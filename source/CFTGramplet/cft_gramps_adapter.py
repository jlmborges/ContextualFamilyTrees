# Contextual Family Trees (CFT) - Gramps addon
# Copyright (C) 2019-2026  José Luís Cabral de Moura Borges
# SPDX-License-Identifier: GPL-2.0-or-later
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; see the LICENSE file.

"""Read-only bridge from Gramps 6.0 records to the CFT people schema.

Converts event dates and family relationships into the compact format used
by preprocessing, retaining Gramps handles for interactive record lookup.
"""
from dataclasses import replace
from time import perf_counter, time
import cProfile
import io
import os
import pstats
import tempfile
from collections import deque

# Developer-only snapshot profiling; enable alongside CFT_PERFORMANCE when needed.
PROFILE_SNAPSHOT = os.environ.get("CFT_PROFILE_SNAPSHOT", "0") == "1"
_DIAGNOSTIC_LINES = deque(maxlen=256)
DIAGNOSTIC_PATH = os.path.join(
    r"C:\temp" if os.name == "nt" else tempfile.gettempdir(),
    "cft_performance.log",
)


def diagnostic_print(message, *, end="\n", flush=True):
    """Keep console output and buffer a copy for writing after the first draw."""
    _DIAGNOSTIC_LINES.append(str(message) + end)
    print(message, end=end, flush=flush)


def flush_diagnostics():
    """Write after timing is captured; logging errors must not break CFT."""
    if not _DIAGNOSTIC_LINES:
        return
    try:
        os.makedirs(os.path.dirname(DIAGNOSTIC_PATH), exist_ok=True)
        with open(DIAGNOSTIC_PATH, "a", encoding="utf-8") as stream:
            stream.write("".join(_DIAGNOSTIC_LINES))
        _DIAGNOSTIC_LINES.clear()
    except OSError as exc:
        print(f"[CFT log] Unable to write {DIAGNOSTIC_PATH}: {exc}", flush=True)
        return
    print(f"[CFT log] {DIAGNOSTIC_PATH}", flush=True)


from contextlib import contextmanager


@contextmanager
def phase_trace(tag):
    """Persist each boundary before proceeding, for opt-in freeze diagnosis."""
    def record(state):
        try:
            os.makedirs(os.path.dirname(DIAGNOSTIC_PATH), exist_ok=True)
            with open(DIAGNOSTIC_PATH, "a", encoding="utf-8") as stream:
                stream.write(f"[CFT phase] time={time():.3f} {tag} {state}\n")
        except OSError:
            pass  # An unavailable diagnostic destination must not stop the tree.

    record("begin")
    started = perf_counter()
    try:
        yield
    except GeneratorExit:
        record("cancelled")
        raise
    except Exception as exc:
        record(f"error={type(exc).__name__} elapsed_ms={(perf_counter() - started) * 1000:.3f}")
        raise
    record(f"end elapsed_ms={(perf_counter() - started) * 1000:.3f}")


def trace_phase(tag, operation, *args, **kwargs):
    with phase_trace(tag):
        return operation(*args, **kwargs)


from gramps.gen.lib import Date, EventType, EventRoleType, Person, FamilyRelType, ChildRefType
from gramps.gen.utils.db import get_birth_or_fallback, get_death_or_fallback
from gramps.gen.display.name import displayer
from cft_preprocessing import CFTDate, marriage_date_key, merge_family_order


def normalized_date(d):
    """Read structured date fields using Gramps' Gregorian conversion.

    Never mutate the stored Date. A missing year or text-only date is not
    usable for a CFT timeline. Gramps supplies the chronological sort value.
    """
    if d is None or not d.get_year():
        return None
    mod, quality = d.get_modifier(), d.get_quality()
    has_end = mod in (Date.MOD_RANGE, Date.MOD_SPAN) and bool(d.get_stop_date()[2])
    # Gramps returns a new Date; incomplete non-Gregorian dates are converted
    # using its conventional sort date, so avoid implying an exact conversion.
    partial_conversion = (d.get_calendar() != Date.CAL_GREGORIAN and
                          not d.get_month())
    greg = d.to_calendar('gregorian')
    qualifier = 'range' if has_end else {
        Date.MOD_BEFORE: 'before', Date.MOD_TO: 'before',
        Date.MOD_AFTER: 'after', Date.MOD_FROM: 'after',
        Date.MOD_ABOUT: 'about',
    }.get(mod, {Date.QUAL_ESTIMATED: 'estimated',
                Date.QUAL_CALCULATED: 'calculated'}.get(quality, 'exact'))
    if partial_conversion and qualifier == 'exact':
        qualifier = 'estimated'
    if not greg.get_year():
        return None
    return CFTDate(year=greg.get_year(), month=greg.get_month(),
                   day=greg.get_day(),
                   end_year=greg.get_stop_date()[2] if has_end else None,
                   qualifier=qualifier, sort_value=d.get_sort_value())


def event_from_ref(db, ref):
    """Resolve an event reference, returning None for absent or stale handles."""
    if ref and ref.ref and db.has_event_handle(ref.ref):
        return db.get_event_from_handle(ref.ref)
    return None


def event_date(event):
    """Return the normalized date of an event, or None."""
    return normalized_date(event.get_date_object()) if event is not None else None


def vital_event(db, person, *, death=False):
    """Return a vital event, its CFT date, and whether it is an alternative.

    Gramps chooses the primary birth/death event or an accepted fallback.
    If that event is undated, look for a dated primary fallback using the
    same native event-type predicates and event order. A dated actual
    birth/death always takes precedence. An undated death-related event
    still provides evidence that the person is deceased.
    """
    lookup = get_death_or_fallback if death else get_birth_or_fallback
    actual_type = EventType.DEATH if death else EventType.BIRTH
    event = lookup(db, person)
    value = event_date(event)
    if event is not None and value is None:
        for ref in person.get_primary_event_ref_list():
            candidate = event_from_ref(db, ref)
            if candidate is None or not ref.get_role().is_primary():
                continue
            kind = candidate.get_type()
            is_fallback = (kind.is_death_fallback() if death
                           else kind.is_birth_fallback())
            if not is_fallback:
                continue
            dated = event_date(candidate)
            if dated is not None:
                event, value = candidate, dated
                break
    alternative = event is not None and event.get_type() != actual_type
    if alternative and value is not None:
        # The date describes another event, not the actual birth/death.
        # Use the existing approximate label, without missing-date dots.
        value = replace(value, qualifier='estimated', end_year=None)
    return event, value, alternative


def date_key(value):
    """Provide the chronological sort key used when merging union events."""
    return marriage_date_key(value)


def earliest_date(a, b):
    """Return the earliest non-empty date according to the chronological sort key."""
    return min((x for x in (a, b) if x), key=date_key, default=None)


def latest_date(a, b):
    """Return the latest non-empty date according to the chronological sort key."""
    return max((x for x in (a, b) if x), key=date_key, default=None)


def merge_unions(a, b):
    """One partner entry even when Gramps contains several family records."""
    if b['status'] not in ('M', 'D', 'A'):
        return
    if a['status'] not in ('M', 'D', 'A'):
        a.update(b)
        return
    a['date'] = earliest_date(a['date'], b['date'])
    if b['status'] in ('D', 'A') and (a['status'] not in ('D', 'A') or latest_date(a['split'], b['split']) == b['split']):
        a['status'] = b['status']
        a['split'] = latest_date(a['split'], b['split'])


# Only event types that normally attest to the person's life. Do not use
# burial, probate, cause of death, posthumous events or arbitrary custom types.
LIFE_EVENT_NAMES = (
    'ADOPT', 'ADULT_CHRISTEN', 'BAPTISM', 'BAR_MITZVAH', 'BAS_MITZVAH',
    'BLESS', 'CHRISTEN', 'CONFIRMATION', 'FIRST_COMMUN', 'ORDINATION',
    'CENSUS', 'RESIDENCE', 'OCCUPATION', 'RETIREMENT', 'EDUCATION',
    'DEGREE', 'GRADUATION', 'ELECTED', 'MILITARY_SERV', 'EMIGRATION',
    'IMMIGRATION', 'NATURALIZATION', 'ENGAGEMENT', 'MARRIAGE', 'WILL',
)


def life_event_dates(db, person):
    """Collect dated personal life events, not posthumous records or mentions.

    Accept the primary role; accept explicit living participants in shared
    events too. Date bounds and chronology are validated in preprocessing.
    """
    types = tuple(getattr(EventType, name) for name in LIFE_EVENT_NAMES
                  if hasattr(EventType, name))
    roles = tuple(getattr(EventRoleType, name) for name in
                  ('PRIMARY', 'FAMILY', 'BRIDE', 'GROOM', 'WITNESS', 'GODPARENT',
                   'CELEBRANT', 'CLERGY', 'AIDE', 'INFORMANT')
                  if hasattr(EventRoleType, name))
    dates = []
    for ref in person.get_event_ref_list():
        event = event_from_ref(db, ref)
        if event is None or ref.get_role() not in roles or event.get_type() not in types:
            continue
        value = event_date(event)
        if value:
            dates.append(value)
    return dates


class ReadMetrics:
    """Opt-in diagnostics for one scene rebuild (no change to caching)."""

    def __init__(self):
        self.started = perf_counter()
        self.snapshot_reused = None
        self.snapshot_profile = None
        self.snapshot_seconds = 0.0
        self.preprocessing_seconds = 0.0
        self.snapshot_people = 0
        self.snapshot_families = 0
        self.data = {kind: {'calls': 0, 'handles': set(), 'seconds': 0.0,
                            'cache_hits': 0, 'lookups': 0}
                     for kind in ('person', 'family', 'event', 'has_person', 'has_family', 'has_event')}

    def fetch(self, kind, getter, handle):
        entry = self.data[kind]
        entry['calls'] += 1
        entry['handles'].add(handle)
        start = perf_counter()
        try:
            return getter(handle)
        finally:
            entry['seconds'] += perf_counter() - start

    def lookup(self, kind, hit):
        entry = self.data[kind]
        entry['lookups'] += 1
        entry['cache_hits'] += int(hit)

    def report(self, generations, scenes):
        elapsed = perf_counter() - self.started
        cache = {True: 'hit', False: 'miss', None: 'not reached'}[self.snapshot_reused]
        lines = [f'[CFT performance] ancestors={generations}; scenes={scenes}; '
                 f'snapshot_cache={cache}; rebuild={elapsed * 1000:.3f} ms',
                 f'  snapshot={self.snapshot_seconds * 1000:.3f} ms; '
                 f'snapshot_people={self.snapshot_people}; snapshot_families={self.snapshot_families}; '
                 f'preprocessing={self.preprocessing_seconds * 1000:.3f} ms; '
                 f'other_rebuild={(elapsed - self.snapshot_seconds - self.preprocessing_seconds) * 1000:.3f} ms']
        for kind, entry in self.data.items():
            distinct = len(entry['handles'])
            name = (f'{kind}_handle' if kind.startswith('has_')
                    else f'get_{kind}_from_handle')
            line = (f'  {name}: calls={entry["calls"]}; '
                    f'distinct={distinct}; repeated={entry["calls"] - distinct}; '
                    f'time={entry["seconds"] * 1000:.3f} ms')
            if kind in ('person', 'family', 'event', 'has_event', 'has_person'):
                line += (f'; reader_lookups={entry["lookups"]}; '
                         f'reader_cache_hits={entry["cache_hits"]}')
            lines.append(line)
        diagnostic_print('\n'.join(lines), flush=True)
        if self.snapshot_profile is not None:
            self.report_snapshot_profile()

    def report_snapshot_profile(self):
        """Print profiling data after capturing the rebuild elapsed time."""
        output = io.StringIO()
        stats = pstats.Stats(self.snapshot_profile, stream=output).strip_dirs()
        output.write('\n[CFT profile] SNAPSHOT: cumulative time (includes subcalls)\n')
        stats.sort_stats('cumulative').print_stats(18)
        output.write('\n[CFT profile] SNAPSHOT: self time (excludes subcalls)\n')
        stats.sort_stats('time').print_stats(15)
        output.write('\n[CFT profile] SNAPSHOT: selected database and adapter functions\n')
        stats.sort_stats('cumulative').print_stats(
            r'\((?:get_(?:person|family|event)_from_handle|has_(?:person|family|event)_handle|'
            r'get_birth_or_fallback|get_death_or_fallback|event_from_ref|event_date|'
            r'vital_event|life_event_dates|normalized_date|to_calendar|read_person|'
            r'read_union|biological_links|biological_parents)\)$')
        diagnostic_print(output.getvalue(), end='', flush=True)


class MeasuredDatabase:
    """Forward reads without caching, including calls by Gramps' vital-event helpers."""

    def __init__(self, db, metrics):
        self._db = db
        self._metrics = metrics

    def __getattr__(self, name):
        return getattr(self._db, name)

    def get_person_from_handle(self, handle):
        return self._metrics.fetch('person', self._db.get_person_from_handle, handle)

    def has_person_handle(self, handle):
        return self._metrics.fetch('has_person', self._db.has_person_handle, handle)

    def get_family_from_handle(self, handle):
        return self._metrics.fetch('family', self._db.get_family_from_handle, handle)

    def has_family_handle(self, handle):
        return self._metrics.fetch('has_family', self._db.has_family_handle, handle)

    def get_event_from_handle(self, handle):
        return self._metrics.fetch('event', self._db.get_event_from_handle, handle)

    def has_event_handle(self, handle):
        return self._metrics.fetch('has_event', self._db.has_event_handle, handle)

class SnapshotCachedDatabase:
    """Memoize event reads and person/event existence checks per snapshot.

    Also covers reads by the native Gramps birth/death fallback helpers.
    Keep the caches separate: a false existence check or a missing event
    is cached as returned by the database, and exceptions are not cached.
    """

    def __init__(self, db, metrics=None):
        self._db = db
        self._metrics = metrics
        self._events = {}
        self._exists = {}
        self._person_exists = {}

    def __getattr__(self, name):
        return getattr(self._db, name)

    def _lookup(self, kind, cache, getter, handle):
        hit = handle in cache
        if self._metrics is not None:
            self._metrics.lookup(kind, hit)
        if not hit:
            cache[handle] = getter(handle)
        return cache[handle]

    def get_event_from_handle(self, handle):
        return self._lookup('event', self._events,
                            self._db.get_event_from_handle, handle)

    def has_event_handle(self, handle):
        return self._lookup('has_event', self._exists,
                            self._db.has_event_handle, handle)

    def has_person_handle(self, handle):
        return self._lookup('has_person', self._person_exists,
                            self._db.has_person_handle, handle)


class ScopedReader:
    """Follow Gramps handles for one active person's CFTs, not the whole tree.

    Raw records are memoized only for this read. Normalized records are built
    only for the couples and their displayed children. Extra family links are
    inspected to classify biological parentage and descendant status.
    """

    def __init__(self, db, metrics=None):
        measured_db = MeasuredDatabase(db, metrics) if metrics is not None else db
        self.db = SnapshotCachedDatabase(measured_db, metrics)
        self.metrics = metrics
        self.persons = {}
        self.families = {}
        self.family_data = {}
        self.links = {}
        self.child_orders = {}
        self.parents = {}
        self.warnings = []
        self.warning_owners = []

    def warn(self, handle, message):
        self.warnings.append(message)
        self.warning_owners.append(handle)

    def person(self, handle):
        hit = handle in self.persons
        if self.metrics is not None:
            self.metrics.lookup('person', hit)
        if not hit:
            if handle and self.db.has_person_handle(handle):
                self.persons[handle] = self.db.get_person_from_handle(handle)
            else:
                self.persons[handle] = None
        return self.persons[handle]

    def family(self, handle):
        hit = handle in self.families
        if self.metrics is not None:
            self.metrics.lookup('family', hit)
        if not hit:
            if handle and self.db.has_family_handle(handle):
                self.families[handle] = self.db.get_family_from_handle(handle)
            else:
                self.families[handle] = None
        return self.families[handle]

    def person_id(self, handle):
        person = self.person(handle)
        return person.get_gramps_id() if person is not None else ''

    def family_record(self, handle):
        if handle not in self.family_data:
            family = self.family(handle)
            if family is None:
                return None
            self.family_data[handle] = self.read_union(family)
        return self.family_data[handle]

    def read_union(self, family):
        db = self.db
        hid = self.person_id(family.get_father_handle())
        mid = self.person_id(family.get_mother_handle())
        marriage = None
        split = None
        has_marriage = False
        split_status = None
        is_married = family.get_relationship() == FamilyRelType.MARRIED
        for ref in family.get_event_ref_list():
            event = event_from_ref(db, ref)
            if event is None:
                continue
            kind = event.get_type()
            if kind == EventType.MARRIAGE:
                candidate = event_date(event)
                marriage = earliest_date(marriage, candidate)
                has_marriage = True
            elif kind in (EventType.DIVORCE, EventType.ANNULMENT):
                candidate = event_date(event)
                if not split_status or latest_date(split, candidate) == candidate:
                    split = latest_date(split, candidate)
                    split_status = 'A' if kind == EventType.ANNULMENT else 'D'
        status = split_status or ('M' if has_marriage or is_married else 'O')
        return {'id': family.get_gramps_id(), 'father': hid, 'mother': mid, 'date': marriage, 'split': split, 'status': status}

    def biological_links(self, handle):
        """Map child handles to biological parent handle pairs in this family."""
        if handle not in self.links:
            links = {}
            family = self.family(handle)
            if family is not None:
                fh, mh = family.get_father_handle(), family.get_mother_handle()
                father = fh if self.person(fh) is not None else ''
                mother = mh if self.person(mh) is not None else ''
                for ref in family.get_child_ref_list():
                    if not ref.ref or not self.db.has_person_handle(ref.ref):
                        continue
                    f = father if ref.get_father_relation() == ChildRefType.BIRTH else ''
                    m = mother if ref.get_mother_relation() == ChildRefType.BIRTH else ''
                    if f or m:
                        links.setdefault(ref.ref, []).append((f, m))
            self.links[handle] = links
        return self.links[handle]

    def biological_child_order(self, handle):
        """Return source child order for each biological parent pair in a family."""
        if handle not in self.child_orders:
            orders = {}
            # biological_links iterates the original Gramps child reference list.
            for child, pairs in self.biological_links(handle).items():
                child_id = self.person_id(child)
                for father, mother in dict.fromkeys(pairs):
                    pair = (self.person_id(father), self.person_id(mother))
                    if child_id:
                        orders.setdefault(pair, []).append(child_id)
            self.child_orders[handle] = {pair: tuple(ids) for pair, ids in orders.items()}
        return self.child_orders[handle]

    def biological_parents(self, handle):
        if handle not in self.parents:
            person = self.person(handle)
            order = dict.fromkeys([person.get_main_parents_family_handle(),
                                   *person.get_parent_family_handle_list()])
            biological = [(f, m) for family in order
                          for f, m in self.biological_links(family).get(handle, ())]
            complete = list(dict.fromkeys((f, m) for f, m in biological
                                          if f and m and f != m))
            if len(complete) > 1:
                self.warn(handle, f'{person.get_gramps_id()}: multiple biological parental couples; one selected')
            # Prefer complete biological parentage; otherwise keep the first
            # recorded partial pair. Never combine unrelated partial records.
            partial = next(((f, m) for f, m in biological if bool(f) != bool(m)), ('', ''))
            self.parents[handle] = (complete[0] if complete else partial,
                                    tuple(dict.fromkeys(biological)))
        return self.parents[handle]

    def has_biological_descendants(self, person):
        return any(person.handle in pair
                   for fh in person.get_family_handle_list()
                   for pairs in self.biological_links(fh).values()
                   for pair in pairs)

    def read_person(self, handle):
        db = self.db
        person = self.person(handle)
        pid = person.get_gramps_id()
        birth, birth_date, birth_fallback = vital_event(db, person)
        death, death_date, death_fallback = vital_event(db, person, death=True)
        parents, biological = self.biological_parents(handle)
        # Retain the source of the selected biological parent pair, including
        # partial pairs, without changing the existing parentage selection.
        parent_family = next((fh for fh in dict.fromkeys([
            person.get_main_parents_family_handle(),
            *person.get_parent_family_handle_list()])
            if any(parents) and parents in self.biological_links(fh).get(handle, ())), None)
        parents = tuple(self.person_id(h) for h in parents)
        biological_pairs = tuple((self.person_id(f), self.person_id(m))
                                 for f, m in biological)
        p = {'id': pid, 'handle': person.handle, 'name': displayer.display(person), 'sex': {Person.MALE: 'M', Person.FEMALE: 'F', Person.OTHER: 'O'}.get(person.get_gender(), 'U'),
           'birth': birth_date, 'death': death_date, 'life_events': life_event_dates(db, person), 'alive': 'N' if death is not None else 'Y',
           'birth_fallback': birth.handle if birth_fallback else None, 'death_fallback': death.handle if death_fallback else None,
           'father': parents[0], 'mother': parents[1],
           'biological_parent_pairs': biological_pairs,
           'has_biological_descendants': self.has_biological_descendants(person),
           'parent_family_handle': parent_family, 'families': [], 'marriages': []}
        # Read name components separately from the user's display format.
        primary = person.get_primary_name()
        p['name_parts'] = (primary.get_first_name(), primary.get_surname(),
                           tuple((surname.get_prefix(), surname.get_surname(),
                                  surname.get_connector())
                                 for surname in primary.get_surname_list()),
                           ' '.join((primary.get_call_name() or '').split()))
        # Keep the recorded family order, independently of event dates.
        # The separate marriage records retain the merged partner information
        # used for temporal geometry and the legacy chronological summary.
        for fh in dict.fromkeys(person.get_family_handle_list()):
            f = self.family_record(fh)
            if not f:
                continue
            partner = f['mother'] if f['father'] == pid else f['father'] if f['mother'] == pid else ''
            if pid in (f['father'], f['mother']):
                p['families'].append({'handle': fh, **f,
                                      'child_order_by_parents': self.biological_child_order(fh)})
            if partner:
                m = {'spouse': partner, 'date': f['date'], 'split': f['split'], 'status': f['status']}
                existing = next((x for x in p['marriages'] if x['spouse'] == partner), None)
                if existing is None:
                    p['marriages'].append(m)
                else:
                    merge_unions(existing, m)
                    self.warn(handle, f'{pid}: repeated union with {partner}; combined')
        return p

    def complete_root_family(self, fh):
        """Return a family with two distinct, existing partners, or None."""
        family = self.family(fh)
        if family is None:
            return None
        father, mother = family.get_father_handle(), family.get_mother_handle()
        if (father and mother and father != mother
                and self.person(father) is not None and self.person(mother) is not None):
            return family
        return None

    def root_families(self, active):
        """Prefer the person's own complete unions; otherwise their biological parents."""
        self.persons[active.handle] = active
        roots = []
        for fh in dict.fromkeys(active.get_family_handle_list()):
            family = self.complete_root_family(fh)
            if family is not None and active.handle in (family.get_father_handle(), family.get_mother_handle()):
                roots.append(fh)
        if roots:
            return roots, None
        (father, mother), _ = self.biological_parents(active.handle)
        if father and mother and father != mother:
            order = dict.fromkeys([active.get_main_parents_family_handle(),
                                   *active.get_parent_family_handle_list()])
            for fh in order:
                if (father, mother) in self.biological_links(fh).get(active.handle, ()):
                    return [fh], active.get_gramps_id()
        return [], None

    def root_selection(self, active, preferred_handle=None, retain=False):
        """Choose an eligible complete family and merge both partners' stored orders."""
        roots, _focus_id = self.root_families(active)
        if not roots:
            return None, []
        if (preferred_handle in roots or (retain and preferred_handle
                and self.complete_root_family(preferred_handle) is not None)):
            selected = preferred_handle
        else:
            selected = roots[0]
        family = self.complete_root_family(selected)
        if family is None:
            return None, []
        partners = (family.get_father_handle(), family.get_mother_handle())
        ordered_partners = partners[::-1] if active.handle == partners[1] else partners
        handles = merge_family_order(*(self.person(h).get_family_handle_list() for h in ordered_partners))
        if selected not in handles:
            handles.append(selected)
        choices = []
        for fh in handles:
            family = self.complete_root_family(fh)
            if family is None or not any(h in partners for h in
                    (family.get_father_handle(), family.get_mother_handle())):
                continue
            record = self.family_record(fh)
            father = self.person(family.get_father_handle())
            mother = self.person(family.get_mother_handle())
            choices.append((fh, record, displayer.display(father), displayer.display(mother)))
        return selected, choices

    def root_choices(self, active):
        """List complete unions of the initial root couple without reading ancestry."""
        return self.root_selection(active)[1]

    def read(self, active, generations, scope_index=None, root_handle=None):
        return finish_steps(self.read_steps(active, generations, scope_index, root_handle))

    def read_steps(self, active, generations, scope_index=None, root_handle=None):
        """Collect complete root couples and known ancestors, including partial pairs.

        Optionally record the first internal depth at which each normalized
        record is required. This permits an exact shallower people/family
        mapping without retaining any raw Gramps records beyond the read.
        """
        roots, focus_id = self.root_families(active)
        if root_handle is not None:
            # Explicit root handles are authorized by the controller's menu.
            # A partner's other union may not contain the active person.
            if self.complete_root_family(root_handle) is None:
                raise ValueError('Selected family is no longer an eligible root.')
            if root_handle not in roots:
                focus_id = None
            roots = [root_handle]
        queue = deque()
        for fh in roots:
            family = self.family(fh)
            self.family_record(fh)
            queue.append((family.get_father_handle(), family.get_mother_handle(), generations))
        required = {}
        visited = set()
        while queue:
            yield None  # The number of ancestral couples is not known yet.
            father, mother, remaining = queue.popleft()
            if remaining < 1:
                continue
            father = father if self.person(father) is not None else ''
            mother = mother if self.person(mother) is not None else ''
            if not (father or mother):
                continue
            key = (father, mother, remaining)
            if key in visited:
                continue
            visited.add(key)
            handles = tuple(h for h in (father, mother) if h)
            depth = generations - remaining + 1
            for handle in handles:
                required.setdefault(handle, depth)
            unions = dict.fromkeys(fh for handle in handles
                                   for fh in self.person(handle).get_family_handle_list())
            for fh in unions:
                # In a partial pair the other family member may be absent
                # or may be a non-biological parent. Match biological links.
                family = self.family(fh)
                if family is None or (father and mother and
                        (family.get_father_handle(), family.get_mother_handle()) != (father, mother)):
                    continue
                for child, pairs in self.biological_links(fh).items():
                    if (father, mother) in pairs:
                        required.setdefault(child, depth)
            if remaining > 1:
                for handle in handles:
                    (f, m), _ = self.biological_parents(handle)
                    queue.append((f, m, remaining - 1))
        # Deterministic snapshot iteration; child order is supplied separately.
        people = {}
        people_depth = {}
        family_depth = dict.fromkeys(roots, 1)
        for done, handle in enumerate(sorted(required)):
            yield done / len(required)
            p = self.read_person(handle)
            people[p['id']] = p
            if scope_index is not None:
                depth = required[handle]
                people_depth[p['id']] = depth
                for fh in self.person(handle).get_family_handle_list():
                    if fh in self.family_data:
                        family_depth[fh] = min(depth, family_depth.get(fh, depth))
        if scope_index is not None:
            scope_index.update(people=people_depth, families=family_depth,
                               warnings=tuple(required.get(h, 0) for h in self.warning_owners))
        return people, self.family_data, self.warnings, (tuple(roots), focus_id)


def finish_steps(steps):
    while True:
        try:
            next(steps)
        except StopIteration as finished:
            return finished.value


def snapshot_steps(db, person, generations, metrics=None, scope_index=None, root_handle=None):
    steps = ScopedReader(db, metrics).read_steps(person, generations, scope_index, root_handle)
    if metrics is None or not PROFILE_SNAPSHOT:
        return (yield from steps)
    profile = cProfile.Profile()
    metrics.snapshot_profile = profile
    # Keep unrelated GTK callbacks out of the optional profile.
    while True:
        try:
            progress = profile.runcall(next, steps)
        except StopIteration as finished:
            return finished.value
        yield progress


def snapshot(db, person, generations, metrics=None, scope_index=None, root_handle=None):
    return finish_steps(snapshot_steps(db, person, generations, metrics, scope_index, root_handle))


class SnapshotCache:
    """Deepest normalized snapshot per visited union of the active person.

    No raw Gramps records are retained. The whole set is discarded when the
    database, active person, display name format or relevant records change.
    A None root key preserves the original all-unions API for external callers.
    """

    def __init__(self):
        self.clear()

    def clear(self):
        self._db = None
        self._person = None
        self._name_format = None
        self._entries = {}

    def select(self, db):
        if self._db is not db:
            self.clear()
            self._db = db

    def invalidate(self, db):
        if self._db is db:
            self._entries = {}

    def select_person(self, db, person):
        """Clear other roots even if the new person has no eligible union."""
        self.select(db)
        name_format = (displayer.get_default_format(),
                       tuple(displayer.get_name_format(only_active=False)))
        if self._person != person.handle or self._name_format != name_format:
            self._entries = {}
            self._person = person.handle
            self._name_format = name_format

    def get(self, db, person, generations, metrics=None, root_handle=None):
        return finish_steps(self.get_steps(db, person, generations, metrics, root_handle))

    def get_steps(self, db, person, generations, metrics=None, root_handle=None):
        self.select_person(db, person)
        entries = self._entries
        entry = self._entries.get(root_handle)
        reuse = entry is not None and entry[0] >= generations
        if metrics is not None:
            metrics.snapshot_reused = reuse
        if not reuse:
            index = {}
            data = yield from snapshot_steps(db, person, generations, metrics, index, root_handle)
            entry = (generations, data, index)
            if entries is self._entries and entries.get(root_handle, (0,))[0] < generations:
                entries[root_handle] = entry
        depth, data, index = entry
        if depth == generations:
            return data
        people, families, warnings, roots = data
        return ({pid: p for pid, p in people.items() if index['people'][pid] <= generations},
                {fh: f for fh, f in families.items() if index['families'][fh] <= generations},
                [w for w, depth in zip(warnings, index['warnings']) if depth <= generations],
                roots)


SNAPSHOTS = SnapshotCache()

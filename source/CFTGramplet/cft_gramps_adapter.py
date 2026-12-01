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

from gramps.gen.lib import Date, EventType, EventRoleType, Person, FamilyRelType, ChildRefType
from gramps.gen.utils.db import get_birth_or_fallback, get_death_or_fallback
from gramps.gen.display.name import displayer
from cft_preprocessing import CFTDate, marriage_date_key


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


def snapshot(db):
    """Read people and families once and return (people, families, warnings).

    Family records distinguish married, divorced, annulled and other unions.
    Multiple records for the same partner are merged for the central glyph;
    Gramps records are not modified.
    """
    people = {}
    handles = {}
    family_data = {}
    biological_families = {}
    warnings = []
    persons = list(db.iter_people())
    for person in persons:
        handles[person.handle] = person.get_gramps_id()
    for family in db.iter_families():
        hid = handles.get(family.get_father_handle(), '')
        mid = handles.get(family.get_mother_handle(), '')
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
        family_data[family.handle] = {'id': family.get_gramps_id(), 'father': hid, 'mother': mid, 'date': marriage, 'split': split, 'status': status}
        # Gramps records the relationship to each parent independently.
        # Never infer a birth relationship from family membership alone.
        for ref in family.get_child_ref_list():
            child_id = handles.get(ref.ref)
            if not child_id:
                continue
            father = hid if ref.get_father_relation() == ChildRefType.BIRTH else ''
            mother = mid if ref.get_mother_relation() == ChildRefType.BIRTH else ''
            if father or mother:
                biological_families.setdefault(child_id, []).append(
                    (family.handle, father, mother))
    for person in persons:
        pid = handles[person.handle]
        birth, birth_date, birth_fallback = vital_event(db, person)
        death, death_date, death_fallback = vital_event(db, person, death=True)
        biological = biological_families.get(pid, ())
        # The couple layout requires both biological parents in one record.
        # Keep all biological links for child membership and descendant status,
        # but choose one complete parental couple for the binary ancestry.
        complete = {fh: (father, mother) for fh, father, mother in biological
                    if father and mother and father != mother}
        order = [person.get_main_parents_family_handle(),
                 *person.get_parent_family_handle_list(), *complete]
        parents = next((complete[fh] for fh in order if fh in complete), ('', ''))
        if len(set(complete.values())) > 1:
            warnings.append(f'{pid}: multiple biological parental couples; one selected')
        biological_pairs = tuple(dict.fromkeys((father, mother)
                                 for _, father, mother in biological))
        p = {'id': pid, 'handle': person.handle, 'name': displayer.display(person), 'sex': {Person.MALE: 'M', Person.FEMALE: 'F'}.get(person.get_gender(), 'U'),
           'birth': birth_date, 'death': death_date, 'life_events': life_event_dates(db, person), 'alive': 'N' if death is not None else 'Y',
           'birth_fallback': birth.handle if birth_fallback else None, 'death_fallback': death.handle if death_fallback else None,
           'father': parents[0], 'mother': parents[1],
           'biological_parent_pairs': biological_pairs, 'marriages': []}
        # Read name components separately from the user's display format.
        primary = person.get_primary_name()
        p['name_parts'] = (primary.get_first_name(), primary.get_surname())
        for fh in person.get_family_handle_list():
            f = family_data.get(fh)
            if not f:
                continue
            partner = f['mother'] if f['father'] == pid else f['father'] if f['mother'] == pid else ''
            if partner:
                m = {'spouse': partner, 'date': f['date'], 'split': f['split'], 'status': f['status']}
                existing = next((x for x in p['marriages'] if x['spouse'] == partner), None)
                if existing is None:
                    p['marriages'].append(m)
                else:
                    merge_unions(existing, m)
                    warnings.append(f'{pid}: repeated union with {partner}; combined')
        people[pid] = p
    return people, family_data, warnings


class SnapshotCache:
    """One read-only snapshot for the active database, shared on GTK's main thread.

    Callers must not mutate the returned mappings. Record-change signals
    invalidate the snapshot before a controller requests another scene.
    """

    def __init__(self):
        self.clear()

    def clear(self):
        """Release the database and all cached data."""
        self._db = None
        self._data = None
        self._name_format = None

    def select(self, db):
        """Discard data from a different database, comparing object identity."""
        if self._db is not db:
            self.clear()
            self._db = db

    def invalidate(self, db):
        """Discard the snapshot only if it belongs to the changed database."""
        if self._db is db:
            self._data = None

    def get(self, db):
        """Read lazily; reuse data until records or name formats change."""
        self.select(db)
        name_format = (displayer.get_default_format(),
                       tuple(displayer.get_name_format(only_active=False)))
        if self._data is None or self._name_format != name_format:
            self._data = None
            self._data = snapshot(db)
            self._name_format = name_format
        return self._data


SNAPSHOTS = SnapshotCache()

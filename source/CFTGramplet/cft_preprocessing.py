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

"""In-memory CFT preprocessing, adapted from the standalone implementation.

The legacy field names and binary couple-slot conventions are retained to
preserve the semantics of the original CFT. This module has no dependency
on Gramps or GTK and never writes to the genealogy database.
"""
from collections import deque
from datetime import date
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class CFTDate:
    """Calendar-normalized date data; no dependency on Gramps or GEDCOM text."""

    year: int
    month: int = 0
    day: int = 0
    end_year: Optional[int] = None
    qualifier: str = 'exact'
    sort_value: int = 0


def year(value, which=1):
    """Return the start year, end year (2), or midpoint (3)."""
    if value is None:
        return None
    if value.end_year is not None:
        if which == 2:
            return value.end_year
        if which == 3:
            return round((value.year + value.end_year) / 2)
    return value.year


def month(value):
    """Return the recorded start month, if known."""
    return (value.month or None) if value is not None else None


def marriage_date_key(value):
    """Sort by the Gramps chronological value, keeping unknown dates last.

    Missing month/day precede known month/day when their sort values tie.
    """
    if value is None:
        return (True, 0, 0, 0, 0)
    return (False, value.sort_value, value.year, value.month, value.day)


def certainty(value, *, death=False):
    """Classify the recorded date: s=exact, n=missing, a=before, d=after, e=estimated."""
    if value is None:
        return 'n'
    tag = value.qualifier
    if tag == 'exact':
        return 's'
    if tag == 'before' or (tag == 'range' and death):
        return 'a'
    if tag in ('after', 'range'):
        return 'd'
    return 'e'


def marriage_year(value):
    """Return the marriage year and the certainty used for drawing its line."""
    if value is None:
        return None, 'n'
    if value.qualifier == 'range':
        return year(value, 3), 's'
    return value.year, ('s' if value.qualifier == 'exact' else 'n')

# Family and individual field construction.
def merge_family_order(primary, secondary):
    """Merge two stored sequences, prioritizing the first on conflicts."""
    primary, secondary = tuple(dict.fromkeys(primary)), tuple(dict.fromkeys(secondary))
    handles = tuple(dict.fromkeys((*primary, *secondary)))
    successors = {fh: set() for fh in handles}
    for first, second in zip(primary, primary[1:]):
        successors[first].add(second)

    def reaches(start, target):
        pending, visited = [start], set()
        while pending:
            node = pending.pop()
            if node == target:
                return True
            if node not in visited:
                visited.add(node)
                pending.extend(successors[node])
        return False

    # A conflicting secondary ordering must not reverse the primary sequence.
    for first, second in zip(secondary, secondary[1:]):
        if not reaches(second, first):
            successors[first].add(second)

    # Stable topological order: prefer primary entries when unconstrained.
    incoming = dict.fromkeys(handles, 0)
    for following in successors.values():
        for fh in following:
            incoming[fh] += 1
    ordered = []
    while incoming:
        fh = next(h for h in handles if h in incoming and incoming[h] == 0)
        ordered.append(fh)
        del incoming[fh]
        for following in successors[fh]:
            incoming[following] -= 1
    return ordered


def family_tick_counts(person, current_handle):
    """Count other recorded families before and after the displayed family.

    Use the source adapter's ordered family list, including families without
    marriage events or identified partners. Dates do not determine the order.
    Do not infer a position if the displayed family cannot be identified.
    """
    if not person or not current_handle:
        return 0, 0
    handles = [f['handle'] for f in person.get('families', ())]
    if current_handle not in handles:
        return 0, 0
    index = handles.index(current_handle)
    return index, len(handles) - index - 1


def displayed_family(h, w, ancestor, root_family_handle):
    """Resolve the family represented by this row for edge ticks only.

    Complete ancestral pairs use the same representative record as existing
    navigation when the CFT merges repeated unions. Partial pairs use the
    child's actual recorded parental family.
    """
    if root_family_handle is not None:
        return root_family_handle
    if h and w:
        pair = (h['id'], w['id'])
        candidates = [f for p in (h, w) for f in p.get('families', ())
                      if (f['father'], f['mother']) == pair]
        if candidates:
            return min(candidates, key=lambda f: (marriage_date_key(f['date']),
                                                   f['id'], f['handle']))['handle']
    return ancestor.get('parent_family_handle') if ancestor else None


def ordered_children(candidates, h, w, pair):
    """Use explicit family child order; retain existing membership and deduplication.

    Repeated family records are still merged into one displayed couple. If
    several records contribute children, merge their compatible sequences in
    stored family order, giving the first parent's list priority. Keep the
    result independent of the displayed family/slot so repeated rows retain
    identical child anchors for canonical connector routing.
    Legacy inputs with no explicit order retain chronological ordering.
    """
    by_id = {p['id']: p for p in candidates}
    records = {}
    for parent in (h, w):
        if parent:
            for family in parent.get('families', ()):
                records.setdefault(family['handle'], family)
    ordered = []
    for family in records.values():
        # The Gramps adapter supplies the recorded sequence for each pair.
        by_pair = family.get('child_order_by_parents')
        if by_pair is not None:
            sequence = by_pair.get(pair, ())
        elif (family.get('father') or '', family.get('mother') or '') == pair:
            # Other adapters may supply a single explicit list per family.
            sequence = family.get('child_order', ())
        else:
            sequence = ()
        explicit = list(dict.fromkeys(pid for pid in sequence if pid in by_id))
        if explicit:
            ordered = merge_family_order(ordered, explicit) if ordered else explicit
    seen = set(ordered)
    missing = (p for pid, p in by_id.items() if pid not in seen)
    # A fallback is necessary only for children not covered by source order.
    return [by_id[pid] for pid in ordered] + sorted(
        missing, key=lambda p: (year(p['birth']) is None, year(p['birth']) or 0,
                                month(p['birth']) or 0))


def child_parent_record(child, pair, family_handle, ancestor_id):
    """Resolve the recorded family used by the child symbol in this row.

    Repeated unions with an identical parent pair share a child strip.
    For the connecting child, prefer its selected ancestral family; for
    other children, prefer the row's representative family. If it is not
    among the child's records, fall back to the first matching record in
    Gramps order.
    """
    records = [(fh, biological) for fh, parents, biological
               in child.get('parent_relationships', ()) if parents == pair]
    if records:
        preferred = (child.get('parent_family_handle')
                     if child['id'] == ancestor_id else family_handle)
        return next((record for record in records if record[0] == preferred), records[0])
    return None


def child_is_biological(child, pair, family_handle, ancestor_id):
    """Classify this child symbol; legacy inputs retain their original fallback."""
    record = child_parent_record(child, pair, family_handle, ancestor_id)
    if record is not None:
        return record[1]
    if (child.get('father') or '', child.get('mother') or '') == pair:
        return child.get('parent_biological', True)
    return True


def other_marriages(person, spouse_id):
    """Return legacy chronological marriage order, count and other married partners.

    Retained for compatibility with standalone inputs that do not supply
    an explicit family list, and for the existing additional-marriages
    output. When a family list is supplied, family_tick_counts determines
    the order of the graphical family markers instead.
    """
    if not person:
        return None, 0, []
    marriages = [m for m in person['marriages'] if m['status'] in ('M', 'D', 'A')]
    ordered = sorted(marriages, key=lambda m: marriage_date_key(m['date']))
    order = next((n for n, m in enumerate(ordered, 1) if m['spouse'] == spouse_id), None)
    return order, len(marriages), [m for m in ordered if m['spouse'] != spouse_id]


def couple_marriage(h, w):
    """Find the union between these two people from either partner record."""
    if not h or not w:
        return None
    return next((m for m in h['marriages'] if m['spouse'] == w['id']), None) or next((m for m in w['marriages'] if m['spouse'] == h['id']), None)


def person_fields(p, prefix, marriage, marriage_c, reference_year, max_age, avg_age, wed_age):
    """Construct one partner’s lifespan fields for drawing.

    When dates are missing, use the existing age heuristics to estimate the
    geometry. Preserve the missing-date flags so estimates are not presented
    as recorded dates.
    """
    female = prefix == 'm'
    fields = {f'id_{prefix}': None, f'nome_{prefix}': None, f'name_parts_{prefix}': None, f'sex_{prefix}': None, f'nasc_{prefix}': None,
              f'nasc_{prefix}_month': None, f'nasc_{prefix}_c': None,
              f'last_{prefix}': None, f'last_{prefix}_c': None,
              ('viva_m' if female else 'vivo_h'): None, f'pai_{prefix}': None, f'mae_{prefix}': None}
    if not p:
        return fields
    if 'parent_biological' in p:
        fields[f'parent_biological_{prefix}'] = p['parent_biological']
    b, d = year(p['birth']), year(p['death'])
    bc, dc = certainty(p['birth']), certainty(p['death'], death=True)
    # Keep both recorded bounds for labels, separately from the legacy
    # representative years/flags used by the lifespan geometry.
    for event, field in (('birth', 'nasc'), ('death', 'last')):
        value = p[event]
        if value is not None and value.qualifier == 'range' and value.end_year is not None:
            fields[f'{field}_{prefix}_range'] = (value.year, value.end_year)
    alive = p['alive'].upper()
    if alive in ('TRUE', '1'):
        alive = 'Y'
    if alive in ('FALSE', '0'):
        alive = 'N'
    if d is not None:
        alive = 'N'
    fields.update({f'id_{prefix}': p['id'], f'nome_{prefix}': p['name'], f'name_parts_{prefix}': p.get('name_parts'), f'sex_{prefix}': p.get('sex'), f'pai_{prefix}': p['father'] or None,
                   f'mae_{prefix}': p['mother'] or None, f'nasc_{prefix}': b, f'nasc_{prefix}_month': None, f'nasc_{prefix}_c': bc})
    if d is not None:
        last = year(p['death'], 2) if p['death'].qualifier == 'range' else d
        if b is None:
            b = marriage - wed_age if marriage is not None and marriage_c == 's' else d - avg_age
    elif b is not None:
        if alive == 'N' or reference_year - b > max_age:
            last = min(b + avg_age, reference_year)
            dc = 'n'
            alive = 'N'
        else:
            last = reference_year
            dc = 's'
    elif marriage is not None and marriage_c == 's':
        b = marriage - wed_age
        if reference_year - b > max_age:
            last = b + avg_age
            alive = 'N'
            dc = 'n'
        else:
            last = reference_year
            dc = 's'
    else:
        last = None
    fields[f'nasc_{prefix}'] = b
    fields[f'last_{prefix}'] = last
    fields[f'last_{prefix}_c'] = dc if last is not None else None
    fields['viva_m' if female else 'vivo_h'] = alive or None
    return fields


def child_life_age(child, reference_year, max_age):
    """Age indicating presumed or last-known life; None means insufficient news.

    A recorded but undated death prevents a living assumption. For older
    people, use the latest valid evidence of life, not the date of death
    or a posthumous event. A BEF date is only an upper bound and does not
    establish survival to that year; ranges use their first year.
    """
    b = year(child['birth'])
    if b is None or b > reference_year:
        return None
    age = reference_year - b
    dead = str(child.get('alive', '')).upper() in ('N', 'FALSE', '0')
    if not dead and age <= max_age:
        return age
    evidence = []
    for value in child.get('life_events', ()):
        if certainty(value) == 'a':
            continue
        event_year = year(value)
        if event_year is not None and b <= event_year <= reference_year:
            evidence.append(event_year - b)
    return max(evidence, default=None)


def child_status(child, ancestor_id, descendant_ids, marriage_date, reference_year, max_age, minor_age, infant_age):
    """Classify a child; s includes presumed or last-known life and adult deaths."""
    b, d = year(child['birth']), year(child['death'])
    if child['id'] == ancestor_id:
        return 'a'
    if child['id'] in descendant_ids:
        return 'g'
    if child['marriages']:
        return 'c'
    if d is None:
        return 's' if child_life_age(child, reference_year, max_age) is not None else 'n'
    if b is None:
        return 's' if marriage_date is not None and d - marriage_date > 40 else 'n'
    age = d - b
    if age < infant_age:
        return 'i'
    if age < minor_age:
        return 'm'
    return 's'


def adjust_spouses(r):
    """Align estimated dates with the partner when the existing rules permit it."""
    for field in ('nasc', 'last'):
        h, m = f'{field}_h', f'{field}_m'
        if r.get(h) is None or r.get(m) is None:
            continue
        ch, cm = r.get(h + '_c'), r.get(m + '_c')
        if ch == cm == 'n':
            r[h] = r[m] = (r[h] + r[m]) / 2
        elif ch == 'n' and cm != 'n' and (field == 'nasc' or r.get('vivo_h') == 'N'):
            r[h] = r[m]
        elif ch != 'n' and cm == 'n' and (field == 'nasc' or r.get('viva_m') == 'N'):
            r[m] = r[h]

# Binary ancestry traversal.
def compute(people, root_h, root_m, generations=5, reference_year=None, max_age=95, avg_age=65, wed_age=20, minor_age=18, infant_age=5, root_family_handle=None, root_child_ids=None):
    """Build breadth-first binary couple slots and additional marriage records.

    The internal root slot and generation are both 1; the parent slots of
    slot k are 2*k and 2*k+1. The controller requests one extra generation
    for the child-to-ancestor links at the upper boundary. Empty slots are
    retained. Recorded family and child order takes precedence over dates
    when supplied by the adapter. Legacy inputs retain date-based ordering.
    A pure individual root has no child sequence; a single-parent family
    may supply its exact recorded child sequence.
    Returns (couple_rows, other_marriages), including the legacy chronological
    marriage summary; the input people mapping is not modified.
    """
    root_h, root_m = root_h or '', root_m or ''
    if not (root_h or root_m) or any(pid and pid not in people for pid in (root_h, root_m)):
        raise ValueError('At least one root ID must be known; all supplied IDs must exist.')
    if not 1 <= generations <= 20:
        raise ValueError('generations must be between 1 and 20.')
    reference_year = reference_year or date.today().year
    # Include all recorded children of each pair, not just children whose
    # selected ancestry uses that pair. Keep the legacy snapshot input format.
    children_by_parents = {}
    descendant_ids = {p['id'] for p in people.values()
                      if p.get('has_descendants', p.get('has_biological_descendants', False))}
    for p in people.values():
        for father, mother in {(f or '', m or '') for f, m in p.get('parent_pairs', p.get('biological_parent_pairs', ()))}:
            descendant_ids.update(x for x in (father, mother) if x)
            if (father or mother) and father != mother:
                children_by_parents.setdefault((father, mother), []).append(p)
    # The final internal generation supplies connector anchors, not extra visible couples.
    queue = deque([(1, 1, root_h, root_m, '')])
    output = []
    others = []
    while queue:
        slot, generation, hid, mid, ancestor_id = queue.popleft()
        h, w = people.get(hid), people.get(mid)
        marriage = couple_marriage(h, w)
        cas, cas_c = marriage_year(marriage['date'] if marriage else None)
        split, split_c = marriage_year(marriage['split'] if marriage else None)
        has_couple = h is not None and w is not None
        r = {'id': slot, 'ger': generation, 'cas': cas, 'cas_c': cas_c if has_couple else None,
           'cas_status': marriage['status'] if marriage else None, 'cas_split': split,
           'cas_split_c': ('s' if marriage and not marriage['split'] else split_c) if has_couple else None}
        if slot == 1 and not has_couple:
            r['individual_root'] = True
            if isinstance(root_family_handle, tuple) and root_family_handle[0] == 'individual':
                r['individual_only'] = True
        r.update(person_fields(h, 'h', cas, cas_c, reference_year, max_age, avg_age, wed_age))
        r.update(person_fields(w, 'm', cas, cas_c, reference_year, max_age, avg_age, wed_age))
        family_handle = displayed_family(h, w, people.get(ancestor_id),
                                         root_family_handle if slot == 1 else None)
        for p, spouse, suffix in ((h, mid, 'h'), (w, hid, 'm')):
            # Explicit source family order takes precedence for graphical markers.
            if p is not None and 'families' in p:
                before, after = ((0, len(p['families'])) if r.get('individual_only')
                                 else family_tick_counts(p, family_handle))
                r[f'family_before_{suffix}'] = before
                r[f'family_after_{suffix}'] = after
            # Retain the chronological marriage fields and additional records
            # for compatibility. The renderer uses these fields only when
            # explicit family-marker counts are absent.
            order, total, additional = other_marriages(p, spouse)
            r[f'cas_order_{suffix}'] = order
            r[f'cas_total_{suffix}'] = total
            if order is not None:
                r[f'cas_before_{suffix}'] = order - 1
            else:
                # Legacy fallback without a central marriage: compare known
                # other marriage dates to the estimated label position.
                births = [year(v['birth']) for v in (h, w) if v]
                known_births = [b for b in births if b is not None]
                ref = max(known_births) + 25 if known_births else None
                r[f'cas_before_{suffix}'] = sum(ref is not None and year(item['date']) is not None and year(item['date']) < ref for item in additional)
            for index, item in enumerate(additional, 2):
                others.append({'couple_slot': slot, 'person_role': suffix, 'marriage_index': index, 'spouse_id': item['spouse'],
                    'marriage_date': item['date'], 'marriage_year': year(item['date']), 'status': item['status'], 'split_date': item['split']})
                if index <= 5:
                    r[f'cas{index}d_{suffix}'] = year(item['date'])
                    r[f'cas{index}s_{suffix}'] = item['spouse']
        if h or w:
            child_pair = (hid, mid)
            candidates = children_by_parents.get(child_pair, [])
            if r.get('individual_only'):
                children = []
            elif slot == 1 and root_child_ids is not None:
                # The adapter supplies the selected single-parent family's
                # exact recorded child sequence; do not merge other unions.
                by_id = {child['id']: child for child in candidates}
                children = [by_id[pid] for pid in dict.fromkeys(root_child_ids)
                            if pid in by_id]
            else:
                children = ordered_children(candidates, h, w, (hid, mid))
            r['child_ids'] = [p['id'] for p in children]
            r['child_biological'] = [
                child_is_biological(p, child_pair, family_handle, ancestor_id)
                for p in children]
            # Keep the actual recorded family behind each represented child
            # symbol, using the same resolution as its biological flag.
            r['child_parent_families'] = [
                record[0] if (record := child_parent_record(p, child_pair, family_handle, ancestor_id)) else None
                for p in children]
            r['filhos'] = len(children)
            r['genero'] = ''.join(p['sex'] for p in children)
            # The individual-root arrow does not confer ancestor status on
            # the selected child. Preserve its actual child glyph; retain the
            # ancestor ID itself for selecting the correct parental family.
            glyph_ancestor = '' if generation == 2 and not (root_h and root_m) else ancestor_id
            r['status'] = ''.join(child_status(p, glyph_ancestor, descendant_ids, cas, reference_year, max_age, minor_age, infant_age) for p in children)
        else:
            r.update(filhos=None, genero=None, status=None)
        adjust_spouses(r)
        output.append(r)
        if generation < generations:
            for side, person in enumerate((h, w)):
                father = person['father'] if person else ''
                mother = person['mother'] if person else ''
                father = father if father and father in people else ''
                mother = mother if mother and mother in people else ''
                queue.append((slot * 2 + side, generation + 1, father, mother,
                              person['id'] if father or mother else ''))
    return output, others


def represented_parent_families(rows, visible_generations):
    """Index the parental families of child symbols in the displayed CFT.

    Like the renderer, draw only the first slot of each nonempty parent
    pair. The extra ancestry generation and hidden duplicates do not
    introduce unrelated parental families into the details panel.
    """
    result = {}
    seen = set()
    for row in rows[:2 ** visible_generations - 1]:
        pair = (row.get('id_h'), row.get('id_m'))
        if not any(pair) or pair in seen:
            continue
        seen.add(pair)
        for pid, fh in zip(row.get('child_ids', ()), row.get('child_parent_families', ())):
            if fh is not None:
                result.setdefault(pid, {})[fh] = None
    return {pid: tuple(families) for pid, families in result.items()}

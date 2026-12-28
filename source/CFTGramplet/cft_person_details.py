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

"""Read-only contextual details for a selected CFT individual or child.

Display recorded Gramps events, not the estimates used in CFT geometry.
An absent event, date or place remains absent from the detail view.
"""
from gramps.gen.lib import EventType
from gramps.gen.datehandler import displayer as date_displayer
from gramps.gen.display.place import displayer as place_displayer
from cft_gramps_adapter import event_from_ref, event_date
from cft_preprocessing import marriage_date_key
from gramps.gen.const import GRAMPS_LOCALE as glocale
try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext


def full_name(person):
    """Return the unabridged primary name, falling back to the Gramps ID."""
    return person.get_primary_name().get_regular_name().strip() or person.get_gramps_id()


def event_details(db, event):
    """Return the formatted recorded date and place, when available."""
    if event is None:
        return '', ''
    date = date_displayer.display(event.get_date_object())
    place = ''
    handle = event.get_place_handle()
    if handle and db.has_place_handle(handle):
        place = place_displayer.display_event(db, event)
    return date or '', place or ''


def represented_parents(db, handle, family_handles):
    """Read the actual per-parent relationship for represented families only."""
    parents = []
    seen = set()
    for fh in dict.fromkeys(family_handles):
        if not db.has_family_handle(fh):
            continue
        family = db.get_family_from_handle(fh)
        ref = next((ref for ref in family.get_child_ref_list() if ref.ref == handle), None)
        if ref is None:
            continue
        for parent, get_relation in ((family.get_father_handle(), ref.get_father_relation),
                                     (family.get_mother_handle(), ref.get_mother_relation)):
            if not parent or not db.has_person_handle(parent):
                continue
            relation = str(get_relation())
            key = parent, relation
            if key not in seen:
                seen.add(key)
                parents.append((full_name(db.get_person_from_handle(parent)), relation))
    return parents


def details(db, handle, parent_family_handles=()):
    """Read recorded life events and own families in Gramps family order.

    Each family is listed once, including unmarried and single-parent
    families. Its relationship type uses Gramps' localized display value.
    Marriage events remain in chronological order within each family.
    """
    if not db.has_person_handle(handle):
        return None
    person = db.get_person_from_handle(handle)
    families = []
    has_partner = False
    for fh in dict.fromkeys(person.get_family_handle_list()):
        if not db.has_family_handle(fh):
            continue
        family = db.get_family_from_handle(fh)
        father, mother = family.get_father_handle(), family.get_mother_handle()
        if handle not in (father, mother) or father == mother:
            continue
        partner = mother if handle == father else father
        partner_exists = bool(partner and db.has_person_handle(partner))
        # Reuse the family scan already needed for the details panel.
        has_partner = has_partner or partner_exists
        partner_name = full_name(db.get_person_from_handle(partner)) if partner_exists else _('No partner recorded')
        events = []
        seen = set()
        for ref in family.get_event_ref_list():
            event = event_from_ref(db, ref)
            if event is None or event.get_type() != EventType.MARRIAGE or event.handle in seen:
                continue
            seen.add(event.handle)
            events.append(event)
        events.sort(key=lambda event: marriage_date_key(event_date(event)))
        families.append((str(family.get_relationship()), partner_name,
                         [event_details(db, event) for event in events]))
    return dict(name=full_name(person), id=person.get_gramps_id(),
                birth=event_details(db, event_from_ref(db, person.get_birth_ref())),
                death=event_details(db, event_from_ref(db, person.get_death_ref())),
                parents=represented_parents(db, handle, parent_family_handles),
                families=families, has_partner=has_partner, has_family=bool(families))

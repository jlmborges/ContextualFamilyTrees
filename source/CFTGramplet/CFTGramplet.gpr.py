# SPDX-License-Identifier: GPL-2.0-or-later
#
# Gramps - a GTK+/GNOME based genealogy program
#
# Copyright (C) 2019-2026  José Luís Cabral de Moura Borges
#
# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the Free Software
# Foundation, Inc., 51 Franklin Street, Fifth Floor, Boston, MA 02110-1301 USA.
#

from gramps.version import major_version, VERSION_TUPLE

# Upper limit = the version in Gramps master (beta). This deliberately stops
# the addon from loading after the next release, so it gets retested and
# re-evaluated. Do not widen it without testing.
if (5, 2, 0) <= VERSION_TUPLE <= (6, 2, 0):
    register(
        GRAMPLET,
        # Identity
        id="CFTGramplet",
        name=_("Contextual Family Trees"),
        description=_(
            "Contextual Family Trees - active person, spouses and their parental families"
        ),
        version="0.9.0",  # build 20261130.2014
        # Compatibility and status
        gramps_target_version=major_version,
        status=BETA,
        # Loading
        fname="CFTGramplet.py",
        gramplet="CFTGramplet",
        gramplet_title=_("Contextual Family Trees"),
        navtypes=["Person"],
        height=100,
        expand=True,
        # People
        authors=["José Luís Cabral de Moura Borges"],
        # Help
        help_url="https://pages.up.pt/~up211706/cft/contextual-family-tree.html",
        # help_url="https://github.com/jlmborges?tab=repositories",
        # help_url="https://pages.up.pt/~up211706/index.html",
        # help_url="https://pages.up.pt/~up211706/cft/contextual-family-tree.html",
        # help_url="https://pages.up.pt/~up211706/visualgenealogy/visualgenealogy.html",
        # help_url="https://www.facebook.com/visualgenealogy/",
        # help_url="https://gramps.discourse.group/t/idea-for-a-new-navigational-view/575/9",        
    )

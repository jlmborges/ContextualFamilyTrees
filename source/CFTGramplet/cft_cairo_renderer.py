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

"""Native Cairo renderer for Contextual Family Trees (CFT type 3).

Layout uses normalized coordinates, with the origin at the lower left.
The Painter converts these coordinates to Cairo canvas coordinates. The same
drawing primitives serve preview, vector PDF, raster export and hit testing.
No Matplotlib, NumPy or external interpreter is required.
"""
from dataclasses import dataclass, replace
from datetime import date
from typing import NamedTuple
import math
try:
    from gramps.gen.const import GRAMPS_LOCALE as glocale
    try:
        _ = glocale.get_addon_translator(__file__).gettext
    except ValueError:
        _ = glocale.translation.gettext
except ImportError:  # standalone use outside Gramps
    def _(message):
        return message

MALE = '#c9e6ed'
FEMALE = '#ffa5a5'
OTHER = '#fcf3d6'
UNKNOWN = '#ebebeb'
BACKGROUND = '#ffffff'
CFT_PALETTE = {'male_color': MALE, 'female_color': FEMALE, 'other_color': OTHER, 'unknown_color': UNKNOWN}
GRAMPS_COLOR_KEYS = {
    'male_color': 'colors.male-alive',
    'female_color': 'colors.female-alive',
    'other_color': 'colors.other-alive',
    'unknown_color': 'colors.unknown-alive',
}
INK = '#303030'
STROKE = '#555555'
UNION_LINE_WEIGHT = .9
# Reference slot height plus half a slot of whitespace (1.5 slots total).
MAX_GENERATION_GAP_FACTOR = .5
METADATA_LINE_PITCH = .050
ASPECT = 1.618
LEGEND_ASPECT = 660 / 760

# Prefer a concrete installed family rather than a platform-dependent alias.
# Helvetica is deliberately late because legacy versions can cause macOS issues.
FONT_FALLBACKS = ('Helvetica Neue', 'Segoe UI', 'Arial', 'DejaVu Sans',
                  'Noto Sans', 'Liberation Sans', 'Helvetica', 'Sans')
_GENERIC_FAMILIES = {'sans', 'sans-serif', 'serif', 'monospace', 'system-ui',
                     'cursive', 'fantasy'}


def installed_font_families(pango):
    """Concrete families exposed by the same PangoCairo backend as the plot."""
    if not pango:
        return []
    try:
        font_map = pango[1].FontMap.get_default()
        return sorted({family.get_name() for family in font_map.list_families()
                       if family.get_name().casefold() not in _GENERIC_FAMILIES},
                      key=str.casefold)
    except (AttributeError, RuntimeError, TypeError, ValueError):
        return []


def _gtk_font_name():
    """Read the current GTK interface default, without requiring GTK headlessly."""
    try:
        from gi.repository import Gtk
        settings = Gtk.Settings.get_default()
        return settings.get_property('gtk-font-name') if settings else None
    except (ImportError, AttributeError, RuntimeError, TypeError, ValueError):
        return None


def resolve_font_family(requested='', pango=None, families=None):
    """Resolve an installed family for the plot, ignoring GTK's size and style.

    An empty preference follows GTK. A removed custom family falls back to
    that default, then the explicit cross-platform alternatives. Resolve once
    per paint so measurement and drawing share the same family.
    """
    if not pango:
        return requested or 'Sans'  # Cairo's standalone toy-font backend.
    Pango, PangoCairo = pango
    available = {name.casefold(): name for name in (
        installed_font_families(pango) if families is None else families)}

    def installed(name):
        return available.get((name or '').casefold())

    if installed(requested):
        return installed(requested)
    try:
        native = _gtk_font_name()
        if native:
            desc = Pango.FontDescription(native)
            if installed(desc.get_family()):
                return installed(desc.get_family())
            # GTK may name a generic alias. Ask Pango which concrete family
            # it resolves to, and accept it only if the backend lists it.
            font_map = PangoCairo.FontMap.get_default()
            font = font_map.load_font(font_map.create_context(), desc)
            if font:
                family = installed(font.describe().get_family())
                if family:
                    return family
    except (AttributeError, RuntimeError, TypeError, ValueError):
        pass
    return next((available[name.casefold()] for name in FONT_FALLBACKS
                 if name.casefold() in available),
                ', '.join(FONT_FALLBACKS))

# Shared visual preferences; export has a separate font-size setting.
DEFAULT_OPTIONS = {
    'font_family': '', 'font_factor': 1.0, 'title_font_factor': 1.0, 'name_length': 25, 'line_factor': 1.0, 'box_width_factor': 1.0,
    'long_arrow_offset_x': 0.0, 'long_arrow_offset_y': 0.0,
    'long_return_offset_x': 0.0, 'long_return_offset_y': 0.0,
    'arrow_return_clearance': 1.0, 'arrow_return_vertical_clearance': 1.0,
    'arrow_curvature': 1.0, 'long_arrow_curvature': 1.0, 'arrowhead_factor': 1.0, 'ring_alpha': .45, 'missing_dot_factor': 1.0,
    'show_title': True, 'show_footer': True, 'show_dates': True, 'show_ages': True,
    'annotation': '', 'annotation_anchor_x': 1.5, 'annotation_anchor_y': 25.,
    'annotation_font_factor': 1.0,
    'annotation_width': 30,
    'multiple_marriages': True, 'show_individual_root': False, 'show_interaction_hints': True, 'max_age': 95,
    'auto_couple_span': True, 'couple_time_span': 100,
    'use_gramps_colors': False, 'parental_family_order': 'biological',
}

OPTION_RANGES = {
    'font_factor': (.5, 2.0), 'title_font_factor': (.5, 2.0), 'name_length': (4, 30),
    'long_arrow_offset_x': (-1., 1.), 'long_arrow_offset_y': (-1., 1.),
    'long_return_offset_x': (-1., 1.), 'long_return_offset_y': (-1., 1.),
    'arrow_return_clearance': (0., 2.5), 'arrow_return_vertical_clearance': (0., 2.5),
    'box_width_factor': (.5, 3.0), 'line_factor': (.5, 3.0), 'arrow_curvature': (0., 2.5), 'long_arrow_curvature': (0., 2.5), 'arrowhead_factor': (.3, 2.0),
    'ring_alpha': (0., 1.), 'missing_dot_factor': (.25, 2.), 'max_age': (65, 130),
    'couple_time_span': (100, 250), 'annotation_font_factor': (.5, 2.),
    'annotation_width': (10, 50),
    'annotation_anchor_x': (0., 100.), 'annotation_anchor_y': (0., 100.),
}


def visual_options(raw=None):
    """Merge and validate persisted visual preferences against supported ranges."""
    result = DEFAULT_OPTIONS.copy()
    if not isinstance(raw, dict):
        return result
    for key, (lo, hi) in OPTION_RANGES.items():
        try:
            n = float(raw.get(key, result[key]))
            if math.isfinite(n):
                result[key] = int(max(lo, min(hi, n))) if key in ('name_length', 'max_age', 'couple_time_span', 'annotation_width') else max(lo, min(hi, n))
        except (TypeError, ValueError, OverflowError):
            pass
    # Existing preferences retain their previous curvature on both link classes.
    if 'long_arrow_curvature' not in raw:
        result['long_arrow_curvature'] = result['arrow_curvature']
    for key in ('show_title', 'show_footer', 'show_dates', 'show_ages', 'multiple_marriages', 'show_individual_root', 'show_interaction_hints', 'auto_couple_span', 'use_gramps_colors'):
        if isinstance(raw.get(key), bool):
            result[key] = raw[key]
    order = raw.get('parental_family_order')
    if order in ('biological', 'non_biological', 'gramps'):
        result['parental_family_order'] = order
    family = raw.get('font_family')
    if isinstance(family, str) and len(family) <= 256 and not any(ord(c) < 32 for c in family):
        result['font_family'] = family.strip()
    if isinstance(raw.get('annotation'), str):
        result['annotation'] = raw['annotation']
    # Migrate the old right-corner selection without discarding the note.
    if 'annotation_anchor_x' not in raw and raw.get('annotation_position') == 'right':
        result['annotation_anchor_x'] = 98.5 - result['annotation_width']
    # Legacy custom colors are deliberately ignored: CFT has two palette modes.
    return result


def gender_palette(use_gramps_colors=False):
    """Resolve the four fills from the active Gramps scheme, or the paper.

    Use the alive fill colors for every lifespan state, since vital status is
    encoded separately in CFT. Never persist copies of the Gramps colors.
    """
    palette = CFT_PALETTE.copy()
    if not use_gramps_colors:
        return palette
    try:
        from gramps.gen.config import config
        scheme = config.get('colors.scheme')
        if scheme not in (0, 1):
            return palette
    except (ImportError, KeyError, TypeError, ValueError):
        return palette
    for key, setting in GRAMPS_COLOR_KEYS.items():
        try:
            value = config.get(setting)[scheme]
            if (isinstance(value, str) and len(value) == 7 and value.startswith('#')
                    and all(c in '0123456789abcdefABCDEF' for c in value[1:])):
                palette[key] = value.lower()
        except (KeyError, IndexError, TypeError, ValueError):
            pass  # Keep the CFT color if the native setting is unavailable.
    return palette


def person_color(options, sex):
    """Use recorded gender consistently for spouses, rings and child glyphs."""
    key = {'M': 'male_color', 'H': 'male_color', 'F': 'female_color',
           'O': 'other_color'}.get(sex, 'unknown_color')
    return options[key]


@ dataclass(frozen=True)
class Position:
    """Normalized position of a couple in a binary generation slot."""
    row: int
    generation: int
    x: float
    y: float

@ dataclass(frozen=True)
class Layout:
    """Base glyph dimensions and generation-specific couple widths."""
    positions: tuple
    box_width: float
    box_height: float
    max_children: int
    max_age: int
    individual_root: bool = False
    box_width_factor: float = 1.0
    generation_width_limits: tuple = ()

    def generation_width_factor(self, generation):
        # The single root retains the width of one box in its parental pair.
        if self.individual_root and generation == 0:
            return 1.35
        return {0: 1.5, 1: 1.35, 2: 1.2}.get(generation, 1.0)

    def width_at(self, generation):
        """Adjust generation-specific couple width without changing heights."""
        base = self.box_width * self.generation_width_factor(generation)
        # A single root expands its occupied ancestry half to the full plot.
        # Generation 1 therefore has one slot, not two.
        depth = max(0, generation - int(self.individual_root))
        # The slot cap does not reduce the base width; a user-selected factor
        # below 1.0 can explicitly narrow the boxes.
        available = max(base, .975 / 2 ** depth - .002)
        width = min(base * self.box_width_factor, available)
        if generation < len(self.generation_width_limits):
            width = min(width, self.generation_width_limits[generation])
        return width


def number(row, key):
    """Read a finite numeric field from a preprocessed couple row."""
    try:
        v = float(row.get(key))
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def layout_for(rows, n, options=None, reference_year=None):
    """Lay out binary slots using one shared temporal scale for all couples.

    Automatic mode preserves the original lifespan-based scale. Manual
    mode sets the years represented by the reference box height; it does
    not clip lifespans or change the genealogical estimates.
    """
    if not 2 <= n <= 7 or len(rows) != 2 ** (n + 1) - 1:
        raise ValueError('Expected complete binary slots with an auxiliary generation.')
    if any(r.get('id') != i + 1 for i, r in enumerate(rows)):
        raise ValueError('Non-consecutive binary slots.')
    h = min(.25, .975 / n)
    individual = bool(rows[0].get('individual_root'))
    w = min(.08, .975 / 2 ** (n - 1 - int(individual)) - .002) * (1.4 if n <= 4 else 1.)
    ys = [.25 if n < 4 else .20 if n == 4 else .15 if n == 5 else .10]
    for g in range(1, n + 1):
        if g == 1:
            y = .20 if n > 5 else .25 if n == 5 else ys[-1] + h * (.5 if n == 4 else 1.25)
        else:
            y = ys[-1] + h
        ys.append(y)
    pos = []
    for i in range(len(rows)):
        g = (i + 1).bit_length() - 1
        k = i - (2 ** g - 1)
        x = (k + .5) / 2 ** g
        if individual and g:
            # Expand only the occupied half of the binary root. The parental
            # family and all its ancestors follow the ordinary binary layout.
            root_half = 0 if rows[0].get('id_h') else 1
            x = 2 * x - root_half
        pos.append(Position(i, g, x, ys[g]))
    # Preserve the standalone minimum of 10 child positions, but accommodate
    # large sibships at every displayed depth rather than clipping them.
    max_children = max([10] + [int(number(r, 'filhos') or 0) for r in rows])
    ages = []
    for r in rows:
        for s in ('h', 'm'):
            b, d = number(r, 'nasc_' + s), number(r, 'last_' + s)
            if b is not None and d is not None:
                ages.append(d - b)
    max_age = max(100, 10 * math.ceil(max(ages, default=100) / 10))
    opts = visual_options(options)
    if not opts['auto_couple_span']:
        max_age = opts['couple_time_span']
    # Preserve the reference font, child and ring sizes.
    lay = Layout(tuple(pos), w, h, max_children, max_age,
                 individual_root=individual, box_width_factor=opts['box_width_factor'])
    return lay


def limit_cross_generation_widths(rows, lay, n, year):
    """Reduce only extra width where vertical box envelopes can intersect.

    Same-generation clearance is already ensured by width_at. A pair with
    overlapping vertical envelopes also needs horizontal separation. Keep
    generation widths uniform and never reduce below the original width,
    even if existing vertical geometry already gives an overlap.
    """
    widths = [lay.width_at(g) for g in range(n)]
    base = [lay.box_width * lay.generation_width_factor(g) for g in range(n)]
    envelopes = []
    seen = set()
    for row, pos in zip(rows[:2 ** n - 1], lay.positions):
        key = couple_key(row)
        if not key or key in seen:
            continue
        seen.add(key)
        bounds = person_box_bounds(row, pos, lay, year)
        if bounds:
            envelopes.append((pos.generation, pos.x,
                              min(lo for lo, hi in bounds), max(hi for lo, hi in bounds)))
    for i, (g, x, low, high) in enumerate(envelopes):
        for h, xx, other_low, other_high in envelopes[i+1:]:
            if g == h or high <= other_low or other_high <= low:
                continue
            # Keep at least the baseline clearance when possible. Any
            # baseline overlap is pre-existing and must not be worsened.
            limit = max(base[g] + base[h], 2. * max(0., abs(x - xx) - .002))
            total = widths[g] + widths[h]
            if total > limit:
                extra_g, extra_h = widths[g] - base[g], widths[h] - base[h]
                extra = extra_g + extra_h
                if extra > 0.:
                    fraction = max(0., min(1., (limit - base[g] - base[h]) / extra))
                    widths[g] = base[g] + extra_g * fraction
                    widths[h] = base[h] + extra_h * fraction
    if lay.individual_root:
        # Keep the root box equal to a box in the parental pair even when
        # only one of these generations reaches a cross-generation limit.
        widths[0] = widths[1] = min(widths[0], widths[1])
    return replace(lay, generation_width_limits=tuple(widths))


def couple_key(row):
    """Identify a nonempty pair, including a single known ancestor."""
    h, m = row.get('id_h'), row.get('id_m')
    return (h, m) if h or m else None


def year_text(year, certain, living=False, current_year=None):
    """Format a year with its certainty marker; omit the living endpoint."""
    if year is None or (living and int(year) == current_year):
        return ''
    if certain == 'n':
        return '?'
    return {'e': '~', 'a': '<', 'd': '>'}.get(certain, '') + str(int(year))


def date_label(p, prefix, year, certain, bounds, size, max_width,
               living=False, current_year=None):
    """Preserve both range endpoints, independently of geometric year.
    
    Prefer four digits for each year; abbreviate the second year only
    within the same century if necessary. Fit the resulting range rather
    than letting ordinary name-style ellipsizing hide its upper bound.
    Other date labels retain their exact prior rendering.
    """
    if not bounds:
        value = year_text(year, certain, living, current_year)
        return (prefix + ' ' + value, size) if value else ('', size)
    first, last = map(int, bounds)
    full = f'{prefix} {first}–{last}'
    limit = max_width * .98  # Pango rounds its logical width to pixels.
    if p.text_fits(full, size, limit):
        return full, size
    compact = full
    if 1000 <= first <= 9999 and first != last and first // 100 == last // 100:
        compact = f'{prefix} {first}–{last % 100:02d}'
    if p.text_fits(compact, size, limit):
        return compact, size
    # A narrow slot or cross-century range may still need a smaller font.
    # Measure with the actual renderer; never remove a recorded endpoint.
    for _ in range(32):
        width = p.text_width(compact, size)
        if width <= limit:
            break
        size *= min(.90, .98 * limit / max(width, 1e-12))
    return compact, size


# Common particles embedded in legacy, unstructured name fields.
NAME_PARTICLES = frozenset(('de', 'da', 'do', 'e', 'd’', "d'",
                            'di', 'du', 'la', 'le', 'el', 'y'))


def name_words(value):
    tokens = str(value or '').split()
    return [t for t in tokens if t.casefold().strip(',') not in NAME_PARTICLES] or tokens


# Given-name fields sometimes contain a compound family name (e.g. Van
# Zeller). Keep its particles attached to the following significant word.
GIVEN_NAME_PARTICLES = NAME_PARTICLES | frozenset(('van', 'von', 'den', 'der',
                                                  'dos', 'das', 'del', 'della', 'bin', 'al'))


def given_name_words(value):
    """Return meaningful given-name units without dangling particles."""
    tokens = str(value or '').split()
    if len(tokens) <= 1:
        return tokens
    units, pending = [], []
    for token in tokens:
        if token.casefold().strip(',') in GIVEN_NAME_PARTICLES:
            pending.append(token)
        else:
            units.append(' '.join(pending + [token]))
            pending.clear()
    # Do not add a trailing particle to an otherwise usable label. If no
    # significant word exists, preserve the original recorded text as a unit.
    return units or [' '.join(tokens)]


def shorten_name_unit(unit, max_length):
    """Abbreviate significant words, never split off a compound's prefix."""
    return ' '.join(word[:4] + '.' if len(word) > max_length and
                    word.casefold() not in GIVEN_NAME_PARTICLES else word
                    for word in unit.split())


def surname_words(parts):
    """Select label words from recorded surname components, not display order.

    Keep significant prefixes available for wide labels. A structured
    hyphen or nonbreaking connector joins the adjacent surname words;
    other connectors are not themselves surname words. Legacy compound
    surname fields still need word selection within their free text.
    """
    if len(parts) < 3 or parts[2] is None:
        return name_words(parts[1])
    result = []
    previous_connector = ''
    for prefix, surname, connector in parts[2]:
        core = name_words(surname)
        if not core:
            continue
        prefixes = [t for t in str(prefix or '').split()
                    if t.casefold() not in NAME_PARTICLES]
        if result and previous_connector in ('-', '‐', '‑', '\u00a0'):
            result[-1] += previous_connector + ' '.join(prefixes + core[:1])
            result.extend(core[1:])
        else:
            result.extend(prefixes + core)
        previous_connector = str(connector or '').strip(' ')
    return result


def call_name(parts):
    """Optional fourth name component; accept older standalone payloads."""
    return str(parts[3] or '').strip() if parts and len(parts) > 3 else ''


def recorded_given_names(parts):
    # Treat a compound Call Name as one unit, rather than dropping its second word.
    preferred = call_name(parts)
    return [preferred] if preferred else given_name_words(parts[0])


def display_name(name, max_length=25, parts=None):
    """Extract the first given name and last surname for a narrow box."""
    if parts is not None:
        given = recorded_given_names(parts)
        surname = surname_words(parts)
        # Do not infer a surname from the given-name field (or vice versa).
        words = [given[0] if given else '', surname[-1] if surname else '']
    else:
        # Compatibility for standalone payloads without Gramps name fields.
        name = str(name or '').strip()
        if ',' in name:
            surname, given = name.split(',', 1)
            a, b = given_name_words(given), name_words(surname)
            words = [a[0] if a else '', b[-1] if b else '']
        else:
            a = name.split()
            words = [a[0] if a else '', a[-1] if len(a) > 1 else '']
    return tuple(shorten_name_unit(word, max_length) for word in words)


def extended_name(name, max_length=25, parts=None, fits=None):
    """Fit meaningful names into the two lines of the wider person boxes.

    Retain the first given name and last surname, preferentially in full.
    Add a second meaningful word only if it fits. If structured components
    are absent, use the display name; a single component may supply both
    lines without implying that the second word is a recorded surname.
    """
    if parts is not None:
        a, b = recorded_given_names(parts), surname_words(parts)
    else:
        given, surname = '', ''
        if ',' in str(name or ''):
            surname, given = str(name).split(',', 1)
        else:
            given = name
        a, b = given_name_words(given), name_words(surname)
    if not a or not b:
        tokens = a or b
        if not tokens:
            return '', ''
        a, b = tokens[:1], tokens[1:]

    def line(tokens, primary_first):
        if not tokens:
            return ''
        primary = tokens[0 if primary_first else -1]
        optional = (tokens[1] if primary_first else tokens[-2]) if len(tokens) > 1 else ''
        def short(word):
            return shorten_name_unit(word, max_length)
        def combine(main, extra):
            return ' '.join(t for t in ((main, extra) if primary_first else (extra, main)) if t)
        candidates = (combine(primary, optional), combine(primary, short(optional)),
                      primary, combine(short(primary), short(optional)), short(primary))
        if fits is None:
            return combine(short(primary), short(optional))
        for candidate in dict.fromkeys(candidates):
            if fits(candidate):
                return candidate
        # A very narrow box still gets the most informative word; Painter
        # handles any final ellipsis (including unusually large font settings).
        return short(primary)

    return line(a, True), line(b, False)


def _scaled_controls(points, curvature):
    """Scale a quadratic/cubic control polygon relative to its endpoint chord."""
    a, b = points[0], points[-1]
    controls = []
    for i, point in enumerate(points[1:-1], 1):
        t = i / (len(points) - 1)
        chord = tuple(a[j] + t * (b[j] - a[j]) for j in (0, 1))
        controls.append(tuple(chord[j] + curvature * (point[j] - chord[j])
                              for j in (0, 1)))
    if len(controls) == 1:
        c = controls[0]
        c1 = tuple(a[j] + 2 * (c[j] - a[j]) / 3 for j in (0, 1))
        c2 = tuple(b[j] + 2 * (c[j] - b[j]) / 3 for j in (0, 1))
    else:
        c1, c2 = controls
    return c1, c2


def _long_base_controls(points, curvature, arrival_side, target_size):
    """Retain the validated long-link cubic construction.

    Long or shallow links need a visible bend at both ends. Give them
    local vertical clearance and an angled arrival from the outside of
    the target box. Blend the change continuously, using normalized
    canvas coordinates; the curvature control scales the bend.
    """
    a, b = points[0], points[-1]
    c1, c2 = _scaled_controls(points, curvature)
    span = abs(b[0] - a[0])
    if arrival_side not in ('h', 'm') or curvature <= 0:
        return c1, c2

    def smooth(value):
        t = max(0., min(1., value))
        return t * t * (3 - 2 * t)

    height = abs(b[1] - a[1])
    # Blend by the same destination-box scale used to classify the edge.
    width = target_size[0]
    long_weight = smooth((span / width - 2.) / (4. / 3.))
    shallow_weight = smooth((.50 - height / span) / .35)
    blend = max(long_weight, shallow_weight)
    if blend == 0:
        return c1, c2

    # Dip below the endpoints for shallow links, including a collapsed
    # pedigree link directly to the root. The vertical arrival handle
    # avoids a nearly straight, horizontal approach to the marriage line.
    #
    # Use span-aware soft limits instead of small hard caps. Otherwise the
    # long-link curvature slider saturates early (around 1.7 for some links),
    # with most of the visible effect concentrated on the very longest root
    # connectors. Shallow long links in the outer generations should still
    # respond progressively at higher settings.
    shallow_ratio = height / max(span, .001)
    shallow_bias = 1. - smooth((shallow_ratio - .38) / .42)
    extra = max(0., curvature - 1.)
    bend_base = max(.040, span * .16, height * .38)
    bend_scale = 1. + .32 * extra + .10 * extra * extra
    bend_limit = max(.14, min(.30, .11 + .30 * span + .12 * shallow_bias + .05 * height))
    bend = min(bend_limit, bend_base * bend_scale)

    departure_limit = max(.17, min(.30, .12 + .22 * span + .10 * shallow_bias))
    departure = max(.0, min(departure_limit, bend * (.90 + .25 * shallow_bias) + max(0., a[1] - b[1]) * .25))
    local1 = (a[0], a[1] - departure)

    offset = min(.10, max(.025, span * (.15 + .05 * shallow_bias)))
    arrival_limit = max(.075, min(.16, .05 + .22 * span + .05 * shallow_bias))
    arrival_drop = min(arrival_limit, bend * (.58 + .18 * shallow_bias))
    # Preserve a downward approach for links with a clear vertical drop;
    # shallow links approach upwards from below the marriage line.
    steep = smooth((a[1] - b[1]) / span / .50)
    local2 = (b[0] + (-offset if arrival_side == 'h' else offset),
              b[1] + arrival_drop * (2 * steep - 1))
    return tuple(tuple(old[j] + blend * (new[j] - old[j]) for j in (0, 1))
                 for old, new in ((c1, local1), (c2, local2)))



# Classification is independent of the curvature settings and zoom.
LONG = 'long'
SAME_LEVEL = 'same_level'
NORMAL_RETURN = 'normal_return'
NORMAL_DIRECT = 'normal_direct'
LEGEND = 'legend'


def connector_class(start, end, side, target_size, source_slot, target_slot):
    """Classify the edge using its actual displayed binary slots first.

    Slots are zero-based: the two parent couples of slot k occupy 2*k+1
    (left) and 2*k+2 (right). A connection in that template is always
    normal, even if its horizontal span exceeds four individual widths.
    Only displaced connections (e.g. collapsed repeated couples) use
    the distance threshold and displayed-generation test.
    """
    template_source = 2 * target_slot + (1 if side == 'h' else 2)
    if source_slot != template_source:
        # The target size is the full couple width (two individual boxes).
        if abs(end[0] - start[0]) > 2. * target_size[0]:
            return LONG
        if (source_slot + 1).bit_length() == (target_slot + 1).bit_length():
            return SAME_LEVEL
    outward = -1 if side == 'h' else 1
    return NORMAL_RETURN if outward * (start[0] - end[0]) < 0 else NORMAL_DIRECT


def _normal_controls(a, b, outward, curvature):
    """Place both handles on one side of the endpoint chord.

    At the reference curvature, the projections are at 1/3 and 2/3 of
    the chord, with perpendicular offsets proportional to its length.
    Give the arrival handle more weight. A reverse-side approach may
    require extending the arrival handle outside the destination box;
    correct only its horizontal component in that exceptional case.
    """
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    if length == 0:
        return a, b
    nx, ny = -dy / length, dx / length
    reverse = outward * (a[0] - b[0]) < 0
    # Direct links always open below the chord (bottom-up coordinates),
    # even when the marriage level is higher than the child marker.
    # Return links and exactly vertical links retain the outward bend.
    if not reverse and dx != 0:
        if ny > 0:
            nx, ny = -nx, -ny
        # On rising, nearly vertical direct links the downward normal
        # points inward. Limit both offsets together to keep the final
        # handle outside the target, without changing their relative shape.
        inward = -outward * nx
        if inward > 0 and curvature > 0:
            curvature = min(curvature, .8 * abs(dx) / (3 * .26 * length * inward))
    elif outward * nx < 0 or (nx == 0 and ny > 0):
        nx, ny = -nx, -ny
    def handle(t, offset):
        return (a[0] + t * dx + nx * offset * length * curvature,
                a[1] + t * dy + ny * offset * length * curvature)
    c1 = handle(1. / 3., .12)
    c2 = handle(2. / 3., .26)
    # At zero the curve is straight. For reverse entries, gradually
    # introduce the minimum outward arrival arm, reaching it at 1.0.
    if curvature > 0 and reverse:
        minimum = .08 * length * curvature
        deficit = max(0., minimum - outward * (c2[0] - b[0]))
        c2 = (c2[0] + outward * deficit * min(1., curvature), c2[1])
    return c1, c2


def _same_level_controls(points, curvature, outward, size):
    """Keep the original route, with both handles below the endpoint chord.

    Preserve horizontal handle coordinates where possible, especially the
    final outward arm. Reflect only a handle on the wrong side of the chord.
    Near-vertical chords use the outward side instead of a vertical offset.
    """
    a, b = points[0], points[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    if length == 0:
        return a, b
    c1, c2 = _scaled_controls(points, 1.4 * curvature)
    if curvature <= 0:
        return c1, c2
    # Keep the original route's arrival side, even for a reverse entry.
    if outward * (c2[0] - b[0]) <= 0:
        c2 = (b[0] + outward * .34 * size[0] * curvature, c2[1])
    # Unit normal pointing down in bottom-up coordinates. For a steep
    # chord choose the outward normal if it is effectively vertical.
    nx, ny = -dy / length, dx / length
    if abs(dx) < .25 * length:
        if outward * nx < 0:
            nx, ny = -nx, -ny
    elif ny > 0:
        nx, ny = -nx, -ny

    def same_side(p):
        distance = (p[0] - a[0]) * nx + (p[1] - a[1]) * ny
        if distance >= 0:
            return p
        # Normally reflect vertically so the departure/arrival x positions
        # stay unchanged. For steep chords, use the outward normal.
        if abs(ny) >= .25:
            return (p[0], p[1] - 2 * distance / ny)
        return (p[0] - 2 * distance * nx, p[1] - 2 * distance * ny)

    def soften(p, fraction, arrival=False):
        # Reduce the perpendicular distance without reversing the bend.
        distance = max(0., (p[0] - a[0]) * nx + (p[1] - a[1]) * ny)
        shift = fraction * distance
        if abs(ny) >= .25:
            # Keep the original horizontal departure/arrival handles.
            return (p[0], p[1] - shift / ny)
        # For steep chords move along the unit normal. Do not lose the
        # existing outward arrival arm when moving towards the chord.
        if arrival and outward * nx > 0:
            arm = outward * (p[0] - b[0])
            shift = min(shift, max(0., .5 * arm / (outward * nx)))
        return (p[0] - shift * nx, p[1] - shift * ny)

    return soften(same_side(c1), .10), soften(same_side(c2), .20, arrival=True)


def _local_controls(points, curvature, side, target_size, kind):
    """Use chord-based handles for normal links and original same-level routes."""
    a, b = points[0], points[-1]
    outward = -1 if side == 'h' else 1
    if kind in (NORMAL_DIRECT, NORMAL_RETURN):
        return _normal_controls(a, b, outward, curvature)
    return _same_level_controls(points, curvature, outward, target_size)


def _long_controls(points, curvature, side, target_size, horizontal, vertical):
    """Build the long curve using clearance factors in geometric units."""
    if curvature == 0 and horizontal == 0 and vertical == 0:
        return _scaled_controls(points, 0.)
    c1, c2 = _long_base_controls(points, curvature, side, target_size)
    a, b = points[0], points[-1]
    outward = -1 if side == 'h' else 1
    span = abs(a[0] - b[0])
    reverse = outward * (a[0] - b[0]) < 0
    outside = outward * (c2[0] - b[0])
    if not reverse and outside > 0:
        return c1, c2
    width, height = target_size
    factor = .70 + .35 * curvature
    if reverse:
        offset = max(.018, outside, .34 * width * factor, .12 * span * factor)
        drop = max(.018, abs(c2[1] - b[1]), .22 * height * factor, .55 * offset)
        turn_above = a[1] > b[1] and curvature > 0
        c2 = (b[0] + outward * offset, b[1] + drop if turn_above else b[1] - drop)
        if turn_above:
            c1 = (c1[0], max(c1[1], b[1]))
        c1 = (c1[0] + (b[0] - c1[0]) * .10, c1[1] + (b[1] - c1[1]) * .06)
        c2 = (b[0] + (c2[0] - b[0]) * horizontal,
              b[1] + (c2[1] - b[1]) * vertical)
    else:
        c2 = (b[0] + outward * max(.012, .22 * width * factor), c2[1])
    return c1, c2


def connector_controls(points, options, arrival_side=None, target_size=None, kind=LEGEND):
    """Dispatch the single edge classification for both fitting and painting."""
    if kind == LONG:
        controls = _long_controls(points, 1.4 * options['long_arrow_curvature'],
                                  arrival_side, target_size,
                                  1.5 * options['arrow_return_clearance'],
                                  1.5 * options['arrow_return_vertical_clearance'])
        # Return offsets are included in the base controls so horizontal
        # fitting and painting use the same adjusted curve.
        return apply_long_return_offsets(points, controls, arrival_side,
                                         target_size, options)
    if kind == LEGEND:
        return _scaled_controls(points, 1.4 * options['arrow_curvature'])
    return _local_controls(points, options['arrow_curvature'], arrival_side, target_size, kind)


def _cubic_label_hits(a, c1, c2, b, labels):
    """Return label indices intersected by a cubic (adaptive subdivision).

    Control-polygon bounds conservatively reject disjoint subcurves. Once
    their bounding boxes are tiny, treat contact as a hit. No sampling gap
    can hide a crossing. Coordinates and label bounds are normalized.
    """
    hits = set()
    def visit(curve, candidates, depth):
        xs, ys = zip(*curve)
        left, right, low, high = min(xs), max(xs), min(ys), max(ys)
        candidates = [i for i in candidates if i not in hits and
                      labels[i][1] <= right and labels[i][2] >= left and
                      labels[i][3] <= high and labels[i][4] >= low]
        if not candidates:
            return
        if depth >= 13 or max(right-left, high-low) < .0002:
            hits.update(candidates)
            return
        def midpoint(p, q):
            return ((p[0]+q[0])*.5, (p[1]+q[1])*.5)
        p0, p1, p2, p3 = curve
        q0, q1, q2 = midpoint(p0,p1), midpoint(p1,p2), midpoint(p2,p3)
        r0, r1 = midpoint(q0,q1), midpoint(q1,q2)
        m = midpoint(r0,r1)
        visit((p0,q0,r0,m), candidates, depth+1)
        visit((m,r1,q2,p3), candidates, depth+1)
    visit((a,c1,c2,b), range(len(labels)), 0)
    return hits


def _chord_offset(a, b, point):
    """Signed vertical offset from a nonvertical endpoint chord."""
    return point[1] - (a[1] + (b[1]-a[1]) * (point[0]-a[0]) / (b[0]-a[0]))


def _root_arrival_controls(a, b, c1, c2):
    """Remove an inverted bend on a descending direct root connector.

    Keep the existing horizontal handles and a horizontal arrival. A
    monotone descent with both handles below the chord avoids an S-shaped
    approach or a dip below the marriage level. Leave good curves alone.
    """
    d1, d2 = _chord_offset(a, b, c1), _chord_offset(a, b, c2)
    if d1*d2 >= -1e-12 and min(c1[1], c2[1]) >= b[1]:
        return c1, c2
    lo = min(a[0], b[0]); hi = max(a[0], b[0])
    # Only use this construction for direct, horizontally monotone handles.
    if not (lo <= c1[0] <= hi and lo <= c2[0] <= hi and
            (c2[0]-c1[0])*(b[0]-a[0]) >= 0):
        return c1, c2
    y1 = max(b[1], min(c1[1], a[1] - (a[1]-b[1]) *
                        (c1[0]-a[0])/(b[0]-a[0])))
    return (c1[0], y1), (c2[0], b[1])


def avoid_intermediate_labels(points, controls, side, kind, options, labels, source, target):
    """Repair only descending direct long links; never change return links.

    Preserve existing curves without text contacts, apart from an inverted
    direct root bend. Prefer changing P1 alone. For a blocked route, also
    try the R-inspired high corridor with a descending or horizontal arrival.
    If a fully clear route is unavailable, accept a strict reduction in
    existing intermediate contacts, never a new contact. All alternative
    horizontal handles lie within the endpoint interval or are unchanged.
    """
    a, b = points[0], points[-1]
    outward = -1 if side == 'h' else 1
    if (kind != LONG or side not in ('h', 'm') or
            options['long_arrow_curvature'] <= 0 or a[1] <= b[1] or
            outward * (a[0]-b[0]) <= 0):
        return controls
    labels = labels or ()
    c1, c2 = controls
    old = _cubic_label_hits(a,c1,c2,b,labels)
    if target == 0:
        root_controls = _root_arrival_controls(a,b,c1,c2)
        if root_controls != controls:
            hits = _cubic_label_hits(a,*root_controls,b,labels)
            if hits <= old:
                c1,c2 = root_controls
                old = hits
    base = c1,c2
    def intermediate(hits):
        return sum(labels[i][0] not in (source,target) for i in hits)
    best_count = intermediate(old)
    if not best_count:
        return base
    best = base
    def consider(p,q):
        nonlocal best, best_count
        if (p,q) == base:
            return False
        # Keep the correct side of arrival and a downward departure.
        if outward*(q[0]-b[0]) <= 0 or p[1] > a[1]+1e-12:
            return False
        # Root connectors must not regain the reversed bend.
        if target == 0 and (_chord_offset(a,b,p)*_chord_offset(a,b,q) < -1e-12
                            or min(p[1],q[1]) < b[1]-1e-12):
            return False
        hits = _cubic_label_hits(a,p,q,b,labels)
        count = intermediate(hits)
        if hits <= old and count < best_count:
            best, best_count = (p,q), count
        return best_count == 0

    # Candidate order affects the curve: accept the first clear route.
    dy = a[1]-b[1]
    level = a[1] - .25 * dy
    for first_only in (True, False):
        for f in (.25,.50,.75,1.):
            p = (c1[0], c1[1]+f*max(0.,level-c1[1]))
            q = c2 if first_only else (c2[0],c2[1]+f*max(0.,level-c2[1]))
            if consider(p,q):
                return best
    # Expand the search while preserving the exact arrival tangent first.
    for fraction in (.25,.50,.75,1.):
        p = (c1[0], c1[1]+fraction*max(0.,a[1]-c1[1]))
        if consider(p,c2):
            return best
    # Then try a horizontal or descending arrival, as in the original R
    # direct long route. Never turn a descending arrival into an upward one.
    # Keep horizontal controls fixed for the first group of candidates.
    for fraction in (.25,.50,.75,1.):
        level = b[1]+dy*fraction
        for y1 in (max(c1[1],level), a[1]):
            if consider((c1[0],y1),(c2[0],level)):
                return best
    # A longer high corridor can be obtained by moving the handles along
    # the endpoint interval, without changing horizontal plot fitting.
    dx = b[0]-a[0]
    for fraction in (.50,.75,1.):
        level = b[1]+dy*fraction
        for t1,t2 in ((.15,.85),(.25,.85),(.25,.93),(.40,.93)):
            if consider((a[0]+t1*dx,a[1]),(a[0]+t2*dx,level)):
                return best
    return best


def apply_long_return_offsets(points, controls, side, target_size, options):
    """Move P2 of long return arrows independently of direct long arrows.

    Positive X extends the arrival arm outwards (mirrored by arrival side);
    positive Y raises P2. Units are the destination couple width and
    generation height respectively. Zero offsets preserve the existing
    return route. Never move a nonzero horizontal arrival arm through the destination.
    """
    ox, oy = options['long_return_offset_x'], options['long_return_offset_y']
    if (not ox and not oy) or side not in ('h', 'm'):
        return controls
    a, b = points[0], points[-1]
    outward = -1 if side == 'h' else 1
    if outward * (a[0] - b[0]) >= 0:
        return controls
    c1, c2 = controls
    width, height = target_size
    x = c2[0]
    if ox:
        arm = outward * (x - b[0])
        minimum = min(.02 * width, arm) if arm > 0 else 0.
        arm = max(minimum, max(0., arm) + ox * width)
        x = b[0] + outward * arm
    return c1, (x, c2[1] + oy * height)


def apply_long_offsets(points, controls, side, kind, target_size, options):
    """Move only P2 of direct long arrows after automatic routing.

    Positive X extends the arrival handle towards the source (mirrored by
    arrival side); positive Y raises it. Units are the destination couple
    width and generation height respectively. Keep the handle on the
    arrival side and do not extend it past the source, unless the original
    handle already extends further. Zero offsets preserve the route.
    """
    ox, oy = options['long_arrow_offset_x'], options['long_arrow_offset_y']
    if (not ox and not oy) or kind != LONG or side not in ('h', 'm'):
        return controls
    a, b = points[0], points[-1]
    outward = -1 if side == 'h' else 1
    span = outward * (a[0] - b[0])
    if span <= 0:
        return controls
    c1, c2 = controls
    x = c2[0]
    if ox:
        width = target_size[0]
        arm = outward * (x - b[0])
        # Never reverse the side of arrival or create a zero tangent.
        minimum = min(.02 * width, arm) if arm > 0 else min(.02 * width, span)
        maximum = max(span, arm)
        arm = max(minimum, min(maximum, arm + ox * width))
        x = b[0] + outward * arm
    return c1, (x, c2[1] + oy * target_size[1])


def rgb(hexstr):
    """Convert a validated hexadecimal color to Cairo RGB components."""
    return tuple(int(hexstr[i:i + 2], 16) / 255 for i in (1, 3, 5))


@ dataclass(frozen=True)
class HitRegion:
    """Clickable rectangle in unzoomed canvas coordinates."""
    person_id: str
    x: float
    y: float
    width: float
    height: float
    kind: str
    family_handle: str = None

    def contains(self, x, y):
        return self.x <= x < self.x + self.width and self.y <= y < self.y + self.height


def hit_region(regions, x, y):
    """Prefer actual glyphs to the optional name-label hit regions."""
    for labels in (False, True):
        for region in reversed(regions):
            if (region.kind == 'label') == labels and region.contains(x, y):
                return region
    return None


def hit_person(regions, x, y):
    region = hit_region(regions, x, y)
    return region.person_id if region else None


def generation_line_scale(ancestor_generations):
    """Root is generation zero; legend uses the original line width."""
    return {5: .6, 6: .35, 7: .25}.get(ancestor_generations, 1.0)


class PreparedText(NamedTuple):
    content: object
    size: float
    dx: float
    dy: float
    left: float
    right: float
    above: float
    below: float


class Painter:
    """Draw normalized CFT glyphs and optionally collect their hit regions."""

    def __init__(self, cr, width, height, pango=None, options=None, dot_scale=1.0, hit_regions=None, hit_offset=(0, 0), line_scale=1.0, hit_clip=None, font_family=None, selected_person_id=None):
        self.cr = cr
        self.w = width
        self.h = height
        self.pango = pango
        self.scale = width / 1600
        self.dot_scale = dot_scale
        self.line_scale = line_scale
        self.selected_person_id = selected_person_id
        self.options = visual_options(options)
        self.options.update(gender_palette(self.options['use_gramps_colors']))
        self.font_family = font_family or resolve_font_family(self.options['font_family'], pango)
        self.hit_regions = hit_regions
        self.label_bounds = None
        self.label_owner = None
        self.navigation_family = None
        self.navigation_parents = ()
        self.hit_offset = hit_offset
        self.hit_clip = hit_clip or (0, 0, width, height)

    def target(self, person_id, x, y, w, h, kind):
        """Register a clipped clickable region for a known person ID."""
        if self.hit_regions is None or not person_id:
            return
        # Match the same clipping rectangle as the painter.
        X, Y = self.xy(x, y + h)
        W, H = w * self.w, h * self.h
        left, top, clip_right, clip_bottom = self.hit_clip
        right, bottom = min(clip_right, X + W), min(clip_bottom, Y + H)
        X, Y = max(left, X), max(top, Y)
        if right > X and bottom > Y:
            family = (self.navigation_family if kind != 'child' and
                      person_id in self.navigation_parents else None)
            self.hit_regions.append(HitRegion(person_id, X + self.hit_offset[0], Y + self.hit_offset[1], right - X, bottom - Y, kind, family))

    def xy(self, x, y):
        """Convert normalized bottom-up coordinates to Cairo top-down coordinates."""
        return x * self.w, (1 - y) * self.h

    def color(self, c, alpha=1):
        self.cr.set_source_rgba(*rgb(c), alpha)

    def outline_factor(self, person_id):
        """Double only the outline of each glyph of the inspected person."""
        return 2.0 if person_id and person_id == self.selected_person_id else 1.0

    def stroke_width(self, lw=1):
        """Use a common scale for all outlines and union strokes."""
        return lw * self.scale * self.options['line_factor'] * self.line_scale

    def stroke(self, color=STROKE, lw=1, dashed=False):
        """Apply configured line thickness, including generation-dependent scaling."""
        self.color(color)
        self.cr.set_line_width(self.stroke_width(lw))
        self.cr.set_dash([5 * self.scale, 4 * self.scale] if dashed else [])
        self.cr.stroke()
        self.cr.set_dash([])

    def hatch(self):
        """Overlay diagonal strokes clipped to the current filled glyph path."""
        cr = self.cr
        path = cr.copy_path()
        x1, y1, x2, y2 = cr.path_extents()
        if x2 <= x1 or y2 <= y1:
            return
        step = max(3.2 * self.scale, min(x2 - x1, y2 - y1) * .35)
        cr.save()
        try:
            cr.clip()
            cr.new_path()
            # Lines at 45 degrees in device-independent canvas coordinates.
            h = y2 - y1
            x = x1 - h + step * .5
            while x < x2:
                cr.move_to(x, y2)
                cr.line_to(x + h, y1)
                x += step
            self.color(STROKE, .66)
            cr.set_line_width(min(self.stroke_width(.55), step * .3))
            cr.set_dash([])
            cr.stroke()
        finally:
            cr.restore()
            cr.new_path()
            cr.append_path(path)

    def rect(self, x, y, w, h, fill, dashed=False, rounded=False, lw=.85, hatched=False):
        if h <= 0 or w <= 0:
            return
        cr = self.cr
        X, Y = self.xy(x, y + h)
        W, H = w * self.w, h * self.h
        r = min(W, H) * .1 if rounded else 0
        cr.new_path()
        if r:
            for cx, cy, a, b in [(X + W - r, Y + r, -math.pi / 2, 0), (X + W - r, Y + H - r, 0, math.pi / 2), (X + r, Y + H - r, math.pi / 2, math.pi), (X + r, Y + r, math.pi, 1.5 * math.pi)]:
                cr.arc(cx, cy, r, a, b)
            cr.close_path()
        else:
            cr.rectangle(X, Y, W, H)
        self.color(fill)
        cr.fill_preserve()
        if hatched:
            self.hatch()
        self.stroke(lw=lw, dashed=dashed)

    def line(self, points, lw=.9, dashed=False):
        cr = self.cr
        cr.new_path()
        cr.move_to(*self.xy(*points[0]))
        for point in points[1:]:
            cr.line_to(*self.xy(*point))
        self.stroke(lw=lw, dashed=dashed)

    def dots(self, x1, x2, y):
        """Outline-colored dots directly on the endpoint, without a white halo.

        Keep at least three separate marks even on narrow boxes. Scale with
        the whole figure so PNG and preview retain the same visual encoding.
        """
        cr = self.cr
        start, Y = self.xy(x1, y)
        end, _end_y = self.xy(x2, y)
        span = end - start
        if span <= 0:
            return
        radius = min(4.2 * self.scale * self.options['missing_dot_factor'], span / 8) * self.dot_scale
        gap = max(3.5 * radius / self.dot_scale, 5 * self.scale)
        count = max(2, round(span / gap))
        for i in range(count + 1):
            X = start + span * i / count
            cr.new_path()
            cr.arc(X, Y, radius, 0, 2 * math.pi)
            self.color(STROKE)
            cr.fill()

    def _rounded_polygon(self, vertices, fill, lw=.8, trim_factor=.08, hatched=False):
        """Draw a subtly rounded polygon from canvas-space vertices."""
        cr = self.cr
        if len(vertices) < 3:
            return
        trim = trim_factor * min(math.dist(v, vertices[i - 1])
                                 for i, v in enumerate(vertices))

        def towards(v, other):
            length = math.dist(v, other)
            fraction = trim / length if length else 0.
            return tuple(a + fraction * (b - a) for a, b in zip(v, other))

        cr.new_path()
        for i, v in enumerate(vertices):
            a = towards(v, vertices[i - 1])
            b = towards(v, vertices[(i + 1) % len(vertices)])
            if i == 0:
                cr.move_to(*a)
            else:
                cr.line_to(*a)
            # Quadratic corner through v, expressed as a cubic Cairo path.
            c1 = tuple(x + (y - x) * 2 / 3 for x, y in zip(a, v))
            c2 = tuple(x + (y - x) * 2 / 3 for x, y in zip(b, v))
            cr.curve_to(*c1, *c2, *b)
        cr.close_path()
        self.color(fill)
        if lw > 0:
            cr.fill_preserve()
            if hatched:
                self.hatch()
            self.stroke(lw=lw)
        else:
            cr.fill()

    def triangle(self, points, fill, lw=.8, hatched=False):
        """Soften child-symbol vertices without changing their nominal geometry."""
        self._rounded_polygon([self.xy(*point) for point in points], fill, lw=lw,
                              trim_factor=.08, hatched=hatched)

    def circle(self, x, y, r, fill):
        cr = self.cr
        cr.new_path()
        cr.arc(*self.xy(x, y), r * self.w, 0, 2 * math.pi)
        self.color(fill, self.options['ring_alpha'])
        cr.fill_preserve()
        self.stroke(lw=UNION_LINE_WEIGHT)

    def text_fits(self, text, size, max_width):
        """Measure unellipsized text using the same font as the painter."""
        return self.text_width(text, size) <= max_width

    def text_width(self, text, size):
        """Return the unellipsized text width in normalized coordinates."""
        cr = self.cr
        cr.save()
        try:
            if self.pango:
                Pango, PangoCairo = self.pango
                lay = PangoCairo.create_layout(cr)
                font = Pango.FontDescription()
                font.set_family(self.font_family)
                font.set_absolute_size(size * self.scale * Pango.SCALE)
                lay.set_font_description(font)
                lay.set_text(text, -1)
                _ink, logical = lay.get_extents()
                measured = logical.width / Pango.SCALE
            else:
                cr.select_font_face(self.font_family)
                cr.set_font_size(size * self.scale)
                extents = cr.text_extents(text)
                measured = max(extents.width, extents.x_advance)
            return measured / self.w
        finally:
            cr.restore()

    def prepare_text(self, s, size, align='center', max_width=None):
        """Prepare one label and obtain its real ink bounds in one pass.

        Offsets reproduce text()'s logical alignment. The layout belongs to
        this painter/draw only: no retained Pango objects or device cache.
        """
        cr = self.cr
        size *= self.scale
        s = str(s)
        if self.pango:
            Pango, PangoCairo = self.pango
            lay = PangoCairo.create_layout(cr)
            font = Pango.FontDescription()
            font.set_family(self.font_family)
            font.set_absolute_size(size * Pango.SCALE)
            lay.set_font_description(font)
            lay.set_text(s, -1)
            if max_width is not None:
                lay.set_width(max(1, int(max_width * self.w * Pango.SCALE)))
                lay.set_ellipsize(Pango.EllipsizeMode.END)
                lay.set_alignment(Pango.Alignment.CENTER if align == 'center' else Pango.Alignment.LEFT)
                lay.set_single_paragraph_mode(True)
            ink, logical = lay.get_pixel_extents()
            dx = -logical.x - (logical.width / 2 if align == 'center' else logical.width if align == 'right' else 0)
            dy = -logical.y - logical.height / 2
            left, right = dx + ink.x, dx + ink.x + ink.width
            above, below = -(dy + ink.y), dy + ink.y + ink.height
            content = lay
        else:
            cr.select_font_face(self.font_family)
            cr.set_font_size(size)
            if max_width is not None:
                while len(s) > 1 and cr.text_extents(s).width > max_width * self.w:
                    s = s[:-2] + '…'
            e = cr.text_extents(s)
            dx = -e.x_bearing - (e.width / 2 if align == 'center' else e.width if align == 'right' else 0)
            dy = -e.y_bearing - e.height / 2
            left, right = dx + e.x_bearing, dx + e.x_bearing + e.width
            above = below = e.height / 2
            content = s
        return PreparedText(content, size, dx, dy, left / self.w, right / self.w,
                            max(0., above / self.h), max(0., below / self.h))

    def draw_prepared(self, x, y, label):
        """Draw the very layout used for placement, without remeasurement."""
        cr = self.cr
        X, Y = self.xy(x, y)
        if self.label_bounds is not None and label.right > label.left:
            # Include half the arrow shaft and a small text clearance.
            pad = self.stroke_width(.8) / 2 + self.scale
            self.label_bounds.append((self.label_owner, x + label.left - pad/self.w,
                                      x + label.right + pad/self.w,
                                      y - label.below - pad/self.h,
                                      y + label.above + pad/self.h))
        self.color(INK)
        cr.move_to(X + label.dx, Y + label.dy)
        if self.pango:
            self.pango[1].show_layout(cr, label.content)
        else:
            cr.select_font_face(self.font_family)
            cr.set_font_size(label.size)
            cr.show_text(label.content)

    def text(self, x, y, s, size=12, align='center', max_width=None):
        if s:
            self.draw_prepared(x, y, self.prepare_text(s, size, align, max_width))

    def arrow(self, points, arrival_side=None, target_size=None, kind=LEGEND, owners=None, controls=None, dashed=False):
        """Draw a Bézier connector and an independently scaled arrowhead."""
        cr = self.cr
        a, b = self.xy(*points[0]), self.xy(*points[-1])
        if controls is None:
            controls = connector_controls(points, self.options, arrival_side, target_size, kind)
        if owners is not None and self.label_bounds is not None and arrival_side != 'top':
            controls = avoid_intermediate_labels(points, controls, arrival_side, kind,
                                                  self.options, self.label_bounds, *owners)
        controls = apply_long_offsets(points, controls, arrival_side, kind,
                                              target_size, self.options)
        c1, c2 = (self.xy(*point) for point in controls)
        dx, dy = b[0] - c2[0], b[1] - c2[1]
        if kind == LONG and c2 == b:
            # When the arrival handle collapses, P1 gives the limiting tangent.
            dx, dy = b[0] - c1[0], b[1] - c1[1]
        norm = math.hypot(dx, dy)
        if norm < 1e-8:
            return
        ux, uy = dx / norm, dy / norm
        # Reference size is the former factor 1.5; 1.0 is now neutral.
        head_scale = self.scale * self.line_scale * (1.5 * self.options['arrowhead_factor'])
        length = 5 * head_scale
        half = 1.8 * head_scale
        left = (b[0] - ux * length - uy * half, b[1] - uy * length + ux * half)
        right = (b[0] - ux * length + uy * half, b[1] - uy * length - ux * half)
        # For a root entered from above, let the curve meet the centre of the
        # arrowhead base instead of its tip. This preserves the clean vertical
        # arrival while avoiding the visual impression that the Bézier joins at
        # the vertex of the triangle.
        shaft_end = ((left[0] + right[0]) / 2, (left[1] + right[1]) / 2) if arrival_side == 'top' else b
        cr.save()
        cr.new_path()
        cr.move_to(*a)
        cr.curve_to(*c1, *c2, *shaft_end)
        cr.set_line_cap(1)
        cr.set_line_join(1)
        self.stroke(lw=.8, dashed=dashed)
        cr.restore()
        self._rounded_polygon([b, left, right], STROKE, lw=0, trim_factor=.12)


@ dataclass
class Geometry:
    """Return the marriage level and child anchors for subsequent edge drawing."""
    marriage_y: float
    anchors: dict
    base: float


# Reduced rectangles are reserved for recorded deaths before adulthood.
CHILD_BAR_FRACTIONS = {'i': .20, 'm': .66, 's': 1., 'c': 1., 'g': 1., 'a': 1.}


def label_block(ideal, extents, lower, upper, gap, compact=False):
    """Translate a small ordered block into an interval, without font scaling.

    Each extent is (before, after) in the direction of placement. The normal
    pitch is preferred; compact mode uses the actual ink height and margin.
    """
    if not ideal:
        return []
    offsets = [0.]
    for i in range(1, len(ideal)):
        step = extents[i-1][1] + extents[i][0] + .15 * gap
        if not compact:
            step = max(step, ideal[i] - ideal[i-1])
        offsets.append(offsets[-1] + step)
    earliest = lower + extents[0][0] + gap
    latest = upper - extents[-1][1] - gap - offsets[-1]
    if latest < earliest:
        return None
    start = min(max(ideal[0], earliest), latest)
    return [start + offset for offset in offsets]


def fit_label_block(ideal, extents, lower, upper, blocked, gap):
    """Find a local free interval, nearest the preferred positions.

    At most two box edges, a union line, a child strip and an ancestry
    marker are relevant. No traversal of other couples or connectors.
    """
    if not ideal:
        return []
    if upper <= lower:
        return None
    positions = label_block(ideal, extents, lower, upper, gap)
    if positions is not None:
        left = positions[0] - extents[0][0] - gap
        right = positions[-1] + extents[-1][1] + gap
        if not any(left < b and right > a for a, b in blocked):
            return positions
    free = []
    start = lower
    for a, b in blocked:
        if b <= start or a >= upper:
            continue
        if a > start:
            free.append((start, a))
        start = max(start, b)
    if start < upper:
        free.append((start, upper))
    # Normal spacing first, compact only if the block cannot otherwise fit.
    for compact in (False, True):
        best, distance = None, float('inf')
        for a, b in free:
            positions = label_block(ideal, extents, a, b, gap, compact)
            if positions is not None:
                cost = sum(abs(p - q) for p, q in zip(positions, ideal))
                if cost < distance:
                    best, distance = positions, cost
        if best is not None:
            return best
    return None


def clear_label_position(position, extent, blocked, gap):
    """Move a label past local obstacles in one ordered pass."""
    before, after = extent
    for a, b in blocked:
        if position + after + gap > a and position - before - gap < b:
            position = b + before + gap
    return position


def label_obstacles(x, label, bands, origin, direction, circles=()):
    """Project only horizontally intersecting local obstacles onto Y.

    Ring obstacles use the circle chord at the closest point of the ink's
    horizontal interval. This avoids reserving empty corners of ring bounds.
    """
    left, right = x + label.left, x + label.right
    result = []
    for x1, x2, y1, y2 in bands:
        if left < x2 and right > x1:
            a, b = direction * (y1 - origin), direction * (y2 - origin)
            result.append((min(a, b), max(a, b)))
    for cx, cy, rx, ry in circles:
        dx = max(left - cx, cx - right, 0.)
        if dx < rx:
            half = ry * math.sqrt(max(0., 1. - (dx / rx) ** 2))
            centre = direction * (cy - origin)
            result.append((centre - half, centre + half))
    return sorted(result)


def label_position_free(position, extent, blocked, gap):
    before, after = extent
    return all(position + after + gap <= a + 1e-12 or
               position - before - gap >= b - 1e-12 for a, b in blocked)


def align_name_blocks(pair, gap, max_shift):
    """Align equal-length names when either existing block is safe for both."""
    if len(pair) != 2:
        return
    a, b = pair
    pa, pb = a['name_dist'], b['name_dist']
    if not pa or len(pa) != len(pb) or max(abs(x-y) for x,y in zip(pa,pb)) > max_shift:
        return
    if pa == pb:
        return
    for candidate in (pa, pb):
        if all(all(label_position_free(d, extent, bands, gap)
                   for d, extent, bands in zip(candidate, person['name_extents'], person['name_bands']))
               and all(candidate[j] - candidate[j-1] >= person['name_extents'][j-1][1] +
                       person['name_extents'][j][0] + .15 * gap - 1e-12
                       for j in range(1, len(candidate)))
               and candidate[0] >= person['name_extents'][0][0] + gap - 1e-12
               for person in pair):
            a['name_dist'] = b['name_dist'] = candidate
            return


def clear_names_above_union(pair, gap, half_stroke):
    """Raise intact name blocks to leave more ink clearance above the union.

    Limit the displacement to the current free interval of every line.
    Keep aligned partner names aligned; never move dates or resize text.
    """
    eligible = [person for person in pair if person['name_dist']]
    groups = ([eligible] if len(eligible) == 2 and
              eligible[0]['name_dist'] == eligible[1]['name_dist']
              else [[person] for person in eligible])
    for group in groups:
        wanted, available = [], []
        for person in group:
            positions = person['name_dist']
            extents = person['name_extents']
            # Prefer a modest visual gap in addition to the actual stroke.
            clearance = half_stroke + .28 * sum(extents[0])
            wanted.append(max(0., clearance - (positions[0] - extents[0][0])))
            room = float('inf')
            for pos, extent, obstacles in zip(positions, extents, person['name_bands']):
                top = pos + extent[1]
                limit = person['name_upper'] - gap
                for a, _b in obstacles:
                    if a >= top + gap - 1e-12:
                        limit = min(limit, a - gap)
                room = min(room, limit - top)
            available.append(max(0., room))
        shift = min(max(wanted), min(available))
        if shift > 1e-12:
            for person in group:
                person['name_dist'] = [pos + shift for pos in person['name_dist']]


def name_gap_extra(lower_ink, upper_ink, separation):
    """Additional baseline separation for a modest measured ink-to-ink gap.

    Extents are ordered from lower to upper (or, equivalently, from the
    first to the second line in the direction of placement).
    """
    clearance = .20 * max(sum(lower_ink), sum(upper_ink))
    return max(0., lower_ink[1] + upper_ink[0] + clearance - separation)


def expand_couple_name_spacing(pair, gap):
    """Move only the upper name line, preserving dates and local clearances.

    Do not relocate names to another free interval or above the box to gain
    additional spacing. Keep aligned two-line names aligned when possible.
    """
    eligible = [person for person in pair if len(person['name_dist'] or ()) == 2]
    groups = ([eligible] if len(eligible) == 2 and
              eligible[0]['name_dist'] == eligible[1]['name_dist']
              else [[person] for person in eligible])
    for group in groups:
        wanted, available = [], []
        for person in group:
            lower, upper = person['name_dist']
            first, second = person['name_extents']
            wanted.append(name_gap_extra(first, second, upper - lower))
            # The top of the upper line must remain below both the box edge
            # and every obstacle ahead of its existing ink envelope.
            limit = person['name_upper'] - second[1] - gap
            for a, _b in person['name_bands'][1]:
                if a >= upper + second[1] + gap - 1e-12:
                    limit = min(limit, a - second[1] - gap)
            available.append(max(0., limit - upper))
        extra = min(max(wanted), min(available))
        if extra > 1e-12:
            for person in group:
                bottom, top = person['name_dist']
                person['name_dist'] = [bottom, top + extra]


def place_couple_metadata(pair, h, gap, my, child_bands, circles, xgap):
    """Place at most three semantic rows, jointly, without a layout search.

    Start from the original pitch. Each line is tested against its own local
    obstacles, rather than fitting the whole block into a single free band.
    Align corresponding rows if a small downward shift is safe for both.
    Only an age displaced by children gets two optional horizontal anchors.
    """
    pitch = METADATA_LINE_PITCH * h
    align_limit = pitch
    for person in pair:
        person['placed'] = []
    for kind in (0, 1, 2):
        candidates = []
        for person in pair:
            line = person['meta'].get(kind)
            if line is None:
                continue
            mx, label, ideal, blocked = line
            extent = (label.above, label.below)
            lower = max(ideal, extent[0] + gap)
            compact = lower
            if person['placed']:
                prev, _, prev_label, prev_ideal = person['placed'][-1]
                ink_height = max(prev_label.above + prev_label.below, label.above + label.below)
                separation = prev_label.below + label.above + max(.15 * gap, .22 * ink_height)
                compact = max(lower, prev + separation)
                lower = max(compact, prev + ideal - prev_ideal)
            pos = clear_label_position(lower, extent, blocked, gap)
            # A small pitch reduction may fit between two actual obstacles.
            if compact < lower and pos > lower + gap:
                trial = clear_label_position(compact, extent, blocked, gap)
                if trial < lower and lower - trial <= align_limit:
                    pos = trial
            # Ages remain centred unless children would force a conspicuous
            # vertical gap. Try the nearest clear anchor on either side of
            # the intersecting child glyphs; never leave this person's width.
            if kind == 2 and pos > lower + .55 * pitch and child_bands:
                hits = [(a,b) for a,b,lo,hi in child_bands
                        if lower + extent[1] + gap > my-hi
                        and lower - extent[0] - gap < my-lo]
                if any(mx + label.left < b and mx + label.right > a for a,b in hits):
                    left = min(a for a,b in hits)
                    right = max(b for a,b in hits)
                    anchors = (left - label.right - xgap, right - label.left + xgap)
                    for anchor in sorted(anchors, key=lambda a: abs(a - mx)):
                        if (anchor + label.left < person['left'] + xgap or
                                anchor + label.right > person['right'] - xgap):
                            continue
                        trial_bands = label_obstacles(anchor, label, person['bands'], my, -1, circles)
                        trial = clear_label_position(lower, extent, trial_bands, gap)
                        if trial < pos - gap:
                            mx, blocked, pos = anchor, trial_bands, trial
            candidates.append((person, pos, mx, label, ideal, blocked))
        if len(candidates) == 2:
            common = max(c[1] for c in candidates)
            # When death dates already align, allow an age a slightly larger
            # downward adjustment across a partner's lower box boundary.
            # Keep the original bound for all other rows and compact spacing.
            row_limit = align_limit
            difference = abs(candidates[0][1] - candidates[1][1])
            if kind == 2 and align_limit < difference <= 1.25 * pitch:
                a, b = candidates[0][0], candidates[1][0]
                if (1 in a['meta'] and 1 in b['meta'] and
                        abs(a['placed'][-1][0] - b['placed'][-1][0]) <= 1e-12):
                    row_limit = 1.25 * pitch
            if (0. < difference <= row_limit and
                    all(label_position_free(common, (c[3].above, c[3].below), c[5], gap)
                        for c in candidates)):
                candidates = [(person, common, mx, label, ideal, bands)
                              for person, _, mx, label, ideal, bands in candidates]
        for person, pos, mx, label, ideal, _ in candidates:
            person['placed'].append((pos, mx, label, ideal))


def shift_dates_right(person, w, my, circles, gap, xgap):
    """Increase the left date margin without changing any vertical positions."""
    # place_couple_metadata emits rows in semantic order (birth, death, age).
    indices = [i for i, kind in enumerate(sorted(person['meta'])) if kind in (0, 1)]
    if not indices:
        return
    placed = person['placed']
    # Both dates retain their common left anchor. Use the existing ink bounds
    # to avoid clipping in unusually narrow boxes or with large fonts.
    shift = min(.030 * w, person['right'] - xgap -
                max(placed[i][1] + placed[i][2].right for i in indices))
    if shift <= 0.:
        return
    # Preserve the existing vertical placement. If the proposed
    # horizontal adjustment introduces a local collision, keep the old anchor.
    for i in indices:
        pos, mx, label, _ideal = placed[i]
        if not label_position_free(pos, (label.above, label.below),
                                   label_obstacles(mx + shift, label, person['bands'],
                                                   my, -1, circles), gap):
            return
    for i in indices:
        pos, mx, label, ideal = placed[i]
        placed[i] = (pos, mx + shift, label, ideal)


def marriage_level(row, births, base, life, ymax, max_age):
    """Use the same marriage ordinate for drawing and extent calculations."""
    known = [b for b in births if b is not None]
    wedding = number(row, 'cas')
    if known:
        reference = wedding if wedding is not None else max(known) + 25
        return base + (ymax - reference) * life / max_age
    return base + life / 3


def undated_box_bounds(base, life, marriage_y, h):
    """Keep a fixed two-thirds height; shift only to accommodate the union.

    Without birth dates the default marriage level is already at the centre
    of the shortened box. Preserve the usual base whenever possible, and
    retain room for the name above the marriage line.
    """
    height = life * (2 / 3)
    margin = .15 * h
    low = min(max(base, marriage_y + margin - height), marriage_y - margin)
    return low, low + height


def has_known_parent(row, side):
    """The snapshot records known parents even beyond the visible tree."""
    return bool(row.get('id_' + side) and
                (row.get('pai_' + side) or row.get('mae_' + side)))


def ancestry_marker_size(couple_width):
    """Scale the upward marker for narrow boxes in deep trees."""
    return min(.0065, .18 * couple_width)


def ancestry_marker(p, x, top, couple_width, scale=1.0, equilateral=False):
    """Small grey upward triangle above the individual box."""
    height = ancestry_marker_size(couple_width) * scale
    # The legend has a portrait aspect ratio; compensate for its unequal
    # normalized x/y scales when drawing an equilateral example.
    half = height * (p.h / (p.w * math.sqrt(3)) if equilateral else .34)
    base = top + height * .14
    p.triangle([(x - half, base), (x + half, base),
                (x, base + height)], '#808080', lw=0)


def draw_individual_labels(p, person_id, x, low, high, w, h, fs, name_lines,
                           meta_lines, child_bands, gap):
    """Place the complete single-root label block inside, or below, its box.

    Without a union level there is no reason to split names and metadata.
    Use actual ink extents, preserve the lifespan height, and never place
    a name above the box or on top of the incoming connector.
    """
    specs = [(x, text, fs, 'center', w * .46) for text in name_lines]
    specs.extend((x - w * .195 if align == 'left' else x, text, size,
                  align, w * (.42 if align == 'left' else .46))
                 for _, align, text, size in meta_lines)
    if not specs:
        return
    def prepare(scale):
        return [(mx, p.prepare_text(text, size * scale, align, max_width))
                for mx, text, size, align, max_width in specs]
    # The name and metadata form two visual groups, even without a union
    # line. Match the usual couple's .078*h transition instead of treating
    # the first date as just another name line. Reserve an ink-to-ink gap
    # at this boundary even if the fitter has to compact the block.
    boundary = len(name_lines) if name_lines and meta_lines else None
    ideal = [(.04 + .045 * j + (.033 + (METADATA_LINE_PITCH - .045) * (j - boundary)
                              if boundary is not None and j >= boundary else 0.)) * h
             for j in range(len(specs))]

    def measured_extents(labels, scale):
        extents = [(label.above, label.below) for _, label in labels]
        # Preserve readable separation of consecutive metadata rows even in
        # the compact fallback, without changing the name-line pitch.
        if boundary is not None:
            for i in range(boundary, len(extents) - 1):
                above, below = extents[i]
                extents[i] = (above, below + .22 * max(sum(extents[i]), sum(extents[i + 1])))
            above, below = extents[boundary - 1]
            extents[boundary - 1] = (above, below + .020 * h * scale)
        return extents

    labels = prepare(1.)
    extents = measured_extents(labels, 1.)
    height = high - low
    distances = fit_label_block(ideal, extents, 0., height, (), gap)
    origin = high
    if distances is not None:
        # Centre the measured block in the available lifespan rectangle.
        start = distances[0] - extents[0][0]
        end = distances[-1] + extents[-1][1]
        centre = (height - start - end) / 2
        distances = [d + centre for d in distances]
    else:
        # Keep names, dates and age together below the box and any children.
        origin = min([low] + [band[2] for band in child_bands])
        available = max(0., origin - .006)
        distances = fit_label_block(ideal, extents, 0., available, (), gap)
        # Very deep trees or large fonts can leave little bottom margin.
        # Compact first; shrink only this fallback block if strictly needed.
        scale = 1.
        while distances is None and scale > .10:
            scale *= .90
            labels = prepare(scale)
            extents = measured_extents(labels, scale)
            distances = fit_label_block([v * scale for v in ideal], extents,
                                        0., available, (), gap * scale)
        if distances is None:
            distances = label_block(ideal, extents, 0., float('inf'), gap, compact=True)
    if len(name_lines) == 2:
        first, second = [(label.above, label.below) for _, label in labels[:2]]
        extra = name_gap_extra(first, second, distances[1] - distances[0])
        # Do not push the name outside the fitted block's allowed region.
        # In a scaled below-box fallback the actual labels are smaller, but
        # deliberately retain the original margin if possible.
        room = max(0., distances[0] - first[0] - gap)
        distances[0] -= min(extra, room)
    for j, (d, (mx, label)) in enumerate(zip(distances, labels)):
        yy = origin - d
        p.draw_prepared(mx, yy, label)
        if j < len(name_lines):
            p.target(person_id, mx + label.left, yy - label.below,
                     label.right - label.left, label.above + label.below, 'label')


def couple(p, row, x, y, w, h, layout, year, visible=True, generation=None, top_generation=False):
    """Draw a couple and its children, or compute anchors for a hidden slot.

    The common chronological scale preserves relative lifespan and date
    positions within the pair. The auxiliary generation and collapsed
    repetitions still supply geometry for the connector pass.
    """
    x0 = x - w / 2
    if row.get('individual_root'):
        # Centre the actual individual box, retaining the usual half-width.
        # Child glyphs already use the central coordinate x.
        x0 += w / 4 if row.get('id_h') else -w / 4
    y0 = y - h / 2
    life = .9 * h
    tri = .02 * h
    strip = .06 * h
    # Keep the original chronological origin and reserve the original slot.
    # Shorten only the child glyphs, moving their triangles and anchors with them.
    base = y0 + .10 * h
    child_bottom = base - strip - tri
    ends = [number(row, 'last_' + s) for s in ('h', 'm')]
    ymax = max((v for v in ends if v is not None), default=year)

    def ordinate(v):
        return base + (ymax - v) * life / layout.max_age
    births = [number(row, 'nasc_' + s) for s in ('h', 'm')]
    known = [b for b in births if b is not None]
    wedding = number(row, 'cas')
    my = marriage_level(row, births, base, life, ymax, layout.max_age)
    known_wedding = wedding is not None and bool(known) and row.get('cas_c') == 's'
    status = str(row.get('cas_status') or '').upper()
    has = status in ('M', 'D', 'A') and bool(row.get('id_h') and row.get('id_m'))
    known_wedding = known_wedding and has
    n = int(number(row, 'filhos') or 0)
    statuses = str(row.get('status') or '')
    genders = str(row.get('genero') or '')
    # Adjust only person-box widths; child glyphs retain the reference size.
    cw = layout.box_width / layout.max_children
    anchors = {}
    child_bands = []
    child_pad = p.stroke_width(.85) / (2 * p.w) if visible else 0.
    ids = row.get('child_ids', [])
    biological = row.get('child_biological', ())
    focus_id = row.get('focus_child_id') if generation == 0 else None
    focus_index = ids.index(focus_id) if focus_id and focus_id in ids else None
    if row.get('id_h') or row.get('id_m'):
        for j in range(n):
            cx = x + (j - (n - 1) / 2) * cw
            focused = j == focus_index
            scale = 1.50 if focused else 1.
            # The normal child pitch equals the glyph width. Make just enough
            # room for the enlarged glyph, keeping its centre and all sizes.
            if focus_index is not None and not focused:
                cx += (-1 if j < focus_index else 1) * cw * .25
            anchors[j] = cx
            if not visible:
                continue
            width, height, triangle = cw * scale, strip * scale, tri * scale
            bottom = base - height - triangle
            child_id = ids[j] if j < len(ids) else None
            if child_id:
                p.target(child_id, cx - width / 2, bottom, width, height + triangle, 'child')
            outline = p.outline_factor(child_id)
            st = statuses[j].lower() if j < len(statuses) else 'n'
            sex = genders[j].upper() if j < len(genders) else 'U'
            color = person_color(p.options, sex)
            hatched = j < len(biological) and not biological[j]
            if st in CHILD_BAR_FRACTIONS:
                bh = height * CHILD_BAR_FRACTIONS[st]
                p.rect(cx - width / 2, base - bh, width, bh, color, rounded=True,
                       lw=.85 * scale * outline, hatched=hatched)
            else:
                glyph_bottom = base - height * .33
                p.triangle([(cx - width / 2, glyph_bottom), (cx - width / 2, base), (cx + width / 2, base)],
                           color, lw=.8 * scale * outline, hatched=hatched)
            if st in ('a', 'g'):
                p.triangle([(cx, bottom), (cx + width / 2, bottom + triangle), (cx - width / 2, bottom + triangle)], color, lw=.8 * scale * outline)
            elif st == 'c':
                p.triangle([(cx, bottom + triangle), (cx + width / 2, bottom), (cx - width / 2, bottom)], color, lw=.8 * scale * outline)
            # Reserve the actual drawn rectangle/triangle envelope, not the
            # maximum sibling height across the entire strip.
            glyph_low = (bottom if st in ('a', 'g', 'c') else
                         base - height * CHILD_BAR_FRACTIONS.get(st, .33))
            pad = child_pad * scale
            child_bands.append((cx - width / 2 - pad, cx + width / 2 + pad, glyph_low, base))
            if focused:
                name = str(row.get('focus_child_name') or '')
                parts = row.get('focus_child_name_parts')
                if call_name(parts):
                    name = ' '.join(t for t in (call_name(parts), parts[1]) if t)
                if name:
                    size = min(14., max(2.6, layout.box_width * 1600 * .092)) * p.options['font_factor']
                    # Reserve the full enlarged symbol height, regardless of
                    # status, so the name stays below the entire sibling row.
                    label_bottom = bottom
                    # Translators: caption for the selected individual when
                    # the parental couple is drawn as the root instead.
                    caption = _('(root without partner)')
                    caption_factor = .8
                    # Keep both complete lines within the existing root margin.
                    max_width = min(.40, 2 * min(cx, 1 - cx) - .02)
                    if max_width > 0:
                        while (not p.text_fits(name, size, max_width) or
                               not p.text_fits(caption, size * caption_factor, max_width)) and size > .5:
                            size *= .9
                        unit = p.scale / p.h
                        gap = max(.003, .2 * size * unit)
                        line_gap = .15
                        height_factor = 1.2 * (1 + caption_factor) + line_gap
                        size = min(size, max(.01, (label_bottom - gap - .002) / (height_factor * unit)))
                        label_y = label_bottom - gap - .6 * size * unit
                        caption_size = size * caption_factor
                        caption_y = label_y - (.6 * (size + caption_size) + line_gap * size) * unit
                        p.text(cx, label_y, name, size)
                        p.text(cx, caption_y, caption, caption_size)
                        for text, yy, font_size in ((name, label_y, size), (caption, caption_y, caption_size)):
                            label_width = p.text_width(text, font_size)
                            p.target(focus_id, cx - label_width / 2, yy - .6 * font_size * unit,
                                     label_width, 1.2 * font_size * unit, 'label')
    if not visible:
        return Geometry(my, anchors, child_bottom)

    def sex_color(side):
        sex = row.get('sex_' + side)
        if sex is None:
            sex = 'M' if side == 'h' else 'F'
        return person_color(p.options, sex)
    box_bounds = {}
    for i, side in enumerate(('h', 'm')):
        color = sex_color(side)
        if not row.get('id_' + side):
            continue
        birth, last = births[i], ends[i]
        xx = x0 + i * w / 2
        outline = p.outline_factor(row['id_' + side])
        if birth is None or last is None:
            low, high = undated_box_bounds(base, life, my, h)
            box_bounds[side] = (low, high)
            p.target(row['id_' + side], xx, low, w / 2, high - low, 'person')
            p.rect(xx, low, w / 2, high - low, '#ffffff', dashed=True, rounded=True, lw=.85 * outline)
        else:
            low, high = ordinate(last), ordinate(birth)
            box_bounds[side] = (low, high)
            p.target(row['id_' + side], xx, low, w / 2, max(high - low, .001), 'person')
            p.rect(xx, low, w / 2, max(high - low, .001), color, rounded=True, lw=.85 * outline)
            if row.get('nasc_' + side + '_c') == 'n':
                p.dots(xx + w * .05, xx + w * .45, high)
            living = row.get('vivo_h' if side == 'h' else 'viva_m') == 'Y'
            if row.get('last_' + side + '_c') == 'n' and not living:
                p.dots(xx + w * .05, xx + w * .45, low)
    if top_generation:
        for i, side in enumerate(('h', 'm')):
            if side in box_bounds and has_known_parent(row, side):
                low, high = box_bounds[side]
                ancestry_marker(p, x0 + (i + .5) * w / 2, max(high, low + .001), w)
    if known_wedding:
        # Use the same generation scaling as the box outlines.
        p.line([(x0, my), (x0 + w, my)], lw=UNION_LINE_WEIGHT)

    def rings(yy):
        r = min(layout.box_width, h) * .035
        spacing = .6 * r
        p.circle(x - spacing, yy, r, sex_color('h'))
        p.circle(x + spacing, yy, r, sex_color('m'))
        return r
    if has:
        rings(my)
    if p.options['multiple_marriages']:
        for side in ('h', 'm'):
            if not row.get('id_' + side):
                continue
            # Explicit family-marker counts follow the source family order,
            # regardless of marriage dates or whether rings are drawn.
            if 'family_before_' + side in row:
                before = int(number(row, 'family_before_' + side) or 0)
                after = int(number(row, 'family_after_' + side) or 0)
            else:
                # For legacy inputs without explicit family-marker counts,
                # retain the former chronological marriage markers.
                total = int(number(row, 'cas_total_' + side) or 0)
                order = int(number(row, 'cas_order_' + side) or 1)
                before = int(number(row, 'cas_before_' + side) if row.get('cas_before_' + side) is not None else(order - 1 if has else 0))
                after = max(0, total - before - int(has))
            edge = x0 if side == 'h' else x0 + w
            inward = 1 if side == 'h' else -1
            if row.get('individual_only') and side in box_bounds:
                low, high = box_bounds[side]
                count = before + after
                spacing = min(.025 * h, max(0., high - low) / (count + 1))
                for index in range(count):
                    yy = (high + low) / 2 + ((count - 1) / 2 - index) * spacing
                    p.line([(edge, yy), (edge + inward * w * .025, yy)])
                continue
            for offset in range(1, before + 1):
                yy = my + offset * .025 * h
                p.line([(edge, yy), (edge + inward * w * .025, yy)])
            for offset in range(1, after + 1):
                yy = my - offset * .025 * h
                p.line([(edge, yy), (edge + inward * w * .025, yy)])
    split = number(row, 'cas_split')
    sy = None
    if has and status in ('D', 'A') and split is not None and known:
        sy = ordinate(split)
        if row.get('cas_split_c') == 's':
            p.line([(x0, sy), (x0 + w, sy)], dashed=True, lw=UNION_LINE_WEIGHT)
    elif has and status in ('D', 'A') and known:
        endpoint = min((v for v in ends if v is not None), default=ymax)
        ref = wedding if wedding is not None else max(known) + 25
        sy = base + ((ymax - endpoint) + (endpoint - ref) * .3) * life / layout.max_age
    if sy is not None:
        r = rings(sy)
        p.line([(x - r * 1.45, sy + r * .30), (x + r * 1.45, sy - r * .30)], lw=UNION_LINE_WEIGHT)
    # Keep the reference font scale; varying box width changes label space,
    # not font size.
    fs = min(14, max(2.6, layout.box_width * 1600 * .092)) * p.options['font_factor']
    ds = fs * .78

    # Clearance includes half the actual union stroke; text uses its measured
    # ink rather than an estimated font-height envelope.
    unit = p.scale / p.h
    gap = max(.004 * h, .12 * ds * unit,
              p.stroke_width(UNION_LINE_WEIGHT) / (2 * p.h))
    common_bands = child_bands.copy()
    circles = []
    if has:
        r = min(layout.box_width, h) * .035
        rx = r + p.stroke_width(UNION_LINE_WEIGHT) / (2 * p.w)
        ry = rx * p.w / p.h
        for yy in (my, sy):
            if yy is not None:
                circles.extend(((x - .6*r, yy, rx, ry), (x + .6*r, yy, rx, ry)))
        if sy is not None and split is not None and row.get('cas_split_c') == 's':
            common_bands.append((x0, x0 + w, sy, sy))
    pair = []

    for i, side in enumerate(('h', 'm')):
        if not row.get('id_' + side):
            continue
        xx = x0 + w * (.25 + i * .5)
        low, high = box_bounds.get(side, (base, base + life))
        high = max(high, low + .001)
        # Only the current person's own box, plus shared local glyphs.
        left, right = xx - w * .25, xx + w * .25
        bands = common_bands + [(left, right, low, low), (left, right, high, high)]
        if top_generation and has_known_parent(row, side):
            marker = ancestry_marker_size(w)
            bands.append((xx - .34 * marker, xx + .34 * marker,
                          high + .14 * marker, high + 1.14 * marker))
        if generation in (0, 1):
            first, last = extended_name(row.get('nome_' + side), p.options['name_length'],
                                        row.get('name_parts_' + side),
                                        fits=lambda text: p.text_fits(text, fs, w * .46))
        else:
            first, last = display_name(row.get('nome_' + side), p.options['name_length'],
                                       row.get('name_parts_' + side))
        name_lines = [line for line in (first, last) if line]
        name_ideal = ([.060 * h] if len(name_lines) == 1 else
                      [.036 * h, .086 * h] if name_lines else [])
        # Prepare in bottom-to-top order, then reuse the same layouts to paint.
        names = [p.prepare_text(line, fs, max_width=w * .46) for line in reversed(name_lines)]
        name_extents = [(label.below, label.above) for label in names]
        # Names lie above the union level; in the usual case the child
        # strip is entirely below it and need not be projected at all.
        name_local_bands = bands[len(child_bands):] if base <= my else bands
        name_bands = [label_obstacles(xx, label, name_local_bands, my, 1, circles) for label in names]
        name_blocked = sorted({band for obstacles in name_bands for band in obstacles})
        name_dist = fit_label_block(name_ideal, name_extents, max(0., low - my),
                                    high - my, name_blocked, gap)
        if name_dist is None:
            # Keep both lines together above the box; do not cross its top or
            # the ancestry marker. This is a local fallback, not global packing.
            top = max(0., high - my)
            name_dist = fit_label_block(name_ideal, name_extents, top,
                                        float('inf'), name_blocked, gap)
        birth, ending = births[i], ends[i]
        bc = row.get('nasc_' + side + '_c')
        ec = row.get('last_' + side + '_c')
        living = row.get('vivo_h' if side == 'h' else 'viva_m') == 'Y'
        meta_lines = []
        if p.options['show_dates']:
            bt, bs = date_label(p, _('b.'), birth, bc, row.get('nasc_' + side + '_range'), ds, w * .42)
            dt, dsize = date_label(p, _('d.'), ending, ec, row.get('last_' + side + '_range'), ds, w * .42, living, year)
            if bt:
                meta_lines.append((0, 'left', bt, bs))
            if dt:
                meta_lines.append((1, 'left', dt, dsize))
        if (p.options['show_ages'] and birth is not None and ending is not None and bc in ('s', 'e', 'c')
                and (ec in ('s', 'e') or living)):
            mark = '~' if bc == 'e' or ec == 'e' else ''
            meta_lines.append((2, 'center', f'({mark}{int(ending-birth)})', ds * .89))
        if row.get('individual_root'):
            draw_individual_labels(p, row['id_' + side], xx, low, high, w, h,
                                   fs, name_lines, meta_lines, child_bands, gap)
            return Geometry(my, anchors, child_bottom)
        meta = {}
        for j, (kind, align, text, size) in enumerate(meta_lines):
            mx = xx - w * .195 if align == 'left' else xx
            label = p.prepare_text(text, size, align, w * (.42 if align == 'left' else .46))
            meta[kind] = (mx, label, (.042 + METADATA_LINE_PITCH * j) * h,
                          label_obstacles(mx, label, bands, my, -1, circles))
        # A tiny outward movement of BOTH date anchors can avoid a ring
        # without wasting an entire row or breaking their left alignment.
        # Do this only if an actual date at its preferred level meets a ring.
        if sy is not None and meta and circles:
            dates = [meta[k] for k in (0, 1) if k in meta]
            ring_hit = any(not label_position_free(ideal, (label.above, label.below), blocked, gap)
                           and not label_position_free(ideal, (label.above, label.below),
                               label_obstacles(mx, label, (), my, -1, circles), gap)
                           for mx, label, ideal, blocked in dates)
            if dates and ring_hit:
                xgap = gap * p.h / p.w
                ring_left = min(cx - rx for cx, cy, rx, ry in circles)
                ring_right = max(cx + rx for cx, cy, rx, ry in circles)
                ink_left = min(mx + label.left for mx, label, ideal, blocked in dates)
                ink_right = max(mx + label.right for mx, label, ideal, blocked in dates)
                shift = (min(0., ring_left - xgap - ink_right) if side == 'h' else
                         max(0., ring_right + xgap - ink_left))
                if (0. < abs(shift) <= .04 * w and
                        ink_left + shift >= left + xgap and ink_right + shift <= right - xgap):
                    for k in (0, 1):
                        if k in meta:
                            mx, label, ideal, blocked = meta[k]
                            mx += shift
                            meta[k] = (mx, label, ideal,
                                       label_obstacles(mx, label, bands, my, -1, circles))
        pair.append(dict(side=side, xx=xx, left=left, right=right, bands=bands,
                         names=names, name_dist=name_dist, name_extents=name_extents,
                         name_bands=name_bands, name_upper=high - my, meta=meta))
    align_name_blocks(pair, gap, .025 * h)
    if known_wedding:
        clear_names_above_union(pair, gap, p.stroke_width(UNION_LINE_WEIGHT) / (2 * p.h))
    expand_couple_name_spacing(pair, gap)
    place_couple_metadata(pair, h, gap, my, child_bands, circles, gap * p.h / p.w)
    for person in pair:
        shift_dates_right(person, w, my, circles, gap, gap * p.h / p.w)
        xx, names, name_dist = person['xx'], person['names'], person['name_dist']
        if names:
            bottom_name = min(my + d - label.below for d, label in zip(name_dist, names))
            top_name = max(my + d + label.above for d, label in zip(name_dist, names))
            p.target(row['id_' + person['side']], xx - w * .23, bottom_name, w * .46,
                     top_name - bottom_name, 'label')
        for d, label in reversed(list(zip(name_dist, names))):
            p.draw_prepared(xx, my + d, label)
        for d, mx, label, _ideal in person['placed']:
            p.draw_prepared(mx, my - d, label)
    return Geometry(my, anchors, child_bottom)


def long_route(source, dest, side, index):
    """Choose control points for the original side-dependent connector geometry."""
    x1, y1 = source
    x2, y2 = dest
    arc = .025
    sx = abs(x1 - x2) < .8 * arc
    sy = abs(y1 - y2) < .02
    if side == 'h':
        if (x1 <= x2 or sx) and (y1 >= y2 or sy):
            if index <= 3:
                return [source, (x1 + arc / 2, y1 - (y1 - y2) * .75), dest]
            if sx:
                return [source, (x1 - arc, y1 - arc if sy else y1 - (y1 - y2) * .75), dest]
            if x2 - x1 >= .3 and not sy:
                return [source, (x1, y1 - (y1 - y2) * .28), (x2 - arc * 1.5, y2), dest]
            return [source, (x1 + arc / 2, y1 - arc if sy else y1 - (y1 - y2) * .75), dest]
        if x1 > x2 and y1 < y2:
            y3 = y1 - (y2 - y1) * .25
            return [source, (x1 - arc / 2, y3), (x2 - arc * 1.5, y3), dest]
        if x1 > x2 and y1 > y2:
            y3 = y1 - (y1 - y2) * .25
            return [source, (x1 - arc / 2, y3), (x2 - arc, y3), dest]
        y3 = y1 - (y2 - y1) * .25
        return [source, (x1 + arc / 2, y3), (x2 - arc, y3), dest]
    if (x1 >= x2 or sx) and (y1 >= y2 or sy):
        if index <= 3:
            return [source, (x1 - arc / 2, y1 - (y1 - y2) * .75), dest]
        return [source, (x1 + arc if sx else x1 - arc / 2, y1 - arc if sy else y1 - (y1 - y2) * .75), dest]
    if x1 < x2 and y1 < y2:
        y3 = y1 - (y2 - y1) * .25
        return [source, (x1 + arc / 2, y3), (x2 + arc * 1.5, y3), dest]
    if x1 < x2 and y1 > y2:
        y3 = y1 - (y1 - y2) * .25
        return [source, (x1 + arc / 2, y3), (x2 + arc, y3), dest]
    y3 = y1 - (y2 - y1) * .25
    return [source, (x1 - arc / 2, y3), (x2 + arc, y3), dest]


def root_title(row):
    """Call Name if defined, otherwise full given names, followed by surnames."""
    def name(display, parts):
        if parts:
            full = ' '.join(str(part or '').strip() for part in (call_name(parts) or parts[0], parts[1])).strip()
            if full:
                return full
        full = str(display or '?').strip()
        if ',' in full:
            surname, given = full.split(',', 1)
            return ' '.join(part.strip() for part in (given, surname) if part.strip())
        return full
    if row.get('focus_child_id'):
        return _('CFT for {person}').format(
            person=name(row.get('focus_child_name'), row.get('focus_child_name_parts')))
    if row.get('individual_root'):
        side = 'h' if row.get('id_h') else 'm'
        return _('CFT for {person}').format(person=name(row.get('nome_' + side), row.get('name_parts_' + side)))
    return _('CFT for {husband} and {wife}').format(
        husband=name(row.get('nome_h'), row.get('name_parts_h')),
        wife=name(row.get('nome_m'), row.get('name_parts_m')))


def figure_footer(payload, generated_on=None):
    """Identify the source tree and the date this figure is rendered."""
    tree = ' '.join(str(payload.get('tree_name') or '').split())
    day = generated_on or date.today()
    try:
        from gramps.gen.datehandler import displayer
        from gramps.gen.lib.date import Date
    except ImportError:  # standalone renderer outside Gramps
        stamp = day.isoformat()
    else:
        stamp = displayer.display(Date(day.year, day.month, day.day))
    generated = _('Generated on {date}').format(date=stamp)
    return f'{tree}  |  {generated}' if tree else generated


def person_box_bounds(row, pos, lay, year):
    """Return the same vertical person-box bounds used by the drawing pass."""
    h = lay.box_height
    base = pos.y - h / 2 + .10 * h
    life = .9 * h
    ends = [number(row, 'last_' + side) for side in ('h', 'm')]
    births = [number(row, 'nasc_' + side) for side in ('h', 'm')]
    ymax = max((v for v in ends if v is not None), default=year)
    my = marriage_level(row, births, base, life, ymax, lay.max_age)
    bounds = []
    for side, birth, ending in zip(('h', 'm'), births, ends):
        if not row.get('id_' + side):
            continue
        if birth is None or ending is None:
            low, high = undated_box_bounds(base, life, my, h)
        else:
            low = base + (ymax - ending) * life / lay.max_age
            high = max(low + .001, base + (ymax - birth) * life / lay.max_age)
        bounds.append((low, high))
    return bounds


def tree_top(rows, lay, visible, year):
    """Upper extent of visible person boxes, including unusually old spouses."""
    top = 0.
    seen = set()
    last_generation = (visible + 1).bit_length() - 2
    for row, pos in zip(rows[:visible], lay.positions):
        key = couple_key(row)
        if key and key in seen:
            continue
        if key:
            seen.add(key)
        sides = (side for side in ('h', 'm') if row.get('id_' + side))
        for side, (_, high) in zip(sides, person_box_bounds(row, pos, lay, year)):
            if pos.generation == last_generation and has_known_parent(row, side):
                high += 1.14 * ancestry_marker_size(lay.width_at(pos.generation))
            top = max(top, high)
    return top


@dataclass(frozen=True)
class Connector:
    points: tuple
    side: str
    size: tuple
    kind: str
    owners: tuple
    controls: tuple
    dashed: bool = False


def tree_geometry(rows, lay, visible, year, options):
    """Prepare canonical slots and connector paths once for fitting and drawing."""
    canonical = {}
    geo = []
    drawn = []
    for i, pos in enumerate(lay.positions):
        key = couple_key(rows[i])
        first = canonical.setdefault(key, i) if key else i
        if i < visible and first == i:
            drawn.append(i)
        # The hidden-slot path computes anchors without drawing any glyphs.
        geo.append(couple(None, rows[i], pos.x, pos.y, lay.width_at(pos.generation),
                          lay.box_height, lay, year, False, generation=pos.generation))
    # Second pass: route edges between the visible canonical couples.
    done = set()
    edges = []
    for i, pos in enumerate(lay.positions[1:], 1):
        target = (i - 1) // 2
        side = 'h' if i % 2 == 1 else 'm'
        row = rows[i]
        key = couple_key(row)
        if not key or not rows[target].get('id_' + side):
            continue
        source = canonical[key]
        if source >= visible:
            continue
        targetkey = couple_key(rows[target])
        target_display = canonical.get(targetkey, target)
        if target_display >= visible:
            continue
        # Identify the actual descendant by ID, not by recorded gender.
        # Repeated pairs may lead to different children in different slots.
        target_id = rows[target]['id_' + side]
        dashed = not rows[target].get('parent_biological_' + side, True)
        matches = [j for j, pid in enumerate(row.get('child_ids', [])) if pid == target_id]
        # Never draw a speculative connection from an incorrect child.
        if len(matches) != 1 or matches[0] not in geo[i].anchors:
            raise ValueError(f'Invalid direct-ancestor child in slot {i+1} ({side}).')
        edge = (source, target_display, rows[target]['id_' + side], side)
        if edge in done:
            continue
        done.add(edge)
        cx = geo[i].anchors[matches[0]] + lay.positions[source].x - pos.x
        destpos = lay.positions[target_display]
        if rows[target_display].get('individual_root'):
            # The root is centred: enter the top of its single box, not a
            # marriage ordinate on its side. A vertical terminal tangent
            # gives the arrowhead the same alignment as the root sketch.
            high = person_box_bounds(rows[target_display], destpos, lay, year)[0][1]
            # Leave from the actual glyph, not the reserved triangle area.
            # A child who died in infancy retains the reduced bar.
            source_row = rows[source]
            child_index = source_row['child_ids'].index(target_id)
            status = source_row['status'][child_index].lower()
            h = lay.box_height
            if status in ('a', 'g', 'c'):
                departure = geo[source].base
            else:
                fraction = CHILD_BAR_FRACTIONS.get(status, .33 / 2)
                departure = geo[source].base + .08 * h - .06 * h * fraction
            start, end = (cx, departure), (destpos.x, high)
            gap = start[1] - end[1]
            controls = ((start[0], start[1] - gap / 3), (end[0], end[1] + max(abs(gap) / 3, .003)))
            size = (lay.width_at(destpos.generation), lay.box_height)
            edges.append(Connector((start, end), 'top', size, NORMAL_DIRECT, (source, target_display), controls, dashed))
            continue
        dx = destpos.x + (-1 if side == 'h' else 1) * lay.width_at(destpos.generation) / 2
        start, end = (cx, geo[source].base), (dx, geo[target_display].marriage_y)
        size = (lay.width_at(destpos.generation), lay.box_height)
        kind = connector_class(start, end, side, size, source, target_display)
        points = long_route(start, end, side, i + 1) if kind in (LONG, SAME_LEVEL) else (start, end)
        controls = connector_controls(points, options, side, size, kind)
        edges.append(Connector(tuple(points), side, size, kind, (source, target_display), controls, dashed))
    return drawn, edges


def cubic_x_bounds(a, c1, c2, b):
    """Exact horizontal bounds of a cubic Bézier, not its control polygon."""
    x0, x1, x2, x3 = (point[0] for point in (a, c1, c2, b))
    A = -x0 + 3 * x1 - 3 * x2 + x3
    B = 2 * (x0 - 2 * x1 + x2)
    C = x1 - x0
    candidates = []
    if abs(A) < 1e-12:
        if abs(B) >= 1e-12:
            candidates.append(-C / B)
    else:
        disc = B * B - 4 * A * C
        if disc >= 0:
            r = math.sqrt(disc)
            candidates.extend(((-B - r) / (2 * A), (-B + r) / (2 * A)))
    values = [x0, x3]
    for t in candidates:
        if 0 < t < 1:
            u = 1 - t
            values.append(u**3 * x0 + 3 * u*u*t*x1 + 3 * u*t*t*x2 + t**3*x3)
    return min(values), max(values)


def tree_horizontal_factor(rows, lay, drawn, edges):
    """Fit visible boxes and actual connector curves inside symmetric margins.

    Keep the root centered. The 2% safety inset also covers strokes and
    arrowheads at their maximum supported size. Never enlarge the tree.
    """
    left = right = .5
    for i in drawn:
        row, pos = rows[i], lay.positions[i]
        if row.get('id_h') or row.get('id_m'):
            half = lay.width_at(pos.generation) / 2
            left, right = min(left, pos.x - half), max(right, pos.x + half)
    for edge in edges:
        lo, hi = cubic_x_bounds(edge.points[0], *edge.controls, edge.points[-1])
        left, right = min(left, lo), max(right, hi)
    radius = max(.5 - left, right - .5, .001)
    return min(1., .48 / radius)


PAPER_DOI_URL = 'https://doi.org/10.1177/1473871619845095'


def fit_footer_size(p, lines, max_width, size):
    """Fit complete lines, without ellipsizing or measuring tree labels."""
    while size > .01 and any(not p.text_fits(line, size, max_width) for line in lines):
        size *= .9
    return size


def wrap_annotation(p, text, width, size):
    """Wrap at the chosen font size, preserving explicit line breaks."""
    result = []
    for line in text.splitlines():
        if p.text_fits(line, size, width):
            result.append(line)
            continue
        current = ''
        for word in line.split():
            candidate = f'{current} {word}' if current else word
            if p.text_fits(candidate, size, width):
                current = candidate
                continue
            if current:
                result.append(current)
                current = ''
            # Break a single oversized word only when necessary. Binary
            # search avoids repeatedly measuring every possible prefix.
            while not p.text_fits(word, size, width) and len(word) > 1:
                lo, hi = 1, len(word) - 1
                while lo < hi:
                    mid = (lo + hi + 1) // 2
                    if p.text_fits(word[:mid], size, width):
                        lo = mid
                    else:
                        hi = mid - 1
                result.append(word[:lo])
                word = word[lo:]
            current = word
        result.append(current)
    return result


def annotation_layout(p, opts, bottom=.015):
    """Keep the note inside the canvas without changing its font or saved anchor.

    Wrap to the available width, moving left only if less than the minimum
    usable width remains. Move up if the wrapped block would cross the bottom.
    If even a full-height block cannot fit, mark the omitted text explicitly.
    """
    margin = .015
    right = 1. - margin
    width = opts['annotation_width'] / 100.
    size = 12. * opts['annotation_font_factor']
    step = 1.4 * size * p.scale / p.h
    min_width = min(width, .10)
    x = max(margin, min(opts['annotation_anchor_x'] / 100., right - min_width))
    available_width = min(width, right - x)
    text = opts['annotation'].strip()
    if not text:
        return x, 0., step, size, []
    lines = wrap_annotation(p, text, available_width, size)
    capacity = max(0, math.floor((1. - margin - bottom) / step))
    if len(lines) > capacity and available_width < width:
        # Prefer a complete note to preserving an anchor that is too far right.
        x = right - width
        available_width = width
        lines = wrap_annotation(p, text, available_width, size)
    if len(lines) > capacity:
        lines = lines[:capacity]
        if lines:
            last = lines[-1].rstrip()
            while last and not p.text_fits(last + '…', size, available_width):
                last = last[:-1].rstrip()
            lines[-1] = last + '…'
    top = min(1. - margin, max(opts['annotation_anchor_y'] / 100.,
                               bottom + len(lines) * step))
    return x, top, step, size, lines


def paint_plot_footer(p, payload, opts, root_left, root_right, corner_top):
    """Draw footer and anchored annotation independently of tree geometry."""
    unit = p.scale / p.h
    right = .985
    bottom = .015
    # Leave room for the root couple; the article citation belongs to GTK only.
    footer_width = right - root_right - .015
    if opts['show_footer'] and footer_width > .005:
        footer = figure_footer(payload)
        size = fit_footer_size(p, [footer], footer_width, min(10., .035 / unit))
        y = max(.015, size * unit)
        p.text(right, y, footer, size, align='right')
        bottom = max(bottom, y + size * unit)
    if not opts['annotation'].strip():
        return
    x, top, step, size, lines = annotation_layout(p, opts, bottom)
    for i, line in enumerate(lines):
        y = top - (i + .5) * step
        p.text(x, y, line, size, align='left')


def fit_preview_title(p, title, size, max_width=.96):
    """Fit the full title, with a bounded fallback for unusual font metrics."""
    for _attempt in range(128):
        if p.text_fits(title, size, max_width):
            return size, True
        if size <= .01:
            break
        size = max(.01, size * .9)
    return size, False


def generation_envelopes(rows, lay, n, year):
    """Return each visible generation's occupied vertical extent relative to its slot.

    Use canonical couples only; include child strips and ancestry markers.
    The local offsets remain valid when the complete generation is translated.
    """
    extents = {}
    seen = set()
    for row, pos in zip(rows[:2 ** n - 1], lay.positions):
        key = couple_key(row)
        if not key or key in seen:
            continue
        seen.add(key)
        local = replace(pos, y=0.)
        bounds = person_box_bounds(row, local, lay, year)
        if not bounds:
            continue
        low = min(a for a, _ in bounds)
        high = max(b for _, b in bounds)
        if number(row, 'filhos'):
            low = min(low, -.48 * lay.box_height)
        if pos.generation == n - 1 and any(has_known_parent(row, side) for side in ('h', 'm')):
            high += 1.14 * ancestry_marker_size(lay.width_at(pos.generation))
        old = extents.get(pos.generation)
        extents[pos.generation] = (min(low, old[0]), max(high, old[1])) if old else (low, high)
    return extents


def root_ink_envelope(cr, rows, lay, n, year, w, h, pango, opts, family):
    """Measure root labels and child captions without constraining their lower margin."""
    import cairo
    surface = cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None)
    measure = cairo.Context(surface)
    measure.set_font_options(cr.get_font_options())
    painter = Painter(measure, w, h, pango, opts, dot_scale=.42,
                      line_scale=generation_line_scale(n - 1), font_family=family)
    # A temporary middle-of-page origin lets the existing individual-root
    # fallback place its complete name/date block before we budget space.
    couple(painter, rows[0], lay.positions[0].x, .5, lay.width_at(0),
           lay.box_height, lay, year, generation=0)
    _, ink_y, _, ink_height = surface.ink_extents()
    return .5 - (ink_y + ink_height) / h, .5 - ink_y / h


def spread_generations(cr, rows, lay, n, year, w, h, pango, opts, family, available_top):
    """Fit the occupied generations between fixed outer margins.

    First budget a shared reference box height at the automatic lifespan
    scale. A larger manual span then shortens the boxes without reclaiming
    that space for the boxes themselves: the gaps grow instead.
    """
    bottom = .055
    # Short boxes can have two name lines above them. Reserve enough space
    # at the top even with larger user-selected fonts or a shallow export.
    fs = min(14., max(2.6, lay.box_width * 1600 * .092)) * opts['font_factor']
    top_clearance = max(.030, 2.7 * fs * (w / 1600) / h)
    top = available_top - top_clearance
    capacity = max(.10, top - bottom)
    nominal = lay.box_height
    # Same reference lifespan calculation as layout_for, independent of the
    # selected manual span. Do not let manual spans enlarge the reference height.
    ages = [d - b for row in rows for side in ('h', 'm')
            if (b := number(row, 'nasc_' + side)) is not None
            and (d := number(row, 'last_' + side)) is not None]
    auto_span = max(100, 10 * math.ceil(max(ages, default=100) / 10))
    ref = replace(lay, max_age=min(auto_span, lay.max_age))
    ref_bounds = generation_envelopes(rows, ref, n, year)
    count = len(ref_bounds)
    if not count:
        return lay
    min_gap = .035 if n <= 4 else .025
    occupied = sum(hi - lo for lo, hi in ref_bounds.values())
    if count > 1 and occupied > 0.:
        box_budget = max(.10, capacity - (count - 1) * min_gap)
        lay = replace(lay, box_height=nominal * min(1., box_budget / occupied))

    # Root labels may extend below short lifespan boxes. Measure actual ink
    # rather than clipping or borrowing from the database/date footer.
    extents = generation_envelopes(rows, lay, n, year)
    if 0 in extents:
        lo, hi = root_ink_envelope(cr, rows, lay, n, year, w, h, pango, opts, family)
        extents[0] = (min(lo, extents[0][0]), max(hi, extents[0][1]))
    occupied = sum(hi - lo for lo, hi in extents.values())
    # If outlying dates or root labels exhausted the gap budget, shrink the
    # common reference box height modestly, then recompute the envelopes.
    if count > 1 and occupied > capacity - (count - 1) * .012:
        scale = max(.65, (capacity - (count - 1) * .012) / occupied)
        lay = replace(lay, box_height=lay.box_height * scale)
        extents = generation_envelopes(rows, lay, n, year)
        if 0 in extents:
            lo, hi = root_ink_envelope(cr, rows, lay, n, year, w, h, pango, opts, family)
            extents[0] = (min(lo, extents[0][0]), max(hi, extents[0][1]))
        occupied = sum(hi - lo for lo, hi in extents.values())
    generations = sorted(extents)
    # Limit whitespace between actual occupied generation envelopes. A
    # full reference-height generation plus the maximum whitespace spans
    # 1.5 reference heights; do not stretch sparse trees to both margins.
    gap = min(MAX_GENERATION_GAP_FACTOR * lay.box_height,
              max(.012, (capacity - occupied) / (count - 1))) if count > 1 else 0.
    heights = {}
    unused = max(0., capacity - occupied - (count - 1) * gap)
    y = bottom + unused / 2
    for g in generations:
        lo, hi = extents[g]
        heights[g] = y - lo
        y += hi - lo + gap
    # Keep hidden/auxiliary binary slots valid; interpolate the few missing
    # intermediate generations, extrapolate beyond the last visible one.
    def ordinate(g):
        if g in heights:
            return heights[g]
        prior = max((i for i in generations if i < g), default=None)
        following = min((i for i in generations if i > g), default=None)
        if prior is not None and following is not None:
            return heights[prior] + (heights[following] - heights[prior]) * (g - prior) / (following - prior)
        if prior is not None:
            return heights[prior] + (g - prior) * lay.box_height
        return heights[following] - (following - g) * lay.box_height
    lay = replace(lay, positions=tuple(replace(pos, y=ordinate(pos.generation))
                                       for pos in lay.positions))
    if opts['box_width_factor'] > 1.:
        lay = limit_cross_generation_widths(rows, lay, n, year)
    return lay


def paint(cr, width, height, payload, pango=None, options=None, fit_preview=True, hit_regions=None, selected_person_id=None):
    """Render directly onto a GTK Cairo context (or a test image surface)."""
    if width <= 0 or height <= 0:
        return
    rows = payload['couples']
    n = payload['visible_generations']
    opts = visual_options(options)
    lay = layout_for(rows, n, opts, payload.get('reference_year'))
    w = min(width, height * ASPECT) if fit_preview else width
    h = w / ASPECT if fit_preview else height
    cr.save()
    try:
        cr.set_source_rgb(*rgb(BACKGROUND))
        cr.paint()
        cr.translate((width - w) / 2, (height - h) / 2)
        cr.rectangle(0, 0, w, h)
        cr.clip()
        year = payload.get('reference_year', date.today().year)
        visible = 2 ** n - 1
        # Reserve an independent title band. Fit the complete title instead
        # of abbreviating the names, and uniformly shrink the tree only if
        # its actual highest visible box would encroach on that band.
        family = resolve_font_family(opts['font_family'], pango)
        title_painter = Painter(cr, w, h, pango, opts, font_family=family)
        title = root_title(rows[0])
        # Factor 1.0 is the established title size (formerly 16 × 1.3).
        title_size = min(20.8 * opts['title_font_factor'], .10 * h / title_painter.scale)
        if opts['show_title']:
            title_size, title_fits = fit_preview_title(title_painter, title, title_size)
            title_px = title_size * title_painter.scale
            band = max(.045 * h, 2.4 * title_px)
        else:
            band = 0.
        available_top = max(.01, 1 - band / h)
        lay = spread_generations(cr, rows, lay, n, year, w, h, pango, opts, family, available_top)
        extent = tree_top(rows, lay, visible, year) + .012
        drawn, edges = tree_geometry(rows, lay, visible, year, opts)
        # Horizontal fitting must not leave the vertical area unused. Keep
        # the shared time scale and reserve the title band independently.
        factor = tree_horizontal_factor(rows, lay, drawn, edges)
        vertical_factor = min(1., available_top / max(extent, .001))
        tw, th = w * factor, h * vertical_factor
        tx, ty = (w - tw) / 2, h - th
        # Clip independently of the title; clickable regions follow the
        # exact same translation and clipping, even for boxes above y=1.
        cr.save()
        cr.rectangle(0, band, w, h - band)
        cr.clip()
        cr.translate(tx, ty)
        p = Painter(cr, tw, th, pango, opts, dot_scale=.42, hit_regions=hit_regions,
                    hit_offset=((width - w) / 2 + tx, (height - h) / 2 + ty),
                    line_scale=generation_line_scale(n - 1),
                    hit_clip=(-tx, band - ty, w - tx, h - ty), font_family=family,
                    selected_person_id=selected_person_id)
        try:
            # Collect actual text bounds during the existing drawing pass;
            # do not remeasure text or run a second layout pass.
            if any(edge.kind == LONG and edge.points[0][1] > edge.points[-1][1] and
                   (-1 if edge.side == 'h' else 1) * (edge.points[0][0] - edge.points[-1][0]) > 0
                   for edge in edges):
                p.label_bounds = []
            for i in drawn:
                pos = lay.positions[i]
                p.label_owner = i
                p.navigation_family = payload.get('navigation_families', {}).get(i)
                p.navigation_parents = (rows[i].get('id_h'), rows[i].get('id_m'))
                couple(p, rows[i], pos.x, pos.y, lay.width_at(pos.generation),
                       lay.box_height, lay, year, True, generation=pos.generation,
                       top_generation=pos.generation == n - 1)
            for edge in edges:
                p.arrow(edge.points, arrival_side=edge.side, target_size=edge.size,
                        kind=edge.kind, owners=edge.owners, controls=edge.controls, dashed=edge.dashed)
        finally:
            cr.restore()
        if opts['show_title']:
            title_painter.text(.5, 1 - band / (2 * h), title, title_size,
                               max_width=None if title_fits else .96)
        root = lay.positions[0]
        root_left = (tx + tw * (root.x - lay.width_at(0) / 2)) / w
        root_right = (tx + tw * (root.x + lay.width_at(0) / 2)) / w
        corner_top = (th / h) * (lay.positions[1].y - lay.box_height / 2)
        paint_plot_footer(title_painter, payload, opts, root_left, root_right,
                          corner_top)
    finally:
        cr.restore()


# Export profiles and physical/pixel dimension validation.
def _paper_catalog():
    """Use Gramps' report paper catalog (cm), converted to CFT units (mm).

    Use only the native catalog when available. Standalone use has a small fallback.
    Gramps' Custom Size sentinel is excluded: CFT has its own custom mode.
    """
    sizes, labels = {}, {}
    try:
        from gramps.gen.plug.report._paper import paper_sizes
    except ImportError:  # standalone use outside Gramps
        paper_sizes = ()
    for paper in paper_sizes:
        name = paper.get_name()
        w, h = paper.get_width(), paper.get_height()
        if not name or not all(math.isfinite(v) and v > 0 for v in (w, h)):
            continue
        sizes[name] = (round(min(w, h) * 10, 6), round(max(w, h) * 10, 6))
        labels[name] = getattr(paper, 'trans_pname', None) or name
    if not sizes:
        sizes = {'A3': (297., 420.), 'A4': (210., 297.)}
        labels = {name: name for name in sizes}
    return sizes, labels


PAPER_PRESETS, PAPER_LABELS = _paper_catalog()
# Preserve the dimensions of old saved A6/A7 profiles without listing them.
_RETIRED_PAPER_SIZES = {'A6': (105., 148.), 'A7': (74., 105.)}
# Fixed 16 x 9 inch canvas; raster density controls its pixel dimensions.
SCREEN_MM = (16 * 25.4, 9 * 25.4)
MIN_DPI, MAX_DPI, DEFAULT_DPI = 200, 1200, 300
# Legacy pixel presets are used only to migrate existing preferences.
LEGACY_SCREEN_WIDTHS = {'HD': 1280, 'Full HD': 1920, 'QHD': 2560,
                        '4K': 3840, '8K': 7680, 'Standard': 1920,
                        'High': 3840, 'Very high': 7680, 'Ultra high': 12288}
DEFAULT_EXPORT = {'mode': 'paper', 'paper': 'A3',
                  'unit': 'mm', 'width': 420., 'height': 297.,
                  'dpi': DEFAULT_DPI, 'file_type': 'png', 'jpeg_quality': 95,
                  'font_factor': 1.0}
# Cairo image surface coordinate limit; actual allocation also depends on memory.
MAX_SIDE = 32767
LARGE_IMAGE_PIXELS = 64_000_000


def page_dimensions(raw):
    """Return width, height and units independently of raster resolution."""
    mode = raw['mode']
    if mode == 'paper':
        w, h = PAPER_PRESETS[raw['paper']]
        return max(w, h), min(w, h), 'mm'
    if mode == 'screen':
        return SCREEN_MM[0], SCREEN_MM[1], 'mm'
    if mode == 'custom' and raw['unit'] in ('mm', 'px'):
        w, h = float(raw['width']), float(raw['height'])
        if all(math.isfinite(v) and v > 0 for v in (w, h)):
            if w <= h:
                raise ValueError(_('Width must be greater than height.'))
            return w, h, raw['unit']
    raise ValueError(_('Choose positive dimensions and a valid export mode.'))


def export_name_suffix(raw):
    """Stable page-format suffix for the suggested export file name."""
    if raw['mode'] == 'paper':
        import re
        return re.sub(r'[^\w-]+', '_', raw['paper']).strip('_')
    if raw['mode'] == 'screen' and raw.get('file_type') != 'pdf':
        w, h, _dpi = export_dimensions(raw)
        return f'{w}x{h}px'
    w, h, unit = page_dimensions(raw)
    return f'{w:g}x{h:g}{unit}'


def max_dpi(w, h):
    """Calculate the DPI ceiling implied by the supported raster side length."""
    return min(MAX_DPI, math.floor(min(MAX_SIDE / w, MAX_SIDE / h) * 25.4))


def export_dimensions(raw):
    """Resolve physical or pixel dimensions to a raster width, height and DPI."""
    w, h, unit = page_dimensions(raw)
    # Pixel dimensions are authoritative in custom pixel mode. 96 DPI is
    # conventional metadata only, not a setting that affects the image.
    dpi = int(raw['dpi']) if unit == 'mm' else 96
    if unit == 'mm':
        if not MIN_DPI <= dpi <= MAX_DPI:
            raise ValueError(_('Resolution must be between 200 and 1200 DPI.'))
        limit = max_dpi(w, h)
        if dpi > limit:
            raise ValueError(_('Maximum resolution for this page: {dpi} DPI ({pixels} px per side).').format(dpi=limit, pixels=MAX_SIDE))
        w, h = w * dpi / 25.4, h * dpi / 25.4
    w, h = round(w), round(h)
    if min(w, h) < 100 or max(w, h) > MAX_SIDE:
        raise ValueError(_('Choose 100–{pixels} pixels per side.').format(pixels=MAX_SIDE))
    return w, h, dpi


def custom_unit_scale(file_type, dpi):
    """Pixels per millimetre for custom size conversion in the export dialog.

    PDF uses the same fixed 96 px/in convention as pdf_dimensions; raster
    conversion uses the selected physical resolution.
    """
    return (96 if file_type == 'pdf' else dpi) / 25.4


def pdf_dimensions(raw):
    """Resolve the chosen page dimensions to PDF points."""
    w, h, unit = page_dimensions(raw)
    # A custom pixel-sized vector PDF has no DPI; 96 px/in is only the conversion
    # convention for its physical page size.
    if unit == 'px':
        scale = custom_unit_scale('pdf', None)
        w, h = w / scale, h / scale
    if not all(math.isfinite(v) and 1 <= v <= 5080 for v in (w, h)):
        raise ValueError(_('PDF dimensions must be between 1 and 5080 mm.'))
    return w * 72 / 25.4, h * 72 / 25.4


def validate_export(raw):
    """Validate an export profile and return its resolved output dimensions."""
    factor = float(raw.get('font_factor', 1.0))
    if not math.isfinite(factor) or not .5 <= factor <= 2:
        raise ValueError(_('Font size factor must be between 0.5 and 2.0.'))
    kind = raw.get('file_type', 'png')
    if kind == 'pdf':
        return pdf_dimensions(raw)
    if kind not in ('png', 'jpg'):
        raise ValueError(_('Unknown file type.'))
    if kind == 'jpg' and not 1 <= int(raw.get('jpeg_quality', 95)) <= 100:
        raise ValueError(_('JPEG quality must be between 1 and 100.'))
    return export_dimensions(raw)


def export_options(raw=None):
    """Load saved settings, migrating older export profiles when necessary."""
    result = DEFAULT_EXPORT.copy()
    if not isinstance(raw, dict):
        return result
    # Migrate previous saved preferences; retired GR becomes custom mm.
    old = raw.get('format')
    if 'mode' not in raw and isinstance(old, str) and old:
        raw = dict(raw)
        if old in PAPER_PRESETS or old in _RETIRED_PAPER_SIZES:
            raw.update(mode='paper', paper=old)
        elif old == 'GR':
            raw.update(mode='custom', unit='mm', width=600., height=600. / ASPECT)
        elif old in ('px', 'mm'):
            raw.update(mode='custom', unit=old)
    try:
        result.update({k: raw[k] for k in result if k in raw})
        if result['paper'] not in PAPER_PRESETS and result['paper'] in _RETIRED_PAPER_SIZES:
            if result['mode'] == 'paper':
                w, h = _RETIRED_PAPER_SIZES[result['paper']]
                result.update(mode='custom', unit='mm', width=max(w, h), height=min(w, h))
            result['paper'] = DEFAULT_EXPORT['paper']
        # Migrate screen presets to a density on the new 16-inch canvas.
        if result['mode'] == 'screen' and 'screen' in raw:
            preset = raw['screen']
            w = LEGACY_SCREEN_WIDTHS.get(preset, raw.get('screen_width'))
            if w is not None:
                result['dpi'] = round(float(w) / 16)
        result['dpi'] = max(MIN_DPI, min(MAX_DPI, int(result['dpi'])))
        if result['paper'] not in PAPER_PRESETS or result['unit'] not in ('mm', 'px'):
            raise ValueError('Invalid preset.')
        # Migrate saved custom portrait dimensions to landscape.
        if result['mode'] == 'custom':
            w, h = float(result['width']), float(result['height'])
            if w < h:
                result['width'], result['height'] = h, w
        w, h, unit = page_dimensions(result)
        if result['file_type'] != 'pdf' and unit == 'mm':
            limit = max_dpi(w, h)
            if limit >= MIN_DPI:
                result['dpi'] = min(result['dpi'], limit)
        validate_export(result)
        # GTK loads every numeric control, including those hidden in this mode.
        for key in ('width', 'height', 'font_factor', 'jpeg_quality'):
            try:
                value = float(result[key])
                if not math.isfinite(value) or value <= 0:
                    raise ValueError
                result[key] = int(value) if key == 'jpeg_quality' else value
                if key == 'jpeg_quality' and not 1 <= result[key] <= 100:
                    raise ValueError
            except (TypeError, ValueError, OverflowError):
                result[key] = DEFAULT_EXPORT[key]
        return result
    except (ValueError, TypeError, KeyError, OverflowError):
        return DEFAULT_EXPORT.copy()


# File rendering. Never reuse or upscale a screenshot of the preview.
def paint_export(cr, width, height, payload, pango, options, settings):
    """Use a stable logical canvas for every DPI and both vector/raster output."""
    w, h, _unit = page_dimensions(settings)
    logical_w = 1600.
    logical_h = logical_w * h / w
    opts = visual_options(options)
    opts['font_factor'] = settings.get('font_factor', opts['font_factor'])
    cr.save()
    try:
        cr.scale(width / logical_w, height / logical_h)
        import cairo
        font_options = cr.get_font_options()
        font_options.set_hint_metrics(cairo.HINT_METRICS_OFF)
        font_options.set_hint_style(cairo.HINT_STYLE_NONE)
        cr.set_font_options(font_options)
        paint(cr, logical_w, logical_h, payload, pango, opts, fit_preview=False)
    finally:
        cr.restore()


def export_png(filename, payload, pango=None, options=None, export=None):
    """Export the same native painter at a chosen size and print resolution."""
    import cairo
    from gi.repository import Gdk
    import os
    import tempfile
    width, height, dpi = export_dimensions(DEFAULT_EXPORT if export is None else export)
    filename = os.path.abspath(os.fspath(filename))
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
    tmp = None
    try:
        cr = cairo.Context(surface)
        cr.set_source_rgb(1, 1, 1)
        cr.paint()
        paint_export(cr, width, height, payload, pango, options, DEFAULT_EXPORT if export is None else export)
        surface.flush()
        fd, tmp = tempfile.mkstemp(prefix='.cft-', suffix='.png', dir=os.path.dirname(filename))
        os.close(fd)
        pixbuf = Gdk.pixbuf_get_from_surface(surface, 0, 0, width, height)
        if pixbuf is None:
            raise MemoryError(_("Could not allocate PNG pixel buffer."))
        density = str(dpi)
        if not pixbuf.savev(tmp, 'png', ['x-dpi', 'y-dpi'], [density, density]):
            raise RuntimeError(_("PNG encoding failed."))
        os.replace(tmp, filename)
        tmp = None
    finally:
        surface.finish()
        if tmp is not None:
            try:
                os.unlink(tmp)
            except OSError:
                pass
    return width, height


def export_file(filename, payload, pango=None, options=None, export=None):
    """Export PNG, vector PDF or JPEG using only Gramps' native stack."""
    import cairo
    import os
    import tempfile
    settings = DEFAULT_EXPORT if export is None else export
    kind = settings.get('file_type', 'png')
    dimensions = validate_export(settings)
    if kind == 'png':
        return export_png(filename, payload, pango, options, settings)
    filename = os.path.abspath(os.fspath(filename))
    fd, tmp = tempfile.mkstemp(prefix='.cft-', suffix='.' + kind, dir=os.path.dirname(filename))
    os.close(fd)
    source = None
    try:
        if kind == 'pdf':
            w, h = dimensions
            surface = cairo.PDFSurface(tmp, w, h)
            try:
                cr = cairo.Context(surface)
                cr.set_source_rgb(1, 1, 1)
                cr.paint()
                paint_export(cr, w, h, payload, pango, options, settings)
                cr.show_page()
            finally:
                surface.finish()
        else:
            from gi.repository import GdkPixbuf
            fd, source = tempfile.mkstemp(prefix='.cft-', suffix='.png', dir=os.path.dirname(filename))
            os.close(fd)
            export_png(source, payload, pango, options, settings)
            pixbuf = GdkPixbuf.Pixbuf.new_from_file(source)
            dpi = str(dimensions[2])
            if not pixbuf.savev(tmp, 'jpeg', ['quality', 'x-dpi', 'y-dpi'],
                                [str(int(settings.get('jpeg_quality', 95))), dpi, dpi]):
                raise RuntimeError(_('JPEG encoding failed.'))
        os.replace(tmp, filename)
        tmp = None
        return dimensions[:2]
    finally:
        for path in (tmp, source):
            if path is not None:
                try:
                    os.unlink(path)
                except OSError:
                    pass


# Standalone key, based on the original integrated CFT legend.
# Legend glyphs use the original line and missing-value marker sizes.
LEGEND_STATES = (
    ('n', MALE, _('Without further news')),
    ('i', FEMALE, _('Died in infancy (under 5 years)')),
    ('m', MALE, _('Died as a minor (5–17 years)')),
    ('s', MALE, _('Alive or died with no recorded descendants')),
    ('c', FEMALE, _('With partner but no recorded descendants')),
    ('g', FEMALE, _('With recorded descendants')),
    ('a', MALE, _('Direct ancestor (connecting arrow)')),
)


def legend_child(p, x, y, width, height, state, color):
    """Draw one representative child glyph for the standalone legend."""
    l, r = x - width / 2, x + width / 2
    tri = height * .28
    if state == 'n':
        p.triangle([(l, y + height * .67), (l, y + height), (r, y + height)], color)
        return
    used = height * CHILD_BAR_FRACTIONS[state]
    p.rect(l, y + height - used, width, used, color, rounded=True)
    if state in ('a', 'g'):
        p.triangle([(x, y - tri), (r, y), (l, y)], color)
    elif state == 'c':
        p.triangle([(x, y), (r, y - tri), (l, y - tri)], color)


def paint_legend(cr, width, height, pango=None, options=None):
    """Fixed full-couple legend, independently scaled from the main CFT."""
    if width <= 0 or height <= 0:
        return
    w = min(width, height * LEGEND_ASPECT)
    h = w / LEGEND_ASPECT
    cr.save()
    try:
        opts = visual_options(options)
        opts['arrowhead_factor'] = 2 / 3  # Preserve the original explanatory arrowhead size.
        cr.set_source_rgb(*rgb(BACKGROUND))
        cr.paint()
        cr.translate((width - w) / 2, (height - h) / 2)
        p = Painter(cr, w, h, pango, opts)
        p.scale = w / 660
        male, female = p.options['male_color'], p.options['female_color']
        states = [(state, male if color == MALE else female, label) for state, color, label in LEGEND_STATES]
        p.text(.5, .965, _('Contextual Family Trees — Legend'), 20)
        left, mid, right = .29, .49, .69
        bottom, mt, ft = .58, .89, .84
        p.rect(left, bottom, mid - left, mt - bottom, male, rounded=True)
        p.rect(mid, bottom, right - mid, ft - bottom, female, rounded=True)
        ancestry_marker(p, .39, mt, right - left, scale=2.0, equilateral=True)
        p.text(.43, .900, _('Further ancestry recorded'), 12, 'left', .55)
        wedding, divorce = .765, .64
        p.line([(left, wedding), (right, wedding)], lw=UNION_LINE_WEIGHT)
        p.line([(left, divorce), (right, divorce)], dashed=True, lw=UNION_LINE_WEIGHT)
        for yy in (wedding, divorce):
            p.circle(mid - .008, yy, .013, male)
            p.circle(mid + .008, yy, .013, female)
        p.line([(mid - .019, divorce + .009), (mid + .019, divorce - .009)], lw=UNION_LINE_WEIGHT)
        p.text(.39, .805, _('Husband'), 15)
        p.text(.59, .805, _('Wife'), 15)
        for xx, birth, death in ((.315, '1900', '?'), (.515, '1910', '1970')):
            p.text(xx, .735, _('b.') + ' ' + birth, 13, 'left')
            p.text(xx, .708, _('d.') + ' ' + death, 13, 'left')
        p.text(.59, .675, '(60)', 12)
        p.dots(left + .012, mid - .012, bottom)
        # Endpoint/event annotations, with no label over a glyph.
        for x, y, x2, label, tx in ((left, mt, .265, '1900', .225), (right, ft, .715, '1910', .755),
            (left, bottom, .265, '?', .225), (right, bottom, .715, '1970', .755)):
            p.line([(x, y), (x2, y)], lw=.8)
            p.text(tx, y, label, 13)
        # Rings encode recorded events; the horizontal lines encode dates.
        # Offset the ring callouts from the date callouts so their leaders
        # terminate at distinct graphical elements of the central couple.
        p.text(.135, .815, _('Marriage recorded'), 12, max_width=.24)
        p.line([(.255, .815), (.31, .785), (.46, .785), (mid - .013, wedding + .011)], lw=.65)
        p.text(.135, wedding, _('Marriage date known'), 12, max_width=.24)
        p.line([(.255, wedding), (left, wedding)], lw=.65)
        p.text(.135, divorce, _('Divorce date known'), 12, max_width=.24)
        p.line([(.255, divorce), (left, divorce)], lw=.65, dashed=True)
        p.text(.135, .605, _('Divorce recorded'), 12, max_width=.24)
        p.line([(.255, .605), (.31, .61), (.46, .61), (mid - .013, divorce - .011)], lw=.65)
        p.text(.15, .548, _('Missing dates'), 13)
        p.line([(.225, .548), (.32, .58)], lw=.65)
        # One tick per other family, following Gramps family order.
        # Explain the marks even when they are disabled in the tree settings.
        for yy, label in ((wedding + .032, _('Previous family')),
                          (wedding - .032, _('Subsequent family'))):
            p.line([(right, yy), (right - (right - left) * .025, yy)])
            p.line([(right + .007, yy), (.729, yy)], lw=.55)
            p.text(.738, yy, label, 12, 'left', max_width=.25)
        # Match the CFT child strip: equal pitch and glyph width, centred
        # on the couple rather than on a fixed starting position.
        child_width = .043 * .85
        child_height = .038 * .85
        for j, (state, color, _label) in enumerate(states):
            cx = mid + (j - (len(states) - 1) / 2) * child_width
            legend_child(p, cx, bottom - child_height, child_width, child_height, state, color)
        # The original example shows the whole couple first and the individual
        # child statuses below it, in the same order as the child strip.
        # The color key applies to both spouses and children. Equal squares.
        for xx, color, label, width in ((.08, male, _('Male'), .15),
                                         (.28, female, _('Female'), .15),
                                         (.48, p.options['other_color'], _('Other'), .15),
                                         (.68, p.options['unknown_color'], _('Unknown'), .27)):
            p.rect(xx, .485 - 9 / 760, 18 / 660, 18 / 760, color)
            p.text(xx + .038, .485, label, 14, 'left', max_width=width)
        p.text(.12, .442, _('Children'), 15, 'left')
        for j, (state, color, label) in enumerate(states):
            y = .399 - j * .045
            height = .029 * .85
            # Center each example within its row, including its triangle.
            used = height * (.33 if state == 'n' else CHILD_BAR_FRACTIONS[state])
            base = y - height + used / 2
            if state in ('a', 'g', 'c'):
                base += height * .28 / 2
            legend_child(p, .095, base, .037 * .85, height, state, color)
            if state == 'a':
                tip = base - height * .28
                p.arrow([(.095, tip), (.105, tip - .013), (.145, tip - .011)])
            p.text(.16, y, label, 14, 'left', .81)
        # Align the relationship example with the child glyph and label columns.
        y = .081
        width, height = .037 * .85, .029 * .85
        p.rect(.095 - width / 2, y - height / 2, width, height, male,
               rounded=True, hatched=True)
        p.arrow([(.095 + width / 2 + .004, y), (.130, y), (.145, y)], dashed=True)
        p.text(.16, y, _('Non-biological parental relationship'), 14, 'left', .81)
        p.text(.05, .055, _('Date prefixes: ~ estimated, < before, > after, ? unknown.'), 12, 'left')
        p.text(.05, .033, _('Dashed empty box: insufficient dates; one edge tick per other family.'), 12, 'left')
    finally:
        cr.restore()

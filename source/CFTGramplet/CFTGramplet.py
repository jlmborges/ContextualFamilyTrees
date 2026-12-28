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

"""GTK controller for the Contextual Family Trees Gramplet.

Coordinates the Gramps selection, read-only scene construction, viewport
interaction, settings, details and export dialogs. Drawing and genealogical
computations live in separate modules.
"""
import os
import logging
import math
from contextlib import nullcontext
from time import perf_counter

# Developer-only instrumentation. Normal use must not measure or log performance.
# Set CFT_PERFORMANCE=1 before starting Gramps to re-enable it.
PERFORMANCE_DIAGNOSTICS = os.environ.get("CFT_PERFORMANCE", "0") == "1"
_module_started = perf_counter() if PERFORMANCE_DIAGNOSTICS else None

from gramps.gen.plug import Gramplet, PluginRegister
from gramps.gen.config import config
from gramps.gui.dialog import ErrorDialog, WarningDialog
from gramps.gui.display import display_url
from gramps.gen.errors import WindowActiveError
from gramps.gen.const import GRAMPS_LOCALE as glocale
try:
    _trans = glocale.get_addon_translator(__file__)
except ValueError:
    _trans = glocale.translation
_ = _trans.gettext
from datetime import date
import re
import sys
import unicodedata
from gi.repository import Gtk, GLib, Gdk, GObject
try:
    from gi.repository import Pango, PangoCairo
    _PANGO = (Pango, PangoCairo)
except (ImportError, ValueError):
    _PANGO = None
# Local plugin modules (Gramps may load the entry file outside a package).
_plugin_dir = os.path.dirname(__file__)
if _plugin_dir not in sys.path:
    sys.path.insert(0, _plugin_dir)
from cft_viewport import Viewport
from cft_preferences import PREFERENCES, MIN_GENERATIONS, MAX_GENERATIONS
from cft_preprocessing import compute, marriage_date_key, represented_parent_families
from cft_gramps_adapter import (SNAPSHOTS, ReadMetrics, MeasuredDatabase,
                                diagnostic_print, flush_diagnostics, phase_trace, PROFILE_SNAPSHOT, ScopedReader)
from cft_person_details import details
from cft_cairo_renderer import (paint, hit_region, layout_for, visual_options, DEFAULT_OPTIONS,
                                paint_legend, export_file, export_options, validate_export, ASPECT, LEGEND_ASPECT, display_name,
                                PAPER_PRESETS, PAPER_LABELS, DEFAULT_EXPORT, page_dimensions, export_name_suffix, max_dpi, MAX_SIDE,
                                MIN_DPI, MAX_DPI, LARGE_IMAGE_PIXELS, custom_unit_scale,
                                PAPER_DOI_URL, GRAMPS_COLOR_KEYS,
                                installed_font_families, resolve_font_family)

if PERFORMANCE_DIAGNOSTICS:
    diagnostic_print(f"[CFT startup] profile={int(PROFILE_SNAPSHOT)}; module_imports={(perf_counter() - _module_started) * 1000:.3f} ms", flush=True)



# Canvas interaction: independent state for each drawing area.
class ZoomControls:
    """One independent view per canvas. No effect on the exported scene."""

    def __init__(self, canvas, active=False, on_person=None, show_hints=True, on_root=None, *, legend=False):
        self.canvas = canvas
        self.legend = legend
        self.view = Viewport(aspect=LEGEND_ASPECT if legend else ASPECT)
        self.active = active
        self.drag = None
        self.press_origin = None
        self.dragged = False
        self.hit_regions = []
        self.on_person = on_person
        self.on_root = on_root
        self._click_timer = None
        self._pending_click = None
        self._double_candidate = None
        self._double_pressed = False
        self.popover = None
        self.selected_person_id = None
        self.toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        self.toolbar.set_halign(Gtk.Align.END)
        self.minus = Gtk.Button(label="−")
        self.plus = Gtk.Button(label="+")
        self.percent = Gtk.Label(label="100%")
        self.percent.set_width_chars(5)
        self.fit_button = Gtk.Button(label=_("Fit to window"))
        self.minus.set_tooltip_text(_("Zoom out"))
        self.plus.set_tooltip_text(_("Zoom in"))
        # xgettext:no-python-format
        self.fit_button.set_tooltip_text(_("Show the entire legend") if legend else
                                         _("Show the entire CFT (100%)"))
        for widget in (self.minus, self.percent, self.plus, self.fit_button):
            self.toolbar.pack_start(widget, False, False, 0)
        self.minus.connect("clicked", lambda *_: self.zoom_by(-1))
        self.plus.connect("clicked", lambda *_: self.zoom_by(1))
        self.fit_button.connect("clicked", lambda *_: self.reset())
        self.set_interaction_hints(show_hints)
        canvas.set_can_focus(True)
        canvas.add_events(Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK |
                          Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.BUTTON_RELEASE_MASK |
                          Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.KEY_PRESS_MASK)
        canvas.connect("key-press-event", self.key_press)
        canvas.connect("scroll-event", self.scroll)
        canvas.connect("button-press-event", self.press)
        canvas.connect("button-release-event", self.release)
        canvas.connect("motion-notify-event", self.motion)
        canvas.connect("grab-broken-event", self.cancel_drag)
        canvas.connect("unmap", self.cancel_interaction)
        canvas.connect("destroy", self.cancel_interaction)
        canvas.connect("size-allocate", self.resize)
        self.update_buttons()

    def set_interaction_hints(self, enabled):
        """Toggle only the canvas interaction hint, not control tooltips."""
        hint = (_("Scroll to zoom; drag to pan.") if self.legend else
                _("Click for details; double-click to change root; scroll to zoom; drag to pan."))
        self.canvas.set_tooltip_text(hint if enabled else None)
        self.canvas.set_has_tooltip(bool(enabled))

    def update_buttons(self):
        self.percent.set_text(f"{round(self.view.zoom * 100)}%")
        self.minus.set_sensitive(self.active and self.view.zoom > 1)
        self.plus.set_sensitive(self.active and self.view.zoom < self.view.MAX_ZOOM)
        self.fit_button.set_sensitive(self.active and self.view.zoom > 1)

    def redraw(self):
        self.update_buttons()
        self.canvas.queue_draw()

    def set_active(self, active):
        self.active = active
        if not active:
            self.reset()
        else:
            self.redraw()

    def reset(self):
        self.cancel_interaction()
        self.hit_regions = []
        self.view.fit()
        self.redraw()

    def resize(self, widget, allocation):
        if (allocation.width, allocation.height) != (self.view.width, self.view.height):
            self.view.resize(allocation.width, allocation.height)
            self.hit_regions = []
            self.cancel_interaction()

    def zoom_by(self, steps, x=None, y=None):
        if not self.active:
            return
        self.cancel_interaction()
        self.view.resize(self.canvas.get_allocated_width(), self.canvas.get_allocated_height())
        self.view.zoom_by(steps, x, y)
        self.redraw()

    def scroll(self, widget, event):
        if not self.active:
            return False
        if event.direction == Gdk.ScrollDirection.UP:
            steps = 1
        elif event.direction == Gdk.ScrollDirection.DOWN:
            steps = -1
        elif event.direction == Gdk.ScrollDirection.SMOOTH:
            valid, dx, dy = event.get_scroll_deltas()
            if not valid or not dy:
                return False
            steps = -dy
        else:
            return False
        self.canvas.grab_focus()
        self.zoom_by(steps, event.x, event.y)
        return True

    def key_press(self, widget, event):
        """Pan the focused, enlarged diagram in the direction of the key."""
        if not self.active or not widget.has_focus():
            return False
        if event.keyval == Gdk.KEY_Escape and self.popover is not None:
            self.close_popover()
            return True
        if self.view.zoom <= 1 or event.state & Gtk.accelerator_get_default_mod_mask():
            return False
        step = 40  # constant movement in viewport pixels, regardless of zoom
        direction = {Gdk.KEY_Left: (-step, 0), Gdk.KEY_Right: (step, 0),
                     Gdk.KEY_Up: (0, -step), Gdk.KEY_Down: (0, step)}.get(event.keyval)
        if direction is None:
            return False
        self.cancel_interaction()
        self.view.pan(*direction)
        self.canvas.queue_draw()
        return True

    def select_person(self, person_id):
        """Highlight only the inspected person in this interactive canvas."""
        if self.selected_person_id != person_id:
            self.selected_person_id = person_id
            self.canvas.queue_draw()

    def close_popover(self):
        popover, self.popover = self.popover, None
        self.select_person(None)
        if popover is not None:
            popover.destroy()

    def _cancel_click(self):
        """Discard deferred details, including on scene changes and destruction."""
        if self._click_timer is not None:
            GLib.source_remove(self._click_timer)
            self._click_timer = None
        self._pending_click = None

    def _person_at(self, x, y):
        if self.active and 0 <= x < self.view.width and 0 <= y < self.view.height:
            region = hit_region(self.hit_regions, *self.view.to_canvas(x, y))
            if region:
                return (region.person_id, region.family_handle)
        return None

    def details_anchor(self, target, x, y):
        """Anchor the details panel to the actual clicked glyph, not the pointer.

        Hit regions use unzoomed coordinates. Convert to widget coordinates
        and clip to the visible viewport, including when zoomed and panned.
        """
        px, py = self.view.to_canvas(x, y)
        region = hit_region(self.hit_regions, px, py)
        if region and (region.person_id, region.family_handle) == target:
            # Name labels can lie outside the box. Anchor to the nearest
            # matching glyph rather than to the text, even for repeated IDs.
            if region.kind == 'label':
                glyphs = [r for r in self.hit_regions if r.kind != 'label' and
                          (r.person_id, r.family_handle) == target]
                if glyphs:
                    def distance(r):
                        dx = max(r.x - px, 0, px - r.x - r.width)
                        dy = max(r.y - py, 0, py - r.y - r.height)
                        return dx * dx + dy * dy
                    region = min(glyphs, key=distance)
            l, t = self.view.from_canvas(region.x, region.y)
            r, b = self.view.from_canvas(region.x + region.width, region.y + region.height)
            # A small gap also keeps the thicker selection outline visible.
            l = max(0, math.floor(l - 3))
            t = max(0, math.floor(t))
            r = min(int(self.view.width), math.ceil(r + 3))
            b = min(int(self.view.height), math.ceil(b))
            if r > l and b > t:
                return l, t, r - l, b - t
        # A stale or entirely clipped glyph must never produce an invalid anchor.
        return int(x), int(y), 1, 1

    def _show_pending_click(self):
        self._click_timer = None
        pending, self._pending_click = self._pending_click, None
        if self.active and pending and self.on_person:
            self.on_person(self, *pending)
        return False

    def _defer_details(self, pid, x, y):
        self._cancel_click()
        self._pending_click = (pid, x, y)
        # GTK emits a regular press followed by a double-button press on the
        # second click. Wait the configured interval (plus a small margin).
        delay = self.canvas.get_settings().get_property('gtk-double-click-time')
        self._click_timer = GLib.timeout_add(int(delay) + 30, self._show_pending_click)

    def press(self, widget, event):
        if not self.active or event.button != 1:
            return False
        if event.type == Gdk.EventType.BUTTON_PRESS:
            self.close_popover()
            self.canvas.grab_focus()
            self._double_candidate = self._pending_click[0] if self._pending_click else None
            self._cancel_click()
            self._double_pressed = False
            self.drag = self.press_origin = (event.x, event.y)
            self.dragged = False
            return True
        double_type = getattr(Gdk.EventType, 'DOUBLE_BUTTON_PRESS', None)
        if double_type is None:
            double_type = Gdk.EventType._2BUTTON_PRESS
        if event.type == double_type and self.drag is not None:
            self._double_pressed = bool(self._double_candidate and
                                        self._double_candidate == self._person_at(event.x, event.y))
            return True
        return False

    def _move(self, x, y):
        if self.drag is None:
            return
        ox, oy = self.press_origin
        if not self.dragged and (x - ox) ** 2 + (y - oy) ** 2 >= 25:
            self.dragged = True
            self._double_pressed = False
            self._double_candidate = None
            self._cancel_click()
        if self.dragged:
            px, py = self.drag
            self.view.pan(x - px, y - py)
            self.drag = (x, y)
            self.canvas.queue_draw()

    def motion(self, widget, event):
        if self.drag is None:
            return False
        if not event.state & Gdk.ModifierType.BUTTON1_MASK:
            self.cancel_drag()
            return False
        self._move(event.x, event.y)
        return True

    def release(self, widget, event):
        if event.button != 1 or self.drag is None:
            return False
        self._move(event.x, event.y)
        clicked = not self.dragged
        double_pid = self._double_candidate if self._double_pressed else None
        self.cancel_drag()
        if clicked:
            pid = self._person_at(event.x, event.y)
            if pid:
                if pid == double_pid and self.on_root:
                    self.on_root(self, pid)
                elif self.on_person:
                    self._defer_details(pid, event.x, event.y)
        return True

    def cancel_drag(self, *_args):
        self.drag = self.press_origin = None
        self.dragged = False
        self._double_candidate = None
        self._double_pressed = False
        return False

    def cancel_interaction(self, *_args):
        self.cancel_drag()
        self._cancel_click()
        self.close_popover()
        return False

    def paint(self, cr, scene, visual):
        w = self.canvas.get_allocated_width()
        h = self.canvas.get_allocated_height()
        self.view.resize(w, h)
        cr.save()
        try:
            cr.rectangle(0, 0, w, h)
            cr.clip()
            self.view.apply(cr)
            # Cairo transforms the drawing commands, not an intermediate bitmap.
            regions = []
            self.hit_regions = []
            paint(cr, w, h, scene, _PANGO, visual, hit_regions=regions,
                  selected_person_id=self.selected_person_id)
            self.hit_regions = regions
        finally:
            cr.restore()


# Gramps lifecycle, scene management and application dialogs.
class CFTGramplet(Gramplet):

    MIN_GENERATIONS = MIN_GENERATIONS
    MAX_GENERATIONS = MAX_GENERATIONS

    def init(self):
        """Initialize preferences, navigation state and the GTK panel."""
        self._startup = None
        if PERFORMANCE_DIAGNOSTICS:
            self._startup = dict(start=perf_counter(), init=0.0, main_calls=0,
                                 main=0.0, layout=0.0, paint=0.0, first_main=None,
                                 first_ready_main=None, empty_main_calls=0,
                                 count_time=0.0)
        self._diagnostic_db = None
        self._preview_perf = None
        self._read_preferences(PREFERENCES.snapshot())
        self.cft_results = {}
        self._root_choices = {}  # displayed family ID -> Gramps family handle
        self._root_context = None  # database and active-person handle
        self._menu_own_families = set()
        self._menu_context = None  # retained through a deferred refresh
        self._menu_fid = None
        self._menu_cache = {}  # family ID -> choices for its two partners
        self._building = False
        self._disposed = False
        self._timer = None
        self._job = None
        self._job_source = None
        self._progress_bars = []
        self._scene = None
        self._pending_record_view = None
        self._pending_navigation = None  # one-shot (db, person handle, family handle)
        self._explicit_root = None  # (db, person handle, 'single' or 'family'), local to this instance
        self._open_windows = {}  # window -> (zoom controller, canvas, status label)
        self._refresh_source = None
        self._pending_reason = "host"
        self._refresh_reason = "host"
        self._refresh_revision = 0
        self._empty_message = _("Select a person in Gramps.")
        self.root_combo = Gtk.ComboBoxText()
        self.root_combo.set_hexpand(True)
        self.root_combo.set_popup_fixed_width(False)
        if _PANGO is not None:
            for cell in self.root_combo.get_cells():
                cell.set_property("ellipsize", Pango.EllipsizeMode.END)
        self.root_combo.connect("changed", self.root_changed)
        self.draw_button = self._icon_button(_("Open window"), "window-new")
        self.draw_button.connect("clicked", self.draw_cft)
        self.draw_button.set_sensitive(False)
        self.save_button = self._fixed_icon_button(_("Save As…"), "save")
        self.save_button.set_sensitive(False)
        self.save_button.connect("clicked", self.save_file)
        self.generation_spin = Gtk.SpinButton.new_with_range(self.MIN_GENERATIONS, self.MAX_GENERATIONS, 1)
        self.generation_spin.set_value(self.generations)
        self.generation_spin.set_tooltip_text(_("Ancestor generations"))
        self.generation_spin.connect("value-changed", self.generations_changed)
        controls = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=3)
        generation_label = Gtk.Label(label=_("Generations"))
        generation_label.set_tooltip_text(_("Ancestor generations"))
        controls.pack_start(generation_label, False, False, 0)
        controls.pack_start(self.generation_spin, False, False, 0)
        settings_button = self._icon_button(_("Settings"), "preferences-system")
        settings_button.connect("clicked", self.show_visual_settings)
        legend_button = self._icon_button(_("Legend"), "view-list")
        legend_button.connect("clicked", self.show_legend)
        fit_button = self._fixed_icon_button(_("Fit to window"), "fit")
        fit_button.connect("clicked", lambda *_: self.preview_zoom.reset())
        help_button = self._fixed_icon_button(_("Help"), "help")
        help_button.connect("clicked", self.show_help)
        # Compact controls; the root family selector receives all remaining width.
        for button in (self.draw_button, settings_button, self.save_button,
                       legend_button, fit_button, help_button):
            controls.pack_start(button, False, False, 0)
        controls.pack_start(self.root_combo, True, True, 0)
        self._control_rows = controls
        self.preview_status = Gtk.Label(label=_("Select a person in Gramps."))
        self.preview_status.set_no_show_all(True)
        self.preview_status.set_line_wrap(True)
        self.preview_status.set_xalign(0)
        self.preview = Gtk.DrawingArea()
        self.preview.set_size_request(120, 260)
        self.preview.set_hexpand(True)
        self.preview.set_vexpand(True)
        self.preview.connect("draw", self.paint_preview)
        self.preview_zoom = ZoomControls(self.preview, on_person=lambda zoom, target, x, y: self.show_person(zoom, self._scene, target, x, y),
                                         show_hints=self.visual['show_interaction_hints'],
                                         on_root=self.navigate_glyph)
        self._preview_fit_binding = self.preview_zoom.fit_button.bind_property(
            "sensitive", fit_button, "sensitive", GObject.BindingFlags.SYNC_CREATE)
        preview_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        preview_box.pack_start(self.preview_status, False, False, 0)
        self._add_progress_bar(preview_box)
        preview_box.pack_start(self.preview_zoom.toolbar, False, False, 0)
        preview_box.pack_start(self.preview, True, True, 0)
        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self._control_rows.set_margin_bottom(6)
        panel.pack_start(self._control_rows, False, False, 0)
        container = self.gui.get_container_widget()
        container.remove(self.gui.textview)
        panel.pack_start(preview_box, True, True, 0)
        self._preview_footer = self._paper_footer()
        panel.pack_start(self._preview_footer, False, False, 0)
        self._undock_extras = None
        container.add_with_viewport(panel)
        self.gui.WIDGET = panel
        panel.connect("destroy", self._destroyed)
        panel.show_all()
        # Gramps can call show_all() when moving the gramplet. Do not let it
        # override the visibility of the control row in Undock mode.
        self._control_rows.set_no_show_all(True)
        self.preview_zoom.toolbar.set_no_show_all(True)
        self._preview_footer.set_no_show_all(True)
        panel.connect("hierarchy-changed", self._sync_docked_controls)
        panel.connect("map", self._sync_docked_controls)
        self._sync_docked_controls(panel)
        self._show_preview_status(_("No family tree open."))
        PREFERENCES.subscribe(self)
        self._color_signals = [config.connect(key, self._gramps_colors_changed)
                               for key in ('colors.scheme', *GRAMPS_COLOR_KEYS.values())]
        self._no_database_signal = self.dbstate.connect("no-database", self._clear_snapshot)
        if self._startup is not None:
            self._startup["init"] = perf_counter() - self._startup["start"]
            diagnostic_print(f"[CFT startup {id(self):x}] init={self._startup['init'] * 1000:.3f} ms", flush=True)

    @staticmethod
    def _icon_button(label, icon_name):
        """Use native theme icons, falling back to the full label if unavailable."""
        theme = Gtk.IconTheme.get_default()
        for name in (icon_name + "-symbolic", icon_name):
            if theme is not None and theme.has_icon(name):
                button = Gtk.Button.new_from_icon_name(name, Gtk.IconSize.BUTTON)
                break
        else:
            button = Gtk.Button(label=label)
        button.set_tooltip_text(label)
        button.get_accessible().set_name(label)
        return button

    @staticmethod
    def _fixed_icon_button(label, symbol):
        """Use consistent pictograms for Save and Help across GTK themes."""
        button = Gtk.Button()
        image = Gtk.DrawingArea()
        image.set_size_request(16, 16)
        image.set_halign(Gtk.Align.CENTER)
        image.set_valign(Gtk.Align.CENTER)
        image.connect("draw", lambda area, cr: CFTGramplet._draw_fixed_icon(
            area, cr, button, symbol))
        button.add(image)
        button.set_tooltip_text(label)
        button.get_accessible().set_name(label)
        return button

    @staticmethod
    def _draw_fixed_icon(area, cr, button, symbol):
        """Draw a 16px pictogram in the theme colour."""
        color = button.get_style_context().get_color(button.get_state_flags())
        cr.save()
        cr.translate((area.get_allocated_width() - 16) / 2,
                     (area.get_allocated_height() - 16) / 2)
        cr.set_source_rgba(color.red, color.green, color.blue, color.alpha)
        cr.set_line_width(1.5)
        cr.set_line_cap(1)  # Cairo LINE_CAP_ROUND
        cr.set_line_join(1)  # Cairo LINE_JOIN_ROUND
        if symbol == "save":
            cr.move_to(2, 1.5)
            cr.line_to(11, 1.5)
            cr.line_to(14.5, 5)
            cr.line_to(14.5, 14.5)
            cr.line_to(1.5, 14.5)
            cr.line_to(1.5, 1.5)
            cr.close_path()
            cr.stroke()
            cr.move_to(4.5, 1.5)
            cr.line_to(4.5, 6)
            cr.line_to(10.5, 6)
            cr.line_to(10.5, 1.5)
            cr.stroke()
            cr.move_to(4, 14.5)
            cr.line_to(4, 9.5)
            cr.line_to(12, 9.5)
            cr.line_to(12, 14.5)
            cr.stroke()
        elif symbol == "fit":
            # Four outward corners: fit the entire drawing in the viewport.
            for x, y, dx, dy in ((2, 2, 1, 1), (14, 2, -1, 1),
                                 (2, 14, 1, -1), (14, 14, -1, -1)):
                cr.move_to(x + 4 * dx, y)
                cr.line_to(x, y)
                cr.line_to(x, y + 4 * dy)
            cr.stroke()
            cr.rectangle(5.5, 5.5, 5, 5)
            cr.stroke()
        elif symbol == "help":
            cr.arc(8, 8, 6.5, 0, 6.283185307179586)
            cr.stroke()
            cr.move_to(5.8, 5.7)
            cr.curve_to(5.8, 3.1, 10.4, 3.1, 10.4, 5.7)
            cr.curve_to(10.4, 7.1, 8, 7.2, 8, 9.3)
            cr.stroke()
            cr.arc(8, 11.6, 0.8, 0, 6.283185307179586)
            cr.fill()
        cr.restore()
        return False

    def _sync_docked_controls(self, panel, *_args):
        """Hide the control row only in the native Gramps Undock window."""
        if self._disposed:
            return
        detached = getattr(self.gui, "detached_window", None)
        # Confirm actual attachment to the window: Gramps updates the reference
        # while moving the tab, and the panel can be temporarily unparented.
        window = getattr(detached, "window", None)
        undocked = window is not None and panel.get_toplevel() == window
        self._control_rows.set_visible(not undocked)
        extras = self._undock_extras
        if extras is not None and (not undocked or extras[0].get_toplevel() != window):
            self._remove_undock_extras()
        if undocked and self._undock_extras is None:
            self._install_undock_extras(window)
        integrated = self._undock_extras is not None
        # The docked row now contains its own fit button. Keep the original
        # toolbar only as a fallback for an unfamiliar detached window layout.
        self.preview_zoom.toolbar.set_visible(undocked and not integrated)
        self._preview_footer.set_visible(not integrated)

    def _install_undock_extras(self, window):
        """Place the citation in the centre of the native dialog action row."""
        if not isinstance(window, Gtk.Dialog):
            return
        action_area = window.get_action_area()
        if not isinstance(action_area, Gtk.ButtonBox) or not action_area.get_visible():
            return
        help_button = window.get_widget_for_response(Gtk.ResponseType.HELP)
        close_button = window.get_widget_for_response(Gtk.ResponseType.CLOSE)
        original_children = action_area.get_children()
        if (len(original_children) != 2 or help_button not in original_children
                or close_button not in original_children or help_button == close_button):
            return  # Do not rearrange an unfamiliar host layout.
        original_layout = action_area.get_layout()
        original_secondary = [action_area.get_child_secondary(child)
                              for child in original_children]
        titlebar = window.get_titlebar()
        header = titlebar if isinstance(titlebar, Gtk.HeaderBar) else None
        group = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        group.set_valign(Gtk.Align.CENTER)
        group.set_halign(Gtk.Align.CENTER)
        footer = self._paper_footer()
        footer.set_margin_bottom(0)
        footer.set_line_wrap(False)
        footer.set_valign(Gtk.Align.CENTER)
        fit = self._fixed_icon_button(_("Fit to window"), "fit")
        fit.set_valign(Gtk.Align.CENTER)
        fit.connect("clicked", lambda *_: self.preview_zoom.reset())
        binding = self.preview_zoom.fit_button.bind_property(
            "sensitive", fit, "sensitive", GObject.BindingFlags.SYNC_CREATE)
        if header is None:
            # Equal-width spacer balances the fit button so the citation
            # remains centred, independently of the size of that button.
            spacer = Gtk.Box()
            size_group = Gtk.SizeGroup(mode=Gtk.SizeGroupMode.HORIZONTAL)
            size_group.add_widget(spacer)
            size_group.add_widget(fit)
            group.pack_start(spacer, False, False, 0)
            group.pack_start(footer, False, False, 0)
            group.pack_start(fit, False, False, 0)
        else:
            group.pack_start(footer, False, False, 0)
            header.pack_end(fit)
            fit.show_all()
            size_group = None
        # ButtonBox END ignores Gtk.Box expansion and puts all secondary
        # children by Help. Use EDGE with three non-secondary children:
        # Help | centred citation group | Close. Keep native response buttons.
        action_area.pack_start(group, False, False, 0)
        action_area.set_child_non_homogeneous(group, True)
        for child in (help_button, group, close_button):
            action_area.set_child_secondary(child, False)
        action_area.set_layout(Gtk.ButtonBoxStyle.EDGE)
        for index, child in enumerate((help_button, group, close_button)):
            action_area.reorder_child(child, index)
        group.show_all()
        self._undock_extras = (action_area, group, fit, binding, original_layout,
                               original_children, original_secondary, size_group)

    def _remove_undock_extras(self):
        """Remove our widgets and restore the host's action-row arrangement."""
        extras, self._undock_extras = self._undock_extras, None
        if extras is None:
            return
        (action_area, group, fit, binding, original_layout,
         original_children, original_secondary, _size_group) = extras
        binding.unbind()
        if fit.get_parent() != group:
            fit.destroy()
        group.destroy()
        if not action_area.in_destruction():
            action_area.set_layout(original_layout)
            for index, (child, secondary) in enumerate(zip(original_children, original_secondary)):
                if child.get_parent() == action_area:
                    action_area.set_child_secondary(child, secondary)
                    action_area.reorder_child(child, index)

    def _report_startup(self, outcome):
        """Report once per instance, after drawing or destruction (not an empty update)."""
        startup = self._startup
        if startup is None:
            return
        total = perf_counter() - startup["start"]
        self._startup = None
        first = startup["first_main"]
        first_label = f"{first * 1000:.3f}" if first is not None else "n/a"
        ready = startup["first_ready_main"]
        ready_label = f"{ready * 1000:.3f}" if ready is not None else "n/a"
        other = total - sum(startup[k] for k in ("init", "main", "layout", "paint"))
        diagnostic_print(f"[CFT startup {id(self):x}] outcome={outcome}; "
              f"ancestors={self.generations}; scenes={len(self.cft_results)}; "
              f"total={total * 1000:.3f} ms; init={startup['init'] * 1000:.3f} ms; "
              f"first_main_at={first_label} ms; first_ready_main_at={ready_label} ms; "
              f"main_calls={startup['main_calls']}; empty_main_calls={startup['empty_main_calls']}; "
              f"main={startup['main'] * 1000:.3f} ms; "
              f"db_count_within_main={startup['count_time'] * 1000:.3f} ms; "
              f"layout_check={startup['layout'] * 1000:.3f} ms; "
              f"paint_including_layout={startup['paint'] * 1000:.3f} ms; "
              f"other_wait={other * 1000:.3f} ms", flush=True)
        flush_diagnostics()

    @staticmethod
    def _paper_footer():
        """Provide a compact, clickable citation outside the drawing area."""
        label = Gtk.Label()
        label.set_markup(
            '<small>' + _('CFT design: {link} — {journal}').format(
                link=f'<a href="{PAPER_DOI_URL}">Borges (2019)</a>',
                journal='<i>Information Visualization</i>') + '</small>'
        )
        label.set_halign(Gtk.Align.CENTER)
        label.set_xalign(0.5)
        label.set_justify(Gtk.Justification.CENTER)
        label.set_line_wrap(True)
        label.set_margin_start(8)
        label.set_margin_end(8)
        label.set_margin_bottom(1)
        label.set_tooltip_text(_("A contextual family tree visualization design (DOI)"))
        return label

    def _show_preview_status(self, message):
        self.preview_status.set_text(message)
        self.preview_status.show()
        for _zoom, _canvas, status in self._open_windows.values():
            status.set_text(message)
            status.show()

    def _add_progress_bar(self, box):
        bar = Gtk.ProgressBar()
        bar.set_no_show_all(True)
        box.pack_start(bar, False, False, 0)
        self._progress_bars.append(bar)
        bar.connect("destroy", lambda widget: self._progress_bars.remove(widget))

    def _stop_job(self):
        if self._job_source is not None:
            GLib.source_remove(self._job_source)
            self._job_source = None
        job, self._job = self._job, None
        if job is not None and not job.gi_running:
            job.close()
        for bar in self._progress_bars:
            bar.hide()

    def _begin_job(self, job):
        self._stop_job()
        self._job = job
        for bar in self._progress_bars:
            bar.set_fraction(0.0)
            bar.pulse()
            bar.show()
        self._job_source = GLib.idle_add(self._advance_job)

    def _advance_job(self):
        job = self._job
        deadline = perf_counter() + .012
        try:
            while True:
                progress = next(job)
                if perf_counter() >= deadline:
                    break
        except StopIteration:
            if self._job is job:
                self._job_source = None
                self._stop_job()
            return False
        except Exception:
            if self._job is job:
                self._job_source = None
                self._stop_job()
            raise
        for bar in self._progress_bars:
            if progress is None:
                bar.pulse()
            else:
                bar.set_fraction(progress)
        return True

    def _read_preferences(self, values):
        """Copy the shared settings without sharing mutable widget state."""
        self.generations = values['generations']
        self.visual = values['visual']
        self.last_export_dir = values['last_export_dir']
        self.export_settings = values['export_settings']

    def _sync_interaction_hints(self):
        """Apply the shared hint preference to all existing canvases."""
        enabled = self.visual['show_interaction_hints']
        self.preview_zoom.set_interaction_hints(enabled)
        for zoom, _canvas, _status in self._open_windows.values():
            zoom.set_interaction_hints(enabled)

    def on_load(self):
        """Use the common settings, not the legacy per-view Gramps data."""
        self._read_preferences(PREFERENCES.snapshot())
        self._sync_spin()
        self._sync_interaction_hints()
        self.preview.queue_draw()

    def preferences_changed(self, values):
        """Apply a committed preference change from any CFT instance."""
        if self._disposed:
            return
        # The lifespan threshold changes the estimated dates and child glyphs,
        # not just the drawing style. Rebuild scenes rather than only repaint.
        rebuild = (self.generations != values['generations']
                   or self.visual['max_age'] != values['visual']['max_age']
                   or self.visual['show_individual_root'] != values['visual']['show_individual_root']
                   or self.visual['parental_family_order'] != values['visual']['parental_family_order'])
        redraw = any(value != values['visual'][key]
                     for key, value in self.visual.items() if key != 'show_interaction_hints')
        hints_changed = self.visual['show_interaction_hints'] != values['visual']['show_interaction_hints']
        if (self.visual['show_individual_root'] != values['visual']['show_individual_root']
                or self.visual['parental_family_order'] != values['visual']['parental_family_order']):
            # Re-evaluate a parental fallback when the ancestry or root mode changes.
            # Keep an explicitly selected own union.
            scene = self._scene or {}
            row = (scene.get('couples') or [{}])[0]
            handles = scene.get('person_handles', {})
            if self.get_active('Person') not in (handles.get(row.get('id_h')),
                                                 handles.get(row.get('id_m'))):
                self._menu_context = None
        # Disabling the feature must also leave any explicit individual
        # mode. Prefer the selected real family when returning to couples.
        if self.visual['show_individual_root'] and not values['visual']['show_individual_root']:
            if self._explicit_root is not None:
                db, handle, _mode = self._explicit_root
                preferred = self._root_choices.get(self.root_combo.get_active_id())
                if isinstance(preferred, tuple):
                    preferred = None
                self._pending_navigation = ((db, handle, preferred)
                    if db is self.dbstate.db and handle == self.get_active('Person') else None)
                self._menu_context = None
            self._explicit_root = None
        self._read_preferences(values)
        self._sync_spin()
        if hints_changed:
            self._sync_interaction_hints()
        if hasattr(self, 'generation_option'):
            self.generation_option.set_value(self.generations)
        if rebuild:
            self._pending_record_view = None
            self._request_refresh("preferences")
        elif redraw:
            self.preview_zoom.hit_regions = []
            self.preview_zoom.cancel_interaction()
            self.preview.queue_draw()
            for zoom, _canvas, _status in self._open_windows.values():
                zoom.hit_regions = []
                zoom.cancel_interaction()
                zoom.redraw()

    def _gramps_colors_changed(self, *_args):
        """Repaint live canvases when Gramps changes its native palette."""
        if not self._disposed and self.visual['use_gramps_colors']:
            self.preview.queue_draw()
            for _zoom, canvas, _status in self._open_windows.values():
                canvas.queue_draw()

    def _sync_spin(self):
        """Synchronize the generation control without triggering a scene rebuild."""
        previous = self._building
        self._building = True
        try:
            self.generation_spin.set_value(self.generations)
        finally:
            self._building = previous

    def generations_changed(self, widget):
        if self._building:
            return
        PREFERENCES.change(generations=widget.get_value_as_int())

    def root_changed(self, widget):
        widget.set_tooltip_text(widget.get_active_text())
        self.draw_button.set_sensitive(bool(widget.get_active_id()))
        if not self._building and self._refresh_source is None:
            self._pending_record_view = None
            self.schedule_preview()

    def _destroyed(self, *_args):
        self._disposed = True
        self._remove_undock_extras()
        self._report_startup("destroyed_before_draw")
        PREFERENCES.unsubscribe(self)
        for signal in self._color_signals:
            config.disconnect(signal)
        self.dbstate.disconnect(self._no_database_signal)
        if not PREFERENCES.instances:
            SNAPSHOTS.clear()
        self._cancel_refresh()
        self.cft_results.clear()
        self._root_choices.clear()
        self._root_context = None
        self._menu_context = None
        self._menu_fid = None
        self._menu_cache.clear()
        self._pending_record_view = None
        self._pending_navigation = None
        self._explicit_root = None
        self.preview_zoom.cancel_interaction()
        for window in list(self._open_windows):
            window.destroy()
        self._invalidate_preview()

    def _invalidate_preview(self):
        """Cancel pending drawing work and invalidate stale click targets."""
        self._stop_job()
        if self._timer is not None:
            GLib.source_remove(self._timer)
            self._timer = None
        self._scene = None
        self._preview_perf = None
        if not self._disposed:
            self.save_button.set_sensitive(False)
            self.preview_zoom.set_active(False)
            self.preview.queue_draw()
            self._sync_open_windows()

    def paint_preview(self, widget, cr):
        if self._scene is not None:
            startup = self._startup
            preview_perf = self._preview_perf
            started = perf_counter() if startup is not None or preview_perf is not None else None
            outcome = "first_draw"
            try:
                self._run_phase("preview-paint", self.preview_zoom.paint, cr, self._scene, self.visual)
            except Exception as exc:
                outcome = "draw_failed"
                self._show_preview_status(_("CFT drawing failed: {error}").format(error=f"{type(exc).__name__}: {exc}"))
                self.save_button.set_sensitive(False)
            finally:
                if started is not None:
                    elapsed = perf_counter() - started
                    if preview_perf is not None:
                        self._preview_perf = None
                        diagnostic_print(f"[CFT preview] outcome={outcome}; ancestors={self.generations}; "
                              f"wait_to_layout={preview_perf['wait'] * 1000:.3f} ms; "
                              f"layout_check={preview_perf['layout'] * 1000:.3f} ms; "
                              f"paint_including_layout={elapsed * 1000:.3f} ms; "
                              f"schedule_to_draw={(perf_counter() - preview_perf['start']) * 1000:.3f} ms",
                              flush=True)
                    if startup is not None:
                        startup["paint"] += elapsed
                        self._report_startup(outcome)
                    elif preview_perf is not None:
                        flush_diagnostics()
        return False

    def schedule_preview(self, delay=True):
        """Schedule a fresh scene preview after selection changes settle."""
        if self._disposed:
            return
        self._invalidate_preview()
        fid = self.root_combo.get_active_id()
        if fid not in self._root_choices:
            self._pending_record_view = None
            self._show_preview_status(self._empty_message)
            return
        if PERFORMANCE_DIAGNOSTICS:
            self._preview_perf = dict(start=perf_counter(), wait=0.0, layout=0.0)
        self._show_preview_status(_("Preparing {cft_id}…").format(cft_id=fid))
        if delay:
            self._timer = GLib.timeout_add(120, self._start_preview)
        else:
            self._timer = GLib.idle_add(self._start_preview)

    def _start_preview(self):
        """Activate the selected scene and restore a pending record view."""
        self._timer = None
        if not self._disposed:
            self._begin_job(self._preview_steps())
        return False

    def _preview_steps(self):
        fid = self.root_combo.get_active_id()
        if self._refresh_source is not None or not self._root_is_current():
            return False
        # Wait ends before any on-demand read, not after it.
        if self._preview_perf is not None:
            self._preview_perf['wait'] = perf_counter() - self._preview_perf['start']
        scene = self.cft_results.get(fid)
        if scene is None and fid in self._root_choices:
            self._refresh_revision += 1
            self._refresh_reason = "marriage"
            metrics = ReadMetrics() if PERFORMANCE_DIAGNOSTICS else None
            try:
                with self._phase("rebuild"):
                    yield from self._load_scene(fid, metrics)
            except Exception as exc:
                self._empty_message = _("CFT preprocessing error: {error}").format(error=f"{type(exc).__name__}: {exc}")
                self._show_preview_status(self._empty_message)
                self._preview_perf = None
                return False
            finally:
                if metrics is not None:
                    metrics.report(self.generations, int(fid in self.cft_results))
                    flush_diagnostics()
            scene = self.cft_results.get(fid)
        if scene is None:
            self._show_preview_status(self._empty_message)
            return False
        # Every selected couple has its own menu; cached returns need no read.
        if fid != self._menu_fid:
            self._set_root_menu(fid, self._menu_cache[fid])
        startup = self._startup
        preview_perf = self._preview_perf
        started = perf_counter() if startup is not None or preview_perf is not None else None
        try:
            self._run_phase('layout', layout_for, scene['couples'], scene['visible_generations'], self.visual, scene.get('reference_year'))
        except Exception as exc:
            if started is not None:
                elapsed = perf_counter() - started
                if preview_perf is not None:
                    self._preview_perf = None
                    diagnostic_print(f"[CFT preview] outcome=layout_failed; layout_check={elapsed * 1000:.3f} ms", flush=True)
                if startup is not None:
                    startup["layout"] += elapsed
                    self._report_startup("layout_failed")
                elif preview_perf is not None:
                    flush_diagnostics()
            self._show_preview_status(_("CFT drawing failed: {error}").format(error=exc))
            return False
        if started is not None:
            elapsed = perf_counter() - started
            if preview_perf is not None:
                preview_perf['layout'] = elapsed
            if startup is not None:
                startup["layout"] += elapsed
        self._scene = scene
        self.preview_status.hide()
        self.save_button.set_sensitive(True)
        self.preview_zoom.set_active(True)
        pending = self._pending_record_view
        self._pending_record_view = None
        if pending is not None:
            if (pending['db'] is self.dbstate.db and pending['handle'] == self.get_active("Person")
                    and pending['fid'] == fid):
                self.preview_zoom.view.resize(self.preview.get_allocated_width(), self.preview.get_allocated_height())
                self.preview_zoom.view.restore(pending['view'])
                self.preview_zoom.redraw()
        self.preview.queue_draw()
        self._sync_open_windows()
        return False

    def _sync_open_windows(self):
        """Refresh detached views from the current scene; never keep old hit targets."""
        fid = self.root_combo.get_active_id() if self._scene is not None else None
        for window, (zoom, _canvas, status) in list(self._open_windows.items()):
            zoom.cancel_interaction()
            zoom.hit_regions = []
            # Unlike the sidebar, preserve each detached viewport's own zoom/pan.
            zoom.active = self._scene is not None
            window.set_title(_("Contextual Family Tree — {cft_id}").format(cft_id=fid) if fid else _("Contextual Family Tree"))
            if zoom.active:
                status.hide()
            else:
                status.set_text(self.preview_status.get_text())
                status.show()
            zoom.redraw()

    def draw_cft(self, *_args):
        """Open a live view of this instance, with independent zoom and pan."""
        if self._scene is None:
            return
        window = Gtk.Window(type=Gtk.WindowType.TOPLEVEL,
                            title=_("Contextual Family Tree"))
        window.set_type_hint(Gdk.WindowTypeHint.NORMAL)
        window.set_decorated(True)
        window.set_resizable(True)
        window.set_deletable(True)
        window.set_default_size(1100, 720)
        canvas = Gtk.DrawingArea()
        zoom = ZoomControls(canvas, on_person=lambda controller, target, x, y:
                            self.show_person(controller, self._scene, target, x, y),
                            show_hints=self.visual['show_interaction_hints'],
                            on_root=self.navigate_glyph)
        def draw(widget, cr):
            if self._scene is not None:
                try:
                    self._run_phase("window-paint", zoom.paint, cr, self._scene, self.visual)
                except Exception as exc:
                    cr.set_source_rgb(.2, .2, .2)
                    cr.move_to(12, 24)
                    cr.show_text(str(exc)[:160])
            return False
        canvas.connect("draw", draw)
        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        status = Gtk.Label()
        status.set_no_show_all(True)
        status.set_line_wrap(True)
        panel.pack_start(status, False, False, 0)
        self._add_progress_bar(panel)
        # Keep the shared zoom controller's toolbar hidden; its fit button
        # supplies the sensitivity state for the footer pictogram.
        zoom.toolbar.set_no_show_all(True)
        zoom.toolbar.hide()
        panel.pack_start(zoom.toolbar, False, False, 0)
        panel.pack_start(canvas, True, True, 0)

        # Match the native Undock footer without adding a top control row.
        footer_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        footer_row.set_halign(Gtk.Align.CENTER)
        footer_row.set_margin_bottom(1)
        footer = self._paper_footer()
        footer.set_margin_bottom(0)
        footer.set_valign(Gtk.Align.CENTER)
        fit = self._fixed_icon_button(_("Fit to window"), "fit")
        fit.set_valign(Gtk.Align.CENTER)
        fit.connect("clicked", lambda *_: zoom.reset())
        zoom.fit_button.bind_property(
            "sensitive", fit, "sensitive", GObject.BindingFlags.SYNC_CREATE)
        # Balance the icon with an equal-width spacer to centre the citation.
        spacer = Gtk.Box()
        size_group = Gtk.SizeGroup(mode=Gtk.SizeGroupMode.HORIZONTAL)
        size_group.add_widget(spacer)
        size_group.add_widget(fit)
        footer_row.pack_start(spacer, False, False, 0)
        footer_row.pack_start(footer, False, False, 0)
        footer_row.pack_start(fit, False, False, 0)
        panel.pack_start(footer_row, False, False, 0)
        window.add(panel)
        self._open_windows[window] = (zoom, canvas, status)
        window.connect("destroy", lambda win: self._open_windows.pop(win, None))
        # Request native window controls explicitly, before mapping the window.
        # In GTK's Quartz backend MAXIMIZE also enables the resizable style.
        window.realize()
        native = window.get_window()
        if native is not None:
            native.set_decorations(Gdk.WMDecoration.BORDER | Gdk.WMDecoration.RESIZEH |
                                   Gdk.WMDecoration.TITLE | Gdk.WMDecoration.MENU |
                                   Gdk.WMDecoration.MINIMIZE | Gdk.WMDecoration.MAXIMIZE)
            native.set_functions(Gdk.WMFunction.RESIZE | Gdk.WMFunction.MOVE |
                                 Gdk.WMFunction.MINIMIZE | Gdk.WMFunction.MAXIMIZE |
                                 Gdk.WMFunction.CLOSE)
        window.show_all()
        self._sync_open_windows()

    # Contextual details and navigation through the Gramps active person.
    def show_person(self, zoom, scene, target, x, y):
        """Inspect a glyph without changing the active person or the viewport."""
        if not scene or scene.get('database') is not self.dbstate.db:
            return
        db = self.dbstate.db
        pid, family_handle = target
        handle = scene.get('person_handles', {}).get(pid)
        if not handle or not db.is_open():
            return
        try:
            info = details(db, handle, scene.get('represented_parent_families', {}).get(pid, ()))
        except Exception as exc:
            parent = zoom.canvas.get_toplevel()
            ErrorDialog("CFT", _("Unable to read person details: {error}").format(error=exc),
                        parent=parent if isinstance(parent, Gtk.Window) else None)
            return
        if info is None:
            return
        zoom.close_popover()
        popover = Gtk.Popover.new(zoom.canvas)
        zoom.popover = popover
        rect = Gdk.Rectangle()
        rect.x, rect.y, rect.width, rect.height = zoom.details_anchor(target, x, y)
        popover.set_pointing_to(rect)
        # Prefer the side with more visible space. GTK may flip or constrain
        # the panel further if the containing window cannot accommodate it.
        left = rect.x
        right = zoom.view.width - (rect.x + rect.width)
        popover.set_position(Gtk.PositionType.RIGHT if right >= left else Gtk.PositionType.LEFT)
        # Do not grab pointer input: a press on the diagram closes this
        # popover and the same gesture can immediately start panning.
        popover.set_modal(False)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7, margin=12)
        def label(text, bold=False):
            widget = Gtk.Label()
            if bold:
                widget.set_markup('<b>' + GLib.markup_escape_text(text) + '</b>')
            else:
                widget.set_text(text)
            widget.set_xalign(0)
            widget.set_line_wrap(True)
            widget.set_max_width_chars(75)
            widget.set_selectable(False)
            box.pack_start(widget, False, False, 0)
        def event_section(title, values):
            known = [v for v in values if v]
            if known:
                label(title, True)
                label(' — '.join(known))
            return bool(known)
        label(f"{info['name']} ({info['id']})", True)
        birth_shown = event_section(_('Birth'), info['birth'])
        if info['parents']:
            label(_('Parents'), True)
            label('\n'.join(f'{name} ({relationship})' for name, relationship in info['parents']))
        for relationship, partner, events in info['families']:
            label(_('Family – {relationship}').format(relationship=relationship), True)
            lines = [partner]
            for event_date, place in events:
                if event_date or place:
                    lines.append(' — '.join(v for v in (event_date, place) if v))
            label('\n'.join(lines))
        death_shown = event_section(_('Death'), info['death'])
        if not (birth_shown or death_shown or info['families']):
            label(_('No life events recorded.'))
        # Give names and places room; long histories remain scrollable.
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_min_content_width(400)
        scroll.set_max_content_height(460)
        scroll.set_size_request(400, -1)
        scroll.set_propagate_natural_height(True)
        scroll.add_with_viewport(box)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin=8)
        outer.pack_start(scroll, True, True, 0)
        edit = Gtk.Button(label=_("Edit person"))
        edit.set_tooltip_text(_("Open the Gramps person editor without changing the CFT root"))
        edit.set_sensitive(not getattr(db, 'readonly', False))
        def edit_selected(*_args):
            parent = zoom.canvas.get_toplevel()
            zoom.close_popover()
            self.edit_person(db, handle, parent)
        edit.connect('clicked', edit_selected)
        outer.pack_start(edit, False, False, 0)
        # Explicit root types are offered only when individual roots are enabled.
        def root_button(caption, mode=None):
            button = Gtk.Button(label=caption)
            button.set_tooltip_text(_("Show the CFT for this person and select them in Gramps"))
            def activate(*_args):
                parent = zoom.canvas.get_toplevel()
                zoom.close_popover()
                self.navigate_person(db, handle, parent, family_handle, mode=mode)
            button.connect('clicked', activate)
            return button
        if self.visual['show_individual_root']:
            individual_button = root_button(_("Set as individual root"), 'single')
            if info['has_family']:
                root_buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, homogeneous=True)
                root_buttons.pack_start(individual_button, True, True, 0)
                root_buttons.pack_start(root_button(_("Set as family root"), 'family'), True, True, 0)
                outer.pack_start(root_buttons, False, False, 0)
            else:
                outer.pack_start(individual_button, False, False, 0)
        elif (handle != self.get_active("Person") or
              (family_handle and family_handle != scene.get('root_family_handle'))):
            outer.pack_start(root_button(_("Set as CFT root")), False, False, 0)
        popover.add(outer)
        def destroyed(widget):
            if zoom.popover is widget:
                zoom.popover = None
                zoom.select_person(None)

        def closed(widget):
            if zoom.popover is widget:
                zoom.close_popover()

        def popover_key_press(widget, event):
            if event.keyval == Gdk.KEY_Escape and zoom.popover is widget:
                zoom.close_popover()
                zoom.canvas.grab_focus()
                return True
            return False

        popover.connect('closed', closed)
        popover.connect('destroy', destroyed)
        popover.connect('key-press-event', popover_key_press)
        zoom.select_person(pid)
        popover.show_all()
        popover.popup()

    def edit_person(self, db, handle, parent):
        """Delegate editing to Gramps without changing the active person."""
        if (self._disposed or db is not self.dbstate.db or not db.is_open()
                or getattr(db, 'readonly', False) or not db.has_person_handle(handle)):
            return
        try:
            from gramps.gui.editors import EditPerson
            EditPerson(self.dbstate, self.uistate, [], db.get_person_from_handle(handle))
        except WindowActiveError:
            # Gramps already manages an open editor for this record.
            pass
        except Exception as exc:
            ErrorDialog("CFT", _("Unable to edit person: {error}").format(error=exc),
                        parent=parent if isinstance(parent, Gtk.Window) else None)

    def navigate_glyph(self, zoom, target):
        """Double-click navigation preserves the default navigation behavior."""
        scene = self._scene
        db = self.dbstate.db
        if self._disposed or not scene or scene.get('database') is not db or not db.is_open():
            return
        pid, family_handle = target
        handle = scene.get('person_handles', {}).get(pid)
        if handle and db.has_person_handle(handle):
            self.navigate_person(db, handle, zoom.canvas.get_toplevel(), family_handle)

    def _root_options(self, mode=None):
        if not self.visual['show_individual_root']:
            mode = None
        return dict(individual_root=self.visual['show_individual_root'],
                    parental_family_order=self.visual['parental_family_order'],
                    force_single=mode == 'single')

    def _current_root_mode(self):
        context = self._explicit_root
        if (self.visual['show_individual_root'] and context is not None and context[0] is self.dbstate.db
                and context[1] == self.get_active("Person")):
            return context[2]
        return None

    @staticmethod
    def _has_own_family(db, person):
        """Check only this person's own recorded families; stop at the first eligible family."""
        reader = ScopedReader(db, individual_root=True)
        return any(person.handle in pair for fh in dict.fromkeys(person.get_family_handle_list())
                   if (pair := reader.root_pair(fh)) is not None)

    def _can_navigate(self, db, handle, mode=None):
        if not db.has_person_handle(handle):
            return False
        person = db.get_person_from_handle(handle)
        if mode == 'family':
            # The explicit action is not the original parental fallback.
            return self._has_own_family(db, person)
        roots, _ = ScopedReader(db, **self._root_options(mode)).root_families(person)
        return bool(roots)

    def navigate_person(self, db, handle, parent=None, family_handle=None, mode=None):
        """Navigate only if a root is available; otherwise preserve the current view."""
        if (self._disposed or db is not self.dbstate.db or not db.is_open()
                or not db.has_person_handle(handle)):
            return
        if mode is not None and not self.visual['show_individual_root']:
            return
        same_person = handle == self.get_active("Person")
        if mode is None and same_person and (not family_handle or
                            family_handle == (self._scene or {}).get('root_family_handle')):
            return
        if isinstance(family_handle, tuple):
            family_handle = None
        if not self._can_navigate(db, handle, mode):
            WarningDialog("CFT", GLib.markup_escape_text(
                _("Unable to draw a CFT: no eligible root family.")),
                parent=parent if isinstance(parent, Gtk.Window) else None)
            return
        self._pending_record_view = None
        self._explicit_root = (db, handle, mode) if mode is not None else None
        # A mode switch must not retain a different family's old menu selection.
        self._pending_navigation = (db, handle, family_handle) if family_handle or mode is not None else None
        if same_person:
            self._request_refresh("person")
        else:
            self.set_active("Person", handle)

    # File export, independent of the active viewport.
    def save_file(self, *_args):
        if self._scene is None:
            return
        parent = self.preview.get_toplevel()
        self._save_scene_file(self._scene, self.visual.copy(), parent)

    @staticmethod
    def _export_stem(scene):
        """Tree name, short focus/root names and visible generation count."""
        def safe(value):
            # Strip accents and cedillas without discarding other scripts.
            value = unicodedata.normalize('NFD', str(value or ''))
            value = ''.join(ch for ch in value if not unicodedata.combining(ch))
            value = re.sub(r'[^\w-]+', '_', value, flags=re.UNICODE).strip('_')
            # Keep each component short, including on byte-limited file systems.
            value = value.encode('utf-8')[:55].decode('utf-8', errors='ignore').rstrip('_')
            return value or 'unknown'

        row = scene['couples'][0]
        def short_name(name, parts):
            if parts and len(parts) >= 3 and not parts[2]:
                parts = (*parts[:2], None, *parts[3:])
            # Reuse the renderer's first-given/last-surname selection, without
            # the length-based abbreviations used inside graphical boxes.
            words = display_name(name, sys.maxsize, parts)
            return safe(' '.join(word for word in words if word))

        if row.get('focus_child_id'):
            names = (short_name(row.get('focus_child_name'), row.get('focus_child_name_parts')),)
        else:
            names = tuple(short_name(row.get('nome_' + side), row.get('name_parts_' + side))
                          for side in ('h', 'm') if row.get('id_' + side))
        # G counts visible generations (root included), as before.
        return '_'.join((safe(scene.get('tree_name')), *names, f"G{scene['visible_generations']}"))

    def _save_scene_file(self, scene, visual, parent):
        """Save the selected scene, including its current visual settings."""
        if not isinstance(parent, Gtk.Window):
            parent = None
        stem = self._export_stem(scene)
        choice = self._choose_export_settings(parent, stem)
        if choice is None:
            return
        settings, filename = choice
        kind = settings['file_type']
        dlg = Gtk.FileChooserDialog(title=_("Save CFT as {file_type}").format(file_type=kind.upper()), transient_for=parent,
                                    action=Gtk.FileChooserAction.SAVE)
        dlg.add_button(_("Cancel"), Gtk.ResponseType.CANCEL)
        dlg.add_button(_("Save"), Gtk.ResponseType.ACCEPT)
        dlg.set_default_response(Gtk.ResponseType.ACCEPT)
        dlg.set_do_overwrite_confirmation(True)
        dlg.set_local_only(True)
        suffixes = ('.jpg', '.jpeg') if kind == 'jpg' else('.' + kind,)
        file_filter = Gtk.FileFilter()
        file_filter.set_name(_("{file_type} files ({patterns})").format(file_type=kind.upper(), patterns=', '.join('*'+ext for ext in suffixes)))
        for ext in suffixes:
            file_filter.add_pattern('*' + ext)
            file_filter.add_pattern('*' + ext.upper())
        dlg.add_filter(file_filter)
        if self.last_export_dir and os.path.isdir(self.last_export_dir):
            dlg.set_current_folder(self.last_export_dir)
        dlg.set_current_name(filename)
        try:
            while dlg.run() == Gtk.ResponseType.ACCEPT:
                path = dlg.get_filename()
                if not path:
                    continue
                # Require the suffix so Gtk's overwrite confirmation applies
                # to the exact destination rather than an auto-appended name.
                if not path.lower().endswith(suffixes):
                    WarningDialog("CFT", GLib.markup_escape_text(
                        _("Use a filename ending in {extensions}").format(extensions=' / '.join(suffixes))),
                        parent=dlg)
                    continue
                try:
                    export_file(path, scene, _PANGO, visual, settings)
                except Exception as exc:
                    ErrorDialog("CFT", _("{file_type} export failed: {error}").format(
                        file_type=kind.upper(), error=f"{type(exc).__name__}: {exc}"), parent=dlg)
                    continue
                PREFERENCES.change(last_export_dir=os.path.dirname(path), export_settings=settings)
                break
        finally:
            dlg.destroy()

    @ staticmethod
    def _export_filename(name, kind):
        """Keep the chosen base name and synchronize the file extension."""
        name = name.strip()
        stem = re.sub(r'\.(png|pdf|jpe?g)$', '', name, flags=re.IGNORECASE)
        return stem + '.' + kind if stem else ''

    def _choose_export_settings(self, parent, stem):
        """Independent paper, screen and custom export profiles."""
        dlg = Gtk.Dialog(title=_("CFT — Export options"), transient_for=parent, modal=True)
        dlg.add_button(_("Restore defaults"), 1)
        dlg.add_button(_("Cancel"), Gtk.ResponseType.CANCEL)
        dlg.add_button(_("Continue"), Gtk.ResponseType.OK)
        dlg.set_default_response(Gtk.ResponseType.OK)
        grid = Gtk.Grid(column_spacing=16, row_spacing=8, margin=16)
        dlg.get_content_area().pack_start(grid, True, True, 0)
        filename = Gtk.Entry()
        filename.set_hexpand(True)
        filename.set_width_chars(54)
        # The first valid refresh sets the automatic name.
        automatic_name = ['']
        def combo(items):
            widget = Gtk.ComboBoxText()
            for key, label in items:
                widget.append(key, label)
            return widget
        def spin(lo, hi, step, digits=0):
            widget = Gtk.SpinButton.new_with_range(lo, hi, step)
            widget.set_numeric(True)
            widget.set_digits(digits)
            return widget
        file_type = combo([('png', _('PNG image')), ('pdf', _('PDF (vector)')), ('jpg', _('JPEG image'))])
        mode = combo([('paper', _('Paper (print)')), ('screen', _('Screen (16:9)')), ('custom', _('Custom'))])
        paper = combo([(key, PAPER_LABELS[key]) for key in PAPER_PRESETS])
        unit = combo([('mm', _('Millimeters (mm)')), ('px', _('Pixels (px)'))])
        width = spin(1, MAX_SIDE, 1, 1)
        height = spin(1, MAX_SIDE, 1, 1)
        dpi = spin(MIN_DPI, MAX_DPI, 50)
        dpi.set_increments(50, 100)
        quality = spin(1, 100, 1)
        font = spin(.5, 2., .1, 1)
        rows = {}
        for i, (key, label, widget) in enumerate([
            ('name', _('File name'), filename), ('type', _('File format'), file_type),
            ('mode', _('Export for'), mode), ('paper', _('Paper size'), paper),
            ('unit', _('Units'), unit), ('width', _('Width'), width), ('height', _('Height'), height),
            ('dpi', _('Resolution (DPI)'), dpi), ('quality', _('JPEG quality'), quality),
            ('font', _('Export font size factor'), font)]):
            text = Gtk.Label(label=label)
            text.set_xalign(0)
            grid.attach(text, 0, i, 1, 1)
            grid.attach(widget, 1, i, 1, 1)
            rows[key] = (text, widget)
        preview = Gtk.Label()
        preview.set_xalign(0)
        preview.set_line_wrap(True)
        preview.set_max_width_chars(58)
        grid.attach(preview, 0, len(rows), 2, 1)
        note = Gtk.Label(label=_('Export settings do not change the Gramplet preview. Colors are shared with Settings.'))
        note.set_xalign(0)
        note.set_line_wrap(True)
        note.set_max_width_chars(58)
        grid.attach(note, 0, len(rows) + 1, 2, 1)
        busy = [False]
        previous_unit = [None]
        previous_type = [None]
        def parsed(widget, integer=False):
            # Read pending edits, including before focus changes. Gtk uses locale-aware numbers.
            import locale
            value = locale.atof(widget.get_text().strip())
            if integer:
                if not value.is_integer():
                    raise ValueError(_('Enter whole numbers for pixels, DPI and JPEG quality.'))
                return int(value)
            return value
        def values():
            is_custom = mode.get_active_id() == 'custom'
            pixels = unit.get_active_id() == 'px'
            physical = mode.get_active_id() in ('paper', 'screen') or (is_custom and not pixels)
            raster = file_type.get_active_id() != 'pdf'
            return {'mode': mode.get_active_id(), 'paper': paper.get_active_id(),
                    'unit': unit.get_active_id(),
                    'width': parsed(width, pixels) if is_custom else width.get_value(),
                    'height': parsed(height, pixels) if is_custom else height.get_value(),
                    'dpi': parsed(dpi, True) if physical and raster else dpi.get_value_as_int(),
                    'file_type': file_type.get_active_id(),
                    'jpeg_quality': parsed(quality, True) if file_type.get_active_id() == 'jpg' else quality.get_value_as_int(),
                    'font_factor': parsed(font)}
        def refresh(*_args):
            if busy[0]:
                return
            try:
                data = values()
                w, h, u = page_dimensions(data)
                dims = validate_export(data)
                suggested = self._export_filename(
                    f'{stem}_{export_name_suffix(data)}', data['file_type'])
                if filename.get_text() == automatic_name[0]:
                    filename.set_text(suggested)
                automatic_name[0] = suggested
                if data['file_type'] == 'pdf':
                    message = _('Vector PDF | {width:.1f} × {height:.1f} mm').format(width=dims[0]*25.4/72, height=dims[1]*25.4/72)
                    if u == 'px':
                        message += _('\nPage size uses 96 px/in; vector output has no fixed resolution.')
                    else:
                        message += _('\nVector output has no fixed resolution.')
                else:
                    x, y, d = dims
                    message = _('Output: {width:,} × {height:,} px ({megapixels:.1f} MP)').format(width=x, height=y, megapixels=x*y/1e6)
                    if data['mode'] == 'screen':
                        message += _(' | {dpi} DPI').format(dpi=d)
                    elif u == 'mm':
                        message += _(' | {dpi} DPI\nPrint: {width:g} × {height:g} mm | Max. DPI: {max_dpi}').format(dpi=d, width=w, height=h, max_dpi=max_dpi(w,h))
                    else:
                        message += _('\nExact pixel dimensions; DPI does not affect the image.')
                    if x * y >= LARGE_IMAGE_PIXELS:
                        message += _('\nWarning: large image; export may require substantial memory.')
                preview.set_text(message)
                dlg.set_response_sensitive(Gtk.ResponseType.OK, True)
            except (ValueError, TypeError, OverflowError, KeyError) as exc:
                preview.set_text(str(exc))
                dlg.set_response_sensitive(Gtk.ResponseType.OK, False)
        def show_row(key, visible):
            for widget in rows[key]:
                widget.set_visible(visible)
        def sync(*_args):
            if busy[0]:
                return
            busy[0] = True
            try:
                selected = mode.get_active_id()
                units = unit.get_active_id()
                kind = file_type.get_active_id()
                if kind != previous_type[0]:
                    if filename.get_text() != automatic_name[0]:
                        filename.set_text(self._export_filename(filename.get_text(), kind))
                    previous_type[0] = kind
                if units != previous_unit[0]:
                    old = previous_unit[0]
                    w, h = width.get_value(), height.get_value()
                    if old is not None:
                        scale = custom_unit_scale(kind, dpi.get_value())
                        w, h = (w * scale, h * scale) if units == 'px' else (w / scale, h / scale)
                    for widget, value in ((width, w), (height, h)):
                        widget.set_digits(0 if units == 'px' else 1)
                        widget.set_value(round(value) if units == 'px' else value)
                    previous_unit[0] = units
                show_row('paper', selected == 'paper')
                for key in ('unit', 'width', 'height'):
                    show_row(key, selected == 'custom')
                physical = selected in ('paper', 'screen') or (selected == 'custom' and units == 'mm')
                show_row('dpi', physical and kind != 'pdf')
                show_row('quality', kind == 'jpg')
                rows['width'][0].set_text(_('Width ({units})').format(units=units))
                rows['height'][0].set_text(_('Height ({units})').format(units=units))
            finally:
                busy[0] = False
            refresh()
        def load(data):
            busy[0] = True
            try:
                for key, widget in [('file_type', file_type), ('mode', mode), ('paper', paper), ('unit', unit)]:
                    widget.set_active_id(data[key])
                previous_unit[0] = data['unit']
                for widget in (width, height):
                    widget.set_digits(0 if data['unit'] == 'px' else 1)
                for key, widget in [('width', width), ('height', height), ('dpi', dpi), ('jpeg_quality', quality), ('font_factor', font)]:
                    widget.set_value(data[key])
            finally:
                busy[0] = False
            sync()
        for widget in (mode, paper, unit, file_type):
            widget.connect('changed', sync)
        for widget in (width, height, dpi, quality, font):
            widget.connect('value-changed', refresh)
            widget.connect('changed', refresh)
        dlg.show_all()
        load(self.export_settings)
        filename.grab_focus()
        filename.select_region(0, len(filename.get_text().rsplit('.', 1)[0]))
        try:
            while True:
                response = dlg.run()
                if response == 1:
                    load(DEFAULT_EXPORT)
                    continue
                if response != Gtk.ResponseType.OK:
                    return None
                try:
                    candidate = values()
                    validate_export(candidate)
                except (ValueError, TypeError, OverflowError, KeyError) as exc:
                    WarningDialog("CFT", GLib.markup_escape_text(str(exc)), parent=dlg)
                    continue
                name = self._export_filename(filename.get_text(), candidate['file_type'])
                base = name.rsplit('.', 1)[0] if name else ''
                if (not base.strip(' .') or re.search(r'[<>:"/\\|?*\x00-\x1f]', name)
                        or re.fullmatch(r'(?i:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])', base.split('.')[0])):
                    WarningDialog("CFT", GLib.markup_escape_text(
                        _('Enter a valid file name, without a folder path.')), parent=dlg)
                    continue
                return candidate, name
        finally:
            dlg.destroy()

    def _dialog(self, title):
        parent = self.preview.get_toplevel()
        if not isinstance(parent, Gtk.Window):
            parent = None
        return Gtk.Dialog(title=title, transient_for=parent, modal=True)

    # Shared visual preferences, legend and help.
    def show_visual_settings(self, *_args):
        """Edit shared visual preferences without modifying genealogy records."""
        dlg = self._dialog(_("CFT — Visual settings"))
        dlg.add_button(_("Restore defaults"), 1).set_tooltip_text(
            _('Restore numeric visual defaults only. Select OK to apply.'))
        dlg.add_button(_("Cancel"), Gtk.ResponseType.CANCEL).set_tooltip_text(_('Close without applying changes.'))
        dlg.add_button(_("OK"), Gtk.ResponseType.OK).set_tooltip_text(_('Apply and save these settings for all CFT views.'))
        dlg.set_default_response(Gtk.ResponseType.OK)
        # Inset only the Settings action buttons, not the other dialogs.
        actions = dlg.get_action_area()
        actions.set_margin_bottom(8)
        actions.set_margin_end(8)
        notebook = Gtk.Notebook()
        notebook.set_margin_start(10)
        notebook.set_margin_end(10)
        notebook.set_margin_top(8)
        notebook.set_margin_bottom(8)
        dlg.get_content_area().pack_start(notebook, True, True, 0)

        def page(label):
            grid = Gtk.Grid(column_spacing=18, row_spacing=8, margin=14)
            notebook.append_page(grid, Gtk.Label(label=label))
            return grid

        display_grid = page(_('Display'))
        geometry_grid = page(_('Geometry & dates'))
        annotation_grid = page(_('Annotation'))
        # Keep geometric controls side-by-side to reduce the dialogue height.
        general_grid = Gtk.Grid(column_spacing=12, row_spacing=8)
        arrows_grid = Gtk.Grid(column_spacing=12, row_spacing=8)
        for group in (general_grid, arrows_grid):
            group.set_valign(Gtk.Align.START)
        separator = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)
        geometry_grid.attach(general_grid, 0, 0, 1, 1)
        geometry_grid.attach(separator, 1, 0, 1, 1)
        geometry_grid.attach(arrows_grid, 2, 0, 1, 1)
        annotation_label = Gtk.Label(label=_('Plot annotation (optional)'))
        annotation_label.set_xalign(0)
        annotation_grid.attach(annotation_label, 0, 0, 2, 1)
        annotation = Gtk.TextView()
        annotation.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        annotation.get_buffer().set_text(self.visual['annotation'])
        annotation.set_tooltip_text(_('Optional text displayed at the selected anchor point. Use Enter to add a line; long lines wrap automatically. Leave empty to hide.'))
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll.set_min_content_height(150)
        scroll.set_min_content_width(420)
        scroll.set_hexpand(True)
        scroll.set_vexpand(True)
        scroll.add(annotation)
        annotation_grid.attach(scroll, 0, 1, 2, 1)
        annotation_controls = Gtk.Grid(column_spacing=12, row_spacing=6)
        annotation_controls.set_halign(Gtk.Align.START)
        annotation_grid.attach(annotation_controls, 0, 2, 2, 1)
        anchor_controls = {}
        for row, (key, label, tip) in enumerate((
                # xgettext:no-python-format
                ('annotation_anchor_x', _('Anchor X (% from left)'),
                 _('Preferred horizontal position of the top-left corner; adjusted if needed to fit the plot.')),
                # xgettext:no-python-format
                ('annotation_anchor_y', _('Anchor Y (% from bottom)'),
                 _('Preferred vertical position of the top-left corner. Text moves up if needed to fit.'))),
                start=0):
            anchor_label = Gtk.Label(label=label)
            anchor_label.set_xalign(0)
            spin = Gtk.SpinButton.new_with_range(0., 100., .5)
            spin.set_digits(1)
            spin.set_numeric(True)
            spin.set_value(self.visual[key])
            anchor_label.set_tooltip_text(tip)
            spin.set_tooltip_text(tip)
            spin.set_width_chars(5)
            annotation_controls.attach(anchor_label, 0, row, 1, 1)
            annotation_controls.attach(spin, 1, row, 1, 1)
            anchor_controls[key] = spin
        size_label = Gtk.Label(label=_('Annotation font size factor'))
        size_label.set_xalign(0)
        annotation_size = Gtk.SpinButton.new_with_range(.5, 2., .1)
        annotation_size.set_digits(1)
        annotation_size.set_numeric(True)
        annotation_size.set_value(self.visual['annotation_font_factor'])
        size_tip = (_('Adjust the annotation font size in the preview and exports. '
                    '1.0 is the reference size. Text wraps without automatic font reduction.'))
        size_label.set_tooltip_text(size_tip)
        annotation_size.set_tooltip_text(size_tip)
        annotation_size.set_width_chars(5)
        annotation_controls.attach(size_label, 0, 2, 1, 1)
        annotation_controls.attach(annotation_size, 1, 2, 1, 1)
        # xgettext:no-python-format
        width_label = Gtk.Label(label=_('Annotation width (% of plot)'))
        width_label.set_xalign(0)
        annotation_width = Gtk.SpinButton.new_with_range(10, 50, 1)
        annotation_width.set_digits(0)
        annotation_width.set_numeric(True)
        annotation_width.set_value(self.visual['annotation_width'])
        width_tip = (_('Set the width of the left-aligned text block as a percentage of the plot. '
                     'Text wraps at the selected width or the available space, without changing its font size.'))
        width_label.set_tooltip_text(width_tip)
        annotation_width.set_tooltip_text(width_tip)
        annotation_width.set_width_chars(5)
        annotation_controls.attach(width_label, 0, 3, 1, 1)
        annotation_controls.attach(annotation_width, 1, 3, 1, 1)
        controls = {**anchor_controls, 'annotation_font_factor': annotation_size, 'annotation_width': annotation_width}
        tips = {
            'font_factor': _('Adjust the size of individual names, dates and ages in the on-screen tree. The title and export labels have separate size settings.'),
            'title_font_factor': _('Adjust the automatic CFT title size in the preview and exports, independently of individual labels.'),
            'name_length': (_('Longer words are abbreviated to four characters followed by a dot. '
                            'In generations 0 and 1, full words may be retained when space permits.')),
            'box_width_factor': _('Adjust the width of individual boxes without changing their height, font size or child symbols. 1.0 is the original width. Each generation is limited separately by its available horizontal space.'),
            'line_factor': _('Adjust the thickness of box outlines, date lines and arrow shafts. 1.0 is the default; known date lines retain a minimum visible thickness.'),
            'arrow_curvature': _('Adjust the curvature of short connecting arrows. 1.0 is the reference curvature. Larger values generally produce more curved connectors.'),
            'long_arrow_curvature': _('Adjust the curvature of arrows outside the normal binary tree template whose horizontal span exceeds four individual destination box widths. 1.0 is the reference curvature.'),
            'long_arrow_offset_x': _('Move the second control point of direct long arrows horizontally, relative to the destination couple width. Positive values move it away from the destination; negative values bring it closer. Zero preserves the automatic horizontal position.'),
            'long_return_offset_x': _('Move the second control point of long return arrows horizontally, relative to the destination couple width. Positive values move it away from the destination; negative values bring it closer. Zero preserves the automatic horizontal position.'),
            'long_arrow_offset_y': _('Move the second control point of direct long arrows vertically, relative to the generation box height. Positive values raise the curve; negative values lower it. Zero preserves the automatic vertical position.'),
            'long_return_offset_y': _('Move the second control point of long return arrows vertically, relative to the generation box height. Positive values raise the curve; negative values lower it. Zero preserves the automatic vertical position.'),
            'arrow_return_clearance': (_('Controls the lateral clearance of arrows that curve back to reach the target box. '
                                       'Increase to give the return curve more room. Normal arrows are unchanged.') + ' ' + _('Only long arrows with a return are affected.')),
            'arrow_return_vertical_clearance': (_('Controls the vertical amplitude of arrows that curve back to reach the target box. 1.0 is the reference amplitude. Normal arrows are unchanged.') + ' ' + _('Only long arrows with a return are affected.')),
            'arrowhead_factor': _('Adjust the size of arrowheads independently of the arrow shafts. 1.0 is the reference size; smaller values reduce it and larger values increase it.'),
            'ring_alpha': _('Adjust the opacity of the filled marriage and divorce rings. 0 is transparent and 1 is opaque; outlines remain visible.'),
            'missing_dot_factor': _('Adjust the size of dots marking missing or estimated dates. 1.0 is the reference size.'),
            'max_age': (_('Without a recorded death event, ages above this threshold are represented as deceased with an estimated, dotted endpoint. '
                        'Children without a recorded death are presumed alive up to this age; beyond it, use the last dated evidence of life.')),
            'couple_time_span': (_('Controls the vertical time scale of the representation. Auto determines the scale from the data. '
                                 'Increasing the number of years reduces the height of individual boxes and helps prevent overlaps between generations.')),
            'show_title': _('Show the automatic title naming the selected person and their partner, if any, in the preview and exports. Hide it to give the tree more vertical space.'),
            'show_footer': _('Show the source family tree name and the date the visualization was generated.'),
            'show_dates': _('Show the birth and death years inside the individual boxes when available.'),
            'show_ages': _('Show individual ages when the available dates permit their calculation.'),
            'multiple_marriages': _('Show a tick for each other family in Gramps order, or for every own family on an individual root.'),
            'show_individual_root': _('Allow individual roots without children and single-parent family roots. When disabled, use only couple roots and the parental-couple fallback.'),
            'use_gramps_colors': _('Use the gender colors from Gramps. '
                                  'When unchecked, use the CFT colors.'),
            'show_interaction_hints': _('Show the click, zoom and pan hint when hovering over a CFT canvas.'),
        }
        display_rows = general_rows = arrow_rows = 0
        display_keys = ('font_factor', 'title_font_factor', 'name_length')
        arrow_keys = ('arrow_curvature', 'long_arrow_curvature',
                      'long_arrow_offset_x', 'long_arrow_offset_y',
                      'arrow_return_clearance', 'arrow_return_vertical_clearance',
                      'long_return_offset_x', 'long_return_offset_y',
                      'arrowhead_factor')
        for key, label, low, high, step, digits in (
            ('font_factor', _('Individual labels font size factor'), .5, 2., .1, 1),
            ('title_font_factor', _('Title font size factor'), .5, 2., .1, 1),
            ('name_length', _('Abbreviate words longer than (characters)'), 4, 30, 1, 0),
            ('box_width_factor', _('Box width factor'), .5, 3., .1, 1),
            ('line_factor', _('Line width factor'), .5, 3., .1, 1),
            ('arrow_curvature', _('Short arrow curvature'), 0., 2.5, .1, 1),
            ('long_arrow_curvature', _('Long arrow curvature'), 0., 2.5, .1, 1),
            ('long_arrow_offset_x', _('Direct long arrow offset X'), -1., 1., .1, 1),
            ('long_arrow_offset_y', _('Direct long arrow offset Y'), -1., 1., .1, 1),
            ('arrow_return_clearance', _('Arrow return horizontal clearance'), 0., 2.5, .1, 1),
            ('arrow_return_vertical_clearance', _('Arrow return vertical clearance'), 0., 2.5, .1, 1),
            ('long_return_offset_x', _('Long return arrow offset X'), -1., 1., .1, 1),
            ('long_return_offset_y', _('Long return arrow offset Y'), -1., 1., .1, 1),
            ('arrowhead_factor', _('Arrowhead size factor'), .3, 2., .1, 2),
            ('ring_alpha', _('Ring opacity'), 0., 1., .05, 2),
            ('missing_dot_factor', _('Missing date dot size factor'), .25, 2., .05, 2),
            ('max_age', _('Maximum assumed lifespan (years)'), 65, 130, 1, 0),
        ):
            if key in display_keys:
                grid, row = display_grid, display_rows
                display_rows += 1
            elif key in arrow_keys:
                grid, row = arrows_grid, arrow_rows
                arrow_rows += 1
            else:
                grid, row = general_grid, general_rows
                general_rows += 1
            text = Gtk.Label(label=label)
            text.set_xalign(0)
            spin = Gtk.SpinButton.new_with_range(low, high, step)
            spin.set_digits(digits)
            spin.set_value(self.visual[key])
            spin.set_numeric(True)
            text.set_tooltip_text(tips[key])
            spin.set_tooltip_text(tips[key])
            grid.attach(text, 0, row, 1, 1)
            grid.attach(spin, 1, row, 1, 1)
            controls[key] = spin
        # One selector for the time scale; keep the existing persisted keys
        # so previously saved manual values and automatic mode remain valid.
        span_label = Gtk.Label(label=_('Years per generation box'))
        span_label.set_xalign(0)
        span = Gtk.ComboBoxText()
        # Avoid a tall single-column popup on small displays (notably Windows).
        span.set_wrap_width(4)
        span.append('auto', _('Auto'))
        # Include a previously saved off-step integer, if any.
        years = sorted(set(range(100, 251, 5)) | {self.visual['couple_time_span']})
        for value in years:
            span.append(str(value), str(value))
        span.set_active_id('auto' if self.visual['auto_couple_span']
                           else str(self.visual['couple_time_span']))
        for widget in (span_label, span):
            widget.set_tooltip_text(tips['couple_time_span'])
        general_grid.attach(span_label, 0, general_rows, 1, 1)
        general_grid.attach(span, 1, general_rows, 1, 1)

        # Native GTK font chooser: select only the family; keep CFT sizes separate.
        font_label = Gtk.Label(label=_('Font family'))
        font_label.set_xalign(0)
        font_label.set_valign(Gtk.Align.START)
        families = installed_font_families(_PANGO)
        automatic = resolve_font_family(pango=_PANGO, families=families)
        auto_label = _('Gramps default')
        if automatic in families:
            auto_label += ' (' + automatic + ')'
        chosen_family = self.visual['font_family']
        font_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        use_default = Gtk.CheckButton(label=auto_label)
        font_button = Gtk.Button()
        font_button.set_hexpand(True)

        def refresh_font(*_args):
            label = chosen_family or automatic
            if chosen_family and chosen_family not in families:
                label += ' (' + _('Unavailable') + ')'
            font_button.set_label(automatic if use_default.get_active() else label)
            font_button.set_sensitive(not use_default.get_active())

        def choose_font(*_args):
            nonlocal chosen_family
            chooser = Gtk.Dialog(title=_('Font family'), transient_for=dlg, modal=True)
            chooser.add_button(_('_Cancel'), Gtk.ResponseType.CANCEL)
            chooser.add_button(_('Select'), Gtk.ResponseType.OK)
            chooser.set_default_size(420, 520)
            chooser.set_resizable(True)
            area = chooser.get_content_area()
            area.set_spacing(6)
            area.set_border_width(12)
            search = Gtk.SearchEntry()
            search.set_placeholder_text(_('Search'))
            area.pack_start(search, False, False, 0)
            store = Gtk.ListStore(str)
            for family in families:
                store.append([family])
            filtered = store.filter_new()
            def visible(model, treeiter, _data=None):
                query = search.get_text().strip().lower()
                return not query or query in model[treeiter][0].lower()
            filtered.set_visible_func(visible)
            tree = Gtk.TreeView(model=filtered, headers_visible=False, enable_search=False)
            tree.get_selection().set_mode(Gtk.SelectionMode.SINGLE)
            renderer = Gtk.CellRendererText()
            renderer.set_property('ellipsize', 3)
            column = Gtk.TreeViewColumn(_('Font family'), renderer, text=0)
            tree.append_column(column)
            tree.connect('row-activated', lambda *_args: chooser.response(Gtk.ResponseType.OK))
            scrolled = Gtk.ScrolledWindow()
            scrolled.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
            scrolled.set_shadow_type(Gtk.ShadowType.IN)
            scrolled.add(tree)
            area.pack_start(scrolled, True, True, 0)

            def select_family(name):
                sel = tree.get_selection()
                filt = filtered.get_iter_first()
                first = None
                while filt is not None:
                    if first is None:
                        first = filt
                    if filtered[filt][0] == name:
                        path = filtered.get_path(filt)
                        sel.select_path(path)
                        tree.scroll_to_cell(path, None, True, 0.35, 0.0)
                        return
                    filt = filtered.iter_next(filt)
                if first is not None:
                    path = filtered.get_path(first)
                    sel.select_path(path)
                    tree.scroll_to_cell(path, None, True, 0.0, 0.0)

            def refilter(*_args):
                filtered.refilter()
                select_family(chosen_family or automatic)
            search.connect('search-changed', refilter)
            chooser.show_all()
            GLib.idle_add(lambda: (search.grab_focus(), False)[1])
            select_family(chosen_family or automatic)
            try:
                if chooser.run() == Gtk.ResponseType.OK:
                    model, treeiter = tree.get_selection().get_selected()
                    if treeiter is not None:
                        chosen_family = model[treeiter][0]
                        refresh_font()
            finally:
                chooser.destroy()

        use_default.set_active(not chosen_family)
        use_default.connect('toggled', refresh_font)
        font_button.connect('clicked', choose_font)
        refresh_font()
        font_box.pack_start(use_default, False, False, 0)
        font_box.pack_start(font_button, False, False, 0)
        font_tip = _('Choose the font family for the CFT, legend and exports. Gramps default follows the interface font when available.')
        for widget in (font_label, use_default, font_button):
            widget.set_tooltip_text(font_tip)
        display_grid.attach(font_label, 0, 3, 1, 1)
        display_grid.attach(font_box, 1, 3, 1, 1)

        order_label = Gtk.Label(label=_('Parental family order'))
        order_label.set_xalign(0)
        parent_order = Gtk.ComboBoxText()
        for key, label in (('biological', _('Biological parents first')),
                           ('non_biological', _('Non-biological parents first')),
                           ('gramps', _('Gramps parental family order'))):
            parent_order.append(key, label)
        parent_order.set_active_id(self.visual['parental_family_order'])
        order_tip = _('Choose the first eligible parental family under this ordering at every generation. Families within each relationship category follow the Gramps order.')
        order_label.set_tooltip_text(order_tip)
        parent_order.set_tooltip_text(order_tip)
        display_grid.attach(order_label, 0, 4, 1, 1)
        display_grid.attach(parent_order, 1, 4, 1, 1)

        grid = display_grid
        for row, (key, label) in enumerate((('show_title', _('Show title')), ('show_footer', _('Show tree name and generation date')),
            ('show_dates', _('Show birth and death dates')), ('show_ages', _('Show ages')),
            ('multiple_marriages', _('Show previous and subsequent families')),
            ('show_individual_root', _('Enable single-person roots')),
            ('use_gramps_colors', _('Use Gramps gender colors')),
            ('show_interaction_hints', _('Show interaction hints'))), 5):
            check = Gtk.CheckButton(label=label)
            check.set_active(self.visual[key])
            check.set_tooltip_text(tips[key])
            grid.attach(check, 0, row, 2, 1)
            controls[key] = check
        dlg.show_all()
        try:
            while True:
                response = dlg.run()
                if response == 1:
                    for key, widget in controls.items():
                        if isinstance(widget, Gtk.SpinButton):
                            widget.set_value(DEFAULT_OPTIONS[key])
                    # The time-scale selector combines a numeric value and
                    # Auto mode. Reset a manual value but preserve that mode.
                    if span.get_active_id() != 'auto':
                        span.set_active_id(str(DEFAULT_OPTIONS['couple_time_span']))
                    # Preserve all non-numeric controls, including unsaved edits.
                    continue
                if response == Gtk.ResponseType.OK:
                    for widget in controls.values():
                        if isinstance(widget, Gtk.SpinButton):
                            widget.update()
                    chosen_span = span.get_active_id()
                    values = {**self.visual, **{key: widget.get_active() if isinstance(widget, Gtk.CheckButton)
                        else widget.get_value() for key, widget in controls.items()}}
                    values['parental_family_order'] = parent_order.get_active_id()
                    values['font_family'] = '' if use_default.get_active() else (chosen_family or automatic)
                    values['auto_couple_span'] = chosen_span == 'auto'
                    values['couple_time_span'] = (DEFAULT_OPTIONS['couple_time_span'] if chosen_span == 'auto'
                                                  else int(chosen_span))
                    buffer = annotation.get_buffer()
                    values['annotation'] = buffer.get_text(buffer.get_start_iter(), buffer.get_end_iter(), True)
                    PREFERENCES.change(visual=visual_options(values))
                break
        finally:
            dlg.destroy()

    def show_legend(self, *_args):
        """Open the standalone legend with independent zoom and pan."""
        dlg = self._dialog(_("CFT — Legend"))
        dlg.add_button(_("Close"), Gtk.ResponseType.CLOSE)
        dlg.set_default_size(660, 760)
        canvas = Gtk.DrawingArea()
        canvas.set_size_request(360, 415)
        canvas.set_hexpand(True)
        canvas.set_vexpand(True)
        zoom = ZoomControls(canvas, active=True, legend=True,
                            show_hints=self.visual['show_interaction_hints'])

        def draw(widget, cr):
            w, h = widget.get_allocated_width(), widget.get_allocated_height()
            zoom.view.resize(w, h)
            cr.save()
            try:
                cr.rectangle(0, 0, w, h)
                cr.clip()
                zoom.view.apply(cr)
                paint_legend(cr, w, h, _PANGO, self.visual)
            finally:
                cr.restore()
            return False

        canvas.connect("draw", draw)
        dlg.get_content_area().pack_start(zoom.toolbar, False, False, 0)
        dlg.get_content_area().pack_start(canvas, True, True, 0)
        dlg.show_all()
        try:
            dlg.run()
        finally:
            dlg.destroy()

    def show_help(self, *_args):
        """Use optional Markdown Dash for local Help; otherwise open GitHub."""
        # Use the MarkdownBased API described in Brian's HelpDocButton.md.
        # Use distinct document names so explicit language links are not
        # redirected by Markdown Dash's automatic locale resolution.
        path = os.path.join(_plugin_dir, "Help.md")
        languages = getattr(glocale, "language", ()) or ()
        if isinstance(languages, str):
            languages = languages.split(":")
        for language in languages:
            code = language.split(".", 1)[0].split("@", 1)[0].replace("-", "_").lower()
            if code in ("pt", "pt_pt"):
                translated = os.path.join(_plugin_dir, "Help-pt_PT.md")
                if os.path.isfile(translated):
                    path = translated
                break
            if code.split("_")[0] == "en":
                break
        try:
            from MarkdownUtils import resolve_markdown_dash_opener
            opener = resolve_markdown_dash_opener()
            if opener is not None and os.path.isfile(path):
                dialog = opener(path, self.uistate, parent=self.uistate.window,
                                addon_name=_("Contextual Family Trees"))
                if dialog is not None:
                    # Use only GTK's public dialog API; do not modify Markdown Dash.
                    try:
                        dialog.get_content_area().set_border_width(16)
                    except Exception:
                        logging.getLogger(__name__).debug(
                            "CFT Help margin unavailable", exc_info=True)
                return
        except Exception:
            # Missing, incompatible or broken optional viewers must not
            # prevent the user from accessing the online documentation.
            logging.getLogger(__name__).debug("CFT local Help unavailable", exc_info=True)
        plugin = PluginRegister.get_instance().get_plugin("CFTGramplet")
        help_url = getattr(plugin, "help_url", None)
        if help_url:
            display_url(help_url)

    # Gramps preferences and database lifecycle.
    def build_options(self):
        from gramps.gen.plug.menu import NumberOption
        self.generation_option = NumberOption(
            _("Ancestor generations"), self.generations,
            self.MIN_GENERATIONS, self.MAX_GENERATIONS,
        )
        self.add_option(self.generation_option)

    def save_options(self):
        PREFERENCES.change(generations=self.generation_option.get_value())

    def on_save(self):
        """Persist the common preferences; no instance can overwrite them with stale data."""
        PREFERENCES.save()

    def db_changed(self):
        """Reset database-scoped navigation and listen for relevant record changes."""
        if self._disposed:
            return
        db = self.dbstate.db
        SNAPSHOTS.select(db)
        self._reset_database_view()
        for entity in ("person", "family", "event", "place"):
            for action in ("add", "update", "delete", "rebuild"):
                self.connect(db, f"{entity}-{action}", self._records_changed)
        # Refresh even when switching trees does not change the active person.
        self._request_refresh("database")

    def _clear_snapshot(self, *_args):
        """Release shared data when Gramps closes the database."""
        SNAPSHOTS.clear()
        if not self._disposed:
            self._reset_database_view()

    def _reset_database_view(self):
        self._cancel_refresh()
        self._diagnostic_db = None
        self._pending_record_view = None
        self._pending_navigation = None
        self._explicit_root = None
        self.cft_results.clear()
        self._root_choices.clear()
        self._root_context = None
        self._menu_context = None
        self._menu_fid = None
        self._menu_cache.clear()
        self._empty_message = _("No family tree open.")
        for window in list(self._open_windows):
            window.destroy()
        self._invalidate_preview()
        self.root_combo.remove_all()
        self.root_combo.set_sensitive(False)
        self.draw_button.set_sensitive(False)
        self._show_preview_status(self._empty_message)

    def active_changed(self, handle):
        if self._explicit_root is not None and (self._explicit_root[0] is not self.dbstate.db
                                                or self._explicit_root[1] != handle):
            self._explicit_root = None
        navigation = self._pending_navigation
        if navigation is not None and (navigation[0] is not self.dbstate.db or navigation[1] != handle):
            self._pending_navigation = None
        pending = self._pending_record_view
        if pending is not None and pending['handle'] != handle:
            self._pending_record_view = None
        self._request_refresh("person")

    def _records_changed(self, *_args):
        """Preserve the sidebar viewport on record changes to the same root.

        Several signals can follow a single commit. Keep the first capture
        until the refreshed scene is activated; detached views retain their
        own transforms through the existing synchronization mechanism.
        """
        if self._disposed:
            return
        SNAPSHOTS.invalidate(self.dbstate.db)
        if self._scene is not None and self._pending_record_view is None:
            fid = self.root_combo.get_active_id()
            handle = self.get_active("Person")
            if fid and handle and self._scene is self.cft_results.get(fid):
                self._pending_record_view = dict(db=self.dbstate.db, handle=handle,
                    fid=fid, view=self.preview_zoom.view.capture())
        self._request_refresh("records")

    def _cancel_refresh(self):
        if self._refresh_source is not None:
            GLib.source_remove(self._refresh_source)
            self._refresh_source = None
        self._pending_reason = "host"

    def _request_refresh(self, reason):
        """Read only the final selection after a short burst of GTK signals."""
        if self._disposed:
            return
        if self._refresh_source is None:
            self._invalidate_preview()
        else:
            self._cancel_refresh()
        # Old scene choices must not be loaded during a deferred host refresh.
        self._root_context = None
        self.cft_results.clear()
        self._pending_reason = reason
        self._refresh_source = GLib.timeout_add(120, self._refresh_queued)

    def _refresh_queued(self):
        self._refresh_source = None
        if not self._disposed:
            if self._open_windows:
                self.main()
            else:
                self.update()  # Gramps defers inactive views until shown.
        return False

    def _run_phase(self, phase, operation, *args, **kwargs):
        with self._phase(phase):
            return operation(*args, **kwargs)

    def _phase(self, phase):
        if not PERFORMANCE_DIAGNOSTICS:
            return nullcontext()
        tag = (f"instance={id(self):x} db={id(self.dbstate.db):x} "
               f"revision={self._refresh_revision} source={self._refresh_reason} "
               f"generations={self.generations} phase={phase}")
        return phase_trace(tag)

    def _root_is_current(self):
        context = self._root_context
        return (context is not None and context[0] is self.dbstate.db
                and context[0].is_open() and context[1] == self.get_active("Person"))

    def _load_scene(self, fid, metrics=None):
        """Read and construct an uncached root choice on demand."""
        if not self._root_is_current() or fid not in self._root_choices:
            return
        db, handle = self._root_context
        reader = MeasuredDatabase(db, metrics) if metrics is not None else db
        if not reader.has_person_handle(handle):
            return
        person = reader.get_person_from_handle(handle)
        fh = self._root_choices[fid]
        chosen, choices = self._run_phase(
            'root-discovery', ScopedReader(db, metrics, **self._root_options(self._current_root_mode())).root_selection, person, fh, True)
        if chosen != fh:
            return
        yield from self._build_scene(db, person, fid, metrics)
        self._menu_cache[fid] = choices

    def _set_root_menu(self, selected, choices):
        """Replace the menu without triggering another preview or losing selection."""
        previous = self._building
        self._building = True
        try:
            self.root_combo.remove_all()
            self._root_choices = {}
            for fh, family, father, mother in choices:
                fid = family['id']
                self._root_choices[fid] = fh
                names = " / ".join(name for name in (father, mother) if name)
                self.root_combo.append(fid, f"{fid} | {names}")
            if not self.root_combo.set_active_id(selected):
                raise ValueError('Selected family is missing from the root menu.')
            self.root_combo.set_sensitive(not isinstance(self._root_choices[selected], tuple))
            self._menu_fid = selected
            db, active_handle = self._root_context
            active = db.get_person_from_handle(active_handle)
            self._menu_own_families = set(active.get_family_handle_list()) if active else set()
            self._menu_context = self._root_context
        finally:
            self._building = previous

    @staticmethod
    def _navigation_families(couples, families, root_handle, people=None, individual_root=False):
        """Resolve displayed families to family handles without extra DB reads.

        Repeated family records for the same partners are merged by the CFT;
        keep the first chronological representative for that pair, independently
        of the root menu order. The selected root retains its exact handle.
        In individual-root mode, partial pairs retain their exact recorded
        parental family when it has only one identified parent.
        """
        by_pair = {}
        for fh, family in families.items():
            pair = (family['father'], family['mother'])
            if all(pair) and pair[0] != pair[1]:
                by_pair.setdefault(pair, []).append(fh)
        result = {0: root_handle}
        for index, row in enumerate(couples[1:], 1):
            pair = (row.get('id_h'), row.get('id_m'))
            handles = by_pair.get(pair, ())
            if handles:
                result[index] = min(handles, key=lambda fh: (
                    marriage_date_key(families[fh]['date']), families[fh]['id'], fh))
            elif individual_root and any(pair) and not all(pair):
                target = couples[(index - 1) // 2]
                child = (people or {}).get(target.get('id_h' if index % 2 else 'id_m'), {})
                fh = child.get('parent_family_handle')
                record = families.get(fh, {})
                if (record.get('father') or None, record.get('mother') or None) == pair:
                    result[index] = fh
        return result

    def _build_scene(self, db, person, fid, metrics=None):
        """Construct only the selected family's ancestry and scene."""
        fh = self._root_choices[fid]
        root_options = self._root_options(self._current_root_mode())
        started = perf_counter() if metrics is not None else None
        try:
            with self._phase("snapshot"):
                data = yield from SNAPSHOTS.get_steps(db, person, self.generations + 2, metrics, root_handle=fh,
                                                     **root_options)
            people, families, _warnings, (root_handles, focus_id) = data
        finally:
            if metrics is not None:
                metrics.snapshot_seconds += perf_counter() - started
        if metrics is not None:
            metrics.snapshot_people = len(people)
            metrics.snapshot_families = len(families)
        f = families[fh]
        h, m = f['father'], f['mother']
        started = perf_counter() if metrics is not None else None
        try:
            couples, others = self._run_phase("preprocess", compute, people, h, m,
                                             self.generations + 2, max_age=self.visual['max_age'],
                                             root_family_handle=fh, root_child_ids=f.get('root_child_ids'))
        finally:
            if metrics is not None:
                metrics.preprocessing_seconds += perf_counter() - started
        if focus_id and focus_id in couples[0].get('child_ids', ()):
            couples[0]['focus_child_id'] = focus_id
            couples[0]['focus_child_name'] = people[focus_id]['name']
            couples[0]['focus_child_name_parts'] = people[focus_id].get('name_parts')
        visible = self.generations + 1
        ids = {pid for row in couples[:2 ** visible - 1]
               for pid in (row.get('id_h'), row.get('id_m'), *row.get('child_ids', [])) if pid}
        self.cft_results[fid] = {'couples': couples, 'other_marriages': others,
            'visible_generations': visible, 'reference_year': date.today().year,
            'database': db, 'tree_name': db.get_dbname() or '',
            'root_family_handle': fh,
            'represented_parent_families': represented_parent_families(couples, visible),
            'navigation_families': self._navigation_families(couples, families, fh, people,
                root_options['individual_root'] or root_options['force_single']),
            'person_handles': {pid: people[pid]['handle'] for pid in ids if pid in people}}

    def main(self):
        """Rebuild the root choices and schedule the selected preview."""
        if self._disposed or self._refresh_source is not None:
            return
        self._invalidate_preview()
        self._begin_job(self._main_steps())

    def _main_steps(self):
        self._refresh_reason = self._pending_reason
        self._pending_reason = "host"
        self._refresh_revision += 1
        startup = self._startup
        started = perf_counter() if startup is not None else None
        if startup is not None:
            if startup["first_main"] is None:
                startup["first_main"] = started - startup["start"]
            startup["main_calls"] += 1
        with self._phase("rebuild"):
            yield from self._refresh_data()
        self.draw_button.set_sensitive(bool(self.root_combo.get_active_id()))
        if startup is not None:
            startup["main"] += perf_counter() - started
            if not self.cft_results:
                startup["empty_main_calls"] += 1
                if startup["empty_main_calls"] == 1:
                    diagnostic_print(f"[CFT startup {id(self):x}] outcome=pending_no_scene; "
                          f"elapsed={(perf_counter() - startup['start']) * 1000:.3f} ms; "
                          "waiting_for_first_draw", flush=True)
            elif startup["first_ready_main"] is None:
                startup["first_ready_main"] = started - startup["start"]
        if self.root_combo.get_active_id() in self.cft_results:
            self.schedule_preview(delay=False)
        else:
            self._pending_record_view = None
            self._invalidate_preview()
            self._show_preview_status(self._empty_message)

    def _report_database_size(self, db):
        """Count records once per database activation; time separately from rebuild."""
        if self._diagnostic_db is db:
            return
        self._diagnostic_db = db
        started = perf_counter()
        counts = []
        for kind, method in (("people", "get_number_of_people"),
                             ("families", "get_number_of_families")):
            try:
                value = getattr(db, method)()
            except Exception as exc:
                value = f"unavailable({type(exc).__name__})"
            counts.append(f"{kind}={value}")
        elapsed = perf_counter() - started
        if self._startup is not None:
            self._startup['count_time'] += elapsed
        diagnostic_print(f"[CFT database] {'; '.join(counts)}; count_time={elapsed * 1000:.3f} ms", flush=True)

    def _refresh_data(self):
        """Resolve the current Gramps selection into available CFT scenes."""
        selected = self._root_choices.get(self.root_combo.get_active_id())
        previous_context = self._menu_context
        navigation, self._pending_navigation = self._pending_navigation, None
        self.cft_results = {}
        self._root_choices = {}
        self._root_context = None
        self._menu_context = None
        self._menu_fid = None
        self._menu_cache.clear()
        self._building = True
        try:
            self.root_combo.remove_all()
            self.root_combo.set_sensitive(False)
        finally:
            self._building = False
        self._empty_message = _("Unable to draw a CFT: no eligible root family.")
        db = self.dbstate.db
        if not db.is_open():
            self._empty_message = _("No family tree open.")
            return
        if PERFORMANCE_DIAGNOSTICS:
            self._report_database_size(db)
        handle = self.get_active("Person")
        metrics = ReadMetrics() if PERFORMANCE_DIAGNOSTICS else None
        reader = MeasuredDatabase(db, metrics) if metrics is not None else db
        if not handle or not reader.has_person_handle(handle):
            SNAPSHOTS.invalidate(db)
            self._empty_message = _("No active person. Select a person in Gramps.")
            return
        try:
            person = reader.get_person_from_handle(handle)
            SNAPSHOTS.select_person(db, person)
            same_db = previous_context is not None and previous_context[0] is db
            retained = same_db and previous_context[1] == handle
            if navigation is not None and navigation[0] is db and navigation[1] == handle:
                # Explicit glyph context takes priority over the old menu.
                # root_selection validates it against the active person's eligible roots.
                preferred, retained = navigation[2], False
            else:
                preferred = selected if same_db else None
                # A formerly own family must not become an implicit partner
                # choice after an edit. Preserve intentional partner navigation.
                if retained and preferred in self._menu_own_families:
                    retained = False
            # If a record edit removes the last own family, the explicit family
            # action is no longer available. Restore the enabled automatic mode.
            if self._current_root_mode() == 'family' and not self._has_own_family(db, person):
                self._explicit_root = None
                preferred, retained = None, False
            chosen, choices = self._run_phase(
                "root-discovery", ScopedReader(db, metrics, **self._root_options(self._current_root_mode())).root_selection,
                person, preferred, retained)
            self._root_context = (db, handle)
            if chosen is not None:
                fid = next(family['id'] for fh, family, _father, _mother in choices if fh == chosen)
                self._set_root_menu(fid, choices)
                self._show_preview_status(_("Preparing {cft_id}…").format(cft_id=fid))
                yield from self._build_scene(db, person, fid, metrics)
                self._menu_cache[fid] = choices
        except Exception as exc:
            self._empty_message = _("CFT preprocessing error: {error}").format(error=f"{type(exc).__name__}: {exc}")
        finally:
            if metrics is not None:
                metrics.report(self.generations, len(self.cft_results))

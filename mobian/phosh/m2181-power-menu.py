#!/usr/bin/env python3
"""Fullscreen power menu for M2181/Phosh, launched by m2181-powerkey."""
import signal
import subprocess
import sys
import time

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

try:
    gi.require_version("GtkLayerShell", "0.1")
    from gi.repository import GtkLayerShell  # noqa: E402
    HAVE_LAYER_SHELL = True
except (ImportError, ValueError):
    GtkLayerShell = None
    HAVE_LAYER_SHELL = False

# The layer-shell overlay hung phoc on the M2181 during testing.
USE_LAYER_SHELL = False

CSS = b"""
window.m2181-power {
  background-color: #000000;
}
label.m2181-title {
  color: #ffffff;
  font-size: 26px;
  font-weight: bold;
}
label.m2181-sub {
  color: #e2e8f0;
  font-size: 16px;
}
button.m2181-action {
  font-size: 22px;
  font-weight: bold;
  padding: 16px 24px;
  border-radius: 14px;
  background-image: none;
  background-color: #1d4ed8;
  color: #ffffff;
  border: 0;
  box-shadow: none;
  text-shadow: none;
  transition: background-color 140ms ease-out, box-shadow 140ms ease-out;
}
button.m2181-action.m2181-danger {
  background-color: #b91c1c;
}
button.m2181-action.m2181-cancel {
  background-color: #f1f5f9;
  color: #0f172a;
}
button.m2181-action:active,
button.m2181-action.m2181-pressed {
  background-color: #1e3a8a;
  box-shadow: inset 0 0 0 3px currentColor;
  transition: none;
}
button.m2181-action.m2181-danger:active,
button.m2181-action.m2181-danger.m2181-pressed {
  background-color: #7f1d1d;
}
button.m2181-action.m2181-cancel:active,
button.m2181-action.m2181-cancel.m2181-pressed {
  background-color: #cbd5e1;
}
"""


class PowerMenu(Gtk.Window):
    def __init__(self):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.set_name("m2181-power")
        self.get_style_context().add_class("m2181-power")
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_resizable(False)
        self.set_default_size(360, 480)
        self.connect("destroy", Gtk.main_quit)
        self.connect("delete-event", self.on_close)
        self.connect("key-press-event", self.on_key)
        self.connect("notify::is-active", self.on_focus_changed)
        self.pending_action = None
        self.confirm_after = 0.0
        self.touches = {}

        if USE_LAYER_SHELL and HAVE_LAYER_SHELL:
            GtkLayerShell.init_for_window(self)
            GtkLayerShell.set_namespace(self, "m2181-power-menu")
            GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
            for edge in (GtkLayerShell.Edge.TOP, GtkLayerShell.Edge.BOTTOM,
                         GtkLayerShell.Edge.LEFT, GtkLayerShell.Edge.RIGHT):
                GtkLayerShell.set_anchor(self, edge, True)
            GtkLayerShell.set_exclusive_zone(self, -1)
            GtkLayerShell.set_keyboard_mode(
                self, GtkLayerShell.KeyboardMode.EXCLUSIVE)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        box.set_halign(Gtk.Align.CENTER)
        box.set_valign(Gtk.Align.CENTER)
        box.set_margin_top(32)
        box.set_margin_bottom(32)
        box.set_margin_start(32)
        box.set_margin_end(32)

        title = Gtk.Label(label="电源")
        title.get_style_context().add_class("m2181-title")
        box.pack_start(title, False, False, 0)

        self.status = Gtk.Label(label="短按电源键也可关闭菜单")
        self.status.get_style_context().add_class("m2181-sub")
        box.pack_start(self.status, False, False, 0)

        self.action_buttons = {}
        for label, action, css in (
            ("关机", "poweroff", "m2181-danger"),
            ("重启", "reboot", "m2181-action"),
            ("取消", "cancel", "m2181-cancel"),
        ):
            button = Gtk.Button(label=label)
            button.get_style_context().add_class("m2181-action")
            button.get_style_context().add_class(css)
            button.set_size_request(280, 60)
            button.add_events(Gdk.EventMask.TOUCH_MASK)
            button.connect("event", self.on_button_event, action)
            button.connect("clicked", self.on_action, action)
            box.pack_start(button, False, False, 0)
            self.action_buttons[action] = button

        self.add(box)

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        screen = Gdk.Screen.get_default()
        if screen is not None:
            Gtk.StyleContext.add_provider_for_screen(
                screen, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        GLib.timeout_add_seconds(45, self.on_timeout)

    def on_focus_changed(self, *_args):
        print(f"power menu active={self.is_active()}", flush=True)

    def on_button_event(self, button, event, action):
        if event.type not in (Gdk.EventType.TOUCH_BEGIN, Gdk.EventType.TOUCH_UPDATE,
                              Gdk.EventType.TOUCH_END, Gdk.EventType.TOUCH_CANCEL):
            return False

        # Handle the touch sequence directly. This device delivers touch
        # events even when GTK does not turn them into button clicks.
        sequence = event.get_event_sequence()
        has_coords, x, y = event.get_coords()
        style = button.get_style_context()
        if event.type == Gdk.EventType.TOUCH_BEGIN:
            if has_coords and action not in self.touches:
                self.touches[action] = (sequence, event.get_time(), x, y)
                style.add_class("m2181-pressed")
            return True
        start = self.touches.get(action)
        if start is None or start[0] != sequence:
            return True
        if event.type in (Gdk.EventType.TOUCH_END, Gdk.EventType.TOUCH_CANCEL):
            self.touches.pop(action, None)
            style.remove_class("m2181-pressed")
        if event.type == Gdk.EventType.TOUCH_END and has_coords:
            _, start_time, start_x, start_y = start
            window = event.get_window()
            inside = (window is not None and 0 <= x < window.get_width() and
                      0 <= y < window.get_height())
            stayed_near = (x - start_x) ** 2 + (y - start_y) ** 2 <= 24 ** 2
            duration = (event.get_time() - start_time) & 0xffffffff
            if inside and stayed_near and duration >= 60:
                if action == "cancel" or self.pending_action != action or duration >= 700:
                    print(f"power menu accepted touch {action} ({duration} ms)", flush=True)
                    self.on_action(button, action)
        return True

    def on_action(self, _button, action):
        print(f"power menu clicked {action}", flush=True)
        if action != "cancel" and self.pending_action != action:
            self.pending_action = action
            for active_action in self.touches:
                self.action_buttons[active_action].get_style_context().remove_class("m2181-pressed")
            self.touches.clear()
            self.confirm_after = time.monotonic() + 0.7
            self.status.set_text("触屏长按确认，或点取消")
            for name, label in (("poweroff", "关机"), ("reboot", "重启")):
                self.action_buttons[name].set_label(
                    "确认" + label if name == action else label)
            return
        if action != "cancel" and time.monotonic() < self.confirm_after:
            return
        Gtk.main_quit()
        if action == "poweroff":
            subprocess.Popen(["systemctl", "poweroff"])
        elif action == "reboot":
            subprocess.Popen(["systemctl", "reboot"])

    def on_close(self, *_args):
        Gtk.main_quit()
        return False

    def on_timeout(self):
        Gtk.main_quit()
        return False

    def on_key(self, _widget, event):
        if event.keyval in (Gdk.KEY_Escape, getattr(Gdk, "KEY_PowerOff", 0)):
            Gtk.main_quit()
            return True
        return False


def main():
    signal.signal(signal.SIGTERM, lambda *_: Gtk.main_quit())
    signal.signal(signal.SIGINT, lambda *_: Gtk.main_quit())
    menu = PowerMenu()
    menu.show_all()
    if not (USE_LAYER_SHELL and HAVE_LAYER_SHELL):
        menu.fullscreen()
    Gtk.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())

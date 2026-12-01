#!/usr/bin/python3
"""Expose the M2181 panel brightness to Phosh's Screen proxy."""
from pathlib import Path

from gi.repository import Gio, GLib

NAME = 'org.gnome.SettingsDaemon.Power'
OBJECT = '/org/gnome/SettingsDaemon/Power'
INTERFACE = NAME + '.Screen'
BACKLIGHT = Path('/sys/class/backlight/ae94000.dsi.0')
DPMS = Path('/sys/class/drm/card0-DSI-1/dpms')
SETTLE_MS = 250
# Stock switches the panel to HBM above 0x07ff. The current kernel only
# sends DBV, so expose the normal-mode range until HBM is implemented.
NORMAL_DBV_MAX = 0x07ff
NODE = Gio.DBusNodeInfo.new_for_xml(f'''
<node><interface name="{INTERFACE}">
  <property name="Brightness" type="i" access="readwrite"/>
</interface></node>
''')


def normal_maximum():
    maximum = int((BACKLIGHT / 'max_brightness').read_text())
    if maximum <= 0:
        raise ValueError('invalid backlight maximum')
    return min(maximum, NORMAL_DBV_MAX)


def brightness_percent(value, maximum):
    return min(100, round(100 * value / maximum))


class ScreenBrightness:
    def __init__(self, connection):
        self.connection = connection
        self.pending = None
        self.source = 0
        self.reported = brightness_percent(int((BACKLIGHT / 'brightness').read_text()),
                                           normal_maximum())

    def get_brightness(self, *_args):
        return GLib.Variant('i', self.reported)

    def set_brightness(self, _connection, _sender, _path, _interface, _property, variant):
        # Acknowledge each drag event promptly. Apply only the settled value.
        self.pending = variant.get_int32()
        if self.source:
            GLib.source_remove(self.source)
        self.source = GLib.timeout_add(SETTLE_MS, self.apply_brightness)
        return True

    def apply_brightness(self):
        self.source = 0
        requested = self.pending
        percent = max(5, min(100, requested))
        previous = self.reported
        try:
            maximum = normal_maximum()
            brightness = BACKLIGHT / 'brightness'
            current = int(brightness.read_text())
            value = round(maximum * percent / 100)
            if DPMS.read_text().strip() != 'On' or (BACKLIGHT / 'bl_power').read_text().strip() != '0':
                percent = brightness_percent(current, maximum)
            elif value != current:
                # The active panel driver sends DCS itself from this sysfs write.
                brightness.write_text(f'{value}\n')
                print(f'M2181 brightness applied {percent}% ({value}/{maximum})', flush=True)
        except (OSError, ValueError, ZeroDivisionError) as exc:
            print(f'M2181 brightness write failed: {exc}', flush=True)
            percent = previous

        self.reported = percent
        if percent != previous or percent != requested:
            self.connection.emit_signal(None, OBJECT, 'org.freedesktop.DBus.Properties',
                                        'PropertiesChanged', GLib.Variant('(sa{sv}as)',
                                        (INTERFACE, {'Brightness': GLib.Variant('i', percent)}, [])))
        return GLib.SOURCE_REMOVE


def main():
    loop = GLib.MainLoop()
    connection = Gio.bus_get_sync(Gio.BusType.SESSION)
    screen = ScreenBrightness(connection)
    connection.register_object(OBJECT, NODE.interfaces[0], None, screen.get_brightness, screen.set_brightness)
    Gio.bus_own_name_on_connection(connection, NAME, Gio.BusNameOwnerFlags.NONE,
                                  None, lambda *_args: loop.quit())
    loop.run()


if __name__ == '__main__':
    main()

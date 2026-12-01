#!/usr/bin/env python3
"""M2181 power key handling.

Short press  : blank / wake the display (point press)
Long press   : show the power menu

Reads the PMIC pwrkey and the Goodix touchscreen directly from evdev so it
does not depend on systemd-logind's power-key action.  While the display is
blanked the touchscreen is grabbed, so the touch that wakes the phone is
swallowed instead of clicking whatever is underneath.
"""
import fcntl
import glob
import os
import select
import signal
import struct
import subprocess
import sys
import time

KEY_POWER = 116
EV_SYN, EV_KEY, EV_ABS = 0, 1, 3
SYN_REPORT = 0
BTN_TOUCH = 330
ABS_MT_TRACKING_ID = 57
LONG_PRESS = 0.65
EVIOCGRAB = 0x40044590

BACKLIGHT = "/sys/class/backlight/ae94000.dsi.0"
DCS_COMMAND = "/sys/module/m2181_panel_backlight/parameters/command"
MENU = "/usr/local/lib/m2181/m2181-power-menu.py"
MENU_PATTERN = r"^/usr/bin/python3 /usr/local/lib/m2181/m2181-power-menu\.py$"

DISPLAY_DEST = "org.gnome.ScreenSaver"
DISPLAY_PATH = "/org/gnome/Mutter/DisplayConfig"
DISPLAY_IFACE = "org.gnome.Mutter.DisplayConfig"

DPMS_PATH = "/sys/class/drm/card0-DSI-1/dpms"
PANEL_PARAMS = "/sys/module/panel_meizu_m2181/parameters"
USE_DPMS = os.environ.get("M2181_POWERKEY_DPMS") == "1"
GRAB_POWER_KEY = USE_DPMS or os.environ.get("M2181_POWERKEY_GRAB") == "1"

touch_fd = None
grabbed = False
display_off = False
off_mode = None
off_since = 0.0
saved_brightness = 0
swallow_until = 0.0
menu_after_unlock_until = 0.0


def log(msg):
    print(f"m2181-powerkey: {msg}", flush=True)


def find_event(name):
    for path in glob.glob("/sys/class/input/event*/device/name"):
        try:
            with open(path, "r") as f:
                if f.read().strip() != name:
                    continue
        except OSError:
            continue
        return "/dev/input/" + path.split("/")[4]
    return None


def brightness_path(leaf):
    return os.path.join(BACKLIGHT, leaf)


def get_brightness():
    try:
        with open(brightness_path("brightness")) as f:
            return int(f.read())
    except (OSError, ValueError):
        return 0


def set_brightness(value):
    try:
        with open(brightness_path("brightness"), "w") as f:
            f.write(str(int(value)))
        return True
    except OSError as exc:
        log(f"brightness write {value} failed: {exc}")
        return False


def grab_touch():
    global grabbed
    if touch_fd is None or grabbed:
        return
    try:
        fcntl.ioctl(touch_fd, EVIOCGRAB, 1)
        grabbed = True
    except OSError as exc:
        log(f"touch grab failed: {exc}")


def ungrab_touch():
    global grabbed
    if touch_fd is None or not grabbed:
        return
    try:
        fcntl.ioctl(touch_fd, EVIOCGRAB, 0)
    except OSError as exc:
        log(f"touch ungrab failed: {exc}")
    grabbed = False


def set_power_save(enable):
    env = phosh_environment()
    if not env or not env.get("DBUS_SESSION_BUS_ADDRESS"):
        log("no Phosh session for PowerSaveMode")
        return False
    try:
        proc = subprocess.run(
            ["busctl", "--address=" + env["DBUS_SESSION_BUS_ADDRESS"], "set-property",
             DISPLAY_DEST, DISPLAY_PATH, DISPLAY_IFACE,
             "PowerSaveMode", "i", "1" if enable else "0"],
            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            timeout=5)
    except (OSError, subprocess.TimeoutExpired) as exc:
        log(f"PowerSaveMode call failed: {exc}")
        return False
    if proc.returncode != 0:
        err = proc.stderr.decode(errors="replace").strip()
        log(f"PowerSaveMode {int(enable)} rc={proc.returncode} {err}")
        return False
    expected = "Off" if enable else "On"
    for _ in range(20):
        if dpms_state() == expected:
            return True
        time.sleep(0.2)
    log(f"DPMS failed to reach {expected}")
    return False


def dpms_state():
    try:
        with open(DPMS_PATH) as f:
            return f.read().strip()
    except OSError:
        return None


def dcs_write(cmd):
    """Send a direct DCS command through the handoff panel module."""
    if not os.path.exists(DCS_COMMAND):
        try:
            subprocess.run(["insmod", "/usr/local/lib/m2181/m2181_panel_backlight.ko"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=5)
        except (OSError, subprocess.TimeoutExpired) as exc:
            log(f"insmod panel backlight failed: {exc}")
    try:
        with open(DCS_COMMAND, "w") as f:
            f.write(cmd)
        return True
    except OSError as exc:
        log(f"DCS command {cmd!r} failed: {exc}")
        return False


def display_on(ungrab=True):
    global display_off, off_mode, saved_brightness
    if USE_DPMS:
        if dpms_state() != "On" and not set_power_save(False):
            return False
        log("display on (DPMS)")
        return True
    if display_off:
        if off_mode == "dcs":
            dcs_write("on")
        elif off_mode == "dpms+bright":
            set_power_save(False)
            set_brightness(saved_brightness or 1365)
        elif off_mode == "bright":
            set_brightness(saved_brightness or 1365)
        display_off = False
        off_mode = None
    if ungrab:
        ungrab_touch()
    return True


def display_off_now():
    global display_off, off_mode, saved_brightness, off_since
    if USE_DPMS:
        if set_power_save(True):
            log("display off (DPMS)")
        return
    if display_off:
        return
    saved_brightness = get_brightness()
    if saved_brightness <= 0:
        saved_brightness = 1365
    if dcs_write("off"):
        off_mode = "dcs"
    else:
        if not set_brightness(0):
            return
        off_mode = "bright"
    if off_mode != "dcs":
        set_brightness(0)
    display_off = True
    off_since = time.monotonic()
    grab_touch()
    log(f"display off ({off_mode})")


def phosh_environment():
    """Return the environment of the running Phosh session (Wayland + D-Bus)."""
    for proc in glob.glob("/proc/[0-9]*"):
        try:
            with open(os.path.join(proc, "comm")) as f:
                if f.read().strip() != "phosh":
                    continue
            with open(os.path.join(proc, "environ"), "rb") as f:
                raw = f.read().split(b"\0")
        except OSError:
            continue
        env = {}
        for item in raw:
            if b"=" in item:
                key, _, value = item.partition(b"=")
                env[key.decode(errors="replace")] = value.decode(errors="replace")
        if "WAYLAND_DISPLAY" not in env:
            continue
        env.setdefault("XDG_RUNTIME_DIR", "/run/phosh")
        env.setdefault("HOME", "/root")
        env["GDK_BACKEND"] = "wayland"
        env["XDG_SESSION_TYPE"] = "wayland"
        return env
    return None


def menu_running():
    return subprocess.run(
        ["pgrep", "-f", MENU_PATTERN], stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL).returncode == 0


def close_menu():
    subprocess.run(["pkill", "-f", MENU_PATTERN], stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)


def show_menu():
    env = phosh_environment()
    if not env:
        log("no Phosh session, cannot show power menu")
        return
    if menu_running():
        return
    try:
        with open("/tmp/m2181-power-menu.log", "ab") as logf:
            subprocess.Popen(
                [sys.executable, MENU], env=env, close_fds=True,
                start_new_session=True,
                stdout=logf, stderr=logf)
        log("power menu launched")
    except OSError as exc:
        log(f"power menu launch failed: {exc}")


def screen_locked():
    env = phosh_environment()
    if not env or not env.get("DBUS_SESSION_BUS_ADDRESS"):
        return None
    try:
        result = subprocess.check_output(
            ["busctl", "--address=" + env["DBUS_SESSION_BUS_ADDRESS"], "call",
             DISPLAY_DEST, "/org/gnome/ScreenSaver", "org.gnome.ScreenSaver",
             "GetActive"], text=True, timeout=2).strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return {"b true": True, "b false": False}.get(result)


def prompt_unlock():
    env = phosh_environment()
    if not env or not env.get("DBUS_SESSION_BUS_ADDRESS"):
        return
    try:
        subprocess.run(
            ["busctl", "--address=" + env["DBUS_SESSION_BUS_ADDRESS"], "call",
             DISPLAY_DEST, "/org/gnome/Shell", "org.gnome.Shell", "ShowOSD",
             "a{sv}", "2", "icon-name", "s", "system-lock-screen-symbolic",
             "label", "s", "解锁后打开电源菜单"], timeout=2, check=True)
    except (OSError, subprocess.SubprocessError) as exc:
        log(f"unlock prompt failed: {exc}")


def short_press():
    global menu_after_unlock_until
    menu_after_unlock_until = 0.0
    if menu_running():
        close_menu()
        return
    is_off = dpms_state() == "Off" if USE_DPMS else display_off
    if is_off:
        log("wake")
        display_on(True)
    else:
        display_off_now()


def long_press():
    global swallow_until, menu_after_unlock_until
    swallow_until = 0.0
    if not display_on(True):
        return
    if GRAB_POWER_KEY and screen_locked() is not False:
        menu_after_unlock_until = time.monotonic() + 30
        log("power menu waiting for unlock")
        prompt_unlock()
        return
    show_menu()


def read_events(fd):
    try:
        data = os.read(fd, 24 * 128)
    except BlockingIOError:
        return []
    except OSError as exc:
        log(f"read error: {exc}")
        return []
    events = []
    for off in range(0, len(data) - 23, 24):
        _sec, _usec, typ, code, val = struct.unpack_from("<qqHHi", data, off)
        events.append((typ, code, val))
    return events


def main():
    global touch_fd, swallow_until, menu_after_unlock_until

    pwr_path = find_event("pmic_pwrkey")
    touch_path = find_event("Goodix Berlin Capacitive TouchScreen")
    if not pwr_path:
        log("pmic_pwrkey event device not found")
        return 1
    if not touch_path:
        log("touchscreen event device not found")
    try:
        pwr_fd = os.open(pwr_path, os.O_RDONLY | os.O_NONBLOCK)
        if USE_DPMS:
            for name, expected in (("early_power_test", "Y"), ("init_mode", "0")):
                with open(os.path.join(PANEL_PARAMS, name)) as f:
                    if f.read().strip() != expected:
                        raise OSError(f"DPMS requires panel parameter {name}={expected}")
        if GRAB_POWER_KEY:
            fcntl.ioctl(pwr_fd, EVIOCGRAB, 1)
            log("power key exclusively handled by m2181-powerkey")
    except OSError as exc:
        log(f"open {pwr_path}: {exc}")
        return 1
    if touch_path:
        try:
            touch_fd = os.open(touch_path, os.O_RDONLY | os.O_NONBLOCK)
        except OSError as exc:
            log(f"open {touch_path}: {exc}")
            touch_fd = None

    log(f"power key {pwr_path}, touch {touch_path}")

    pending = []
    wake_r, wake_w = os.pipe()
    os.set_blocking(wake_r, False)
    os.set_blocking(wake_w, False)
    signal.set_wakeup_fd(wake_w)
    signal.signal(signal.SIGUSR1, lambda *_: pending.append("short"))
    signal.signal(signal.SIGUSR2, lambda *_: pending.append("long"))

    fds = [pwr_fd, wake_r]
    if touch_fd is not None:
        fds.append(touch_fd)

    press_at = None
    long_done = False
    swallow = False
    swallow_until = 0.0
    next_lock_check = 0.0

    try:
        while True:
            now = time.monotonic()
            timeout = 0.5
            if press_at is not None and not long_done:
                timeout = min(timeout, max(0.0, press_at + LONG_PRESS - now))
            if swallow:
                timeout = min(timeout, max(0.0, swallow_until - now))
            try:
                ready, _, _ = select.select(fds, [], [], timeout)
            except InterruptedError:
                ready = []

            if wake_r in ready:
                try:
                    os.read(wake_r, 4096)
                except OSError:
                    pass
            while pending:
                action = pending.pop(0)
                if action == "short":
                    short_press()
                elif action == "long":
                    long_press()

            for fd in ready:
                if fd == pwr_fd:
                    for typ, code, val in read_events(pwr_fd):
                        if typ != EV_KEY or code != KEY_POWER:
                            continue
                        if val == 1:
                            press_at = time.monotonic()
                            long_done = False
                        elif val == 0 and press_at is not None:
                            press_at = None
                            if not long_done:
                                short_press()
                            long_done = False
                elif fd == touch_fd:
                    # While blanked the device is grabbed; drain and discard
                    # mostly-noise events so they cannot wake the screen.
                    read_events(touch_fd)

            now = time.monotonic()
            if press_at is not None and not long_done and now - press_at >= LONG_PRESS:
                long_done = True
                long_press()
            if now >= menu_after_unlock_until:
                menu_after_unlock_until = 0.0
            elif now >= next_lock_check:
                next_lock_check = now + 1.0
                if dpms_state() == "On" and screen_locked() is False:
                    menu_after_unlock_until = 0.0
                    show_menu()
            if swallow and now >= swallow_until:
                ungrab_touch()
                swallow = False
    finally:
        if display_off:
            display_on(True)
        ungrab_touch()
        os.close(pwr_fd)
        if touch_fd is not None:
            os.close(touch_fd)


if __name__ == "__main__":
    sys.exit(main())

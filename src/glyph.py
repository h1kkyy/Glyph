import tkinter as tk
from tkinter import ttk, messagebox
import math
import itertools
import json
import re
import tempfile
from pathlib import Path
import os
import ctypes
import ctypes.wintypes
import queue
import subprocess
import threading
import time
import sys
import winreg
from uuid import UUID
from glyph_i18n import translate
APP_DIR=os.path.dirname(os.path.abspath(__file__))
ICON_PATH = Path(APP_DIR) / "glyph.ico"
for dependency_dir in (os.path.join(APP_DIR,"vendor"),os.path.join(APP_DIR,"work","vendor")):
    if os.path.isdir(dependency_dir):sys.path.insert(0,dependency_dir)
import pystray
from PIL import Image, ImageDraw, ImageTk

BG = "#101416"
PANEL = "#191f22"
HERO = "#1c2726"
CARD = "#222a2e"
HOVER = "#303c40"
BORDER = "#344045"
TEXT = "#f0f4f2"
MUTED = "#a9b7b9"
ACCENT = "#d7f99c"
ACCENT_DIM = "#2b392b"
BOUND_TEXT = "#bdcfac"
DANGER = "#38282e"
DANGER_TEXT = "#ffd4dc"
DANGER_ACTIVE = "#673542"
FLOAT_ERROR = "#ffb5bc"
TRANSPARENT_KEY = "#010203"
DEFAULT_THEME = "green"
MAX_CUSTOM_COLORS = 6
THEME_CHOICES = {
    DEFAULT_THEME: ("Зелёный", "#a8e9c6", "#101c17"),
    "purple": ("Фиолетовый", "#cdb6ff", "#1a1328"),
    "blue": ("Голубой", "#a4dbff", "#101c30"),
    "amber": ("Янтарный", "#ffcb82", "#21180e"),
}
VK_MEDIA_PLAY_PAUSE, VK_VOLUME_MUTE = 0xB3, 0xAD
VK_MEDIA_NEXT_TRACK, VK_MEDIA_PREV_TRACK = 0xB0, 0xB1
KEYEVENTF_KEYUP = 0x0002
DIRECTIONS = {
    "Влево": (-1, 0), "Вправо": (1, 0), "Вверх": (0, -1), "Вниз": (0, 1),
    "Влево вверх": (-1, -1), "Влево вниз": (-1, 1),
    "Вправо вверх": (1, -1), "Вправо вниз": (1, 1),
}
ORIGINAL_FIGURES = ("Круг", "Треугольник", "Квадрат", "Галочка")
NEW_FIGURES = ("Сердце", "Буква Z", "Песочные часы")
FIGURES = (*DIRECTIONS, *ORIGINAL_FIGURES, *NEW_FIGURES)
MATCH_THRESHOLD = .37
NEW_FIGURE_MARGIN = .08
ACTIONS = ["Воспроизведение / пауза", "Включить / выключить звук", "Следующее", "Предыдущее"]
MODIFIER_KEYS = {"Ctrl": 0x11, "Alt": 0xA4, "Shift": 0x10}
MODIFIER_COMBINATIONS = {
    " + ".join(keys): tuple(MODIFIER_KEYS[key] for key in keys)
    for count in range(1, len(MODIFIER_KEYS) + 1)
    for keys in itertools.combinations(MODIFIER_KEYS, count)
}
EXTRA_KEYS = {key: ord(key) for key in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"}
EXTRA_KEYS.update({f"F{i}": 0x6F + i for i in range(1, 13)})
DEFAULT_MODIFIERS = "Ctrl + Alt"
SIDE_BUTTONS = {1: "Mouse 4 (Назад)", 2: "Mouse 5 (Вперёд)"}
SYSTEM_TARGETS = {
    "Открыть Мой компьютер": "::{20D04FE0-3AEA-1069-A2D8-08002B30309D}",
    "Параметры Windows": "ms-settings:",
    "Параметры экрана": "ms-settings:display",
    "Параметры звука": "ms-settings:sound",
    "Сеть и Интернет": "ms-settings:network-status",
    "Установленные приложения": "ms-settings:appsfeatures",
    "Редактор реестра": r"%SystemRoot%\regedit.exe",
    "Диспетчер задач": r"%SystemRoot%\System32\Taskmgr.exe",
    "Панель управления": r"%SystemRoot%\System32\control.exe",
    "Диспетчер устройств": r"%SystemRoot%\System32\devmgmt.msc",
    "Управление дисками": r"%SystemRoot%\System32\diskmgmt.msc",
    "Просмотр событий": r"%SystemRoot%\System32\eventvwr.msc",
    "Службы Windows": r"%SystemRoot%\System32\services.msc",
}
MINIMIZE_ALL_ACTION = "Свернуть все окна"
SYSTEM_ACTIONS = (*SYSTEM_TARGETS, MINIMIZE_ALL_ACTION)
CLOSE_WINDOW_ACTION = "Закрыть текущее окно"


class MouseHookData(ctypes.Structure):
    _fields_ = [
        ("point", ctypes.wintypes.POINT),
        ("mouse_data", ctypes.wintypes.DWORD),
        ("flags", ctypes.wintypes.DWORD),
        ("time", ctypes.wintypes.DWORD),
        ("extra_info", ctypes.c_size_t),
    ]


def mix_color(base, tint, fraction):
    channels = zip(bytes.fromhex(base[1:]), bytes.fromhex(tint[1:]))
    return "#" + "".join(f"{round(a + (b - a) * fraction):02x}" for a, b in channels)


def build_theme(accent, background):
    def surface(tint):
        return mix_color(background, accent, tint)

    return {
        "accent": accent,
        "accentHover": mix_color(accent, "#ffffff", .33),
        "onAccent": background,
        "ink": mix_color(accent, "#ffffff", .82),
        "muted": surface(.73),
        "disabled": surface(.53),
        "softInk": mix_color(accent, "#ffffff", .36),
        "background": background,
        "bar": surface(.065),
        "panel": surface(.105),
        "card": surface(.155),
        "input": surface(.058),
        "hover": surface(.195),
        "line": surface(.235),
        "scroll": surface(.40),
        "selection": surface(.20),
        "selectionHover": surface(.28),
        "selectionLine": surface(.37),
        "focusLine": surface(.68),
        "heroStart": surface(.21),
        "heroEnd": surface(.10),
        "rings": surface(.34),
    }
THEME_COLORS = {
    key: build_theme(accent, background)
    for key, (_, accent, background) in THEME_CHOICES.items()
}


def custom_theme(color):
    # Brighten dark hues before tinting the UI, keeping the raw RGB swatch intact.
    rgb = bytes.fromhex(color[1:])
    peak = max(rgb)
    if 0 < peak < 200:
        gain = min(200 / peak, 6)
        color = "#" + "".join(f"{round(channel * gain):02x}" for channel in rgb)
    red, green, blue = bytes.fromhex(color[1:])
    brightness = (.2126 * red + .7152 * green + .0722 * blue) / 255
    if brightness < .65:
        accent = mix_color(color, "#ffffff", (.65 - brightness) / (1 - brightness))
    else:
        accent = color
    theme = build_theme(accent, mix_color("#101014", color, .075))
    theme["muted"] = mix_color(theme["muted"], "#ffffff", .22)
    return theme


class MonitorInfo(ctypes.Structure):
    _fields_ = [
        ("size", ctypes.wintypes.DWORD),
        ("screen", ctypes.wintypes.RECT),
        ("work", ctypes.wintypes.RECT),
        ("flags", ctypes.wintypes.DWORD),
    ]


def cursor_work_area():
    user = ctypes.windll.user32
    point = ctypes.wintypes.POINT()
    if not user.GetCursorPos(ctypes.byref(point)):
        return None
    user.MonitorFromPoint.argtypes = [ctypes.wintypes.POINT, ctypes.wintypes.DWORD]
    user.MonitorFromPoint.restype = ctypes.wintypes.HMONITOR
    user.GetMonitorInfoW.argtypes = [ctypes.wintypes.HMONITOR, ctypes.POINTER(MonitorInfo)]
    monitor = user.MonitorFromPoint(point, 2)  # MONITOR_DEFAULTTONEAREST
    info = MonitorInfo(size=ctypes.sizeof(MonitorInfo))
    return info.work if user.GetMonitorInfoW(monitor, ctypes.byref(info)) else None


def profile_dir():
    return Path(os.environ.get("APPDATA") or Path.home()) / "Glyph"


def acquire_instance_mutex():
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.wintypes.BOOL, ctypes.c_wchar_p]
    kernel.CreateMutexW.restype = ctypes.wintypes.HANDLE
    kernel.CloseHandle.argtypes = [ctypes.wintypes.HANDLE]
    handle = kernel.CreateMutexW(None, False, r"Local\Glyph.SingleInstance")
    error = ctypes.get_last_error()
    if not handle:
        raise ctypes.WinError(error)
    if error == 183:  # ERROR_ALREADY_EXISTS
        kernel.CloseHandle(handle)
        handle = None
    return kernel, handle


def create_quit_event(kernel):
    """Request a normal shutdown, including when the window is in the tray."""
    kernel.CreateEventW.argtypes = [ctypes.c_void_p, ctypes.wintypes.BOOL, ctypes.wintypes.BOOL, ctypes.c_wchar_p]
    kernel.CreateEventW.restype = ctypes.wintypes.HANDLE
    kernel.SetEvent.argtypes = [ctypes.wintypes.HANDLE]
    kernel.WaitForSingleObject.argtypes = [ctypes.wintypes.HANDLE, ctypes.wintypes.DWORD]
    event = kernel.CreateEventW(None, False, False, r"Local\Glyph.QuitForReset")
    if not event:
        raise ctypes.WinError(ctypes.get_last_error())
    return event


def wait_for_shutdown(kernel):
    event = create_quit_event(kernel)
    try:
        if not kernel.SetEvent(event):
            raise ctypes.WinError(ctypes.get_last_error())
        for _ in range(100):
            time.sleep(.05)
            _, instance = acquire_instance_mutex()
            if instance:
                return instance
        raise TimeoutError("Закройте Glyph и повторите сброс.\nClose Glyph and try again.")
    finally:
        kernel.CloseHandle(event)


def resample(points, count=64):
    if len(points)<2:return []
    pts=[points[0]]
    for q in points[1:]:
        if math.dist(pts[-1],q)>0.5:pts.append(q)
    lengths=[0.0]
    for x,y in zip(pts,pts[1:]):lengths.append(lengths[-1]+math.dist(x,y))
    total=lengths[-1]
    if total<1:return []
    out=[]; j=1
    for k in range(count):
        d=total*k/(count-1)
        while j<len(lengths)-1 and lengths[j]<d:j+=1
        span=lengths[j]-lengths[j-1]; t=0 if span==0 else (d-lengths[j-1])/span
        out.append((pts[j-1][0]+t*(pts[j][0]-pts[j-1][0]),pts[j-1][1]+t*(pts[j][1]-pts[j-1][1])))
    return out


def template_points(name):
    if name in DIRECTIONS:
        return [(0, 0), DIRECTIONS[name]]
    if name=="Круг":return [(math.cos(2*math.pi*i/160),math.sin(2*math.pi*i/160)) for i in range(161)]
    if name=="Квадрат":return [(-1,-1),(1,-1),(1,1),(-1,1),(-1,-1)]
    if name=="Треугольник":return [(0,-1),(.866,.5),(-.866,.5),(0,-1)]
    if name=="Ромб":return [(0,-1),(1,0),(0,1),(-1,0),(0,-1)]
    if name=="Буква Z":return [(-1,-1),(1,-1),(-1,1),(1,1)]
    if name=="Галочка":return [(-1,0),(-.2,.8),(1,-1)]
    if name == "Песочные часы":
        return [(-.72, -1), (.72, -1), (-.72, 1), (.72, 1), (-.72, -1)]
    # Heart outline sampled around a smooth, single-stroke contour.
    return [((16*math.sin(2*math.pi*i/120)**3)/18, -(13*math.cos(2*math.pi*i/120)-5*math.cos(4*math.pi*i/120)-2*math.cos(6*math.pi*i/120)-math.cos(8*math.pi*i/120))/18) for i in range(121)]

CLOSED_FIGURES = ("Круг", "Треугольник", "Квадрат", "Сердце", "Песочные часы")


def figure_names(custom_figures):
    return [*(name for name in FIGURES if name not in custom_figures), *custom_figures]


def preview_points(name, custom_figures):
    if name in custom_figures:
        return custom_figures[name]
    if name not in DIRECTIONS:
        return template_points(name)
    # The arrowhead belongs only to the preview. Users draw a single line.
    dx, dy = DIRECTIONS[name]
    scale = math.hypot(dx, dy)
    x, y = dx / scale, dy / scale
    return [(0, 0), (x, y), (.70*x + .30*y, .70*y - .30*x),
            (x, y), (.70*x - .30*y, .70*y + .30*x)]


def dimensions(points):
    if not points:
        return 0, 0
    xs, ys = zip(*points)
    diagonal = math.hypot(max(xs) - min(xs), max(ys) - min(ys))
    return diagonal, math.dist(points[0], points[-1])


def normalized_trace(points, closed):
    path = [*points, points[0]] if closed else points
    samples = resample(path, 49 if closed else 48)
    if closed:
        samples = samples[:-1]
    if not samples:
        return []
    trace = [complex(x, y) for x, y in samples]
    center = sum(trace) / len(trace)
    trace = [z - center for z in trace]
    # Correct moderate stretching on closed shapes, in their own principal axes.
    power = sum(abs(z) ** 2 for z in trace)
    if power < 1:
        return []
    if closed:
        moment = sum(z * z for z in trace)
        spread = min(.98, abs(moment) / power)
        stretch = min(1.6, ((1 + spread) / (1 - spread)) ** .40)
        axis = complex(math.cos(-math.atan2(moment.imag, moment.real) / 2),
                       math.sin(-math.atan2(moment.imag, moment.real) / 2))
        aligned = [z * axis for z in trace]
        trace = [complex(z.real, z.imag * stretch) * axis.conjugate() for z in aligned]
    radius = math.sqrt(sum(abs(z) ** 2 for z in trace) / len(trace))
    return [z / radius for z in trace]


def trace_error(trace, template, closed, directional=False):
    # Closed outlines may start anywhere. Open custom strokes also encode
    # direction, so separate left/right and up/down swipes can be assigned.
    n = len(trace)
    if not n or len(template) != n:
        return float("inf")
    best = -n
    for sequence in ((template,) if directional else (template, template[::-1])):
        doubled = sequence + sequence
        for offset in (range(n) if closed else (0,)):
            corr = sum(a * b for a, b in zip(trace, doubled[offset:offset+n]))
            if directional:
                # Allow up to 25 degrees of freehand rotation.
                angle = max(0, abs(math.atan2(corr.imag, corr.real)) - math.radians(25))
                match = abs(corr) * math.cos(angle)
            else:
                match = abs(corr)
            best = max(best, match)
    return math.sqrt(max(0, 2 - 2 * best / n))


def make_template(points, closed, directional=False):
    return closed, directional, normalized_trace(points, closed)


BUILTIN_TEMPLATES = {
    name: make_template([(100*x, 100*y) for x, y in template_points(name)], name in CLOSED_FIGURES)
    for name in FIGURES if name not in DIRECTIONS
}


def line_direction(trace):
    if not trace:
        return None
    start = trace[0]
    vector = trace[-1] - start
    if not vector:
        return None
    # Compare equally spaced samples with a straight stroke in drawing order.
    # This rejects turns and backtracking even if the endpoints line up.
    for index, point in enumerate(trace):
        if abs((point - start) / vector - index / (len(trace) - 1)) > .10:
            return None

    def projection(name):
        dx, dy = DIRECTIONS[name]
        return (dx * vector.real + dy * vector.imag) / math.hypot(dx, dy)

    return max(DIRECTIONS, key=projection)


def match_gesture(points, custom_templates, *, prefer_existing=False):
    diagonal, gap = dimensions(points)
    if len(points) < 2 or diagonal < 12:
        return None, float("inf")
    gap_ratio = gap / diagonal
    traces = {}
    if gap_ratio > .8:
        trace = normalized_trace(points, False)
        direction = line_direction(trace)
        if direction:
            return direction, 0.0
        traces[False] = [z.conjugate() for z in trace]
    existing = (float("inf"), None)
    added = (float("inf"), None)
    templates = {**BUILTIN_TEMPLATES, **custom_templates}
    for name, (closed, directional, template) in templates.items():
        if closed and gap_ratio > .55:
            continue
        if closed not in traces:
            traces[closed] = [z.conjugate() for z in normalized_trace(points, closed)]
        error = trace_error(traces[closed], template, closed, directional)
        if closed:
            error += max(0, gap_ratio - .28) * .18
        if name in NEW_FIGURES and name not in custom_templates:
            if error < added[0]:
                added = error, name
        elif error < existing[0]:
            existing = error, name
    best = min(existing, added, key=lambda match: match[0])
    if prefer_existing and existing[0] < MATCH_THRESHOLD:
        # A new template must beat a known contour clearly. Custom profiles keep their own gesture.
        if existing[1] in custom_templates or added[0] + NEW_FIGURE_MARGIN >= existing[0]:
            best = existing
    return best[1], best[0]


def classify(points, enabled, custom_templates=None):
    if not enabled:
        return None
    figure, error = match_gesture(points, custom_templates or {}, prefer_existing=True)
    if figure in DIRECTIONS and figure not in enabled and custom_templates:
        # A profile saved before directional cards may already bind this stroke.
        for name, (_, directional, trace) in custom_templates.items():
            if directional and name in enabled and line_direction(trace) == figure:
                return name
    # Rank every figure first. An unassigned triangle cannot trigger a circle.
    return figure if figure in enabled and error < MATCH_THRESHOLD else None


APPS_FOLDER = "shell:AppsFolder\\"


def program_key(target):
    return os.path.normcase(os.path.normpath(target))


class WtsProcess(ctypes.Structure):
    _fields_ = [
        ("session", ctypes.wintypes.DWORD),
        ("pid", ctypes.wintypes.DWORD),
        ("name", ctypes.wintypes.LPWSTR),
        ("sid", ctypes.c_void_p),
    ]


def tray_executables():
    # Windows keeps old tray entries too. Use these only as hints for live processes.
    names = {"steam.exe"}
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\NotifyIconSettings") as root:
            for index in range(winreg.QueryInfoKey(root)[0]):
                try:
                    with winreg.OpenKey(root, winreg.EnumKey(root, index)) as entry:
                        path, _ = winreg.QueryValueEx(entry, "ExecutablePath")
                except OSError:
                    continue
                if isinstance(path, str) and path.lower().endswith(".exe"):
                    # The directory may be a Windows known-folder GUID.
                    names.add(os.path.basename(path).lower())
    except OSError:
        pass
    return names


def background_process_ids(names):
    wt = ctypes.wintypes
    session = wt.DWORD()
    if not ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(session)):
        return []
    wts = ctypes.windll.wtsapi32
    processes = ctypes.POINTER(WtsProcess)()
    count = wt.DWORD()
    if not wts.WTSEnumerateProcessesW(None, 0, 1, ctypes.byref(processes), ctypes.byref(count)):
        return []
    try:
        return [entry.pid for entry in processes[:count.value]
                if entry.session == session.value and (entry.name or "").lower() in names]
    finally:
        wts.WTSFreeMemory(processes)


def steam_client_path(path):
    # The library window can belong to Steam's embedded browser.
    if os.path.basename(path).lower() == "steamwebhelper.exe":
        for folder in Path(path).parents:
            if folder.name.lower() == "bin":
                client = folder.parent / "steam.exe"
                if client.is_file():
                    return str(client)
    return path


def program_windows(*, picker=False, known_targets=()):
    """Return launch targets with a visible window, or None for background apps in the picker."""
    user = ctypes.windll.user32
    kernel = ctypes.windll.kernel32
    wt = ctypes.wintypes
    callback_type = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    user.EnumWindows.argtypes = [callback_type, wt.LPARAM]
    user.IsWindowVisible.argtypes = [wt.HWND]
    user.GetWindowTextLengthW.argtypes = [wt.HWND]
    user.GetWindowThreadProcessId.argtypes = [wt.HWND, wt.LPDWORD]
    user.FindWindowExW.argtypes = [wt.HWND, wt.HWND, wt.LPCWSTR, wt.LPCWSTR]
    user.FindWindowExW.restype = wt.HWND
    user.GetShellWindow.restype = wt.HWND
    user.GetWindowLongW.argtypes = [wt.HWND, ctypes.c_int]
    get_attribute = ctypes.windll.dwmapi.DwmGetWindowAttribute
    get_attribute.argtypes = [wt.HWND, wt.DWORD, ctypes.c_void_p, wt.DWORD]
    kernel.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
    kernel.OpenProcess.restype = wt.HANDLE
    kernel.CloseHandle.argtypes = [wt.HANDLE]
    kernel.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, wt.LPDWORD]
    get_app_id = getattr(kernel, "GetApplicationUserModelId", None)
    if get_app_id:
        get_app_id.argtypes = [wt.HANDLE, wt.LPDWORD, wt.LPWSTR]
    processes = {}
    buffer = ctypes.create_unicode_buffer(32768)
    desktop = user.GetShellWindow()
    windows = []
    hidden = set()

    def process_info(pid):
        if not pid or pid == os.getpid():
            return None
        if pid in processes:
            return processes[pid]
        processes[pid] = None
        handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return None
        try:
            size = wt.DWORD(len(buffer))
            if not kernel.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
                return None
            path = target = steam_client_path(buffer.value)
            # Store apps use an activation ID that survives a package version change.
            size.value = len(buffer)
            if get_app_id and get_app_id(handle, ctypes.byref(size), buffer) == 0 and buffer.value:
                target = APPS_FOLDER + buffer.value
            processes[pid] = (path, target)
            return processes[pid]
        finally:
            kernel.CloseHandle(handle)

    def window_info(hwnd):
        pid = wt.DWORD()
        user.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        return process_info(pid.value)

    def visit(hwnd, _):
        if hwnd == desktop:
            return True
        visible = user.IsWindowVisible(hwnd)
        if not visible:
            if not picker:
                return True
            # Some tray apps hide their main window and have no registered tray entry.
            style = user.GetWindowLongW(hwnd, -16)
            if style & 0x00C80000 != 0x00C80000:  # WS_CAPTION | WS_SYSMENU
                return True
        info = window_info(hwnd)
        if not info or not user.GetWindowTextLengthW(hwnd):
            return True
        if picker:
            if user.GetWindowLongW(hwnd, -20) & 0x80:  # WS_EX_TOOLWINDOW
                return True
            if not visible:
                hidden.add(info)
                return True
            cloaked = wt.DWORD()
            get_attribute(hwnd, 14, ctypes.byref(cloaked), ctypes.sizeof(cloaked))  # DWMWA_CLOAKED
            if cloaked.value:
                return True
        if os.path.basename(info[0]).lower() == "applicationframehost.exe":
            # The frame belongs to Windows. Its child belongs to the actual app.
            child = user.FindWindowExW(hwnd, None, "Windows.UI.Core.CoreWindow", None)
            info = window_info(child) if child else None
        if info:
            windows.append((hwnd, *info))
        return True

    user.EnumWindows(callback_type(visit), 0)
    if picker:
        names = tray_executables()
        names.update(os.path.basename(path).lower() for path in known_targets)
        for pid in background_process_ids(names):
            info = process_info(pid)
            if info:
                hidden.add(info)
        active = {program_key(target) for _, _, target in windows}
        system = Path(os.environ["SystemRoot"])
        system_dirs = (system / "System32", system / "SysWOW64", system / "SystemApps")
        for path, target in hidden:
            if program_key(target) in active or program_key(path) == program_key(sys.executable):
                continue
            if any(Path(path).is_relative_to(folder) for folder in system_dirs):
                continue
            if os.path.basename(path).lower() not in ("explorer.exe", "steamwebhelper.exe"):
                windows.append((None, path, target))
    return windows


def find_program_window(path_key):
    user = ctypes.windll.user32
    user.GetForegroundWindow.restype = ctypes.wintypes.HWND
    foreground = user.GetForegroundWindow()
    first = None
    for hwnd, path, target in program_windows():
        if program_key(path) == path_key or (path != target and program_key(target) == path_key):
            if hwnd == foreground:
                return hwnd
            if first is None:
                first = hwnd
    return first


def activate_program_window(hwnd):
    user = ctypes.windll.user32
    wt = ctypes.wintypes
    user.IsIconic.argtypes = [wt.HWND]
    user.ShowWindowAsync.argtypes = [wt.HWND, ctypes.c_int]
    user.SetForegroundWindow.argtypes = [wt.HWND]
    user.GetForegroundWindow.restype = wt.HWND
    if user.IsIconic(hwnd):
        user.ShowWindowAsync(hwnd, 9)  # SW_RESTORE
    if user.GetForegroundWindow() != hwnd:
        user.SetForegroundWindow(hwnd)


def minimize_all_windows():
    # Shell.Application implements IShellDispatch on the desktop shell.
    clsid_shell = UUID("13709620-c279-11ce-a49e-444553540000").bytes_le
    iid_shell_dispatch = UUID("d8f015c0-c278-11ce-a49e-444553540000").bytes_le
    ole32 = ctypes.windll.ole32
    ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, ctypes.wintypes.DWORD]
    ole32.CoInitializeEx.restype = ctypes.c_long
    initialization = ole32.CoInitializeEx(None, 2)  # COINIT_APARTMENTTHREADED
    if initialization < 0 and initialization != -2147417850:  # RPC_E_CHANGED_MODE
        raise ctypes.WinError(initialization)

    try:
        shell = ctypes.c_void_p()
        create = ctypes.OleDLL("ole32").CoCreateInstance
        create.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.wintypes.DWORD,
                           ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
        create(clsid_shell, None, 1, iid_shell_dispatch, ctypes.byref(shell))  # CLSCTX_INPROC_SERVER
        methods = ctypes.cast(shell, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        release = ctypes.WINFUNCTYPE(ctypes.wintypes.ULONG, ctypes.c_void_p)(methods[2])
        try:
            # IShellDispatch::MinimizeAll follows Explore in the published interface.
            minimize = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p)(methods[14])
            result = minimize(shell)
            if result < 0:
                raise ctypes.WinError(result)
        finally:
            release(shell)
    finally:
        if initialization >= 0:
            ole32.CoUninitialize()


def send_media_key(vk):
    ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
    ctypes.windll.user32.keybd_event(vk, 0, KEYEVENTF_KEYUP, 0)




def ui_button(parent, text, command, *, bg=CARD, fg=TEXT, hover=HOVER, **options):
    options.setdefault("font", ("Segoe UI", 10, "bold"))
    return tk.Button(
        parent, text=text, command=command, bg=bg, fg=fg, activebackground=hover,
        activeforeground=TEXT, relief="flat", bd=0, highlightthickness=1,
        highlightbackground=bg, highlightcolor=ACCENT, cursor="hand2", **options,
    )


def gesture_outline(points, center_x, center_y, size):
    left = min(x for x, _ in points)
    right = max(x for x, _ in points)
    top = min(y for _, y in points)
    bottom = max(y for _, y in points)
    scale = size / max(right - left, bottom - top)
    return [
        (center_x + (x - (left + right) / 2) * scale,
         center_y + (y - (top + bottom) / 2) * scale)
        for x, y in points
    ]


def gesture_icon(points, color, background=None):
    image = Image.new("RGBA", (176, 176), background)
    draw = ImageDraw.Draw(image)
    points = gesture_outline(points, 88, 88, 116)
    draw.line(points, fill=color, width=9, joint="curve")
    for x, y in (points[0], points[-1]):
        draw.ellipse((x - 5, y - 5, x + 5, y + 5), fill=color)
    return ImageTk.PhotoImage(image.resize((44, 44), Image.Resampling.LANCZOS))


def rounded_panel(canvas, x0, y0, x1, y1, radius, **options):
    corners = ((x1-radius, y0+radius, -90), (x1-radius, y1-radius, 0),
               (x0+radius, y1-radius, 90), (x0+radius, y0+radius, 180))
    coords = []
    for x, y, start in corners:
        for step in range(9):
            angle = math.radians(start + step * 90 / 8)
            coords.extend((x + radius * math.cos(angle), y + radius * math.sin(angle)))
    return canvas.create_polygon(coords, **options)


class GestureOverlay:
    STENCIL_WIDTH = 226

    def __init__(self, root):
        self.root = root
        self.window = None
        self.canvas = None
        self.hwnd = None
        self.visible = False
        self.stroke = None
        self.count = 0
        self.stencil_position = (0, 0)
        self.stencil_preview = None
        self.user = ctypes.windll.user32
        self.user.GetAncestor.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        self.user.GetAncestor.restype = ctypes.c_void_p
        self.user.SetWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p,
                                          ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                          ctypes.c_int, ctypes.c_uint]
        self.user.RedrawWindow.argtypes = [ctypes.c_void_p, ctypes.c_void_p,
                                           ctypes.c_void_p, ctypes.c_uint]
        self.user.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
        self.user.GetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int]
        self.user.SetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_long]

    def create_window(self):
        self.window = tk.Toplevel(self.root)
        self.window.withdraw()
        self.window.attributes("-alpha", 0)
        self.window.overrideredirect(True)
        self.window.attributes("-transparentcolor", TRANSPARENT_KEY)
        self.window.configure(bg=TRANSPARENT_KEY)
        self.canvas = tk.Canvas(self.window, bg=TRANSPARENT_KEY, bd=0, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.window.geometry("1x1+0+0")
        self.window.update_idletasks()
        self.window.deiconify()
        self.window.update_idletasks()
        self.hwnd = self.user.GetAncestor(self.window.winfo_id(), 2)
        self.user.ShowWindow(self.hwnd, 0)
        get_style = self.user.GetWindowLongW
        set_style = self.user.SetWindowLongW
        # Mouse pass-through, no activation, and no separate taskbar entry.
        set_style(self.hwnd, -20, get_style(self.hwnd, -20) | 0x80000 | 0x20 | 0x08000000 | 0x80)

    def position_window(self, app):
        user = self.user
        self.x, self.y = (user.GetSystemMetrics(i) for i in (76, 77))
        width, height = (user.GetSystemMetrics(i) for i in (78, 79))
        self.window.geometry(f"{width}x{height}+0+0")
        self.window.update_idletasks()
        user.SetWindowPos(self.hwnd, ctypes.c_void_p(-1), self.x, self.y, width, height, 0x10 | 0x40)
        if app.show_stencil.get():
            work = cursor_work_area()
            right, top = (work.right - self.x, work.top - self.y) if work is not None else (width, 0)
            self.stencil_position = (right - self.STENCIL_WIDTH - 16, top + 16)

    def update_stencil(self, app):
        names = figure_names(app.custom_figures)
        name = app.stencil_name.get()
        preview = (name, names.index(name), len(names), app.theme_name, app.language) if app.show_stencil.get() else None
        if preview == self.stencil_preview:
            return
        self.canvas.delete("stencil")
        self.stencil_preview = preview
        if preview is None:
            return
        _, index, count, theme_name, _ = preview
        theme = app.themes[theme_name]
        pts = preview_points(name, app.custom_figures)
        x, y = self.stencil_position
        right = x + self.STENCIL_WIDTH
        center = (x + right) / 2
        canvas = self.canvas
        rounded_panel(canvas, x, y, right, y+176, 15, fill=theme["panel"], outline=theme["line"], tags="stencil")
        canvas.create_text(x+14, y+20, text=app.tr("Трафарет"), anchor="w", fill=theme["ink"],
                           font=("Segoe UI", 10, "bold"), tags="stencil")
        canvas.create_text(right-14, y+20, text=f"{index + 1} / {count}", anchor="e",
                           fill=theme["muted"], font=("Segoe UI", 9), tags="stencil")
        rounded_panel(canvas, x+12, y+37, right-12, y+122, 11,
                      fill=theme["card"], outline=theme["line"], tags="stencil")
        canvas.create_line(*[v for p in gesture_outline(pts, center, y+79, 57) for v in p],
                           fill=theme["accent"], width=3, capstyle="round", joinstyle="round", tags="stencil")
        for key_x, arrow in ((x+13, "←"), (right-39, "→")):
            rounded_panel(canvas, key_x, y+136, key_x+26, y+162, 7,
                          fill=theme["selection"], outline=theme["selectionLine"], tags="stencil")
            canvas.create_text(key_x+13, y+149, text=arrow, fill=theme["accent"],
                               font=("Segoe UI", 11), tags="stencil")
        canvas.create_text(center, y+149, text=app.figure_label(name), fill=theme["ink"], width=self.STENCIL_WIDTH-90,
                           font=("Segoe UI", 9, "bold"), justify="center", tags="stencil")
        canvas.tag_lower("stencil")

    def update(self, app):
        points = app.global_points if app.show_trace.get() and app.global_drawing else None
        if app.figure_editor is not None or (
            not app.show_stencil.get() and (points is None or len(points) < 2)
        ):
            self.hide()
            return
        if self.count > 1 and points is not self.stroke:
            self.hide()
        opening = not self.visible
        if opening:
            self.create_window()
            self.position_window(app)
        self.update_stencil(app)
        if points is not self.stroke:
            self.stroke, self.count = points, 0
        if points is not None and len(points) > max(1, self.count):
            # Paint only new segments once per UI tick, outside the mouse hook.
            coords = []
            for x, y in points[max(0, self.count-1):]:
                coords.extend((x-self.x, y-self.y))
            self.canvas.create_line(*coords, fill=app.themes[app.theme_name]["accent"], width=3, capstyle="round",
                                    joinstyle="round", tags="trace")
            self.count = len(points)
        if opening:
            # Keep the new window transparent through the first paint.
            redraw_flags = 0x0001 | 0x0004 | 0x0080 | 0x0100  # INVALIDATE, ERASE, ALLCHILDREN, UPDATENOW
            self.user.RedrawWindow(self.hwnd, None, None, redraw_flags)
            self.window.update_idletasks()
            self.window.attributes("-alpha", 1)
            self.visible = True

    def hide(self):
        if self.window is not None:
            self.window.attributes("-alpha", 0)
            # A hidden layered window can show old pixels when a new trace starts.
            self.window.destroy()
            self.window = None
            self.canvas = None
            self.hwnd = None
            self.visible = False
            self.stroke, self.count = None, 0
            self.stencil_preview = None


class GestureApp:
    def __init__(self, root):
        self.root=root
        root.title("Glyph")
        root.geometry("1250x760")
        root.minsize(1100,650)
        root.configure(bg=BG)
        root.overrideredirect(True)
        self.maximized=False
        self.assignments={}; self.selected_action=None
        self.program_actions={}
        self.pending_launches = set()
        self.finished_launches = queue.SimpleQueue()
        self.stop_launches = threading.Event()
        self.latest_launch = None
        self.toast_window = None
        self.toast_timer = None
        self.global_drawing = False
        self.global_points = []
        self.drawing_button = None
        self.pressed_buttons = set()
        self.pressed_arrows = {}
        self.stencil_steps = 0
        self.completed_gestures = []
        self.hotkey_modifiers = DEFAULT_MODIFIERS
        self.hotkey_extra = ""
        self.side_buttons = set(SIDE_BUTTONS)
        self.figure_editor = None
        self.guide_window = None
        self.guide_seen = False
        self.language = None
        self.custom_figures = {}
        self.custom_templates = {}
        self.theme_name = DEFAULT_THEME
        self.profile_path = profile_dir() / "gestures.json"
        self.profile_error = None
        self.show_trace = tk.BooleanVar(root, value=True)
        self.show_stencil = tk.BooleanVar(root, value=False)
        self.notifications_enabled = tk.BooleanVar(root, value=True)
        self.stencil_name = tk.StringVar(root, value=FIGURES[0])
        self.load_profile()
        self.close_current_action = CLOSE_WINDOW_ACTION
        self.program_actions[self.close_current_action] = ("close_current", "")
        self.system_actions = SYSTEM_ACTIONS
        valid_actions = set(ACTIONS) | set(self.system_actions) | self.program_actions.keys()
        self.assignments = {name: action for name, action in self.assignments.items() if action in valid_actions}
        self.stencil_saved = self.stencil_name.get()
        self.stencils_enabled = self.show_stencil.get()
        self.update_shortcut()
        self.build_ui()
        self.overlay = GestureOverlay(root)
        if self.profile_error:
            self.status.config(text=self.tr("Не удалось загрузить профиль: {error}", error=self.profile_error), fg=DANGER_TEXT)
        self.root.update_idletasks()
        self.enable_taskbar_button()
        self.install_input_hooks()
        self.start_input_poll()
        self.start_tray()
        root.protocol("WM_DELETE_WINDOW",self.quit_app)
        if not self.guide_seen and self.profile_error is None:
            self.schedule_guide()

    def schedule_guide(self):
        self.root.after_idle(self.show_guide)

    def enable_taskbar_button(self):
        user32=ctypes.windll.user32
        user32.GetAncestor.argtypes=[ctypes.c_void_p,ctypes.c_uint]
        user32.GetAncestor.restype=ctypes.c_void_p
        hwnd=user32.GetAncestor(ctypes.c_void_p(self.root.winfo_id()),2) # GA_ROOT
        if not hwnd:hwnd=ctypes.c_void_p(self.root.winfo_id())
        get_style=user32.GetWindowLongPtrW;set_style=user32.SetWindowLongPtrW
        get_style.argtypes=[ctypes.c_void_p,ctypes.c_int];get_style.restype=ctypes.c_ssize_t
        set_style.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_ssize_t];set_style.restype=ctypes.c_ssize_t
        exstyle=get_style(hwnd,-20)
        user32.SetWindowLongPtrW(hwnd,-20,(exstyle|0x00040000)&~0x00000080)
        # Clear any owner so Explorer creates a separate taskbar button.
        user32.SetWindowLongPtrW(hwnd,-8,0) # GWL_HWNDPARENT
        user32.SetWindowPos(hwnd,None,0,0,0,0,0x0027)
        user32.ShowWindow(hwnd,0) # refresh shell taskbar registration
        user32.ShowWindow(hwnd,5)
        self.taskbar_hwnd=hwnd

    def begin_window_drag(self,event):
        self._drag_x=event.x_root-self.root.winfo_x(); self._drag_y=event.y_root-self.root.winfo_y()
    def drag_window(self,event):
        if not self.maximized:self.root.geometry(f"+{event.x_root-self._drag_x}+{event.y_root-self._drag_y}")
    def toggle_maximize(self):
        if self.maximized:
            self.root.geometry("1050x710+100+80"); self.maximized=False
        else:
            self.root.geometry(f"{self.root.winfo_screenwidth()}x{self.root.winfo_screenheight()}+0+0"); self.maximized=True

    def build_ui(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(
            "Glyph.Vertical.TScrollbar", background=BORDER, troughcolor=PANEL,
            bordercolor=PANEL, lightcolor=BORDER, darkcolor=BORDER, gripcount=0,
            arrowsize=10, arrowcolor=MUTED,
        )
        style.map("Glyph.Vertical.TScrollbar", background=[("active", HOVER)])
        style.configure(
            "Glyph.TCheckbutton", background=CARD, foreground=TEXT,
            font=("Segoe UI", 11), padding=(12, 10), indicatorbackground=BG,
            indicatorforeground=BG, bordercolor=BORDER, focuscolor=ACCENT,
        )
        style.map(
            "Glyph.TCheckbutton", background=[("active", CARD)],
            indicatorbackground=[("selected", ACCENT)],
        )

        titlebar = tk.Frame(self.root, bg=PANEL, height=56)
        titlebar.pack(fill="x")
        titlebar.pack_propagate(False)
        brand = tk.Frame(titlebar, bg=PANEL)
        brand.pack(side="left", padx=(23, 32))
        mark = tk.Canvas(brand, width=30, height=30, bg=PANEL, highlightthickness=0)
        mark.pack(side="left")
        mark.create_rectangle(1, 1, 29, 29, fill=ACCENT, outline="")
        mark.create_line(7, 16, 13, 22, 23, 9, fill=BG, width=2, capstyle="round", joinstyle="round")
        wordmark = tk.Label(brand, text="Glyph", bg=PANEL, fg=TEXT, font=("Segoe UI", 16, "bold"))
        wordmark.pack(side="left", padx=(9, 0))
        for widget in (titlebar, brand, mark, wordmark):
            widget.bind("<Button-1>", self.begin_window_drag)
            widget.bind("<B1-Motion>", self.drag_window)

        self.page_bar = tk.Frame(titlebar, bg=PANEL)
        self.page_bar.pack(side="left", fill="y", pady=9)
        controls = tk.Frame(titlebar, bg=PANEL)
        controls.pack(side="right", fill="y", padx=(0, 8))
        for text, command, active in (
            ("−", self.hide_to_tray, HOVER),
            ("□", self.toggle_maximize, HOVER),
            ("×", self.quit_app, DANGER_ACTIVE),
        ):
            ui_button(
                controls, text, command, bg=PANEL, fg=MUTED, hover=active,
                font=("Segoe UI Symbol", 12), width=4,
            ).pack(side="left", fill="y")
        tk.Frame(self.root, bg=BORDER, height=1).pack(fill="x")

        self.pages = tk.Frame(self.root, bg=BG)
        self.pages.pack(fill="both", expand=True)
        home = tk.Frame(self.pages, bg=BG, padx=24, pady=18)
        settings = tk.Frame(self.pages, bg=BG, padx=24, pady=18)
        self.page_frames = {"Главная": home, "Настройки": settings}
        self.page_buttons = {}
        for name in self.page_frames:
            button = ui_button(
                self.page_bar, name, lambda n=name: self.show_page(n),
                bg=PANEL, fg=MUTED, padx=16,
            )
            button.pack(side="left", fill="y", padx=(0, 5))
            self.page_buttons[name] = button
        ui_button(self.page_bar, "Инструкция", self.show_guide, bg=PANEL, fg=MUTED,
                  padx=16).pack(side="left", fill="y")

        tk.Label(
            settings, text="Настройки", bg=BG, fg=TEXT, font=("Segoe UI", 25, "bold")
        ).pack(anchor="w", pady=(3, 10))
        notification_panel = tk.Frame(
            settings, bg=PANEL, padx=18, pady=10, highlightthickness=1, highlightbackground=BORDER
        )
        notification_panel.pack(fill="x")
        tk.Label(
            notification_panel, text="Уведомления", bg=PANEL, fg=TEXT, font=("Segoe UI", 14, "bold")
        ).pack(anchor="w", pady=(0, 5))
        ttk.Checkbutton(
            notification_panel, text="Показывать уведомления после выполненного жеста",
            variable=self.notifications_enabled, style="Glyph.TCheckbutton",
        ).pack(fill="x")

        visual = tk.Frame(settings, bg=PANEL, padx=18, pady=10)
        visual.pack(fill="x", pady=(12, 0))
        tk.Label(visual, text="Подсказки при рисовании", font=("Segoe UI", 14, "bold"),
                 bg=PANEL, fg=TEXT).pack(anchor="w", pady=(0, 8))
        def save_visuals():
            self.stencils_enabled = self.show_stencil.get()
            self.overlay.hide()
            self.save_profile()

        for label, variable in (("Показывать след курсора", self.show_trace),
                                ("Показывать трафарет при удержании бинда", self.show_stencil)):
            ttk.Checkbutton(visual, text=label, variable=variable, command=save_visuals,
                            style="Glyph.TCheckbutton").pack(fill="x", pady=2)
        tk.Label(visual, text="Удерживай бинд и нажимай ← или →, чтобы листать трафареты.",
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w", pady=(4, 0))
        self.build_shortcut_settings(settings)

        hero = tk.Frame(home, bg=HERO, highlightthickness=1, highlightbackground=BORDER)
        hero.pack(fill="x", pady=(0, 15))
        self.draw_gesture_header(hero)
        intro = tk.Frame(hero, bg=HERO)
        intro.pack(side="left", padx=21, pady=13)
        tk.Label(
            intro, text="Назначения жестов", bg=HERO, fg=TEXT, font=("Segoe UI", 25, "bold")
        ).pack(anchor="w")
        tk.Label(
            intro, text="Выбери действие слева, затем свободную фигуру справа.",
            bg=HERO, fg=MUTED, font=("Segoe UI", 11),
        ).pack(anchor="w", pady=(4, 0))

        footer = tk.Frame(home, bg=PANEL, highlightthickness=1, highlightbackground=BORDER)
        footer.pack(side="bottom", fill="x", pady=(13, 0))
        shortcut = tk.Frame(footer, bg=PANEL)
        shortcut.pack(side="right", padx=(12, 11), pady=7)
        tk.Label(
            shortcut, textvariable=self.shortcut_label, bg=ACCENT_DIM, fg=ACCENT, padx=8, pady=4,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")
        tk.Label(
            shortcut, text="+ ЛКМ", bg=PANEL, fg=MUTED, font=("Segoe UI", 9),
        ).pack(side="left", padx=(6, 0))
        self.status = tk.Label(
            footer, text="Выбери действие слева", bg=PANEL, fg=MUTED,
            font=("Segoe UI", 10), anchor="w", justify="left", wraplength=660,
        )
        self.status.pack(side="left", fill="both", expand=True, padx=(12, 0), pady=6)
        footer.bind(
            "<Configure>", lambda event: self.status.configure(
                wraplength=max(160, event.width - shortcut.winfo_reqwidth() - 48)
            ),
        )

        columns = tk.Frame(home, bg=BG)
        columns.pack(fill="both", expand=True)
        left = tk.Frame(
            columns, bg=PANEL, padx=15, pady=13, width=322,
            highlightthickness=1, highlightbackground=BORDER,
        )
        left.pack(side="left", fill="y", padx=(0, 14))
        left.pack_propagate(False)
        tk.Label(
            left, text="Действия", bg=PANEL, fg=TEXT, font=("Segoe UI", 15, "bold"),
        ).pack(anchor="w", pady=(0, 12))
        self.action_buttons = {}
        self.action_rows = {}
        self.category = "Медиа"
        category_bar = tk.Frame(left, bg=PANEL)
        category_bar.pack(fill="x", pady=(0, 9))
        self.category_buttons = {}
        for name in ("Медиа", "Программы", "Система"):
            button = ui_button(
                category_bar, name, lambda n=name: self.show_category(n),
                fg=MUTED, font=("Segoe UI", 9, "bold"), padx=6, pady=8,
            )
            button.pack(side="left", fill="x", expand=True, padx=(0, 3))
            self.category_buttons[name] = button

        self.action_canvas = tk.Canvas(left, bg=PANEL, highlightthickness=0, borderwidth=0)
        self.action_wheel_delta = 0
        self.action_scroll = ttk.Scrollbar(
            left, orient="vertical", command=self.action_canvas.yview, style="Glyph.Vertical.TScrollbar",
        )
        self.action_canvas.configure(yscrollcommand=self.action_scroll.set)
        self.action_scroll.pack(side="right", fill="y", padx=(5, 0))
        self.action_canvas.pack(side="left", fill="both", expand=True)
        self.action_list = tk.Frame(self.action_canvas, bg=PANEL)
        self.action_window = self.action_canvas.create_window((0, 0), window=self.action_list, anchor="nw")
        self.action_list.bind(
            "<Configure>", lambda event: self.action_canvas.configure(scrollregion=self.action_canvas.bbox("all")),
        )
        self.action_canvas.bind(
            "<Configure>", lambda event: self.action_canvas.itemconfigure(self.action_window, width=event.width),
        )
        self.root.bind("<MouseWheel>", self.scroll_actions, add="+")
        for action in ACTIONS:
            self.add_action_button(action)
        self.add_action_button(self.close_current_action)
        self.add_program_button = ui_button(
            self.action_list, "＋ Добавить программу", self.choose_program,
            bg=ACCENT_DIM, fg=ACCENT, anchor="w", padx=10, pady=9,
        )
        for action in self.system_actions:
            self.add_action_button(action)
        for action in self.program_actions:
            if action not in self.action_buttons:
                self.add_action_button(action)
        self.show_category("Медиа")

        right = tk.Frame(
            columns, bg=PANEL, padx=15, pady=13, highlightthickness=1, highlightbackground=BORDER,
        )
        right.pack(side="left", fill="both", expand=True)
        figure_header = tk.Frame(right, bg=PANEL)
        figure_header.pack(fill="x", pady=(0, 9))
        tk.Label(
            figure_header, text="Фигуры", bg=PANEL, fg=TEXT, font=("Segoe UI", 15, "bold"),
        ).pack(side="left")
        ui_button(
            figure_header, "Сбросить бинды", self.confirm_reset_bindings,
            bg=DANGER, fg=DANGER_TEXT, hover=DANGER_ACTIVE, padx=10, pady=6,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="right", padx=(0, 3))
        ui_button(
            figure_header, "+ Своя фигура", self.edit_figure,
            bg=ACCENT_DIM, fg=ACCENT, padx=10, pady=6,
        ).pack(side="right", padx=(0, 8))
        self.figure_pager = tk.Frame(right, bg=PANEL)
        self.figure_grid = tk.Frame(right, bg=PANEL)
        self.figure_grid.pack(fill="both", expand=True)
        self.render_figures(0)
        self.show_page("Главная")

    def build_shortcut_settings(self, parent):
        panel = tk.Frame(parent, bg=PANEL, padx=18, pady=10)
        panel.pack(fill="x", pady=(12, 0))
        tk.Label(panel, text="Бинд жестов", bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 14, "bold")).pack(anchor="w", pady=(0, 5))
        row = tk.Frame(panel, bg=PANEL)
        row.pack(anchor="w")
        modifiers = ttk.Combobox(row, values=list(MODIFIER_COMBINATIONS), width=20, state="readonly")
        modifiers.set(self.hotkey_modifiers)
        modifiers.pack(side="left")
        extra = ttk.Combobox(row, values=["Без доп. клавиши", *EXTRA_KEYS], width=19, state="readonly")
        extra.set(self.hotkey_extra or "Без доп. клавиши")
        extra.pack(side="left", padx=8)
        tk.Label(row, text="Используется левый Alt", bg=PANEL, fg=MUTED).pack(side="left")
        buttons = tk.Frame(panel, bg=PANEL)
        buttons.pack(anchor="w", pady=5)
        side_options = {}
        for number, name in SIDE_BUTTONS.items():
            side_options[number] = tk.BooleanVar(self.root, value=number in self.side_buttons)
            ttk.Checkbutton(buttons, text=name, variable=side_options[number],
                            style="Glyph.TCheckbutton").pack(side="left", padx=(0, 6))
        notice = tk.Label(panel, text="", bg=PANEL, fg=MUTED, anchor="w")

        def apply_shortcut():
            keys = modifiers.get()
            extra_key = extra.get() if extra.get() in EXTRA_KEYS else ""
            if len(MODIFIER_COMBINATIONS[keys]) == 1 and not extra_key:
                notice.configure(text="Выбери два модификатора или добавь клавишу.", fg=DANGER_TEXT)
                return
            self.hotkey_modifiers = keys
            self.hotkey_extra = extra_key
            self.side_buttons = {number for number, enabled in side_options.items() if enabled.get()}
            self.update_shortcut()
            saved = self.save_profile()
            notice.configure(text="Бинд сохранён." if saved else "Бинд изменён до выхода.", fg=ACCENT)

        ui_button(buttons, "Применить", apply_shortcut, bg=ACCENT_DIM, fg=ACCENT,
                  padx=12, pady=6).pack(side="left", padx=6)
        notice.pack(fill="x")

    def update_shortcut(self):
        self.hotkey_keys = MODIFIER_COMBINATIONS[self.hotkey_modifiers]
        label = self.hotkey_modifiers
        if self.hotkey_extra:
            self.hotkey_keys += (EXTRA_KEYS[self.hotkey_extra],)
            label += f" + {self.hotkey_extra}"
        if not hasattr(self, "shortcut_label"):
            self.shortcut_label = tk.StringVar(self.root)
        self.shortcut_label.set(label)

    def show_guide(self):
        if self.guide_window is not None:
            self.guide_window.lift()
            self.guide_window.focus_set()
            return
        dialog = tk.Toplevel(self.root)
        self.guide_window = dialog
        dialog.withdraw()
        dialog.transient(self.root)
        dialog.title("Инструкция Glyph")
        dialog.configure(bg=PANEL, padx=24, pady=19)
        dialog.resizable(False, False)
        tk.Label(dialog, text="Как пользоваться Glyph", bg=PANEL, fg=ACCENT,
                 font=("Segoe UI", 18, "bold")).pack(anchor="w", pady=(0, 12))
        for title, description in (
            ("Назначь действие", "На главной выбери действие в разделе «Медиа», «Программы» "
             "или «Система», затем нажми на свободную фигуру. В «Программах» можно добавить свой .exe."),
            ("Нарисуй жест", "Удерживай Ctrl + левый Alt, зажми левую кнопку мыши и нарисуй фигуру. "
             "После рисунка отпусти клавиши. С боковой кнопкой достаточно зажать её, нарисовать "
             "фигуру и отпустить. Изменить бинд и выключить боковые кнопки можно в настройках."),
            ("Используй трафареты", "Включи трафареты в настройках. Удерживай бинд или боковую "
             "кнопку и нажимай ← или →, чтобы переключаться между фигурами."),
            ("Создай свою фигуру", "Нажми «+ Своя фигура», нарисуй её одним движением и сохрани. "
             "Glyph продолжает принимать жесты, когда окно свёрнуто в трей."),
        ):
            tk.Label(dialog, text=title, bg=PANEL, fg=TEXT,
                     font=("Segoe UI", 11, "bold")).pack(anchor="w")
            tk.Label(dialog, text=description, bg=PANEL, fg=MUTED, justify="left",
                     wraplength=480, font=("Segoe UI", 10)).pack(anchor="w", pady=(2, 9))

        def close_guide():
            dialog.destroy()
            self.guide_window = None
            if not self.guide_seen:
                self.guide_seen = True
                self.save_profile()

        close_button = ui_button(dialog, "Понятно", close_guide, bg=ACCENT_DIM, fg=ACCENT,
                                 padx=15, pady=6)
        close_button.pack(anchor="e", pady=(4, 0))
        dialog.protocol("WM_DELETE_WINDOW", close_guide)
        dialog.bind("<Escape>", lambda event: close_guide())
        dialog.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - dialog.winfo_reqwidth()) // 2
        y = self.root.winfo_rooty() + (self.root.winfo_height() - dialog.winfo_reqheight()) // 2
        dialog.geometry(f"+{x}+{y}")
        dialog.deiconify()
        dialog.grab_set()
        close_button.focus_set()

    def render_figures(self, page):
        names = figure_names(self.custom_figures)
        pages = (len(names) + 5) // 6
        self.figure_page = min(max(0, page), pages - 1)
        grid = self.figure_grid
        for widget in (*grid.winfo_children(), *self.figure_pager.winfo_children()):
            widget.destroy()
        if pages > 1:
            self.figure_pager.pack(side="bottom", fill="x", before=grid)
            for text, target in (("‹", self.figure_page - 1), ("›", self.figure_page + 1)):
                button = ui_button(self.figure_pager, text, lambda p=target: self.render_figures(p), width=4)
                button.pack(side="left", padx=2)
                if not 0 <= target < pages:
                    button.configure(state="disabled")
            tk.Label(self.figure_pager, text=f"{self.figure_page + 1} / {pages}", bg=PANEL, fg=MUTED).pack(side="left", padx=8)
        else:
            self.figure_pager.pack_forget()
        start = self.figure_page * 6
        visible = names[start:start + 6]
        self.figure_buttons = {}
        self.figure_remove_buttons = {}
        self.figure_icons = {}
        for index, name in enumerate(visible):
            row, column = divmod(index, 3)
            cell = tk.Frame(grid, bg=BORDER, padx=1, pady=1, width=1, height=1)
            cell.pack_propagate(False)
            cell.grid(row=row, column=column * 2 + (row if len(visible) == 5 else 0), columnspan=2, sticky="nsew", padx=4, pady=4)
            points = preview_points(name, self.custom_figures)
            self.figure_icons[name] = (
                gesture_icon(points, ACCENT), gesture_icon(points, BOUND_TEXT, ACCENT_DIM),
            )
            button = ui_button(
                cell, "", lambda n=name: self.assign(n), image=self.figure_icons[name][0],
                compound="top", disabledforeground=BOUND_TEXT, justify="center", pady=5,
            )
            button.pack(fill="both", expand=True)
            self.figure_buttons[name] = button
            cell.bind(
                "<Configure>", lambda event, b=button: b.configure(wraplength=max(80, event.width - 54)),
            )
            self.figure_remove_buttons[name] = ui_button(
                cell, "×", lambda n=name: self.unassign_figure(n),
                bg=DANGER, fg=DANGER_TEXT, hover=DANGER_ACTIVE, width=2, pady=0,
                font=("Segoe UI", 10, "bold"),
            )
            if name in self.custom_figures:
                ui_button(cell, "Удалить", lambda n=name: self.delete_figure(n), bg=CARD, fg=MUTED,
                          font=("Segoe UI", 8)).place(x=5, y=5)
        for column in range(6):
            grid.columnconfigure(column, weight=1, uniform="figures")
        for row in range(2):
            grid.rowconfigure(row, weight=1, uniform="figures")
        self.refresh()

    @property
    def custom_colors(self):
        return [key for key in self.themes if key not in THEME_CHOICES]

    def add_theme(self, color):
        if not isinstance(color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
            return False
        color = color.lower()
        if (len(self.custom_colors) >= MAX_CUSTOM_COLORS or color in self.themes
                or any(color == accent for _, accent, _ in THEME_CHOICES.values())):
            return False
        self.themes[color] = custom_theme(color)
        return True

    def tr(self, text, **values):
        return translate(self.language, text, **values)

    def figure_label(self, name):
        return name if name in self.custom_figures else self.tr(name)

    def program_label(self, name):
        # Only Windows application aliases supplied by Glyph are translatable.
        base = name.partition(" (")[0]
        if base in ("Проводник", "Блокнот", "Калькулятор", "Параметры Windows"):
            return self.tr(base) + name[len(base):]
        return name

    def action_label(self, action):
        if action.startswith("Открыть: "):
            return self.tr("Открыть: {name}", name=self.program_label(action.removeprefix("Открыть: ")))
        return self.tr(action)

    def load_profile(self):
        self.themes = THEME_COLORS.copy()
        try:
            data = json.loads(self.profile_path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("Неверный формат профиля")
            self.guide_seen = data.get("guide_seen") is True
            language = data.get("language")
            if language in ("ru", "en"):
                self.language = language
            elif self.guide_seen:
                # Profiles created before language selection used Russian.
                self.language = "ru"
            colors = data.get("custom_colors", [])
            if isinstance(colors, list):
                for color in colors:
                    self.add_theme(color)
            theme_name = data.get("theme")
            if isinstance(theme_name, str) and theme_name in self.themes:
                self.theme_name = theme_name
            shortcut = data.get("shortcut", {})
            if isinstance(shortcut, dict):
                modifiers, extra = shortcut.get("modifiers"), shortcut.get("extra")
                if (isinstance(modifiers, str) and modifiers in MODIFIER_COMBINATIONS
                        and isinstance(extra, str) and (not extra or extra in EXTRA_KEYS)
                        and (extra or len(MODIFIER_COMBINATIONS[modifiers]) > 1)):
                    self.hotkey_modifiers, self.hotkey_extra = modifiers, extra
                side = shortcut.get("side")
                if isinstance(side, list):
                    self.side_buttons = {number for number in side if type(number) is int and number in SIDE_BUTTONS}
            visuals = data.get("visuals", {})
            if isinstance(visuals, dict):
                self.show_trace.set(visuals.get("trace", True) is True)
                self.show_stencil.set(visuals.get("stencil", False) is True)
                self.notifications_enabled.set(visuals.get("notifications", True) is True)
                name = visuals.get("figure")
                if isinstance(name, str):
                    self.stencil_name.set(name)
            figures = data.get("figures", {})
            programs = data.get("programs", {})
            bindings = data.get("bindings", {})
            if not all(isinstance(part, dict) for part in (figures, programs, bindings)):
                raise ValueError("Неверный формат профиля")
            for name, points in figures.items():
                if (not name.strip() or name in ORIGINAL_FIGURES or not isinstance(points, list)
                        or not 2 <= len(points) <= 256):
                    continue
                if not all(isinstance(p, list) and len(p) == 2 and
                           all(isinstance(v, (int, float)) and abs(v) < 1e6 for v in p) for p in points):
                    continue
                if dimensions(points)[0] >= 12:
                    # Preserve a user's older shape if its name is now built in.
                    if name in DIRECTIONS:
                        old_name = name
                        name += " (своя)"
                        while name in figures or name in self.custom_figures:
                            name += " +"
                        if old_name in bindings:
                            bindings[name] = bindings.pop(old_name)
                        if self.stencil_name.get() == old_name:
                            self.stencil_name.set(name)
                    self.register_figure(name, points)
            if self.stencil_name.get() not in FIGURES and self.stencil_name.get() not in self.custom_figures:
                self.stencil_name.set(FIGURES[0])
            for name, path in programs.items():
                if name.startswith("Открыть: ") and isinstance(path, str) and path:
                    self.program_actions[name] = ("open", steam_client_path(path))
            self.assignments.update({
                name: action for name, action in bindings.items()
                if (name in FIGURES or name in self.custom_figures) and isinstance(action, str)
            })
        except FileNotFoundError:
            pass
        except (ValueError, OSError) as exc:
            self.profile_error = self.tr(str(exc))

    def save_profile(self):
        data = {
            "guide_seen": self.guide_seen,
            "language": self.language,
            "theme": self.theme_name,
            "custom_colors": self.custom_colors,
            "shortcut": {"modifiers": self.hotkey_modifiers, "extra": self.hotkey_extra,
                         "side": sorted(self.side_buttons)},
            "visuals": {"trace": self.show_trace.get(), "stencil": self.show_stencil.get(),
                        "notifications": self.notifications_enabled.get(),
                        "figure": self.stencil_name.get()},
            "figures": self.custom_figures,
            "programs": {a: path for a, (mode, path) in self.program_actions.items() if mode == "open"},
            "bindings": self.assignments,
        }
        temp_path = None
        try:
            self.profile_path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile("w", dir=self.profile_path.parent, delete=False,
                                             encoding="utf-8") as handle:
                temp_path = Path(handle.name)
                json.dump(data, handle, ensure_ascii=False, allow_nan=False)
            os.replace(temp_path, self.profile_path)
            self.stencil_saved = self.stencil_name.get()
            return True
        except OSError as exc:
            self.warn_profile(exc)
            return False
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)

    def warn_profile(self, error):
        messagebox.showwarning("Glyph", f"Изменения действуют до выхода. Ошибка сохранения профиля:\n{error}", parent=self.root)

    def register_figure(self, name, points):
        diagonal, gap = dimensions(points)
        closed = gap / diagonal <= .32
        self.custom_figures[name] = points
        self.custom_templates[name] = make_template(points, closed, directional=not closed)

    def edit_figure(self):
        dialog = tk.Toplevel(self.root)
        self.figure_editor = dialog
        dialog.bind("<Destroy>", lambda event: self.leave_figure_editor(dialog, event))
        dialog.title("Новая фигура")
        dialog.transient(self.root)
        dialog.configure(bg=PANEL, padx=18, pady=16)
        dialog.resizable(False, False)
        dialog.grab_set()
        dialog.bind("<Escape>", lambda event: dialog.destroy())
        tk.Label(dialog, text="Название фигуры", bg=PANEL, fg=TEXT,
                 font=("Segoe UI", 11, "bold")).pack(anchor="w")
        name_box = tk.Entry(dialog, bg=CARD, fg=TEXT, insertbackground=ACCENT,
                            font=("Segoe UI", 12), relief="flat")
        name_box.pack(fill="x", ipady=5, pady=(5, 14))
        tk.Label(dialog, text="Нарисуй одним движением левой кнопки мыши.",
                 bg=PANEL, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w")
        canvas = tk.Canvas(dialog, width=450, height=240, bg=BG, cursor="crosshair",
                           highlightthickness=1, highlightbackground=BORDER)
        canvas.pack(pady=8)
        points = []
        def start(event):
            canvas.delete("all")
            points[:] = [(event.x, event.y)]
        def draw(event):
            point = (event.x, event.y)
            if points and points[-1] != point:
                canvas.create_line(*points[-1], *point, fill=ACCENT, width=3, capstyle="round")
                points.append(point)
        canvas.bind("<Button-1>", start)
        canvas.bind("<B1-Motion>", draw)
        canvas.bind("<ButtonRelease-1>", draw)
        hint = tk.StringVar(value="Для открытого жеста важно направление. Чтобы перерисовать, начни новый штрих.")
        tk.Label(dialog, textvariable=hint, fg=MUTED, bg=PANEL, wraplength=440,
                 justify="left").pack(anchor="w")
        def save():
            error = self.save_drawn_figure(name_box.get(), points)
            if error:
                hint.set(error)
            else:
                dialog.destroy()
        buttons = tk.Frame(dialog, bg=PANEL)
        buttons.pack(fill="x", pady=(10, 0))
        ui_button(buttons, "Сохранить фигуру", save, bg=ACCENT_DIM, fg=ACCENT,
                  padx=12, pady=6).pack(side="right")
        ui_button(buttons, "Отмена", dialog.destroy, padx=10, pady=6).pack(side="right", padx=6)
        name_box.focus_set()

    def save_drawn_figure(self, name, points):
        name = name.strip()
        if not name or len(name) > 40:
            return self.tr("Введи название длиной от 1 до 40 символов.")
        names = figure_names(self.custom_figures)
        if name.casefold() in {n.casefold() for n in names} | {translate("en", n).casefold() for n in FIGURES}:
            return self.tr("Такое название уже есть.")
        if dimensions(points)[0] < 16:
            return self.tr("Нарисуй фигуру чуть крупнее.")
        samples = resample(points)
        existing, error = match_gesture(samples, self.custom_templates)
        if error < .045:
            return self.tr("Штрих совпадает с фигурой «{name}». Измени его или выбери её карточку.",
                           name=self.figure_label(existing))
        self.register_figure(name, samples)
        self.save_profile()
        self.render_figures(len(names) // 6)
        self.status.config(text=self.tr("Фигура «{name}» создана. Выбери действие и нажми её карточку.", name=name), fg=ACCENT)
        return ""

    def leave_figure_editor(self, dialog, event):
        if event.widget is dialog:
            self.figure_editor = None

    def delete_figure(self, name):
        if not self.confirm(self.tr("Удалить фигуру?"), self.tr("Удалить «{name}» и её назначение?", name=name)):
            return
        if self.stencil_name.get() == name:
            self.stencil_name.set(FIGURES[0])
        self.custom_figures.pop(name)
        self.custom_templates.pop(name)
        self.assignments.pop(name, None)
        self.save_profile()
        self.render_figures(self.figure_page)
        self.status.config(text=self.tr("Фигура «{name}» удалена.", name=name), fg=MUTED)

    def draw_gesture_header(self, parent):
        chart = tk.Canvas(parent, bg=HERO, width=338, height=98, highlightthickness=0)
        chart.pack(side="right", padx=(0, 10))
        for y in range(8, 94, 12):
            for x in range(10, 337, 12):
                chart.create_oval(x, y, x + 2, y + 2, fill=BORDER, outline="")
        for name, x, y, size, color in (
            ("Круг", 63, 51, 51, "#53694e"),
            ("Галочка", 169, 43, 71, ACCENT),
            ("Буква Z", 267, 49, 53, "#82916e"),
        ):
            points = gesture_outline(template_points(name), x, y, size)
            coordinates = [coordinate for point in points for coordinate in point]
            chart.create_line(*coordinates, fill=color, width=2, capstyle="round", joinstyle="round")
            for px, py in (points[0], points[-1]):
                chart.create_oval(px - 3, py - 3, px + 3, py + 3, fill=HERO, outline=color, width=2)



    def show_page(self,name):
        for frame in self.page_frames.values():frame.pack_forget()
        self.page_frames[name].pack(fill="both",expand=True)
        for key,button in self.page_buttons.items():
            self.style_navigation_button(button, active=(key == name), background=PANEL)

    def style_navigation_button(self, button, *, active, background):
        color = ACCENT if active else background
        button.configure(
            bg=color, fg=BG if active else MUTED, highlightbackground=color,
            activebackground="#e6ffbb" if active else HOVER,
            activeforeground=BG if active else TEXT,
        )

    def show_category(self,name):
        self.category=name
        for key, button in self.category_buttons.items():
            self.style_navigation_button(button, active=(key == name), background=CARD)
        for action,button in self.action_buttons.items():
            frame=self.action_rows.get(action,button)
            visible=(name=="Программы" and action in self.program_actions) or (name=="Система" and action in self.system_actions) or (name=="Медиа" and action not in self.program_actions and action not in getattr(self,"system_actions",set()))
            if visible:frame.pack(fill="x",pady=4)
            else:frame.pack_forget()
        if name=="Программы":self.add_program_button.pack(fill="x",pady=5)
        else:self.add_program_button.pack_forget()
        self.action_wheel_delta = 0
        self.action_canvas.yview_moveto(0)

    def scroll_actions(self, event):
        if not self.action_canvas.winfo_ismapped():
            return
        widget = self.root.winfo_containing(event.x_root, event.y_root)
        while widget is not None and widget not in (self.action_canvas, self.action_scroll):
            widget = widget.master
        if widget is None or self.action_canvas.yview() == (0.0, 1.0):
            return

        self.action_wheel_delta += event.delta
        steps = int(self.action_wheel_delta / 120)
        if steps:
            self.action_wheel_delta -= steps * 120
            self.action_canvas.yview_scroll(-steps, "units")
        return "break"

    def add_action_button(self, action):
        parent = self.action_list
        if action in self.program_actions:
            parent = tk.Frame(self.action_list, bg=CARD)
            self.action_rows[action] = parent
            parent.pack(fill="x", pady=4)
            if action != self.close_current_action:
                ui_button(
                    parent, "×", lambda a=action: self.remove_program_action(a),
                    bg=DANGER, fg=DANGER_TEXT, hover=DANGER_ACTIVE, width=3,
                    font=("Segoe UI", 11, "bold"),
                ).pack(side="right", fill="y")
        button = ui_button(
            parent, action, lambda a=action: self.select_action(a),
            anchor="w", justify="left", padx=11, pady=9, wraplength=210,
        )
        if parent is self.action_list:
            button.pack(fill="x", pady=4)
        else:
            button.pack(side="left", fill="both", expand=True)
        self.action_buttons[action] = button

    def remove_program_action(self,action):
        if action == self.close_current_action:
            return
        self.program_actions.pop(action,None)
        self.remove_program_button(action)
        for figure,bound in list(self.assignments.items()):
            if bound==action:self.assignments.pop(figure,None)
        if self.selected_action==action:self.selected_action=None
        self.save_profile()
        self.status.config(text=self.tr("Удалено действие: {action}", action=self.action_label(action)), fg=MUTED)
        self.refresh()

    def remove_program_button(self, action):
        row=self.action_rows.pop(action,None)
        if row:row.destroy()
        self.action_buttons.pop(action,None)

    def select_action(self,a):
        self.selected_action=a
        self.status.config(text=self.tr("Выбрано: {action} · теперь выбери свободную фигуру", action=self.action_label(a)), fg=ACCENT)
        self.refresh()

    def choose_program(self):
        from tkinter import filedialog
        path=filedialog.askopenfilename(parent=self.root,title="Выбери исполняемый файл программы",filetypes=[("Программы Windows","*.exe"),("Все файлы","*.*")])
        self.add_program_path(path)

    def add_program_path(self, path, display_name=None):
        if not path:
            return
        path = os.fspath(path)
        if not path.startswith(APPS_FOLDER):
            path = steam_client_path(os.path.abspath(path))
        name = display_name or Path(path).stem
        for action, (mode, existing) in self.program_actions.items():
            if mode == "open" and program_key(existing) == program_key(path):
                self.select_action(action)
                return
        base = label = f"Открыть: {name}"
        i = 2
        while label in self.program_actions or label in ACTIONS or label in self.system_actions:
            label = f"{base} ({i})"
            i += 1
        self.program_actions[label] = ("open", path)
        self.add_action_button(label)
        self.selected_action = label
        self.save_profile()
        self.status.config(text=self.tr("Добавлено действие открытия: {name}", name=self.program_label(name)), fg=ACCENT)
        self.show_category("Программы")
        self.refresh()

    def close_current_window(self):
        user32=ctypes.windll.user32
        hwnd=user32.GetForegroundWindow()
        if not hwnd or hwnd == self.taskbar_hwnd:raise OSError(self.tr("Нет активного окна для закрытия"))
        user32.PostMessageW(hwnd,0x0010,0,0)  # WM_CLOSE

    def start_program_launch(self, path):
        key = program_key(path)
        self.latest_launch = key
        if key in self.pending_launches:
            return
        self.pending_launches.add(key)
        worker = threading.Thread(target=self.launch_program, args=(key, path),
                                  name="Glyph program launcher", daemon=True)
        try:
            worker.start()
        except RuntimeError:
            self.pending_launches.remove(key)

    def launch_program(self, key, path):
        # Windows calls and startup waits stay off the thread servicing the mouse hook.
        try:
            hwnd = find_program_window(key)
            if self.stop_launches.is_set():
                return
            if not hwnd:
                if path.startswith(APPS_FOLDER):
                    os.startfile(path)
                else:
                    subprocess.Popen([path], close_fds=True)
                deadline = time.monotonic() + 10
                while time.monotonic() < deadline and not self.stop_launches.wait(0.2):
                    hwnd = find_program_window(key)
                    if hwnd:
                        break
            if not hwnd:
                return
            user = ctypes.windll.user32
            deadline = time.monotonic() + 2.5
            while (self.latest_launch == key and not self.stop_launches.is_set()
                   and time.monotonic() < deadline):
                if hwnd and user.GetForegroundWindow() == hwnd:
                    break
                if hwnd:
                    activate_program_window(hwnd)
                if self.stop_launches.wait(0.2):
                    break
                hwnd = find_program_window(key)
        except (OSError, ValueError):
            pass
        finally:
            self.finished_launches.put(key)

    def finish_program_launches(self):
        while self.pending_launches:
            try:
                key = self.finished_launches.get_nowait()
            except queue.Empty:
                return
            self.pending_launches.discard(key)

    def assign(self,figure):
        if figure in self.assignments:
            self.status.config(text=self.tr("{figure} уже назначена: {action}", figure=self.figure_label(figure),
                                           action=self.action_label(self.assignments[figure])), fg="#ffbd72")
            return
        if not self.selected_action:
            self.status.config(text=self.tr("Сначала выбери действие слева"),fg="#ffbd72"); return
        # One figure per action; replacing an action releases its old figure.
        for f,a in list(self.assignments.items()):
            if a==self.selected_action: del self.assignments[f]
        self.assignments[figure]=self.selected_action
        self.save_profile()
        self.status.config(text=self.tr("{action} назначено на {figure}", action=self.action_label(self.selected_action),
                                       figure=self.figure_label(figure)), fg="#91e0b0")
        self.refresh()

    def confirm_reset_bindings(self):
        if not self.assignments:
            self.status.config(text=self.tr("Бинды уже сброшены"),fg=MUTED)
            return
        confirmed = self.confirm(self.tr("Сбросить бинды?"), self.tr(
            "Вы уверены, что хотите удалить все назначения фигур?\nДобавленные программы останутся в списке."))
        if not confirmed:return
        self.assignments.clear()
        self.selected_action=None
        self.save_profile()
        self.status.config(text=self.tr("Все бинды сброшены"),fg=MUTED)
        self.refresh()

    def confirm(self, title, question):
        return messagebox.askyesno(title, question, parent=self.root)

    def unassign_figure(self,figure):
        action=self.assignments.pop(figure,None)
        if action:
            self.save_profile()
            self.status.config(text=self.tr("С фигуры {figure} снято действие {action}", figure=self.figure_label(figure),
                                           action=self.action_label(action)), fg=MUTED)
            self.refresh()

    def refresh(self):
        for action, button in self.action_buttons.items():
            selected = action == self.selected_action
            assigned = action in self.assignments.values()
            background = ACCENT if selected else ACCENT_DIM if assigned else CARD
            button.configure(
                bg=background, fg=BG if selected else TEXT, highlightbackground=background,
                activebackground="#e6ffbb" if selected else HOVER,
                activeforeground=BG if selected else TEXT,
            )
        for figure, button in self.figure_buttons.items():
            assigned = self.assignments.get(figure)
            background = ACCENT_DIM if assigned else CARD
            free_icon, bound_icon = self.figure_icons[figure]
            button.configure(
                text=f"{figure}\n{assigned or 'Свободна'}",
                image=bound_icon if assigned else free_icon,
                state="disabled" if assigned else "normal", bg=background,
                highlightbackground=background,
            )
            remove = self.figure_remove_buttons[figure]
            if assigned:
                remove.place(relx=1.0, x=-7, y=7, anchor="ne")
            else:
                remove.place_forget()

    def finish_gesture(self, pts):
        found = classify(pts, self.assignments, self.custom_templates)
        if not found:
            # Give immediate, useful feedback for every completed gesture.
            xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
            diag=math.hypot(max(xs)-min(xs),max(ys)-min(ys)) if pts else 0
            gap=math.dist(pts[0],pts[-1]) if len(pts)>1 else 0
            self.status.config(text=self.tr(
                "Не распознано: {count} точек, разрыв контура {gap:.0f}px (размер {size:.0f}px). Рисунок не похож на назначенную фигуру: сделай его крупнее и попробуй ещё раз.",
                count=len(pts), gap=gap, size=diag), fg="#ffbd72")
            return
        action=self.assignments[found]
        if action == MINIMIZE_ALL_ACTION:
            try:
                minimize_all_windows()
            except OSError as exc:
                self.status.config(text=self.tr("Не удалось свернуть окна: {error}", error=exc), fg=DANGER_TEXT)
            return
        mode, path = self.program_actions.get(action, (None, None))
        if mode == "open":
            self.start_program_launch(path)
            return
        try:
            if action in SYSTEM_TARGETS:
                os.startfile(os.path.expandvars(SYSTEM_TARGETS[action]))
            elif mode=="close_current":self.close_current_window()
            elif action=="Воспроизведение / пауза":send_media_key(VK_MEDIA_PLAY_PAUSE)
            elif action=="Включить / выключить звук":send_media_key(VK_VOLUME_MUTE)
            elif action=="Следующее":send_media_key(VK_MEDIA_NEXT_TRACK)
            elif action=="Предыдущее":send_media_key(VK_MEDIA_PREV_TRACK)
        except (OSError, ValueError) as exc:
            self.report_action(found, action, str(exc))
        else:
            self.report_action(found, action)

    def report_action(self, figure, action, error=None):
        figure, action = self.figure_label(figure), self.action_label(action)
        if error is None:
            self.status.config(text=self.tr("Распознана фигура {figure} · {action}", figure=figure, action=action), fg="#91e0b0")
            message = self.tr("Готово · {action}", action=action)
        else:
            self.status.config(text=f"{figure} · {action}: {error}", fg="#ff8585")
            message = error
        if self.notifications_enabled.get():
            self.show_toast(message, is_error=error is not None)

    def show_toast(self, message, *, is_error=False):
        self.dismiss_toast()
        toast = self.toast_window = tk.Toplevel(self.root)
        toast.withdraw()
        toast.overrideredirect(True)
        toast.attributes("-alpha", 0)
        toast.attributes("-transparentcolor", TRANSPARENT_KEY)
        toast.configure(bg=TRANSPARENT_KEY)

        width = 374
        canvas = tk.Canvas(toast, width=width, bg=TRANSPARENT_KEY, highlightthickness=0)
        canvas.pack()
        theme = self.themes[self.theme_name]
        accent = FLOAT_ERROR if is_error else theme["accent"]
        badge = "#402b34" if is_error else theme["selection"]
        card_line = "#69414c" if is_error else theme["selectionLine"]
        rounded_panel(canvas, 14, 14, 51, 51, 9, fill=badge, outline=card_line)
        icon_path = ICON_PATH.with_name("glyph-mark.png")
        if is_error:
            canvas.create_line(32, 24, 32, 34, width=2, capstyle="round", fill=accent)
            canvas.create_oval(31, 38, 33, 40, fill=accent, outline="")
        elif icon_path.is_file():
            with Image.open(icon_path) as icon:
                toast.mark = ImageTk.PhotoImage(icon.resize((29, 29), Image.Resampling.LANCZOS), master=toast)
            canvas.create_image(32, 32, image=toast.mark)
        else:
            canvas.create_line(24, 33, 30, 39, 41, 26, width=2, capstyle="round", fill=accent)
        canvas.create_text(64, 15, text="Glyph", anchor="nw", fill=accent, font=("Segoe UI", 9, "bold"))
        message = " ".join(message.split())
        if len(message) > 280:
            message = message[:279] + "…"
        label = canvas.create_text(64, 36, text=message, anchor="nw", fill=theme["ink"],
                                   width=width-80, font=("Segoe UI", 10))
        height = max(72, canvas.bbox(label)[3] + 15)
        canvas.configure(height=height)
        background = rounded_panel(canvas, 1, 1, width-2, height-2, 15,
                                   fill=theme["panel"], outline=card_line)
        canvas.tag_lower(background)

        work = cursor_work_area()
        right, bottom = (work.right, work.bottom) if work is not None else (
            self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        )
        toast.geometry(f"{width}x{height}+0+0")
        toast.update_idletasks()
        toast.deiconify()
        toast.update_idletasks()
        user = self.overlay.user
        hwnd = user.GetAncestor(toast.winfo_id(), 2)
        style = user.GetWindowLongW(hwnd, -20)
        # Keep the notification click-through and outside task switching.
        user.SetWindowLongW(hwnd, -20, style | 0x20 | 0x08000000 | 0x80)
        user.SetWindowPos(hwnd, ctypes.c_void_p(-1), right-width-16, bottom-height-16,
                          width, height, 0x10 | 0x40)
        start = time.monotonic()
        fade_in, hold, fade_out = 0.24, 3.0, 0.18
        fade_out_start = fade_in + hold

        def animate():
            self.toast_timer = None
            elapsed = time.monotonic() - start
            if elapsed < fade_in:
                toast.attributes("-alpha", 1 - (1 - elapsed / fade_in) ** 3)
                delay = 15
            elif elapsed < fade_out_start:
                toast.attributes("-alpha", 1)
                delay = max(1, math.ceil((fade_out_start - elapsed) * 1000))
            elif elapsed < fade_out_start + fade_out:
                toast.attributes("-alpha", 1 - ((elapsed - fade_out_start) / fade_out) ** 2)
                delay = 15
            else:
                self.dismiss_toast()
                return
            self.toast_timer = toast.after(delay, animate)

        self.toast_timer = toast.after(15, animate)

    def dismiss_toast(self):
        if self.toast_window is None:
            return
        if self.toast_timer is not None:
            self.toast_window.after_cancel(self.toast_timer)
            self.toast_timer = None
        self.toast_window.destroy()
        self.toast_window = None

    def install_input_hooks(self):
        user = ctypes.WinDLL("user32", use_last_error=True)
        kernel = ctypes.windll.kernel32
        hook_proc = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, ctypes.c_size_t, ctypes.c_ssize_t)
        user.SetWindowsHookExW.argtypes = [ctypes.c_int, hook_proc, ctypes.c_void_p, ctypes.c_uint]
        user.SetWindowsHookExW.restype = ctypes.c_void_p
        user.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_size_t, ctypes.c_ssize_t]
        user.CallNextHookEx.restype = ctypes.c_ssize_t
        user.UnhookWindowsHookEx.argtypes = [ctypes.c_void_p]
        user.UnhookWindowsHookEx.restype = ctypes.wintypes.BOOL
        user.GetAsyncKeyState.argtypes = [ctypes.c_int]
        user.GetAsyncKeyState.restype = ctypes.c_short
        kernel.GetModuleHandleW.argtypes = [ctypes.c_wchar_p]
        kernel.GetModuleHandleW.restype = ctypes.c_void_p
        self.input_user = user
        self.input_hooks = []

        @hook_proc
        def mouse_hook(code, message, data):
            if code >= 0:
                event = ctypes.cast(data, ctypes.POINTER(MouseHookData)).contents
                if self.handle_mouse_input(message, event):
                    return 1
            return user.CallNextHookEx(None, code, message, data)

        @hook_proc
        def keyboard_hook(code, message, data):
            if code >= 0:
                key = ctypes.cast(data, ctypes.POINTER(ctypes.wintypes.DWORD)).contents.value
                if key in (0x25, 0x27) and self.handle_stencil_key(key, message):
                    return 1
            return user.CallNextHookEx(None, code, message, data)

        module = kernel.GetModuleHandleW(None)
        errors = []
        for kind, callback, label in ((14, mouse_hook, "мышь"), (13, keyboard_hook, "стрелки")):
            handle = user.SetWindowsHookExW(kind, callback, module, 0)
            if handle:
                self.input_hooks.append((handle, callback))
            else:
                errors.append(f"{self.tr(label)} ({ctypes.get_last_error()})")
        if errors:
            self.status.config(text=self.tr("Не удалось подключить ввод: {errors}", errors=', '.join(errors)), fg="#ff8585")

    def hotkey_down(self):
        return all(self.input_user.GetAsyncKeyState(key) & 0x8000 for key in self.hotkey_keys)

    def gestures_allowed(self):
        return self.figure_editor is None and self.guide_window is None

    def handle_stencil_key(self, key, message):
        if message in (0x0101, 0x0105):  # WM_KEYUP / WM_SYSKEYUP
            return self.pressed_arrows.pop(key, False)
        if key not in self.pressed_arrows:
            claimed = (self.stencils_enabled and self.gestures_allowed()
                       and (self.drawing_button in SIDE_BUTTONS or self.hotkey_down()))
            self.pressed_arrows[key] = claimed
            if claimed:
                self.stencil_steps += -1 if key == 0x25 else 1
        return self.pressed_arrows[key]

    def handle_mouse_input(self, message, event):
        if message == 0x0200:  # WM_MOUSEMOVE
            if self.global_drawing and self.drawing_button in self.pressed_buttons:
                self.capture_point(event.point)
            return False
        if message not in (0x0201, 0x0202, 0x020B, 0x020C):
            return False
        button = (event.mouse_data >> 16) if message in (0x020B, 0x020C) else 0
        if message in (0x0202, 0x020C):  # WM_LBUTTONUP / WM_XBUTTONUP
            if button not in self.pressed_buttons:
                return False
            self.pressed_buttons.remove(button)
            if self.drawing_button == button:
                self.capture_point(event.point)
                if button in SIDE_BUTTONS:
                    self.complete_gesture()
            return True
        if not self.gestures_allowed() or (self.global_drawing and self.drawing_button in self.pressed_buttons):
            return False
        enabled = self.hotkey_down() if button == 0 else button in self.side_buttons
        if not enabled:
            return False
        self.pressed_buttons.add(button)
        self.drawing_button = button
        self.global_drawing = True
        self.global_points = []
        self.capture_point(event.point)
        return True

    def capture_point(self, point):
        pos = (point.x, point.y)
        if not self.global_points or pos != self.global_points[-1]:
            self.global_points.append(pos)

    def complete_gesture(self):
        if len(self.global_points) > 1:
            self.completed_gestures.append(self.global_points)
        self.global_points = []
        self.global_drawing = False
        self.drawing_button = None

    def start_input_poll(self):
        def tick():
            self.poll_global_input()
            self.input_poll = self.root.after(12, tick)

        self.input_poll = self.root.after(20, tick)

    def stop_input_poll(self):
        self.root.after_cancel(self.input_poll)

    def poll_global_input(self):
        if self.pending_launches:
            self.finish_program_launches()
        hotkey = self.hotkey_down()
        if self.drawing_button == 0 and not hotkey:
            self.complete_gesture()
        steps, self.stencil_steps = self.stencil_steps, 0
        if steps:
            names = figure_names(self.custom_figures)
            index = names.index(self.stencil_name.get())
            self.stencil_name.set(names[(index + steps) % len(names)])
        if self.gestures_allowed() and (hotkey or self.drawing_button in SIDE_BUTTONS):
            self.overlay.update(self)
        else:
            self.overlay.hide()
        completed, self.completed_gestures = self.completed_gestures, []
        if self.gestures_allowed():
            for points in completed:
                self.finish_gesture(points)

    def create_tray_icon(self):
        image = Image.new("RGBA", (64, 64))
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((5, 5, 58, 58), radius=12, fill=ACCENT)
        draw.line([(16, 32), (27, 43), (48, 20)], fill=BG, width=5, joint="curve")
        menu=pystray.Menu(
            pystray.MenuItem("Открыть Glyph",lambda icon,item:self.show_from_tray(),default=True),
            pystray.MenuItem("Выход",lambda icon,item:self.root.after(0,self.quit_app)))
        return pystray.Icon("Glyph",image,"Glyph",menu)

    def start_tray(self):
        self.tray_icon = self.create_tray_icon()
        self.tray_icon.run_detached()

    def stop_tray(self):
        if getattr(self, "tray_icon", None):
            self.tray_icon.stop()

    def hide_to_tray(self):
        self.root.withdraw()

    def show_from_tray(self):
        self.root.after(0,self.restore_window)

    def restore_window(self):
        self.root.deiconify()
        self.root.update_idletasks()
        self.enable_taskbar_button()
        self.root.lift()
        self.root.focus_force()

    def quit_app(self):
        self.stop_launches.set()
        self.stop_input_poll()
        self.dismiss_toast()
        for handle, callback in self.input_hooks:
            self.input_user.UnhookWindowsHookEx(handle)
        self.input_hooks.clear()
        if self.stencil_name.get() != self.stencil_saved:
            self.save_profile()
        self.stop_tray()
        self.root.destroy()


if __name__=="__main__":
    kernel, instance = acquire_instance_mutex()
    reset = sys.argv[1:] == ["--reset"]
    if reset and not instance:
        try:
            instance = wait_for_shutdown(kernel)
        except OSError as error:
            ctypes.windll.user32.MessageBoxW(None, str(error), "Glyph", 0x10)
            sys.exit(1)
    if instance:
        try:
            try:
                set_dpi_context = ctypes.windll.user32.SetProcessDpiAwarenessContext
                set_dpi_context.argtypes = [ctypes.c_void_p]
                set_dpi_context(ctypes.c_void_p(-4))
            except AttributeError:
                ctypes.windll.user32.SetProcessDPIAware()
            shell = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID
            shell.argtypes = [ctypes.c_wchar_p]
            shell("Glyph.Portable")
            try:
                import PySide6
            except ModuleNotFoundError as error:
                if error.name != "PySide6":
                    raise
                root = tk.Tk()
                if ICON_PATH.is_file():
                    root.iconbitmap(str(ICON_PATH))
                GestureApp(root)
                root.mainloop()
            else:
                sys.modules["glyph"] = sys.modules[__name__]
                from glyph_qt import reset_profile, run
                if reset:
                    try:
                        reset_profile()
                    except OSError as error:
                        ctypes.windll.user32.MessageBoxW(
                            None, f"Не удалось сбросить Glyph.\nCould not reset Glyph.\n\n{error}", "Glyph", 0x10)
                        sys.exit(1)
                run()
        finally:
            kernel.CloseHandle(instance)

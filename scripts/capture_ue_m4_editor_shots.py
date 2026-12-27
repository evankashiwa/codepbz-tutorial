"""Capture authentic UE 5.8 Editor and DataAsset configuration screenshots for CodePBZ M4.

Runs inside UE 5.8's embedded Python (`UnrealEditor.exe ... -ExecutePythonScript=...`)
using non-blocking Slate tick phases so Win32 clicks and keystrokes are pumped by Slate before capture.
"""

import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import struct
import time
import traceback
import zlib

import unreal

OUT_DIR = Path(__file__).resolve().parents[1] / "m4" / "media"
OUT_DIR.mkdir(parents=True, exist_ok=True)

PW_RENDERFULLCONTENT = 2
SRCCOPY = 0x00CC0020
SW_RESTORE = 9
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_WHEEL = 0x0800
KEYEVENTF_UNICODE = 0x0004
KEYEVENTF_KEYUP = 0x0002
WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_CHAR = 0x0102
MK_LBUTTON = 0x0001

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("union", INPUT_UNION)]


def send_unicode_text(text: str):
    for ch in text:
        code = ord(ch)
        down = INPUT(type=1, union=INPUT_UNION(ki=KEYBDINPUT(0, code, KEYEVENTF_UNICODE, 0, 0)))
        up = INPUT(type=1, union=INPUT_UNION(ki=KEYBDINPUT(0, code, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, 0, 0)))
        user32.SendInput(1, ctypes.byref(down), ctypes.sizeof(INPUT))
        user32.SendInput(1, ctypes.byref(up), ctypes.sizeof(INPUT))


def post_click_window_pos(hwnd: int, rel_x: int, rel_y: int):
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    pt = wintypes.POINT(rect.left + rel_x, rect.top + rel_y)
    user32.ScreenToClient(hwnd, ctypes.byref(pt))
    lparam = ((pt.y & 0xFFFF) << 16) | (pt.x & 0xFFFF)
    user32.SetCursorPos(rect.left + rel_x, rect.top + rel_y)
    user32.PostMessageW(hwnd, WM_MOUSEMOVE, 0, lparam)
    user32.PostMessageW(hwnd, WM_LBUTTONDOWN, MK_LBUTTON, lparam)
    user32.PostMessageW(hwnd, WM_LBUTTONUP, 0, lparam)


def post_type_text(hwnd: int, text: str):
    for ch in text:
        user32.PostMessageW(hwnd, WM_CHAR, ord(ch), 0)


def click_window_pos(hwnd: int, rel_x: int, rel_y: int, shift: bool = False):
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    user32.keybd_event(0x12, 0, 0, 0)
    user32.keybd_event(0x12, 0, KEYEVENTF_KEYUP, 0)
    user32.SetForegroundWindow(hwnd)
    user32.SetCursorPos(rect.left + rel_x, rect.top + rel_y)
    if shift:
        user32.keybd_event(0x10, 0, 0, 0)
    user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
    if shift:
        user32.keybd_event(0x10, 0, KEYEVENTF_KEYUP, 0)


def scroll_window_pos(hwnd: int, rel_x: int, rel_y: int, delta: int):
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    user32.SetForegroundWindow(hwnd)
    user32.SetCursorPos(rect.left + rel_x, rect.top + rel_y)
    user32.mouse_event(MOUSEEVENTF_WHEEL, 0, 0, delta, 0)


def send_vk(vk_code: int):
    user32.keybd_event(vk_code, 0, 0, 0)
    user32.keybd_event(vk_code, 0, KEYEVENTF_KEYUP, 0)


def write_png_from_bgra(path: Path, width: int, height: int, bgra_bytes: bytes):
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    rows = bytearray()
    stride = width * 4
    mv = memoryview(bgra_bytes)
    for y in range(height):
        rows.append(0)
        row = mv[y * stride:(y + 1) * stride]
        rgb_row = bytearray(width * 3)
        rgb_row[0::3] = row[2::4]
        rgb_row[1::3] = row[1::4]
        rgb_row[2::3] = row[0::4]
        rows.extend(rgb_row)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(rows), level=6)
    png_data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
    path.write_bytes(png_data)


def buffer_luma_stats(bgra_bytes: bytes, width: int, height: int):
    step = max(1, (width * height) // 4000) * 4
    samples = bgra_bytes[::step]
    if not samples:
        return 0.0, 0.0
    n = len(samples)
    mean = sum(samples) / n
    var = sum((x - mean) ** 2 for x in samples) / n
    return mean, var ** 0.5


def enum_process_windows(pid: int):
    windows = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def callback(hwnd, _lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        proc_id = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(proc_id))
        if proc_id.value != pid:
            return True
        rect = wintypes.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        w = rect.right - rect.left
        h = rect.bottom - rect.top
        if w < 300 or h < 200:
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        windows.append((hwnd, buf.value, (rect.left, rect.top, rect.right, rect.bottom), w * h))
        return True

    user32.EnumWindows(callback, 0)
    return windows


def pick_target_window(pid: int, title_hint: str = ""):
    wins = enum_process_windows(pid)
    if not wins:
        return None
    if title_hint:
        low = title_hint.lower()
        for item in wins:
            if low in item[1].lower():
                return item
    fg = user32.GetForegroundWindow()
    for item in wins:
        if item[0] == fg:
            return item
    wins.sort(key=lambda x: x[3], reverse=True)
    return wins[0]


def prepare_window(hwnd: int, target_w: int = 1600, target_h: int = 960):
    user32.ShowWindow(hwnd, SW_RESTORE)
    screen_w = user32.GetSystemMetrics(0)
    screen_h = user32.GetSystemMetrics(1)
    w = min(target_w, max(1280, screen_w - 40))
    h = min(target_h, max(820, screen_h - 60))
    x = max(0, (screen_w - w) // 2)
    y = max(0, (screen_h - h) // 2)
    user32.MoveWindow(hwnd, x, y, w, h, True)
    user32.SetForegroundWindow(hwnd)
    return w, h


def capture_hwnd_bgra(hwnd: int, use_screen_blt: bool = False):
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    w = rect.right - rect.left
    h = rect.bottom - rect.top
    if w <= 0 or h <= 0:
        return None, 0, 0

    src_dc = user32.GetDC(0) if use_screen_blt else user32.GetWindowDC(hwnd)
    mem_dc = gdi32.CreateCompatibleDC(src_dc)
    bmp = gdi32.CreateCompatibleBitmap(src_dc, w, h)
    old_obj = gdi32.SelectObject(mem_dc, bmp)

    if use_screen_blt:
        ok = gdi32.BitBlt(mem_dc, 0, 0, w, h, src_dc, rect.left, rect.top, SRCCOPY)
    else:
        ok = user32.PrintWindow(hwnd, mem_dc, PW_RENDERFULLCONTENT)

    bmi = BITMAPINFO()
    bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bmi.bmiHeader.biWidth = w
    bmi.bmiHeader.biHeight = -h
    bmi.bmiHeader.biPlanes = 1
    bmi.bmiHeader.biBitCount = 32
    bmi.bmiHeader.biCompression = 0

    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mem_dc, bmp, 0, h, buf, ctypes.byref(bmi), 0)

    gdi32.SelectObject(mem_dc, old_obj)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mem_dc)
    user32.ReleaseDC(0 if use_screen_blt else hwnd, src_dc)

    if not ok:
        return None, w, h
    return bytes(buf), w, h


def check_endure_selection(bgra: bytes, width: int, height: int):
    """Reject empty Details panels and missed clicks before replacing the tutorial image."""
    if (width, height) != (1600, 960):
        raise RuntimeError("Endure notify selection requires the 1600x960 Montage editor layout")

    # UE 5.8's dark theme draws a blue selection over the purple notify. Inspect
    # only the first window of PBZ_Track_3, excluding handles and adjacent rows.
    selected = 0
    for y in range(786, 805):
        for x in range(658, 735):
            pos = (y * width + x) * 4
            b, g, r = bgra[pos:pos + 3]
            if b > 150 and g > 95 and r < 75:
                selected += 1
    # Look for text in the value column, below the search box and category names.
    value_rows = sum(
        any(bgra[(y * width + x) * 4 + 2] > 145 for x in range(1360, 1500))
        for y in range(200, 450)
    )
    if selected < 30 or value_rows < 12:
        raise RuntimeError(f"Check Endure selection and Details values ({selected=}, {value_rows=})")


def capture_prepared_window(hwnd: int, title: str, out_path: Path, check=None):
    bgra, w, h = capture_hwnd_bgra(hwnd, use_screen_blt=False)
    mean, std = buffer_luma_stats(bgra, w, h) if bgra else (0.0, 0.0)
    if bgra is None or mean < 6.0 or std < 4.0:
        unreal.log_warning(f"[UE-SHOT-M4] PrintWindow low variance ({mean:.1f}, {std:.1f}) for {out_path.name}, trying BitBlt on {title!r}")
        user32.SetForegroundWindow(hwnd)
        bgra, w, h = capture_hwnd_bgra(hwnd, use_screen_blt=True)

    if not bgra:
        unreal.log_error(f"[UE-SHOT-M4] Capture failed for {out_path.name}")
        return False

    if check:
        check(bgra, w, h)
    write_png_from_bgra(out_path, w, h, bgra)
    unreal.log(f"[UE-SHOT-M4] Saved {out_path.name} ({w}x{h}) from window {title!r}")
    return True


class M4EditorScreenshotRunner:
    def __init__(self):
        self.asset_editor = unreal.get_editor_subsystem(unreal.AssetEditorSubsystem)
        self.level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        self.opened_assets = []
        self.step_idx = 0
        self.phase = "setup"
        self.phase_start = time.monotonic()
        self.ui_queue = []
        self.wait_until = 0.0
        self.active_hwnd = None
        self.active_title = ""
        self.handle = None

        raw_filter = os.environ.get("PBZ_SHOT_FILTER", "").strip()
        only_set = {s.strip() for s in raw_filter.split(",") if s.strip()} if raw_filter else None

        all_tasks = [
            {
                "name": "ue_m4_content_combat_assets.png",
                "delay": 2.8,
                "hint": "CodePBZ - Unreal Editor",
                "fn": self.open_content_browser_m4,
                "ui": [],
            },
            {
                "name": "ue_m4_hitreactset_tang.png",
                "delay": 2.6,
                "hint": "DA_HitReactSet_TangBlade",
                "fn": lambda: self.open_asset("/Game/PBZ/Combat/DA_HitReactSet_TangBlade"),
                "ui": [
                    ("click", 120, 152, 0.30),
                    ("type", "Slomo", 0.70),
                ],
            },
            {
                "name": "ue_m4_hitreactset_double.png",
                "delay": 2.6,
                "hint": "DA_HitReactSet_DoubleBlade",
                "fn": lambda: self.open_asset("/Game/PBZ/Combat/DA_HitReactSet_DoubleBlade"),
                "ui": [
                    ("click", 120, 152, 0.30),
                    ("type", "Slomo", 0.70),
                ],
            },
            {
                "name": "ue_m4_hitreactset_spearman.png",
                "delay": 2.6,
                "hint": "DA_HitReactSet_SpearMan",
                "fn": lambda: self.open_asset("/Game/PBZ/Combat/DA_HitReactSet_SpearMan"),
                "ui": [
                    ("click", 120, 152, 0.30),
                    ("type", "Break", 0.70),
                ],
            },
            {
                "name": "ue_m4_montage_spear_endure.png",
                "delay": 3.5,
                "hint": "AM_PBZ_SpearMan_Skill_01_BlueEye",
                "fn": lambda: self.open_asset("/Game/PBZ/Animation/Montages/SpearMan/AM_PBZ_SpearMan_Skill_01_BlueEye"),
                "check": check_endure_selection,
                "ui": [
                    ("post_click", 573, 902, 0.30),
                    ("post_click", 478, 902, 0.35),
                    # First PBZ_Track_3 window, PBZ|Endure: Endure Level 2, Poise Multiplier 1.5.
                    ("post_click", 695, 795, 0.50),
                    ("post_click", 1260, 152, 0.30),
                    ("post_type", "Endure", 0.75),
                ],
            },
            {
                "name": "ue_m4_escape_heroconfig.png",
                "delay": 3.2,
                "hint": "DA_HeroConfig_Hun",
                "fn": lambda: self.open_asset("/Game/PBZ/Character/DA_HeroConfig_Hun"),
                "ui": [
                    ("click", 220, 152, 0.35),
                    ("click", 220, 152, 0.35),
                    ("type", "Escape", 0.80),
                ],
            },
            {
                "name": "ue_m4_montage_roll_escape.png",
                "delay": 4.8,
                "hint": "AM_Hun_Tang_Roll_B",
                "fn": lambda: self.open_asset("/Game/PBZ/Combat/Escape/AM_Hun_Tang_Roll_B"),
                "ui": [
                    ("post_click", 573, 902, 0.35),
                    ("post_click", 478, 902, 0.40),
                ],
            },
            {
                "name": "ue_m4_exec_da_double02.png",
                "delay": 2.6,
                "hint": "DA_Execution_DoubleBlade_02",
                "fn": lambda: self.open_asset("/Game/PBZ/Combat/DA_Execution_DoubleBlade_02"),
                "ui": [
                    ("click", 120, 152, 0.30),
                    ("type", "Speed", 0.70),
                ],
            },
            {
                "name": "ue_m4_exec_da_spearman.png",
                "delay": 2.6,
                "hint": "DA_Execution_SpearMan_Purple_01",
                "fn": lambda: self.open_asset("/Game/PBZ/Combat/DA_Execution_SpearMan_Purple_01"),
                "ui": [
                    ("click", 120, 152, 0.30),
                    ("type", "Sec", 0.70),
                ],
            },
            {
                "name": "ue_m4_exec_da_tang01.png",
                "delay": 2.6,
                "hint": "DA_Execution_TangBlade_01",
                "fn": lambda: self.open_asset("/Game/PBZ/Combat/DA_Execution_TangBlade_01"),
                "ui": [
                    ("click", 120, 152, 0.30),
                    ("type", "Regen", 0.70),
                ],
            },
            {
                "name": "ue_m4_bandit_visuals_policy.png",
                "delay": 2.6,
                "hint": "DA_Bandit_Visuals",
                "fn": lambda: self.open_asset("/Game/PBZ/Character/DA_Bandit_Visuals"),
                "ui": [
                    ("click", 120, 152, 0.30),
                    ("type", "Exec", 0.70),
                ],
            },
            {
                "name": "ue_m4_spearman_visuals_policy.png",
                "delay": 2.6,
                "hint": "DA_SpearMan_Visuals",
                "fn": lambda: self.open_asset("/Game/PBZ/Character/DA_SpearMan_Visuals"),
                "ui": [
                    ("click", 120, 152, 0.30),
                    ("type", "Exec", 0.70),
                ],
            },
            {
                "name": "ue_m4_hitreactset_bandit.png",
                "delay": 2.6,
                "hint": "DA_HitReactSet_Bandit",
                "fn": lambda: self.open_asset("/Game/PBZ/Combat/DA_HitReactSet_Bandit"),
                "ui": [
                    ("click", 120, 152, 0.30),
                    ("type", "Sound", 0.70),
                ],
            },
            {
                "name": "ue_m4_mat_blood_decal.png",
                "delay": 3.8,
                "hint": "M_PBZ_BloodDecal",
                "fn": lambda: self.open_asset("/Game/PBZ/VFX/Materials/M_PBZ_BloodDecal"),
                "ui": [],
            },
            {
                "name": "ue_m4_mat_blood_spray.png",
                "delay": 3.8,
                "hint": "M_PBZ_BloodSpray",
                "fn": lambda: self.open_asset("/Game/PBZ/VFX/Materials/M_PBZ_BloodSpray"),
                "ui": [],
            },
        ]

        self.tasks = [t for t in all_tasks if (only_set is None or t["name"] in only_set)]

    def cleanup_current(self):
        for asset in self.opened_assets:
            try:
                self.asset_editor.close_all_editors_for_asset(asset)
            except Exception:
                pass
        self.opened_assets.clear()

    def open_content_browser_m4(self):
        self.level_editor.load_level("/Game/Maps/CombatRoom")
        unreal.EditorAssetLibrary.sync_browser_to_objects([
            "/Game/PBZ/Combat/DA_Execution_SpearMan_Purple_01",
            "/Game/PBZ/Combat/DA_Execution_TangBlade_01",
            "/Game/PBZ/Combat/DA_HitReactSet_TangBlade",
            "/Game/PBZ/Combat/DA_HitReactSet_Bandit",
        ])

    def open_asset(self, asset_path: str):
        asset = unreal.EditorAssetLibrary.load_asset(asset_path)
        if not asset:
            raise RuntimeError(f"Failed to load asset {asset_path}")
        self.opened_assets.append(asset)
        self.asset_editor.open_editor_for_assets([asset])

    def tick(self, _delta: float):
        try:
            now = time.monotonic()
            if self.step_idx >= len(self.tasks):
                self.cleanup_current()
                unreal.unregister_slate_post_tick_callback(self.handle)
                unreal.log("[UE-SHOT-M4] All editor screenshots completed, quitting editor.")
                unreal.EditorPythonScripting.set_keep_python_script_alive(False)
                unreal.SystemLibrary.quit_editor()
                return

            task = self.tasks[self.step_idx]
            if self.phase == "setup":
                if now - self.phase_start < 1.5 and self.step_idx == 0:
                    return
                self.cleanup_current()
                unreal.log(f"[UE-SHOT-M4] Preparing {task['name']}")
                try:
                    task["fn"]()
                    self.wait_until = time.monotonic() + task["delay"]
                    self.phase = "prepare"
                except Exception:
                    unreal.log_error(f"[UE-SHOT-M4] Task setup failed for {task['name']}:\n" + traceback.format_exc())
                    self.step_idx += 1
                    self.phase = "setup"
                    self.phase_start = time.monotonic()

            elif self.phase == "prepare":
                if now < self.wait_until:
                    return
                win = pick_target_window(os.getpid(), task["hint"])
                if not win:
                    unreal.log_error(f"[UE-SHOT-M4] No visible window for {task['name']}")
                    self.step_idx += 1
                    self.phase = "setup"
                    return
                self.active_hwnd, self.active_title, _, _ = win
                prepare_window(self.active_hwnd)
                self.ui_queue = list(task.get("ui") or [])
                self.wait_until = now + 0.65
                self.phase = "ui" if self.ui_queue else "capture"

            elif self.phase == "ui":
                if now < self.wait_until:
                    return
                if self.ui_queue:
                    act = self.ui_queue.pop(0)
                    if act[0] == "click":
                        click_window_pos(self.active_hwnd, act[1], act[2], False)
                        self.wait_until = now + act[3]
                    elif act[0] == "post_click":
                        post_click_window_pos(self.active_hwnd, act[1], act[2])
                        self.wait_until = now + act[3]
                    elif act[0] == "post_type":
                        post_type_text(self.active_hwnd, act[1])
                        self.wait_until = now + act[2]
                    elif act[0] == "type":
                        send_unicode_text(act[1])
                        self.wait_until = now + act[2]
                    elif act[0] == "wheel":
                        scroll_window_pos(self.active_hwnd, act[1], act[2], act[3])
                        self.wait_until = now + act[4]
                    elif act[0] == "vk":
                        send_vk(act[1])
                        self.wait_until = now + act[2]
                if not self.ui_queue:
                    self.phase = "capture"

            elif self.phase == "capture":
                if now < self.wait_until:
                    return
                try:
                    capture_prepared_window(self.active_hwnd, self.active_title, OUT_DIR / task["name"], task.get("check"))
                except Exception:
                    unreal.log_error(f"[UE-SHOT-M4] Capture failed for {task['name']}:\n" + traceback.format_exc())
                self.step_idx += 1
                self.phase = "setup"
                self.phase_start = time.monotonic()

        except Exception:
            unreal.log_error("[UE-SHOT-M4] Exception:\n" + traceback.format_exc())
            self.cleanup_current()
            unreal.unregister_slate_post_tick_callback(self.handle)
            unreal.EditorPythonScripting.set_keep_python_script_alive(False)
            unreal.SystemLibrary.quit_editor()

    def start(self):
        unreal.EditorPythonScripting.set_keep_python_script_alive(True)
        self.handle = unreal.register_slate_post_tick_callback(self.tick)


RUNNER = M4EditorScreenshotRunner()
RUNNER.start()

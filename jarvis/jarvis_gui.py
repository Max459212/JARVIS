# -*- coding: utf-8 -*-
"""
ДЖАРВІС 3.0 — сильніша версія для дипломної роботи.

Можливості:
- Google Speech Recognition для голосу;
- локальний AI через Ollama, модель gemma3:1b;
- відкриття програм: Opera GX, Chrome, Edge, Firefox, Steam, Discord, Spotify, Telegram, VS Code тощо;
- якщо програми немає — відкриває пошук Google у вибраному браузері;
- пошук у Google / YouTube без ручного введення;
- керування мишею та клавіатурою через pyautogui;
- історія команд і просте навчання псевдонімів у файлі learned_commands.json;
- опціональний аналіз екрана через Ollama vision-модель, якщо вона встановлена.
"""

import base64
import datetime as _dt
import json
import os
import platform
import queue
import re
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import tkinter as tk
from tkinter import messagebox, ttk

APP_NAME = "Джарвіс"
APP_VERSION = "3.6-UA-Screen-Mouse-Learning"
BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "commands_uk.json"
LEARNED_PATH = BASE_DIR / "learned_commands.json"
HISTORY_PATH = BASE_DIR / "command_history.jsonl"
SCREENSHOT_PATH = BASE_DIR / "screen.png"
GAME_PATHS_PATH = BASE_DIR / "game_paths.json"
DEFAULT_FOLDER = Path.home() / "Desktop" / "Jarvis"

DEFAULT_CONFIG = {
    "assistant_name": "джарвіс",
    "confidence_threshold": 0.58,
    "speech_language": "uk-UA",
    "voice_timeout_seconds": 5,
    "phrase_time_limit_seconds": 8,
    "ollama_base_url": "http://127.0.0.1:11434",
    "ollama_model": "gemma3:1b",
    "ollama_vision_model": "llava:7b",
    "ollama_timeout_seconds": 120,
    "preferred_browser": "Opera GX",
    "speak_enabled": True,
    "speak_ai_answers": False,
    "wake_word_required": False,
    "assistant_active": True,
    "auto_execute_voice": True,
    "auto_learning_enabled": True,
    "auto_context_seconds": 45,
    "tts_prefer_ukrainian": True,
    "tts_engine": "edge_tts",
    "edge_tts_voice": "uk-UA-OstapNeural",
    "game_scan_enabled": True,
    "commands": {
        "open_google": ["відкрий гугл", "запусти google", "google", "открой гугл", "гугл"],
        "open_youtube": ["відкрий ютуб", "запусти youtube", "youtube", "открой ютуб", "ютуб"],
        "open_browser": ["відкрий браузер", "запусти браузер", "браузер", "открой браузер"],
        "open_opera_gx": ["відкрий opera gx", "відкрий опера gx", "запусти опера gx", "опера gx", "открой оперу gx"],
        "open_steam": ["відкрий steam", "відкрий стім", "запусти стім", "открой стим", "стім", "steam"],
        "open_discord": ["відкрий discord", "відкрий діскорд", "запусти дискорд", "открой дискорд", "discord", "дискорд"],
        "open_spotify": ["відкрий spotify", "відкрий спотіфай", "запусти спотіфай", "открой спотифай", "spotify", "спотіфай", "спотифай"],
        "open_telegram": ["відкрий telegram", "відкрий телеграм", "запусти телеграм", "открой телеграм", "telegram"],
        "open_notepad": ["відкрий блокнот", "запусти блокнот", "нотатник", "блокнот", "открой блокнот"],
        "open_calculator": ["відкрий калькулятор", "запусти калькулятор", "калькулятор", "открой калькулятор"],
        "create_folder": ["створи папку", "створити папку", "нова папка", "создай папку"],
        "alt_tab": ["перемкни вікно", "наступне вікно", "альт таб", "alt tab"],
        "volume_up": ["збільш гучність", "гучніше", "додай звук", "сделай громче"],
        "volume_down": ["зменш гучність", "тихіше", "зменши звук", "сделай тише"],
        "mouse_left": ["миша вліво", "мишку вліво", "курсор вліво", "мышку влево"],
        "mouse_right": ["миша вправо", "мишку вправо", "курсор вправо", "мышку вправо"],
        "mouse_up": ["миша вгору", "мишку вверх", "курсор вверх", "мышку вверх"],
        "mouse_down": ["миша вниз", "мишку вниз", "курсор вниз", "мышку вниз"],
        "mouse_click": ["клік", "натисни мишкою", "клацни", "клик"],
        "scroll_down": ["прокрути вниз", "скрол вниз", "листай вниз"],
        "scroll_up": ["прокрути вгору", "скрол вверх", "листай вверх"],
        "screen": ["що на екрані", "подивись на екран", "аналіз екрана", "що ти бачиш на екрані"],
        "time_now": ["котра година", "скільки часу", "який час"],
        "date_today": ["яка сьогодні дата", "сьогоднішня дата", "який сьогодні день"],
        "help": ["що ти вмієш", "довідка", "команди", "помощь"],
        "open_news": ["відкрий новини", "відкрий новости", "покажи новини", "покажи новости", "новини", "новости"],
        "ai_help": ["поясни", "що таке", "розкажи", "запитай", "чому", "як зробити"],
        "exit": ["завершити роботу", "закрийся", "вийти"]
    }
}

APP_ALIASES = {
    "steam": ["steam", "стім", "стим"],
    "discord": ["discord", "діскорд", "дискорд"],
    "spotify": ["spotify", "спотіфай", "спотифай"],
    "telegram": ["telegram", "телеграм"],
    "opera gx": ["opera gx", "опера gx", "опера джі екс", "опера"],
    "chrome": ["chrome", "хром", "google chrome"],
    "edge": ["edge", "едж", "microsoft edge"],
    "firefox": ["firefox", "файрфокс"],
    "brave": ["brave", "брейв"],
    "notepad": ["notepad", "блокнот", "нотатник"],
    "calculator": ["calculator", "калькулятор"],
    "vscode": ["visual studio code", "vs code", "vscode", "код"],
    "epic games": ["epic games", "епік", "эпик"],
    "battle.net": ["battle net", "battle.net", "батлнет"],
    "minecraft": ["minecraft", "майнкрафт"],
    "roblox": ["roblox", "роблокс"],
    "fortnite": ["fortnite", "фортнайт"],
    "valorant": ["valorant", "валорант"],
    "league of legends": ["league of legends", "лол", "ліга легенд", "лига легенд"],
    "counter strike": ["counter strike", "counter-strike", "cs2", "кс", "контра"],
    "dota 2": ["dota 2", "дота", "дота 2"],
    "gta": ["gta", "гта", "grand theft auto"],
    "genshin impact": ["genshin impact", "геншин"],
    "world of tanks": ["world of tanks", "танки", "ворлд оф танкс"],
}

APP_SEARCH_TERMS = {
    "steam": "Steam official download",
    "discord": "Discord official download",
    "spotify": "Spotify official download",
    "telegram": "Telegram Desktop official download",
    "opera gx": "Opera GX official download",
    "chrome": "Google Chrome official download",
    "firefox": "Firefox official download",
    "brave": "Brave browser official download",
    "vscode": "Visual Studio Code official download",
    "epic games": "Epic Games Launcher official download",
    "battle.net": "Battle.net official download",
    "minecraft": "Minecraft official launcher download",
    "roblox": "Roblox official download",
    "fortnite": "Fortnite official Epic Games",
    "valorant": "Valorant official download",
    "league of legends": "League of Legends official download",
    "counter strike": "Counter Strike 2 Steam",
    "dota 2": "Dota 2 Steam",
    "gta": "Grand Theft Auto official",
    "genshin impact": "Genshin Impact official download",
    "world of tanks": "World of Tanks official download",
}


def read_json(path: Path, default):
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        pass
    return default


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=4), encoding="utf-8")


@dataclass
class CommandResult:
    ok: bool
    message: str
    speak: bool = True


class BrowserLauncher:
    BROWSERS = {
        "Opera GX": [
            r"%LOCALAPPDATA%\Programs\Opera GX\opera.exe",
            r"%PROGRAMFILES%\Opera GX\opera.exe",
            r"%PROGRAMFILES(X86)%\Opera GX\opera.exe",
        ],
        "Chrome": [
            r"%PROGRAMFILES%\Google\Chrome\Application\chrome.exe",
            r"%PROGRAMFILES(X86)%\Google\Chrome\Application\chrome.exe",
            r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe",
        ],
        "Edge": [
            r"%PROGRAMFILES(X86)%\Microsoft\Edge\Application\msedge.exe",
            r"%PROGRAMFILES%\Microsoft\Edge\Application\msedge.exe",
        ],
        "Firefox": [
            r"%PROGRAMFILES%\Mozilla Firefox\firefox.exe",
            r"%PROGRAMFILES(X86)%\Mozilla Firefox\firefox.exe",
        ],
        "Brave": [
            r"%PROGRAMFILES%\BraveSoftware\Brave-Browser\Application\brave.exe",
            r"%PROGRAMFILES(X86)%\BraveSoftware\Brave-Browser\Application\brave.exe",
            r"%LOCALAPPDATA%\BraveSoftware\Brave-Browser\Application\brave.exe",
        ],
    }

    @staticmethod
    def _expand(path: str) -> Path:
        return Path(os.path.expandvars(path))

    @classmethod
    def find_exe(cls, browser_name: str) -> Optional[Path]:
        for candidate in cls.BROWSERS.get(browser_name, []):
            path = cls._expand(candidate)
            if path.exists():
                return path
        return None

    @classmethod
    def open_url(cls, url: str, preferred: str = "Opera GX") -> Tuple[bool, str]:
        order = [preferred, "Opera GX", "Chrome", "Edge", "Firefox", "Brave"]
        seen = set()
        for browser in order:
            if not browser or browser in seen:
                continue
            seen.add(browser)
            exe = cls.find_exe(browser)
            if exe:
                subprocess.Popen([str(exe), url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True, browser
        webbrowser.open(url)
        return True, "браузері за замовчуванням"


class AppLauncher:
    """Пошук і запуск програм на Windows."""

    COMMON = {
        "steam": [
            r"%PROGRAMFILES(X86)%\Steam\steam.exe",
            r"%PROGRAMFILES%\Steam\steam.exe",
        ],
        "discord": [
            r"%LOCALAPPDATA%\Discord\Update.exe",
            r"%LOCALAPPDATA%\Discord\app-*\Discord.exe",
        ],
        "spotify": [
            r"%APPDATA%\Spotify\Spotify.exe",
            r"%LOCALAPPDATA%\Microsoft\WindowsApps\Spotify.exe",
        ],
        "telegram": [
            r"%APPDATA%\Telegram Desktop\Telegram.exe",
            r"%LOCALAPPDATA%\Programs\Telegram Desktop\Telegram.exe",
        ],
        "vscode": [
            r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe",
            r"%PROGRAMFILES%\Microsoft VS Code\Code.exe",
        ],
        "epic games": [
            r"%PROGRAMFILES(X86)%\Epic Games\Launcher\Portal\Binaries\Win64\EpicGamesLauncher.exe",
            r"%PROGRAMFILES%\Epic Games\Launcher\Portal\Binaries\Win64\EpicGamesLauncher.exe",
        ],
        "battle.net": [
            r"%PROGRAMFILES(X86)%\Battle.net\Battle.net Launcher.exe",
            r"%PROGRAMFILES%\Battle.net\Battle.net Launcher.exe",
        ],
        "minecraft": [
            r"%PROGRAMFILES(X86)%\Minecraft Launcher\MinecraftLauncher.exe",
            r"%PROGRAMFILES%\Minecraft Launcher\MinecraftLauncher.exe",
            r"%LOCALAPPDATA%\Programs\Minecraft Launcher\MinecraftLauncher.exe",
        ],
        "roblox": [
            r"%LOCALAPPDATA%\Roblox\Versions\*\RobloxPlayerBeta.exe",
        ],
        "valorant": [
            r"%PROGRAMDATA%\Microsoft\Windows\Start Menu\Programs\Riot Games\VALORANT.lnk",
            r"%PROGRAMFILES%\Riot Games\Riot Client\RiotClientServices.exe",
        ],
        "fortnite": [
            r"%PROGRAMDATA%\Microsoft\Windows\Start Menu\Programs\Fortnite.lnk",
            r"%PROGRAMFILES%\Epic Games\Fortnite\FortniteGame\Binaries\Win64\FortniteLauncher.exe",
        ],
        "league of legends": [
            r"%PROGRAMDATA%\Microsoft\Windows\Start Menu\Programs\League of Legends.lnk",
            r"%PROGRAMFILES%\Riot Games\League of Legends\LeagueClient.exe",
        ],
        "genshin impact": [
            r"%PROGRAMFILES%\Genshin Impact\launcher.exe",
            r"%PROGRAMFILES(X86)%\Genshin Impact\launcher.exe",
        ],
        "world of tanks": [
            r"%PROGRAMDATA%\Microsoft\Windows\Start Menu\Programs\Wargaming.net Game Center.lnk",
            r"%PROGRAMFILES(X86)%\Wargaming.net\GameCenter\wgc.exe",
        ],
        "opera gx": BrowserLauncher.BROWSERS["Opera GX"],
        "chrome": BrowserLauncher.BROWSERS["Chrome"],
        "edge": BrowserLauncher.BROWSERS["Edge"],
        "firefox": BrowserLauncher.BROWSERS["Firefox"],
        "brave": BrowserLauncher.BROWSERS["Brave"],
    }

    @staticmethod
    def _glob_expand(pattern: str) -> List[Path]:
        import glob
        pattern = os.path.expandvars(pattern)
        return [Path(p) for p in glob.glob(pattern) if Path(p).exists()]

    @classmethod
    def normalize_app_name(cls, text: str) -> Optional[str]:
        t = text.lower()
        best = None
        best_score = 0.0
        for app, aliases in APP_ALIASES.items():
            for a in aliases:
                if a in t:
                    return app
                score = SequenceMatcher(None, t, a).ratio()
                if score > best_score:
                    best, best_score = app, score
        if best_score >= 0.72:
            return best
        return None

    @classmethod
    def find_exe(cls, app_name: str) -> Optional[Path]:
        app_name = app_name.lower().strip()
        if app_name in ["notepad", "calculator"]:
            return None
        for pattern in cls.COMMON.get(app_name, []):
            found = cls._glob_expand(pattern)
            if found:
                return found[-1]
        # Search start menu shortcuts by name
        if platform.system().lower() == "windows":
            start_dirs = cls.start_menu_dirs()
            aliases = APP_ALIASES.get(app_name, [app_name])
            for base in start_dirs:
                if not base.exists():
                    continue
                for shortcut in base.rglob("*.lnk"):
                    name = shortcut.stem.lower()
                    if any(a in name for a in aliases):
                        return shortcut
        return None

    @classmethod
    def start_menu_dirs(cls) -> List[Path]:
        if platform.system().lower() != "windows":
            return []
        return [
            Path(os.environ.get("APPDATA", "")) / r"Microsoft\Windows\Start Menu\Programs",
            Path(os.environ.get("PROGRAMDATA", "")) / r"Microsoft\Windows\Start Menu\Programs",
            Path.home() / "Desktop",
            Path(os.environ.get("PUBLIC", r"C:\Users\Public")) / "Desktop",
        ]

    @classmethod
    def _score_name(cls, query: str, name: str) -> float:
        q = cls._simple(query)
        n = cls._simple(name)
        if not q or not n:
            return 0.0
        if q == n:
            return 1.0
        if q in n or n in q:
            return 0.92
        q_words = set(q.split())
        n_words = set(n.split())
        overlap = len(q_words & n_words) / max(1, len(q_words | n_words))
        return max(SequenceMatcher(None, q, n).ratio(), overlap)

    @staticmethod
    def _simple(text: str) -> str:
        text = text.lower().replace("ё", "е")
        for a, b in {
            "стім": "steam", "стим": "steam", "майнкрафт": "minecraft", "роблокс": "roblox",
            "фортнайт": "fortnite", "валорант": "valorant", "дота": "dota 2", "гта": "gta",
            "танки": "world of tanks", "кс": "counter strike", "контра": "counter strike",
        }.items():
            text = text.replace(a, b)
        text = re.sub(r"[^а-яіїєa-z0-9\s]", " ", text, flags=re.IGNORECASE)
        return re.sub(r"\s+", " ", text).strip()

    @classmethod
    def find_shortcut_by_query(cls, query: str) -> Optional[Path]:
        """Шукає встановлену програму або гру за назвою у меню Пуск/на робочому столі."""
        q = cls._simple(query)
        if not q:
            return None
        best_path = None
        best_score = 0.0
        for base in cls.start_menu_dirs():
            if not base.exists():
                continue
            for ext in ("*.lnk", "*.url", "*.exe"):
                try:
                    iterator = base.rglob(ext)
                except Exception:
                    continue
                for item in iterator:
                    name = item.stem
                    score = cls._score_name(q, name)
                    if score >= 0.90:
                        return item
                    if score > best_score:
                        best_path, best_score = item, score
        return best_path if best_score >= 0.58 else None

    @classmethod
    def steam_library_dirs(cls) -> List[Path]:
        """Знаходить бібліотеки Steam, включно з дисками D/E, якщо вони записані у libraryfolders.vdf."""
        dirs: List[Path] = []
        candidates = [
            Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")) / "Steam",
            Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "Steam",
        ]
        for root in candidates:
            if (root / "steamapps").exists():
                dirs.append(root)
            vdf = root / "steamapps" / "libraryfolders.vdf"
            if vdf.exists():
                try:
                    txt = vdf.read_text(encoding="utf-8", errors="ignore")
                    for m in re.finditer(r'"path"\s+"([^\"]+)"', txt):
                        path = Path(m.group(1).replace('\\\\', '\\'))
                        if path.exists():
                            dirs.append(path)
                    # старий формат Steam: "1" "D:\\SteamLibrary"
                    for m in re.finditer(r'"\d+"\s+"([A-Za-z]:[^\"]+)"', txt):
                        path = Path(m.group(1).replace('\\\\', '\\'))
                        if path.exists():
                            dirs.append(path)
                except Exception:
                    pass
        # типові назви бібліотек на інших дисках
        for drive in "CDEFGH":
            for tail in ["SteamLibrary", r"Games\SteamLibrary", r"Steam\steamapps"]:
                path = Path(f"{drive}:\\") / tail
                if path.exists():
                    dirs.append(path if path.name != "steamapps" else path.parent)
        unique: List[Path] = []
        seen = set()
        for d in dirs:
            key = str(d).lower()
            if key not in seen:
                seen.add(key)
                unique.append(d)
        return unique

    @classmethod
    def find_steam_game_uri(cls, query: str) -> Optional[Tuple[str, str]]:
        """Повертає (steam://rungameid/ID, назва), якщо гра встановлена у Steam."""
        q = cls._simple(query)
        best = None
        best_score = 0.0
        for lib in cls.steam_library_dirs():
            steamapps = lib / "steamapps"
            if not steamapps.exists():
                continue
            for manifest in steamapps.glob("appmanifest_*.acf"):
                try:
                    txt = manifest.read_text(encoding="utf-8", errors="ignore")
                    appid_m = re.search(r'"appid"\s+"(\d+)"', txt)
                    name_m = re.search(r'"name"\s+"([^\"]+)"', txt)
                    installdir_m = re.search(r'"installdir"\s+"([^\"]+)"', txt)
                    if not appid_m:
                        continue
                    name = name_m.group(1) if name_m else manifest.stem
                    aliases = [name]
                    if installdir_m:
                        aliases.append(installdir_m.group(1))
                    score = max(cls._score_name(q, a) for a in aliases)
                    if score > best_score:
                        best_score = score
                        best = (f"steam://rungameid/{appid_m.group(1)}", name)
                except Exception:
                    continue
        return best if best and best_score >= 0.50 else None

    @classmethod
    def common_scan_roots(cls) -> List[Path]:
        roots = []
        envs = ["PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA", "APPDATA"]
        for e in envs:
            val = os.environ.get(e)
            if val:
                roots.append(Path(val))
        for drive in "CDEFGH":
            for tail in ["Games", "Program Files", "Program Files (x86)", "Epic Games", "Riot Games", "XboxGames"]:
                p = Path(f"{drive}:\\") / tail
                if p.exists():
                    roots.append(p)
        return list(dict.fromkeys(roots))

    @classmethod
    def find_installed_exe_by_query(cls, query: str, max_seconds: float = 7.0) -> Optional[Path]:
        """Шукає exe у типових папках. Це допомагає, коли у гри немає ярлика в меню Пуск."""
        q = cls._simple(query)
        if not q:
            return None
        ignore = ["unins", "uninstall", "setup", "install", "update", "crash", "report", "helper", "service", "redist", "launcherhelper"]
        best_path = None
        best_score = 0.0
        start = time.time()
        for root in cls.common_scan_roots():
            if time.time() - start > max_seconds:
                break
            if not root.exists():
                continue
            try:
                for dirpath, dirnames, filenames in os.walk(root):
                    if time.time() - start > max_seconds:
                        break
                    # не ліземо занадто глибоко в службові/кеш-папки
                    low_dir = dirpath.lower()
                    if any(x in low_dir for x in ["\\windows\\", "\\temp", "\\cache", "\\node_modules", "\\python", "\\drivers"]):
                        dirnames[:] = []
                        continue
                    # якщо папка взагалі не схожа на запит, все одно перевіряємо exe, але без нескінченного сканування
                    for fn in filenames:
                        if not fn.lower().endswith(".exe"):
                            continue
                        low = fn.lower()
                        if any(x in low for x in ignore):
                            continue
                        path = Path(dirpath) / fn
                        candidate = " ".join([path.stem, path.parent.name, path.parent.parent.name if path.parent.parent else ""])
                        score = cls._score_name(q, candidate)
                        if score >= 0.88:
                            return path
                        if score > best_score:
                            best_path, best_score = path, score
            except Exception:
                continue
        return best_path if best_score >= 0.62 else None

    @classmethod
    def find_game_target(cls, query: str) -> Optional[Tuple[str, str]]:
        """Шукає гру у 4 місцях: вивчені шляхи, ярлики, Steam-бібліотеки, exe у типових папках."""
        learned_paths = read_json(GAME_PATHS_PATH, {})
        q = cls._simple(query)
        for name, path in learned_paths.items():
            if cls._score_name(q, name) >= 0.72 and Path(path).exists():
                return (str(Path(path)), Path(path).stem)
        shortcut = cls.find_shortcut_by_query(query)
        if shortcut:
            return (str(shortcut), shortcut.stem)
        steam = cls.find_steam_game_uri(query)
        if steam:
            return steam
        exe = cls.find_installed_exe_by_query(query)
        if exe:
            try:
                learned_paths[query] = str(exe)
                write_json(GAME_PATHS_PATH, learned_paths)
            except Exception:
                pass
            return (str(exe), exe.stem)
        return None

    @classmethod
    def list_installed_games_and_apps(cls, limit: int = 80) -> List[str]:
        names = []
        seen = set()
        ignore = ["uninstall", "readme", "documentation", "help", "update", "setup"]

        def add(name: str):
            name = name.strip()
            low = name.lower()
            if not name or any(x in low for x in ignore) or low in seen:
                return
            seen.add(low)
            names.append(name)

        # 1) ярлики Windows
        for base in cls.start_menu_dirs():
            if not base.exists():
                continue
            for item in base.rglob("*.lnk"):
                add(item.stem)
                if len(names) >= limit:
                    return names

        # 2) встановлені Steam-ігри з appmanifest_*.acf
        for lib in cls.steam_library_dirs():
            steamapps = lib / "steamapps"
            if not steamapps.exists():
                continue
            for manifest in steamapps.glob("appmanifest_*.acf"):
                try:
                    txt = manifest.read_text(encoding="utf-8", errors="ignore")
                    m = re.search(r'"name"\s+"([^\"]+)"', txt)
                    if m:
                        add(m.group(1))
                        if len(names) >= limit:
                            return names
                except Exception:
                    pass

        # 3) вручну вивчені шляхи
        for name in read_json(GAME_PATHS_PATH, {}).keys():
            add(name)
        return names[:limit]

    @classmethod
    def open_app(cls, app_name: str, preferred_browser: str, log: Callable[[str], None]) -> CommandResult:
        app_name = app_name.lower().strip()
        try:
            if app_name == "notepad":
                subprocess.Popen(["notepad.exe"])
                return CommandResult(True, "Так, відкриваю блокнот.")
            if app_name == "calculator":
                subprocess.Popen(["calc.exe"])
                return CommandResult(True, "Так, відкриваю калькулятор.")
            exe = cls.find_exe(app_name)
            if exe:
                if app_name == "discord" and exe.name.lower() == "update.exe":
                    subprocess.Popen([str(exe), "--processStart", "Discord.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                else:
                    os.startfile(str(exe)) if platform.system().lower() == "windows" else subprocess.Popen([str(exe)])
                nice = app_name.upper() if app_name in ["vscode"] else app_name.title()
                return CommandResult(True, f"Так, відкриваю {nice}.")
            target = cls.find_game_target(app_name)
            if target:
                target_path, display_name = target
                if target_path.startswith("steam://"):
                    os.startfile(target_path) if platform.system().lower() == "windows" else webbrowser.open(target_path)
                else:
                    os.startfile(target_path) if platform.system().lower() == "windows" else subprocess.Popen([target_path])
                return CommandResult(True, f"Так, відкриваю {display_name}.")
            search = APP_SEARCH_TERMS.get(app_name, app_name)
            url = "https://www.google.com/search?q=" + urllib.parse.quote(search)
            _, browser = BrowserLauncher.open_url(url, preferred_browser)
            return CommandResult(False, f"{app_name.title()} не знайдено на комп'ютері. Відкриваю пошук Google у {browser}.")
        except Exception as e:
            log(f"Помилка запуску {app_name}: {e}")
            url = "https://www.google.com/search?q=" + urllib.parse.quote(APP_SEARCH_TERMS.get(app_name, app_name))
            BrowserLauncher.open_url(url, preferred_browser)
            return CommandResult(False, f"Не вдалося запустити {app_name}. Відкриваю пошук Google.")


class OllamaAssistant:
    def __init__(self, config: Dict, log_callback: Callable[[str], None]):
        self.config = config
        self.log = log_callback

    @property
    def base_url(self) -> str:
        return str(self.config.get("ollama_base_url", "http://127.0.0.1:11434")).rstrip("/")

    @property
    def model(self) -> str:
        return str(self.config.get("ollama_model", "gemma3:1b")).strip() or "gemma3:1b"

    @property
    def vision_model(self) -> str:
        return str(self.config.get("ollama_vision_model", "llava:7b")).strip() or "llava:7b"

    @property
    def timeout(self) -> int:
        try:
            return int(self.config.get("ollama_timeout_seconds", 120))
        except Exception:
            return 120

    def _request_json(self, endpoint: str, payload: Optional[dict] = None, method: str = "GET") -> dict:
        url = self.base_url + endpoint
        data = None
        headers = {"Content-Type": "application/json"}
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            method = "POST"
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw) if raw.strip() else {}

    def installed_models(self) -> List[str]:
        data = self._request_json("/api/tags")
        return [str(x.get("name")) for x in data.get("models", []) if x.get("name")]

    def choose_model(self, vision: bool = False) -> str:
        models = self.installed_models()
        wanted = self.vision_model if vision else self.model
        if wanted in models:
            return wanted
        base = wanted.split(":")[0]
        for m in models:
            if m.split(":")[0] == base:
                return m
        if vision:
            raise RuntimeError("Для аналізу екрана потрібна vision-модель Ollama, наприклад: ollama pull llava:7b")
        if models:
            self.config["ollama_model"] = models[0]
            return models[0]
        raise RuntimeError("Ollama працює, але моделей немає. Виконайте: ollama pull gemma3:1b")

    def check_status(self) -> str:
        try:
            models = self.installed_models()
            if not models:
                return "Ollama знайдено, але моделей немає. Виконайте: ollama pull gemma3:1b"
            model = self.choose_model(False)
            return "Ollama працює. Активна модель: " + model + ". Доступні: " + ", ".join(models)
        except Exception as e:
            return f"Ollama не відповідає або не налаштована: {e}"

    def ask(self, prompt: str) -> str:
        prompt = prompt.strip()
        if not prompt:
            return "Напишіть або скажіть питання для AI."
        model = self.choose_model(False)
        system_prompt = (
            "Ти Джарвіс — український локальний AI-асистент для керування комп'ютером. "
            "Відповідай ТІЛЬКИ українською мовою, якщо користувач прямо не просить іншу мову. "
            "Не починай відповідь англійськими словами. Не використовуй англійські вставки, Sure, Okay, As an AI, I can. "
            "Відповідай коротко, чітко і як живий помічник. "
            "Якщо користувач питає навчальне питання — поясни нормально, простими словами. "
            "Якщо користувач просить відкрити програму або сайт — відповідай коротко українською: 'Так, відкриваю ...'. "
            "Якщо питання потребує актуальних даних, наприклад погода, курс валют або новини, не вигадуй значення, а скажи, що краще виконати пошук у Google."
        )
        payload = {
            "model": model,
            "prompt": system_prompt + "\n\nЗапит користувача: " + prompt,
            "stream": False,
            "options": {"temperature": 0.2, "num_predict": 300},
        }
        data = self._request_json("/api/generate", payload=payload)
        return str(data.get("response", "")).strip() or "Ollama не повернула текст відповіді."

    def classify(self, text: str) -> dict:
        """Допоміжна класифікація, якщо звичайний парсер не впорався."""
        try:
            model = self.choose_model(False)
            prompt = (
                "Визнач намір команди для голосового асистента. Відповідай тільки JSON без пояснень. "
                "Можливі intent: open_app, open_site, google_search, youtube_search, type_text, mouse_move, unknown. "
                "Поля: intent, target, query, direction, text. Українська або російська команда: " + text
            )
            payload = {"model": model, "prompt": prompt, "stream": False, "options": {"temperature": 0.0, "num_predict": 120}}
            raw = str(self._request_json("/api/generate", payload=payload).get("response", ""))
            m = re.search(r"\{.*\}", raw, flags=re.S)
            if m:
                return json.loads(m.group(0))
        except Exception as e:
            self.log(f"AI-класифікація не спрацювала: {e}")
        return {"intent": "unknown"}

    def analyze_screen(self, image_path: Path) -> str:
        model = self.choose_model(True)
        img64 = base64.b64encode(image_path.read_bytes()).decode("ascii")
        prompt = "Опиши українською, що видно на екрані. Коротко і практично."
        payload = {"model": model, "prompt": prompt, "images": [img64], "stream": False, "options": {"temperature": 0.1, "num_predict": 250}}
        data = self._request_json("/api/generate", payload=payload)
        return str(data.get("response", "")).strip() or "Не вдалося отримати опис екрана."


class JarvisEngine:
    def __init__(self, log_callback: Callable[[str], None], status_callback: Callable[[str], None]):
        self.log = log_callback
        self.set_status = status_callback
        self.config = self.load_config()
        self.learned = read_json(LEARNED_PATH, {"aliases": {}})
        self.system = platform.system().lower()
        self.ai = OllamaAssistant(self.config, self.log)
        self.input_mode = None
        self.input_expires = 0.0

    def load_config(self) -> Dict:
        if not CONFIG_PATH.exists():
            write_json(CONFIG_PATH, DEFAULT_CONFIG)
            return json.loads(json.dumps(DEFAULT_CONFIG, ensure_ascii=False))
        config = read_json(CONFIG_PATH, {})
        for key, value in DEFAULT_CONFIG.items():
            config.setdefault(key, value)
        config.setdefault("commands", {})
        for key, value in DEFAULT_CONFIG["commands"].items():
            config["commands"].setdefault(key, value)
        return config

    def save_config(self) -> None:
        write_json(CONFIG_PATH, self.config)
        write_json(LEARNED_PATH, self.learned)

    def remember_history(self, raw: str, result: CommandResult) -> None:
        try:
            with HISTORY_PATH.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"time": time.time(), "command": raw, "result": result.message, "ok": result.ok}, ensure_ascii=False) + "\n")
        except Exception:
            pass
        # Просте самонавчання: якщо команда успішно виконалась, зберігаємо її фразу
        # в історії й залишаємо можливість додати псевдонім через learned_commands.json.
        if result.ok and self.config.get("auto_learning_enabled", True):
            try:
                norm = self.normalize(raw)
                if norm and len(norm) <= 80:
                    self.learned.setdefault("successful_phrases", {})[norm] = {
                        "last_result": result.message,
                        "time": time.time()
                    }
                    write_json(LEARNED_PATH, self.learned)
            except Exception:
                pass

    def normalize(self, text: str) -> str:
        text = text.lower().strip()
        assistant_name = self.config.get("assistant_name", "джарвіс").lower()
        text = re.sub(rf"\b{re.escape(assistant_name)}\b", "", text).strip()
        replacements = {
            "открой": "відкрий", "запусти": "запусти", "найди": "знайди", "поищи": "знайди",
            "ютюб": "ютуб", "ютаб": "ютуб", "дискорд": "discord", "діскорд": "discord",
            "стим": "steam", "стім": "steam", "спотифай": "spotify", "спотіфай": "spotify",
            "гугл": "google", "хром": "chrome", "оперу": "opera", "мышку": "мишку", "мышка": "миша", "мышь": "миша", "мишьку": "мишку",
            "в право": "вправо", "в лево": "вліво", "в низ": "вниз", "в верх": "вгору",
            "новости": "новини", "новость": "новини", "новостi": "новини",
            "майнкрафт": "minecraft", "роблокс": "roblox", "фортнайт": "fortnite", "валорант": "valorant", "дота": "dota 2", "танки": "world of tanks",
        }
        for a, b in replacements.items():
            text = text.replace(a, b)
        text = text.replace("ґ", "г")
        text = re.sub(r"[^а-яіїєёa-z0-9\s\.\-:/]", " ", text, flags=re.IGNORECASE)
        return re.sub(r"\s+", " ", text).strip()

    def speak(self, text: str, force: bool = False) -> None:
        """Озвучка коротких відповідей українською.
        Спочатку пробуємо edge-tts з українським голосом Microsoft. Якщо пакета немає
        або немає інтернету, використовуємо pyttsx3 і системні голоси Windows.
        """
        self.log(f"Джарвіс: {text}")
        if not self.config.get("speak_enabled", True):
            return
        clean_text = str(text).replace("\n", " ").strip()[:450]
        if not clean_text:
            return
        engine = str(self.config.get("tts_engine", "edge_tts")).lower()
        if engine == "edge_tts":
            try:
                import asyncio
                import tempfile
                import edge_tts
                voice = str(self.config.get("edge_tts_voice", "uk-UA-OstapNeural"))
                out = Path(tempfile.gettempdir()) / "jarvis_ua_voice.mp3"

                async def _make_voice():
                    communicate = edge_tts.Communicate(clean_text, voice)
                    await communicate.save(str(out))

                asyncio.run(_make_voice())
                if platform.system().lower() == "windows":
                    ms = max(1800, min(12000, len(clean_text.split()) * 520))
                    ps = (
                        "Add-Type -AssemblyName presentationCore; "
                        f"$p=New-Object System.Windows.Media.MediaPlayer; $p.Open([Uri]'{out.as_uri()}'); "
                        f"$p.Play(); Start-Sleep -Milliseconds {ms}; $p.Close()"
                    )
                    subprocess.Popen(["powershell", "-NoProfile", "-Command", ps], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    return
                else:
                    subprocess.Popen(["xdg-open", str(out)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    return
            except Exception as e:
                self.log(f"Українська онлайн-озвучка edge-tts недоступна, пробую системний голос Windows. Деталі: {e}")
        try:
            import pyttsx3
            tts = pyttsx3.init()
            voices = tts.getProperty("voices") or []
            preferred = None
            fallback = None
            for v in voices:
                name = (getattr(v, "name", "") + " " + getattr(v, "id", "") + " " + str(getattr(v, "languages", ""))).lower()
                if any(x in name for x in ["ukrain", "uk_", "uk-", "укра", "ukrainian"]):
                    preferred = v
                    break
                if fallback is None and any(x in name for x in ["russian", "ru_", "ru-", "polish", "pl_", "pl-"]):
                    fallback = v
            if preferred is not None:
                tts.setProperty("voice", preferred.id)
            elif fallback is not None:
                tts.setProperty("voice", fallback.id)
            else:
                self.log("Український голос Windows не знайдено. Для кращої озвучки встановіть пакет edge-tts або український голос Windows.")
            tts.setProperty("rate", 165)
            tts.say(clean_text)
            tts.runAndWait()
        except Exception as e:
            self.log(f"Озвучка недоступна: {e}")

    def set_input_mode(self, mode: Optional[str]) -> None:
        self.input_mode = mode
        try:
            sec = int(self.config.get("auto_context_seconds", 45))
        except Exception:
            sec = 45
        self.input_expires = time.time() + max(10, sec)

    def is_command_like(self, text: str) -> bool:
        command_words = [
            "відкрий", "запусти", "знайди", "пошук", "клік", "клик", "миша", "мишку", "курсор", "вправо", "вліво", "вниз", "вгору", "вверх",
            "скрол", "прокрути", "введи текст", "надрукуй текст", "впиши текст", "спи", "слухай",
            "поясни", "що таке", "розкажи", "котра година", "яка дата", "завершити"
        ]
        return any(w in text for w in command_words)

    def continue_context_input(self, text: str) -> Optional[CommandResult]:
        """Після відкриття Google/YouTube користувач може просто сказати запит,
        і Джарвіс сам введе його як пошук без кнопок.
        """
        if not self.input_mode or time.time() > self.input_expires:
            self.input_mode = None
            return None
        query = text.strip()
        if not query or self.is_command_like(query):
            return None
        if self.input_mode == "youtube_search":
            url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote(query)
            BrowserLauncher.open_url(url, self.config.get("preferred_browser", "Opera GX"))
            self.set_input_mode("youtube_search")
            return CommandResult(True, f"Так, шукаю на YouTube: {query}.")
        if self.input_mode == "google_search":
            url = "https://www.google.com/search?q=" + urllib.parse.quote(query)
            BrowserLauncher.open_url(url, self.config.get("preferred_browser", "Opera GX"))
            self.set_input_mode("google_search")
            return CommandResult(True, f"Так, шукаю в Google: {query}.")
        return None

    def match_command(self, text: str) -> Tuple[Optional[str], float, str]:
        normalized = self.normalize(text)
        best_key, best_score, best_phrase = None, 0.0, ""
        # learned aliases first
        for phrase, action in self.learned.get("aliases", {}).items():
            p = self.normalize(phrase)
            if p and p in normalized:
                return action, 1.0, phrase
        for key, phrases in self.config.get("commands", {}).items():
            for phrase in phrases:
                phrase_norm = self.normalize(phrase)
                if phrase_norm and phrase_norm in normalized:
                    return key, 1.0, phrase
                score = SequenceMatcher(None, normalized, phrase_norm).ratio()
                if score > best_score:
                    best_key, best_score, best_phrase = key, score, phrase
        threshold = float(self.config.get("confidence_threshold", 0.58))
        if best_score >= threshold:
            return best_key, best_score, best_phrase
        return None, best_score, best_phrase

    def execute(self, raw_text: str) -> CommandResult:
        text = self.normalize(raw_text)
        if not text:
            return CommandResult(False, "Команда порожня або не розпізнана.")

        result = self._execute_inner(raw_text, text)
        self.remember_history(raw_text, result)
        return result

    def process_voice_text(self, raw_text: str) -> Optional[CommandResult]:
        """Обробка голосу в стилі Джарвіса: реагує тільки на ім'я, уміє засинати і прокидатися."""
        original = raw_text.strip()
        text = self.normalize(original)
        if not text:
            return None

        name = str(self.config.get("assistant_name", "джарвіс")).lower()
        wake_required = bool(self.config.get("wake_word_required", True))
        has_name = name in original.lower() or name in text or "jarvis" in original.lower() or "джервис" in text

        sleep_words = ["спи", "засни", "режим очікування", "не слухай", "відключись", "вимкнись", "стоп слухати", "усни", "спать", "выключись", "не слушай", "перестань слушать"]
        wake_words = ["прокинься", "слухай", "увімкнись", "включись", "активуйся", "починай", "проснись", "слушай", "включайся", "активируйся"]

        if has_name and any(w in text for w in sleep_words):
            self.config["assistant_active"] = False
            self.save_config()
            return CommandResult(True, "Добре, переходжу в режим очікування. Щоб увімкнути мене, скажіть: Джарвіс, слухай.")

        if has_name and any(w in text for w in wake_words):
            self.config["assistant_active"] = True
            self.save_config()
            return CommandResult(True, "Я слухаю. Скажіть команду після слова Джарвіс.")

        if not self.config.get("assistant_active", True):
            if has_name:
                return CommandResult(True, "Я в режимі очікування. Скажіть: Джарвіс, слухай.")
            self.log(f"Почув: {original} — ігнорую, бо Джарвіс вимкнений.")
            return None

        if wake_required and not has_name:
            self.log(f"Почув: {original} — чекаю звернення 'Джарвіс'.")
            return None

        # прибираємо ім'я асистента і виконуємо команду
        cleaned = re.sub(r"\b(джарвіс|джервис|jarvis)\b", "", original, flags=re.IGNORECASE).strip()
        if not cleaned:
            return CommandResult(True, "Так, я слухаю.")
        return self.execute(cleaned)

    def _execute_inner(self, raw_text: str, text: str) -> CommandResult:
        # навчання псевдоніма: "навчи команду дс як discord"
        learned = self.try_learn_alias(text)
        if learned:
            return learned

        # Спочатку керування мишею/клавіатурою. Це важливо: якщо відкрито YouTube,
        # команда "мишку вниз" не повинна потрапляти в пошуковий рядок.
        mouse = self.try_mouse(text)
        if mouse:
            return mouse

        # Відкриття програм та ігор: "відкрий Steam", "запусти Minecraft" тощо.
        app = self.try_open_app(text)
        if app:
            return app

        # Введення тексту в активне поле виконується тільки за явною фразою "введи текст ...".
        type_res = self.try_type_text(raw_text, text)
        if type_res:
            return type_res

        # Прямий пошук Google / YouTube.
        search = self.try_search_commands(text)
        if search:
            return search

        # Якщо перед цим було відкрито Google/YouTube, наступна ЗВИЧАЙНА фраза стає пошуком.
        # Команди типу "мишку вниз", "клік", "відкрий гру" сюди вже не потрапляють.
        context_result = self.continue_context_input(text)
        if context_result:
            return context_result

        command, score, phrase = self.match_command(text)
        self.log(f"Розпізнано: '{raw_text}' | команда: {command or 'невідомо'} | збіг: {score:.2f}")

        actions = {
            "open_google": lambda: self.open_url("https://www.google.com", "Відкриваю Google."),
            "open_youtube": lambda: self.open_url("https://www.youtube.com", "Відкриваю YouTube."),
            "open_browser": lambda: self.open_url("https://www.google.com", "Відкриваю браузер."),
            "open_opera_gx": lambda: AppLauncher.open_app("opera gx", self.config.get("preferred_browser", "Opera GX"), self.log),
            "open_steam": lambda: AppLauncher.open_app("steam", self.config.get("preferred_browser", "Opera GX"), self.log),
            "open_discord": lambda: AppLauncher.open_app("discord", self.config.get("preferred_browser", "Opera GX"), self.log),
            "open_spotify": lambda: AppLauncher.open_app("spotify", self.config.get("preferred_browser", "Opera GX"), self.log),
            "open_telegram": lambda: AppLauncher.open_app("telegram", self.config.get("preferred_browser", "Opera GX"), self.log),
            "open_notepad": lambda: AppLauncher.open_app("notepad", self.config.get("preferred_browser", "Opera GX"), self.log),
            "open_calculator": lambda: AppLauncher.open_app("calculator", self.config.get("preferred_browser", "Opera GX"), self.log),
            "create_folder": self.create_folder,
            "alt_tab": self.alt_tab,
            "volume_up": lambda: self.volume("up"),
            "volume_down": lambda: self.volume("down"),
            "time_now": self.time_now,
            "date_today": self.date_today,
            "screen": self.screen_analyze,
            "help": self.help_text,
            "open_news": lambda: self.try_search_commands("відкрий новини") or CommandResult(True, "Відкриваю новини."),
            "ai_help": lambda: self.ask_ai(text),
            "exit": lambda: CommandResult(True, "Завершую роботу Джарвіса."),
        }
        if command in actions:
            return actions[command]()
        if command and command.startswith("open_custom:"):
            name = command.split(":", 1)[1]
            target = AppLauncher.find_game_target(name)
            if target:
                target_path, display_name = target
                if target_path.startswith("steam://"):
                    os.startfile(target_path) if platform.system().lower() == "windows" else webbrowser.open(target_path)
                else:
                    os.startfile(target_path) if platform.system().lower() == "windows" else subprocess.Popen([target_path])
                return CommandResult(True, f"Так, відкриваю {display_name}.")

        # AI класифікує незрозумілий текст і може перетворити його в дію.
        classified = self.execute_ai_classification(text)
        if classified:
            return classified

        return self.ask_ai(text)

    def try_learn_alias(self, text: str) -> Optional[CommandResult]:
        # Приклад 1: "навчи команду дс як discord"
        # Приклад 2: "навчи гру майнкрафт шлях C:\Games\Minecraft\MinecraftLauncher.exe"
        if any(x in text for x in ["навчи гру", "запамятай гру", "запам'ятай гру"]):
            m = re.search(r"(?:навчи гру|запамятай гру|запам'ятай гру)\s+(.+?)\s+шлях\s+(.+)$", text, flags=re.IGNORECASE)
            if not m:
                return CommandResult(False, "Щоб вручну додати гру, скажіть: 'навчи гру майнкрафт шлях C:\\Games\\Minecraft\\MinecraftLauncher.exe'.")
            name = m.group(1).strip()
            path_txt = m.group(2).strip().strip('"')
            path = Path(path_txt)
            if not path.exists():
                return CommandResult(False, f"Я не бачу такого файлу: {path_txt}. Скопіюйте точний шлях до .exe або ярлика.")
            learned_paths = read_json(GAME_PATHS_PATH, {})
            learned_paths[name] = str(path)
            write_json(GAME_PATHS_PATH, learned_paths)
            self.learned.setdefault("aliases", {})[name] = "open_custom:" + name
            self.save_config()
            return CommandResult(True, f"Запам'ятав гру '{name}'. Тепер можна сказати: відкрий {name}.")

        if not any(x in text for x in ["навчи команду", "запамятай", "запам'ятай"]):
            return None
        m = re.search(r"(?:навчи команду|запамятай|запам'ятай)\s+(.+?)\s+(?:як|це)\s+(.+)$", text)
        if not m:
            return CommandResult(False, "Щоб навчити команду, скажіть: 'навчи команду дс як discord'.")
        phrase = m.group(1).strip()
        target = m.group(2).strip()
        app = AppLauncher.normalize_app_name(target) or target
        self.learned.setdefault("aliases", {})[phrase] = "open_" + app.replace(" ", "_").replace(".", "_")
        if app not in APP_ALIASES:
            APP_ALIASES[app] = [app]
        self.save_config()
        return CommandResult(True, f"Запам'ятав: команда '{phrase}' буде відкривати {app}.")

    def try_search_commands(self, text: str) -> Optional[CommandResult]:
        # YouTube search
        if any(x in text for x in ["знайди на ютуб", "пошук на ютуб", "відео", "видео"]):
            query = text
            for pat in ["знайди на ютубі", "знайди на ютуб", "пошук на ютубі", "пошук на ютуб", "відео", "видео"]:
                query = query.replace(pat, " ")
            query = query.strip()
            if not query:
                query = "популярні відео"
            url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote(query)
            ok, browser = BrowserLauncher.open_url(url, self.config.get("preferred_browser", "Opera GX"))
            self.set_input_mode("youtube_search")
            return CommandResult(ok, f"Так, шукаю на YouTube: {query}.")

        # Google search, including weather/current info/news to avoid hallucination
        if (text.startswith("знайди") or text.startswith("пошук") or
            any(x in text for x in ["погода", "курс валют", "новини", "новости"]) or
            any(x in text for x in ["відкрий новини", "відкрий новости", "покажи новини", "покажи новости"])):
            query = re.sub(r"^(знайди|пошук|знайди в google|знайди в гуглі|відкрий|покажи)", "", text).strip()
            if query in ["новини", "новости", ""]:
                query = "новини Україна сьогодні"
            if not query:
                query = text
            url = "https://www.google.com/search?q=" + urllib.parse.quote(query)
            ok, browser = BrowserLauncher.open_url(url, self.config.get("preferred_browser", "Opera GX"))
            self.set_input_mode("google_search")
            return CommandResult(ok, f"Так, шукаю в Google: {query}.")

        # Open website
        if text.startswith("відкрий сайт") or text.startswith("відкрити сайт"):
            site = text.replace("відкрий сайт", "").replace("відкрити сайт", "").strip()
            if site and not site.startswith(("http://", "https://")):
                site = "https://" + site
            ok, browser = BrowserLauncher.open_url(site, self.config.get("preferred_browser", "Opera GX"))
            return CommandResult(ok, f"Так, відкриваю сайт: {site}.")
        return None

    def try_type_text(self, raw: str, text: str) -> Optional[CommandResult]:
        """Введення тексту виконується тільки за явною командою.
        Звичайне 'напиши відповідь/текст/пояснення' більше НЕ друкується в активне поле,
        а йде в AI-відповідь.
        """
        explicit_triggers = [
            "введи текст", "введи в поле", "надрукуй текст", "надрукуй в поле",
            "впиши текст", "впиши в поле", "напечатай текст", "напечатай в поле"
        ]
        trigger = None
        for t in explicit_triggers:
            if text.startswith(t):
                trigger = t
                break
        if trigger is None:
            return None
        content = text[len(trigger):].strip()
        if not content:
            return CommandResult(False, "Скажіть текст, який потрібно ввести в активне поле.")
        try:
            import pyautogui
            import pyperclip
            pyperclip.copy(content)
            pyautogui.hotkey("ctrl", "v")
            return CommandResult(True, f"Вводжу текст в активне поле: {content[:60]}.")
        except Exception as e:
            return CommandResult(False, f"Для введення тексту потрібні pyautogui і pyperclip. Деталі: {e}")

    def try_mouse(self, text: str) -> Optional[CommandResult]:
        try:
            import pyautogui
        except Exception:
            if any(x in text for x in ["миша", "мишку", "курсор", "клік", "скрол"]):
                return CommandResult(False, "Для керування мишею потрібно встановити pyautogui.")
            return None
        amount = 140
        nums = re.findall(r"\d+", text)
        if nums:
            amount = min(1000, max(10, int(nums[0])))
        if any(x in text for x in ["вліво", "влево"]):
            pyautogui.moveRel(-amount, 0, duration=0.15)
            return CommandResult(True, "Рухаю мишку вліво.")
        if any(x in text for x in ["вправо"]):
            pyautogui.moveRel(amount, 0, duration=0.15)
            return CommandResult(True, "Рухаю мишку вправо.")
        if any(x in text for x in ["вгору", "вверх"]):
            pyautogui.moveRel(0, -amount, duration=0.15)
            return CommandResult(True, "Рухаю мишку вгору.")
        if any(x in text for x in ["вниз"]):
            pyautogui.moveRel(0, amount, duration=0.15)
            return CommandResult(True, "Рухаю мишку вниз.")
        if any(x in text for x in ["подвійний клік", "двойной клик"]):
            pyautogui.doubleClick()
            return CommandResult(True, "Виконую подвійний клік.")
        if any(x in text for x in ["клік", "клик", "клацни", "натисни мишкою"]):
            pyautogui.click()
            return CommandResult(True, "Натискаю мишкою.")
        if "скрол" in text or "прокрути" in text or "листай" in text:
            if any(x in text for x in ["вгору", "вверх"]):
                pyautogui.scroll(5)
                return CommandResult(True, "Прокручую вгору.")
            pyautogui.scroll(-5)
            return CommandResult(True, "Прокручую вниз.")
        return None

    def try_open_app(self, text: str) -> Optional[CommandResult]:
        if not any(x in text for x in ["відкрий", "запусти", "open", "открыть"]):
            return None
        app_text = re.sub(r"^(відкрий|запусти|open|открыть)\s+", "", text).strip()
        app = AppLauncher.normalize_app_name(app_text)
        if not app:
            # Якщо користувач сказав "відкрий [назва гри]", шукаємо не тільки ярлик,
            # а й Steam-бібліотеки та exe у типових папках ігор.
            target = AppLauncher.find_game_target(app_text)
            if target:
                target_path, display_name = target
                try:
                    if target_path.startswith("steam://"):
                        os.startfile(target_path) if platform.system().lower() == "windows" else webbrowser.open(target_path)
                    else:
                        os.startfile(target_path) if platform.system().lower() == "windows" else subprocess.Popen([target_path])
                        learned_paths = read_json(GAME_PATHS_PATH, {})
                        learned_paths[app_text] = target_path
                        write_json(GAME_PATHS_PATH, learned_paths)
                    self.learned.setdefault("aliases", {})[app_text] = "open_custom:" + app_text
                    self.save_config()
                    return CommandResult(True, f"Так, відкриваю {display_name}.")
                except Exception as e:
                    self.log(f"Не вдалося відкрити знайдену гру/програму {target_path}: {e}")
            # якщо нічого не знайдено — шукаємо в Google, а не відкриваємо блокнот/не друкуємо в YouTube
            url = "https://www.google.com/search?q=" + urllib.parse.quote(app_text + " official")
            BrowserLauncher.open_url(url, self.config.get("preferred_browser", "Opera GX"))
            return CommandResult(False, f"Я не знайшов '{app_text}' на комп'ютері. Відкриваю пошук Google. Щоб я точно запам'ятав гру, скажіть: навчи гру {app_text} шлях C:\\шлях\\Game.exe")
        # запам'ятовуємо фразу, щоб наступного разу збіг був кращий
        self.learned.setdefault("aliases", {})[app_text] = "open_" + app.replace(" ", "_").replace(".", "_")
        self.save_config()
        return AppLauncher.open_app(app, self.config.get("preferred_browser", "Opera GX"), self.log)

    def execute_ai_classification(self, text: str) -> Optional[CommandResult]:
        data = self.ai.classify(text)
        intent = str(data.get("intent", "unknown"))
        if intent == "open_app":
            target = str(data.get("target", "")).strip() or text
            app = AppLauncher.normalize_app_name(target)
            if app:
                return AppLauncher.open_app(app, self.config.get("preferred_browser", "Opera GX"), self.log)
        if intent == "google_search":
            query = str(data.get("query", "")).strip() or text
            url = "https://www.google.com/search?q=" + urllib.parse.quote(query)
            BrowserLauncher.open_url(url, self.config.get("preferred_browser", "Opera GX"))
            return CommandResult(True, f"Шукаю в Google: {query}.")
        if intent == "youtube_search":
            query = str(data.get("query", "")).strip() or text
            url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote(query)
            BrowserLauncher.open_url(url, self.config.get("preferred_browser", "Opera GX"))
            return CommandResult(True, f"Шукаю на YouTube: {query}.")
        return None

    def ask_ai(self, text: str) -> CommandResult:
        answer = self.ai.ask(text)
        self.save_config()
        return CommandResult(True, answer, speak=bool(self.config.get("speak_ai_answers", False)))

    def open_url(self, url: str, message: str) -> CommandResult:
        ok, browser = BrowserLauncher.open_url(url, self.config.get("preferred_browser", "Opera GX"))
        low = url.lower()
        if "youtube.com" in low:
            self.set_input_mode("youtube_search")
        elif "google.com" in low or "google." in low:
            self.set_input_mode("google_search")
        return CommandResult(ok, ("Так, " + message[0].lower() + message[1:]).replace(".", f" у {browser}."))

    def create_folder(self) -> CommandResult:
        DEFAULT_FOLDER.mkdir(parents=True, exist_ok=True)
        return CommandResult(True, f"Папку створено: {DEFAULT_FOLDER}")

    def alt_tab(self) -> CommandResult:
        try:
            import pyautogui
            pyautogui.hotkey("alt", "tab")
            return CommandResult(True, "Перемикаю активне вікно.")
        except Exception:
            return CommandResult(False, "Для цієї функції потрібно встановити pyautogui.")

    def volume(self, direction: str) -> CommandResult:
        try:
            import pyautogui
            pyautogui.press("volumeup" if direction == "up" else "volumedown", presses=3)
            return CommandResult(True, "Гучність змінено.")
        except Exception:
            return CommandResult(False, "Для керування гучністю потрібно встановити pyautogui.")

    def time_now(self) -> CommandResult:
        return CommandResult(True, "Поточний час: " + _dt.datetime.now().strftime("%H:%M"))

    def date_today(self) -> CommandResult:
        return CommandResult(True, "Сьогодні: " + _dt.datetime.now().strftime("%d.%m.%Y"))

    def screen_analyze(self) -> CommandResult:
        try:
            import pyautogui
            img = pyautogui.screenshot()
            img.save(SCREENSHOT_PATH)
        except Exception as e:
            return CommandResult(False, f"Не вдалося зробити скріншот. Потрібен pyautogui. Деталі: {e}")
        try:
            text = self.ai.analyze_screen(SCREENSHOT_PATH)
            return CommandResult(True, text, speak=False)
        except Exception as e:
            return CommandResult(False, f"Скріншот збережено, але для аналізу екрана потрібна vision-модель Ollama, наприклад llava:7b. Деталі: {e}", speak=False)

    def help_text(self) -> CommandResult:
        examples = [
            "Джарвіс, відкрий YouTube",
            "Джарвіс, відкрий Steam",
            "Джарвіс, відкрий Minecraft",
            "Джарвіс, відкрий Roblox",
            "Джарвіс, відкрий Discord",
            "Джарвіс, відкрий Spotify",
            "Джарвіс, знайди в Google погода Кривий Ріг",
            "Джарвіс, знайди на YouTube огляд iPhone",
            "Джарвіс, введи текст привіт",
            "Джарвіс, мишку вліво 200",
            "Джарвіс, клік",
            "Джарвіс, що на екрані",
            "Джарвіс, навчи команду дс як discord",
            "Джарвіс, спи",
            "Джарвіс, слухай",
        ]
        return CommandResult(True, "Приклади команд:\n" + "\n".join("• " + x for x in examples), speak=False)


class GoogleSpeechWorker:
    def __init__(self, engine: JarvisEngine, output_queue: queue.Queue):
        self.engine = engine
        self.output_queue = output_queue
        self.running = False
        self.thread: Optional[threading.Thread] = None

    def start(self) -> None:
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self) -> None:
        self.running = False

    def _run(self) -> None:
        try:
            import speech_recognition as sr
        except Exception as e:
            self.output_queue.put(("error", f"Не встановлено SpeechRecognition/PyAudio: {e}"))
            self.running = False
            return
        recognizer = sr.Recognizer()
        recognizer.dynamic_energy_threshold = True
        language = self.engine.config.get("speech_language", "uk-UA")
        timeout = int(self.engine.config.get("voice_timeout_seconds", 5))
        phrase_limit = int(self.engine.config.get("phrase_time_limit_seconds", 8))
        try:
            with sr.Microphone() as source:
                self.output_queue.put(("log", "Калібрування мікрофона…"))
                recognizer.adjust_for_ambient_noise(source, duration=0.8)
                self.output_queue.put(("log", "Авто-голос запущено. Команди виконуються самі: 'відкрий YouTube', 'відкрий Steam'. Щоб вимкнути: 'Джарвіс, спи'."))
                while self.running:
                    try:
                        audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_limit)
                        text = recognizer.recognize_google(audio, language=language).strip()
                        if text:
                            self.output_queue.put(("command", text))
                    except sr.WaitTimeoutError:
                        continue
                    except sr.UnknownValueError:
                        self.output_queue.put(("log", "Мовлення не розпізнано. Повторіть коротше."))
                    except sr.RequestError as e:
                        self.output_queue.put(("error", f"Google Speech Recognition недоступний. Перевірте інтернет. Деталі: {e}"))
                        break
        except Exception as e:
            self.output_queue.put(("error", f"Помилка голосового режиму: {e}"))
        finally:
            self.running = False
            self.output_queue.put(("log", "Голосовий режим зупинено."))


class JarvisApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME} — голосове керування комп'ютером")
        self.geometry("1120x760")
        self.minsize(980, 640)
        self.configure(bg="#0f172a")
        self.queue: queue.Queue = queue.Queue()
        self.engine = JarvisEngine(self.add_log, self.set_status)
        self.voice_worker = GoogleSpeechWorker(self.engine, self.queue)
        self.ai_busy = False
        self._build_style()
        self._build_ui()
        self.after(200, self.process_queue)
        self.after(900, self.check_ollama_background)

    def _build_style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#0f172a")
        style.configure("Card.TFrame", background="#111827")
        style.configure("TLabel", background="#0f172a", foreground="#e5e7eb", font=("Segoe UI", 11))
        style.configure("Title.TLabel", font=("Segoe UI", 25, "bold"), foreground="#f8fafc", background="#0f172a")
        style.configure("Subtitle.TLabel", font=("Segoe UI", 11), foreground="#93c5fd", background="#0f172a")
        style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=8)
        style.configure("Accent.TButton", background="#2563eb", foreground="white")

    def _build_ui(self) -> None:
        header = ttk.Frame(self)
        header.pack(fill="x", padx=22, pady=(18, 8))
        ttk.Label(header, text="ДЖАРВІС", style="Title.TLabel").pack(anchor="w")
        ttk.Label(header, text="Українська система голосового керування ПК • автоматичне виконання голосу + локальна Ollama", style="Subtitle.TLabel").pack(anchor="w", pady=(2, 0))

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=22, pady=12)
        left = ttk.Frame(body, style="Card.TFrame")
        left.pack(side="left", fill="both", expand=True, padx=(0, 10))
        right = ttk.Frame(body, style="Card.TFrame")
        right.pack(side="right", fill="y", padx=(10, 0))

        tk.Label(left, text="Журнал роботи системи", bg="#111827", fg="#f8fafc", font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=14, pady=(14, 6))
        self.log_box = tk.Text(left, height=22, bg="#020617", fg="#d1d5db", insertbackground="white", relief="flat", font=("Consolas", 10), wrap="word")
        self.log_box.pack(fill="both", expand=True, padx=14, pady=(0, 12))
        command_frame = ttk.Frame(left, style="Card.TFrame")
        command_frame.pack(fill="x", padx=14, pady=(0, 14))
        self.command_var = tk.StringVar()
        self.command_entry = tk.Entry(command_frame, textvariable=self.command_var, bg="#1f2937", fg="white", insertbackground="white", relief="flat", font=("Segoe UI", 12))
        self.command_entry.pack(side="left", fill="x", expand=True, ipady=9)
        self.command_entry.bind("<Return>", lambda event: self.run_command())
        ttk.Button(command_frame, text="Виконати", command=self.run_command, style="Accent.TButton").pack(side="left", padx=(10, 0))

        tk.Label(right, text="Панель керування", bg="#111827", fg="#f8fafc", font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=14, pady=(14, 10))
        self.status_var = tk.StringVar(value="Система готова")
        tk.Label(right, textvariable=self.status_var, bg="#111827", fg="#86efac", font=("Segoe UI", 10), wraplength=310, justify="left").pack(anchor="w", padx=14, pady=(0, 14))

        buttons = [
            ("🔎 Перевірити Ollama", self.check_ollama_button),
            ("▶ Запустити авто-голос", self.start_voice),
            ("■ Зупинити голос", self.stop_voice),
            ("🛌 Джарвіс спить/слухає", self.toggle_active),
            ("🤖 Запитати AI", self.ask_ai_dialog),
            ("🌐 Google", lambda: self.quick("відкрий google")),
            ("▶ YouTube", lambda: self.quick("відкрий ютуб")),
            ("🅞 Opera GX", lambda: self.quick("відкрий opera gx")),
            ("🎮 Steam", lambda: self.quick("відкрий steam")),
            ("🎲 Знайдені ігри/програми", self.show_installed_apps),
            ("💬 Discord", lambda: self.quick("відкрий discord")),
            ("🎵 Spotify", lambda: self.quick("відкрий spotify")),
            ("🖱 Клік мишкою", lambda: self.quick("клік")),
            ("👁 Що на екрані", lambda: self.quick("що на екрані")),
            ("⚙ Налаштування", self.open_config),
            ("🧪 Приклади команд", self.show_help),
        ]
        for text, command in buttons:
            ttk.Button(right, text=text, command=command).pack(fill="x", padx=14, pady=3)

        tk.Label(right, text="Основний браузер:", bg="#111827", fg="#e5e7eb", font=("Segoe UI", 9)).pack(anchor="w", padx=14, pady=(10, 4))
        self.browser_var = tk.StringVar(value=self.engine.config.get("preferred_browser", "Opera GX"))
        ttk.Combobox(right, textvariable=self.browser_var, values=["Opera GX", "Chrome", "Edge", "Firefox", "Brave"], state="readonly", font=("Segoe UI", 9)).pack(fill="x", padx=14, pady=(0, 8), ipady=3)

        tk.Label(right, text="Модель Ollama:", bg="#111827", fg="#e5e7eb", font=("Segoe UI", 9)).pack(anchor="w", padx=14, pady=(6, 4))
        self.model_var = tk.StringVar(value=self.engine.config.get("ollama_model", "gemma3:1b"))
        tk.Entry(right, textvariable=self.model_var, bg="#1f2937", fg="white", insertbackground="white", relief="flat", font=("Segoe UI", 9)).pack(fill="x", padx=14, pady=(0, 8), ipady=6)

        self.speak_var = tk.BooleanVar(value=bool(self.engine.config.get("speak_enabled", True)))
        ttk.Checkbutton(right, text="Озвучувати короткі відповіді", variable=self.speak_var, command=self.sync_settings_from_ui).pack(anchor="w", padx=14, pady=(4, 2))
        self.speak_ai_var = tk.BooleanVar(value=bool(self.engine.config.get("speak_ai_answers", False)))
        ttk.Checkbutton(right, text="Озвучувати довгі AI-відповіді", variable=self.speak_ai_var, command=self.sync_settings_from_ui).pack(anchor="w", padx=14, pady=(2, 8))

        footer = ttk.Frame(self)
        footer.pack(fill="x", padx=22, pady=(0, 14))
        ttk.Label(footer, text=f"Версія {APP_VERSION} • авто-виконання голосу + контекстний пошук + українська озвучка + самонавчання").pack(anchor="w")

        self.add_log("Система Джарвіс запущена.")
        self.add_log("Команди відкриття програм виконуються напряму. Якщо програми немає — відкривається Google у вибраному браузері. Вдалі фрази запам'ятовуються.")
        self.add_log("Ollama відповідає українською та допомагає розбирати незрозумілі команди.")
        self.add_log("Голосовий режим виконує команди автоматично: скажіть 'відкрий YouTube' або 'відкрий Google'.")
        self.add_log("Після відкриття Google/YouTube скажіть просто запит, наприклад: 'новини України' або 'музика для навчання'.")
        self.add_log("Після відкриття Google або YouTube можна одразу говорити запит — Джарвіс сам введе його як пошук.")

    def add_log(self, text: str) -> None:
        timestamp = time.strftime("%H:%M:%S")
        self.log_box.insert("end", f"[{timestamp}] {text}\n")
        self.log_box.see("end")

    def set_status(self, text: str) -> None:
        self.status_var.set(text)

    def sync_settings_from_ui(self) -> None:
        self.engine.config["ollama_model"] = self.model_var.get().strip() or "gemma3:1b"
        self.engine.config["preferred_browser"] = self.browser_var.get().strip() or "Opera GX"
        self.engine.config["speak_enabled"] = bool(self.speak_var.get())
        self.engine.config["speak_ai_answers"] = bool(self.speak_ai_var.get())
        self.engine.save_config()

    def run_command(self) -> None:
        text = self.command_var.get().strip()
        if not text:
            return
        self.sync_settings_from_ui()
        self.add_log(f"Користувач: {text}")
        # Довгі AI/невідомі команди запускаємо в окремому потоці.
        norm = self.engine.normalize(text)
        direct = any(x in norm for x in ["відкрий", "запусти", "знайди", "пошук", "клік", "мишка", "миша", "введи текст", "введи в поле", "надрукуй текст", "впиши текст", "скрол", "погода", "новини", "новости"])
        command, _, _ = self.engine.match_command(norm)
        if not direct and (command is None or command == "ai_help"):
            self.ask_ai_async(text)
            return
        # screen analyze and AI classification may also take time
        if command == "screen":
            self.ask_ai_async(text)
            return
        result = self.engine.execute(text)
        self.handle_result(result)

    def handle_result(self, result: CommandResult):
        self.set_status(result.message)
        if result.speak:
            self.engine.speak(result.message)
        else:
            self.add_log("Джарвіс: " + result.message)
        if result.message.startswith("Завершую"):
            self.after(600, self.destroy)

    def ask_ai_async(self, text: str) -> None:
        if self.ai_busy:
            self.add_log("AI вже працює. Зачекайте кілька секунд.")
            return
        self.ai_busy = True
        self.set_status("Джарвіс обробляє запит…")
        def worker():
            result = self.engine.execute(text)
            self.queue.put(("ai_result", result))
        threading.Thread(target=worker, daemon=True).start()

    def ask_ai_direct_async(self, text: str) -> None:
        """Кнопка AI завжди дає відповідь через Ollama і не виконує введення тексту/пошук/команди."""
        if self.ai_busy:
            self.add_log("AI вже працює. Зачекайте кілька секунд.")
            return
        self.sync_settings_from_ui()
        self.ai_busy = True
        self.add_log(f"Користувач до AI: {text}")
        self.set_status("Джарвіс думає через Ollama…")
        def worker():
            try:
                result = self.engine.ask_ai(text)
            except Exception as e:
                result = CommandResult(False, f"Помилка Ollama: {e}", speak=False)
            self.queue.put(("ai_result", result))
        threading.Thread(target=worker, daemon=True).start()

    def quick(self, text: str) -> None:
        self.command_var.set(text)
        self.run_command()

    def ask_ai_dialog(self) -> None:
        text = self.command_var.get().strip() or "поясни коротко що таке голосовий асистент"
        self.ask_ai_direct_async(text)

    def show_help(self) -> None:
        result = self.engine.help_text()
        self.add_log(result.message)
        messagebox.showinfo("Приклади команд", result.message)

    def check_ollama_background(self) -> None:
        def worker():
            msg = self.engine.ai.check_status()
            self.queue.put(("log_status", msg))
        threading.Thread(target=worker, daemon=True).start()

    def check_ollama_button(self) -> None:
        self.sync_settings_from_ui()
        self.set_status("Перевіряю Ollama…")
        self.check_ollama_background()

    def start_voice(self) -> None:
        self.sync_settings_from_ui()
        self.voice_worker.start()
        self.set_status("Голосовий режим запускається…")

    def stop_voice(self) -> None:
        self.voice_worker.stop()
        self.set_status("Голосовий режим зупиняється…")

    def toggle_active(self) -> None:
        current = bool(self.engine.config.get("assistant_active", True))
        self.engine.config["assistant_active"] = not current
        self.engine.save_config()
        msg = "Джарвіс слухає команди." if not current else "Джарвіс перейшов у режим очікування."
        self.set_status(msg)
        self.engine.speak(msg)


    def show_installed_apps(self) -> None:
        names = AppLauncher.list_installed_games_and_apps(80)
        if not names:
            self.add_log("Не знайшов ярлики програм/ігор у меню Пуск або на робочому столі.")
            return
        self.add_log("Знайдені програми/ігри, які можна відкривати голосом:")
        for name in names[:80]:
            self.add_log("• " + name)
        self.add_log("Скажіть: 'відкрий ' + назва, наприклад: 'відкрий Minecraft'.")
    def open_config(self) -> None:
        self.sync_settings_from_ui()
        try:
            if platform.system().lower() == "windows":
                os.startfile(CONFIG_PATH)  # type: ignore[attr-defined]
            else:
                subprocess.Popen(["xdg-open", str(CONFIG_PATH)])
        except Exception:
            messagebox.showinfo("Файл налаштувань", str(CONFIG_PATH))

    def process_queue(self) -> None:
        while not self.queue.empty():
            kind, payload = self.queue.get_nowait()
            if kind == "command":
                self.add_log(f"Голос: {payload}")
                self.command_var.set(payload)
                self.set_status("Почув команду. Виконую автоматично…")
                def voice_job(text=payload):
                    try:
                        result = self.engine.process_voice_text(text)
                    except Exception as e:
                        result = CommandResult(False, f"Помилка обробки голосової команди: {e}", speak=False)
                    self.queue.put(("voice_result", result))
                threading.Thread(target=voice_job, daemon=True).start()
            elif kind == "voice_result":
                if payload is not None:
                    self.handle_result(payload)
            elif kind == "ai_result":
                self.ai_busy = False
                self.handle_result(payload)
            elif kind == "error":
                self.add_log("Помилка: " + payload)
                self.set_status(payload)
                messagebox.showwarning("Голосовий режим", payload)
            elif kind == "log_status":
                self.add_log(payload)
                self.set_status(payload)
            else:
                self.add_log(str(payload))
        self.after(200, self.process_queue)


# =====================
# JARVIS 3.6 PATCH
# Покращення: чутливість миші, прокрутка, бачення екрана, сайти/фільми/аніме, самонавчання.
# =====================

DEFAULT_SITE_ALIASES_36 = {
    "google": "https://www.google.com",
    "youtube": "https://www.youtube.com",
    "вікіпедія": "https://uk.wikipedia.org",
    "wikipedia": "https://uk.wikipedia.org",
    "megogo": "https://megogo.net/ua",
    "sweet tv": "https://sweet.tv",
    "netflix": "https://www.netflix.com",
    "crunchyroll": "https://www.crunchyroll.com",
    "myanimelist": "https://myanimelist.net",
    "аніме": "https://www.google.com/search?q=" + urllib.parse.quote("дивитися аніме легально українською"),
    "аниме": "https://www.google.com/search?q=" + urllib.parse.quote("дивитися аніме легально українською"),
    "фільми": "https://www.google.com/search?q=" + urllib.parse.quote("дивитися фільми онлайн легально українською"),
    "фильмы": "https://www.google.com/search?q=" + urllib.parse.quote("дивитися фільми онлайн легально українською"),
    "серіали": "https://www.google.com/search?q=" + urllib.parse.quote("дивитися серіали онлайн легально українською"),
    "сериалы": "https://www.google.com/search?q=" + urllib.parse.quote("дивитися серіали онлайн легально українською"),
}

_OLD_JARVIS_INIT_36 = JarvisEngine.__init__
def _jarvis_init_36(self, log_callback, status_callback):
    _OLD_JARVIS_INIT_36(self, log_callback, status_callback)
    changed = False
    defaults = {
        "mouse_step": 220,
        "mouse_duration": 0.08,
        "scroll_step": 7,
        "auto_screen_enabled": True,
        "website_learning_enabled": True,
        "screen_vision_hint": "Для бачення екрана встановіть vision-модель: ollama pull llava:7b або ollama pull llama3.2-vision:11b",
    }
    for k, v in defaults.items():
        if k not in self.config:
            self.config[k] = v
            changed = True
    self.learned.setdefault("site_aliases", {})
    self.learned.setdefault("open_memory", {})
    if changed:
        self.save_config()
JarvisEngine.__init__ = _jarvis_init_36


def _site_aliases_36(engine):
    aliases = dict(DEFAULT_SITE_ALIASES_36)
    aliases.update(engine.learned.get("site_aliases", {}))
    return aliases


def _clean_open_target_36(text: str) -> str:
    t = text.strip().lower()
    t = re.sub(r"^(відкрий|відкрити|запусти|открой|открыть|open)\s+", "", t).strip()
    t = t.replace("сайт ", "").replace("website ", "").strip()
    return t


def _open_website_by_target_36(engine, target: str) -> Optional[CommandResult]:
    target = target.strip().lower()
    if not target:
        return None
    aliases = _site_aliases_36(engine)
    # URL напряму
    if re.search(r"[a-z0-9\-]+\.[a-z]{2,}", target, flags=re.I):
        url = target
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        ok, browser = BrowserLauncher.open_url(url, engine.config.get("preferred_browser", "Opera GX"))
        return CommandResult(ok, f"Так, відкриваю сайт {target} у {browser}.")
    # Вивчені/типові сайти
    for name, url in aliases.items():
        if name.lower() in target or target in name.lower() or SequenceMatcher(None, target, name.lower()).ratio() >= 0.82:
            ok, browser = BrowserLauncher.open_url(url, engine.config.get("preferred_browser", "Opera GX"))
            engine.learned.setdefault("open_memory", {})[target] = {"type": "site", "url": url, "time": time.time()}
            engine.save_config()
            return CommandResult(ok, f"Так, відкриваю {name} у {browser}.")
    return None


def _try_learn_alias_36(self, text: str) -> Optional[CommandResult]:
    # Навчання сайтів: "запам'ятай сайт zfilm як https://example.com" або "навчи сайт anime як example.com"
    if any(x in text for x in ["запамятай сайт", "запам'ятай сайт", "навчи сайт", "додай сайт"]):
        m = re.search(r"(?:запамятай сайт|запам'ятай сайт|навчи сайт|додай сайт)\s+(.+?)\s+(?:як|это|це|=)\s+(.+)$", text, flags=re.I)
        if not m:
            return CommandResult(False, "Скажіть так: запам'ятай сайт аніме як https://site.com")
        name = m.group(1).strip().lower()
        url = m.group(2).strip()
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        self.learned.setdefault("site_aliases", {})[name] = url
        self.save_config()
        return CommandResult(True, f"Запам'ятав сайт '{name}'. Тепер можна сказати: відкрий {name}.")
    # Навчання дії: "коли я кажу X відкривай Y" (просте запам'ятовування сайту або програми)
    if any(x in text for x in ["коли я кажу", "когда я говорю"]):
        m = re.search(r"(?:коли я кажу|когда я говорю)\s+(.+?)\s+(?:відкривай|открывай|відкрий|открой)\s+(.+)$", text, flags=re.I)
        if m:
            phrase = m.group(1).strip().lower()
            target = m.group(2).strip().lower()
            site = _open_website_by_target_36(self, target)
            if site:
                # якщо відкрився сайт, запам'ятовуємо псевдонім на той самий url із open_memory
                mem = self.learned.get("open_memory", {}).get(target)
                url = mem.get("url") if isinstance(mem, dict) else None
                if url:
                    self.learned.setdefault("site_aliases", {})[phrase] = url
                    self.save_config()
                    return CommandResult(True, f"Запам'ятав: '{phrase}' відкриватиме {target}.")
            app = AppLauncher.normalize_app_name(target)
            if app:
                self.learned.setdefault("aliases", {})[phrase] = "open_" + app.replace(" ", "_").replace(".", "_")
                self.save_config()
                return CommandResult(True, f"Запам'ятав: '{phrase}' відкриватиме {app}.")
    return _OLD_TRY_LEARN_ALIAS_36(self, text)

_OLD_TRY_LEARN_ALIAS_36 = JarvisEngine.try_learn_alias
JarvisEngine.try_learn_alias = _try_learn_alias_36


def _try_mouse_36(self, text: str) -> Optional[CommandResult]:
    # Налаштування чутливості голосом
    if any(x in text for x in ["чутливість миш", "чувствительность мыш", "швидкість миш", "скорость мыш"]):
        nums = re.findall(r"\d+", text)
        if nums:
            step = min(1200, max(20, int(nums[0])))
            self.config["mouse_step"] = step
            self.save_config()
            return CommandResult(True, f"Чутливість миші встановлено: {step} пікселів.")
        if any(x in text for x in ["більше", "швидше", "быстрее", "вище"]):
            step = min(1200, int(self.config.get("mouse_step", 220)) + 60)
            self.config["mouse_step"] = step
            self.save_config()
            return CommandResult(True, f"Збільшив чутливість миші до {step}.")
        if any(x in text for x in ["менше", "повільніше", "медленнее", "нижче"]):
            step = max(20, int(self.config.get("mouse_step", 220)) - 60)
            self.config["mouse_step"] = step
            self.save_config()
            return CommandResult(True, f"Зменшив чутливість миші до {step}.")
        return CommandResult(True, f"Поточна чутливість миші: {self.config.get('mouse_step', 220)} пікселів.")

    if any(x in text for x in ["чутливість прокрут", "скорость прокрут", "швидкість прокрут"]):
        nums = re.findall(r"\d+", text)
        if nums:
            step = min(30, max(1, int(nums[0])))
            self.config["scroll_step"] = step
            self.save_config()
            return CommandResult(True, f"Швидкість прокрутки встановлено: {step}.")

    mouse_words = ["миша", "мишку", "курсор", "клік", "клик", "клацни", "скрол", "прокрути", "листай", "колесо"]
    direction_words = ["вліво", "вправо", "вгору", "вверх", "вниз", "влево"]
    if not any(x in text for x in mouse_words + direction_words):
        return None
    try:
        import pyautogui
    except Exception:
        return CommandResult(False, "Для керування мишею потрібно встановити pyautogui: pip install pyautogui")

    amount = int(self.config.get("mouse_step", 220))
    duration = float(self.config.get("mouse_duration", 0.08))
    nums = re.findall(r"\d+", text)
    if nums and not any(x in text for x in ["чутлив", "скорость", "швидкість"]):
        amount = min(1600, max(5, int(nums[0])))
    scroll_step = int(self.config.get("scroll_step", 7))
    if "прокрути" in text or "скрол" in text or "листай" in text or "колесо" in text:
        if nums:
            scroll_step = min(35, max(1, int(nums[0])))
        if any(x in text for x in ["вгору", "вверх"]):
            pyautogui.scroll(scroll_step)
            return CommandResult(True, f"Прокручую вгору на {scroll_step}.")
        pyautogui.scroll(-scroll_step)
        return CommandResult(True, f"Прокручую вниз на {scroll_step}.")
    if any(x in text for x in ["вліво", "влево"]):
        pyautogui.moveRel(-amount, 0, duration=duration)
        return CommandResult(True, f"Рухаю мишку вліво на {amount}.")
    if "вправо" in text:
        pyautogui.moveRel(amount, 0, duration=duration)
        return CommandResult(True, f"Рухаю мишку вправо на {amount}.")
    if any(x in text for x in ["вгору", "вверх"]):
        pyautogui.moveRel(0, -amount, duration=duration)
        return CommandResult(True, f"Рухаю мишку вгору на {amount}.")
    if "вниз" in text:
        pyautogui.moveRel(0, amount, duration=duration)
        return CommandResult(True, f"Рухаю мишку вниз на {amount}.")
    if any(x in text for x in ["подвійний клік", "двойной клик"]):
        pyautogui.doubleClick()
        return CommandResult(True, "Виконую подвійний клік.")
    if any(x in text for x in ["клік", "клик", "клацни", "натисни мишкою"]):
        pyautogui.click()
        return CommandResult(True, "Натискаю мишкою.")
    return None
JarvisEngine.try_mouse = _try_mouse_36


def _continue_context_input_36(self, text: str) -> Optional[CommandResult]:
    # Заборона: системні команди миші/кліку/прокрутки ніколи не друкуємо в YouTube/Google.
    if any(x in text for x in ["миша", "мишку", "курсор", "клік", "клик", "прокрути", "скрол", "вліво", "вправо", "вниз", "вгору", "вверх"]):
        return None
    return _OLD_CONTEXT_36(self, text)
_OLD_CONTEXT_36 = JarvisEngine.continue_context_input
JarvisEngine.continue_context_input = _continue_context_input_36


def _try_search_commands_36(self, text: str) -> Optional[CommandResult]:
    # Спочатку сайти/фільми/аніме/вивчені сайт-аліаси
    if any(text.startswith(x) for x in ["відкрий сайт", "відкрити сайт", "відкрий", "запусти"]):
        target = _clean_open_target_36(text)
        site_res = _open_website_by_target_36(self, target)
        if site_res:
            return site_res
    return _OLD_SEARCH_36(self, text)
_OLD_SEARCH_36 = JarvisEngine.try_search_commands
JarvisEngine.try_search_commands = _try_search_commands_36


def _try_open_app_36(self, text: str) -> Optional[CommandResult]:
    if not any(x in text for x in ["відкрий", "запусти", "open", "открыть"]):
        return None
    app_text = _clean_open_target_36(text)
    # Якщо це сайт або вивчений сайт — відкриваємо сайт, а не Google-пошук.
    site_res = _open_website_by_target_36(self, app_text)
    if site_res:
        return site_res
    app = AppLauncher.normalize_app_name(app_text)
    if app:
        res = AppLauncher.open_app(app, self.config.get("preferred_browser", "Opera GX"), self.log)
        if res.ok:
            self.learned.setdefault("open_memory", {})[app_text] = {"type": "app", "target": app, "time": time.time()}
            self.save_config()
        return res
    target = AppLauncher.find_game_target(app_text)
    if target:
        target_path, display_name = target
        try:
            if target_path.startswith("steam://"):
                os.startfile(target_path) if platform.system().lower() == "windows" else webbrowser.open(target_path)
            else:
                os.startfile(target_path) if platform.system().lower() == "windows" else subprocess.Popen([target_path])
            self.learned.setdefault("open_memory", {})[app_text] = {"type": "game", "target": target_path, "name": display_name, "time": time.time()}
            self.learned.setdefault("aliases", {})[app_text] = "open_custom:" + app_text
            self.save_config()
            return CommandResult(True, f"Так, відкриваю {display_name}.")
        except Exception as e:
            return CommandResult(False, f"Знайшов {display_name}, але не зміг запустити. Деталі: {e}")
    # Якщо не знайшов — краще чесно шукати в Google.
    url = "https://www.google.com/search?q=" + urllib.parse.quote(app_text)
    ok, browser = BrowserLauncher.open_url(url, self.config.get("preferred_browser", "Opera GX"))
    return CommandResult(False, f"Я не знайшов '{app_text}' на комп'ютері. Відкриваю пошук у {browser}.")
JarvisEngine.try_open_app = _try_open_app_36


def _choose_model_36(self, vision: bool = False) -> str:
    models = self.installed_models()
    wanted = self.vision_model if vision else self.model
    if wanted in models:
        return wanted
    if vision:
        preferred = ["llava", "llava:7b", "llama3.2-vision", "llama3.2-vision:11b", "minicpm-v", "bakllava"]
        for pref in preferred:
            for m in models:
                if m.lower().split(":")[0] == pref.lower().split(":")[0] or pref.lower().split(":")[0] in m.lower():
                    self.config["ollama_vision_model"] = m
                    return m
        raise RuntimeError("Не знайдено vision-модель. Встановіть одну командою: ollama pull llava:7b")
    base = wanted.split(":")[0]
    for m in models:
        if m.split(":")[0] == base:
            return m
    if models:
        self.config["ollama_model"] = models[0]
        return models[0]
    raise RuntimeError("Ollama працює, але моделей немає. Виконайте: ollama pull gemma3:1b")
OllamaAssistant.choose_model = _choose_model_36


def _analyze_screen_36(self, image_path: Path) -> str:
    model = self.choose_model(True)
    img64 = base64.b64encode(image_path.read_bytes()).decode("ascii")
    prompt = (
        "Ти режим зору асистента Джарвіс. Опиши українською, що видно на скріншоті екрана. "
        "Особливо зверни увагу на відкриті програми, поля пошуку, кнопки, помилки та що користувачу можна зробити далі. "
        "Відповідай коротко і практично."
    )
    payload = {"model": model, "prompt": prompt, "images": [img64], "stream": False, "options": {"temperature": 0.1, "num_predict": 350}}
    data = self._request_json("/api/generate", payload=payload)
    return str(data.get("response", "")).strip() or "Не вдалося отримати опис екрана."
OllamaAssistant.analyze_screen = _analyze_screen_36


def _help_text_36(self) -> CommandResult:
    examples = [
        "Джарвіс, відкрий YouTube",
        "Джарвіс, відкрий Minecraft / Dota 2 / Steam",
        "Джарвіс, відкрий аніме",
        "Джарвіс, відкрий фільми",
        "Джарвіс, запам'ятай сайт аніме як https://site.com",
        "Джарвіс, мишку вниз",
        "Джарвіс, мишку вправо 400",
        "Джарвіс, прокрути вниз 10",
        "Джарвіс, чутливість миші 300",
        "Джарвіс, що на екрані",
        "Джарвіс, коли я кажу мультики відкривай YouTube",
        "Джарвіс, навчи гру майнкрафт шлях C:\\Games\\Minecraft\\MinecraftLauncher.exe",
    ]
    return CommandResult(True, "Приклади команд:\n" + "\n".join("• " + x for x in examples), speak=False)
JarvisEngine.help_text = _help_text_36

# Підсилення тексту інтерфейсу без повної перебудови GUI
_OLD_BUILD_UI_36 = JarvisApp._build_ui
def _build_ui_36(self):
    _OLD_BUILD_UI_36(self)
    try:
        self.add_log("Версія 3.6: додано чутливість миші, прокрутку, бачення екрана, вивчені сайти та кращу пам'ять команд.")
        self.add_log("Для зору екрана встановіть: ollama pull llava:7b")
        self.add_log("Щоб навчити сайт: 'запам'ятай сайт аніме як https://site.com'.")
        self.add_log("Миша: 'чутливість миші 300', 'мишку вправо 400', 'прокрути вниз 10'.")
    except Exception:
        pass
JarvisApp._build_ui = _build_ui_36



# ======================= ДЖАРВІС 3.7 — ПАТЧ КЕРУВАННЯ, СКАНУВАННЯ, ДИКТУВАННЯ =======================
# Цей блок спеціально доданий після версії 3.6, щоб не ламати робочу логіку.
# Нове: повне сканування ПК, налаштування миші/прокрутки/затримки голосу/швидкості озвучки,
# режим диктування після відкриття блокнота/калькулятора, покращене відкриття знайдених програм.

APP_VERSION = "3.7-UA-Control-Scan-Dictation"
INSTALLED_INDEX_PATH = BASE_DIR / "installed_apps_index.json"

# Додаємо нові параметри в DEFAULT_CONFIG і у вже завантажений config через load_config.
DEFAULT_CONFIG.setdefault("mouse_sensitivity", 220)
DEFAULT_CONFIG.setdefault("scroll_amount", 6)
DEFAULT_CONFIG.setdefault("voice_pause_threshold", 1.25)
DEFAULT_CONFIG.setdefault("voice_phrase_time_limit_seconds", 12)
DEFAULT_CONFIG.setdefault("tts_rate", "+0%")
DEFAULT_CONFIG.setdefault("dictation_after_open", True)
DEFAULT_CONFIG.setdefault("scan_all_drives", True)


def _safe_startfile_37(path_or_uri: str):
    if platform.system().lower() == "windows":
        os.startfile(path_or_uri)  # type: ignore[attr-defined]
    else:
        if path_or_uri.startswith(("http://", "https://", "steam://")):
            webbrowser.open(path_or_uri)
        else:
            subprocess.Popen([path_or_uri])


def _normalize_name_37(text: str) -> str:
    text = (text or "").lower().replace("ё", "е")
    repl = {
        "стим": "steam", "стім": "steam", "діскорд": "discord", "дискорд": "discord",
        "спотифай": "spotify", "спотіфай": "spotify", "майнкрафт": "minecraft",
        "роблокс": "roblox", "фортнайт": "fortnite", "валорант": "valorant",
        "дота": "dota 2", "кс": "counter strike", "контра": "counter strike",
        "гта": "gta", "калькулятор": "calculator", "блокнот": "notepad", "нотатник": "notepad",
        "опера": "opera gx", "ютуб": "youtube", "гугл": "google",
    }
    for a,b in repl.items():
        text = text.replace(a,b)
    text = re.sub(r"[^а-яіїєa-z0-9\s\.\-_]", " ", text, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", text).strip()


def _score_37(query: str, name: str) -> float:
    q = _normalize_name_37(query)
    n = _normalize_name_37(name)
    if not q or not n:
        return 0.0
    if q == n:
        return 1.0
    if q in n or n in q:
        return 0.94
    qw, nw = set(q.split()), set(n.split())
    overlap = len(qw & nw) / max(1, len(qw | nw))
    return max(SequenceMatcher(None, q, n).ratio(), overlap)


def _index_add_37(index: dict, name: str, target: str, kind: str):
    name = (name or "").strip()
    target = (target or "").strip()
    if not name or not target:
        return
    low = name.lower()
    bad = ["uninstall", "unins", "setup", "install", "update", "crash", "report", "helper", "service", "redist"]
    if any(x in low for x in bad):
        return
    key = _normalize_name_37(name)
    if not key:
        return
    old = index.get(key)
    if not old or len(name) < len(old.get("name", name)) + 20:
        index[key] = {"name": name, "target": target, "kind": kind, "time": time.time()}


@classmethod
def _full_scan_computer_37(cls, log: Optional[Callable[[str], None]] = None, max_seconds: float = 45.0) -> dict:
    """Сканує ярлики, Steam-ігри і типові папки. Результат зберігається в installed_apps_index.json."""
    started = time.time()
    index = {}
    def logmsg(msg):
        if log:
            try: log(msg)
            except Exception: pass

    # 1) меню Пуск та робочий стіл
    logmsg("Сканую меню Пуск і робочий стіл…")
    for base in cls.start_menu_dirs():
        if time.time() - started > max_seconds: break
        if not base.exists(): continue
        for ext in ("*.lnk", "*.url", "*.exe"):
            try:
                for item in base.rglob(ext):
                    _index_add_37(index, item.stem, str(item), "shortcut")
            except Exception:
                pass

    # 2) Steam manifests
    logmsg("Сканую Steam-бібліотеки…")
    try:
        for lib in cls.steam_library_dirs():
            steamapps = lib / "steamapps"
            if not steamapps.exists(): continue
            for manifest in steamapps.glob("appmanifest_*.acf"):
                try:
                    txt = manifest.read_text(encoding="utf-8", errors="ignore")
                    appid = re.search(r'"appid"\s+"(\d+)"', txt)
                    name = re.search(r'"name"\s+"([^\"]+)"', txt)
                    if appid and name:
                        _index_add_37(index, name.group(1), f"steam://rungameid/{appid.group(1)}", "steam")
                except Exception:
                    pass
    except Exception as e:
        logmsg(f"Steam-сканування пропущено: {e}")

    # 3) типові папки програм/ігор. Не ідеально весь диск, але безпечніше і швидше.
    logmsg("Сканую типові папки програм та ігор…")
    roots = []
    try:
        roots.extend(cls.common_scan_roots())
    except Exception:
        pass
    # Додаткові папки на дисках
    for drive in "CDEFGH":
        for tail in ["Games", "Program Files", "Program Files (x86)", "Epic Games", "Riot Games", "XboxGames", "SteamLibrary"]:
            pp = Path(f"{drive}:\\") / tail
            if pp.exists(): roots.append(pp)
    # унікальність
    uniq=[]; seen=set()
    for r in roots:
        k=str(r).lower()
        if k not in seen and r.exists():
            seen.add(k); uniq.append(r)
    ignore_dirs = ["\\windows\\", "\\temp", "\\cache", "\\node_modules", "\\python", "\\drivers", "\\winsxs", "\\appdata\\local\\packages"]
    for root in uniq:
        if time.time() - started > max_seconds:
            logmsg("Час сканування вичерпано. Частина програм уже збережена.")
            break
        try:
            for dirpath, dirnames, filenames in os.walk(root):
                if time.time() - started > max_seconds: break
                low_dir = dirpath.lower()
                if any(x in low_dir for x in ignore_dirs):
                    dirnames[:] = []
                    continue
                # обмежуємо дуже глибокий обхід
                rel_depth = len(Path(dirpath).parts) - len(root.parts)
                if rel_depth > 5:
                    dirnames[:] = []
                    continue
                for fn in filenames:
                    if not fn.lower().endswith(".exe"):
                        continue
                    path = Path(dirpath) / fn
                    display = path.stem
                    # Часто launcher у папці гри — краще назвати за папкою.
                    if display.lower() in ["launcher", "start", "game", "client", "play"] and path.parent.name:
                        display = path.parent.name
                    _index_add_37(index, display, str(path), "exe")
        except Exception:
            continue
    write_json(INSTALLED_INDEX_PATH, index)
    logmsg(f"Сканування завершено. Знайдено {len(index)} програм/ігор.")
    return index
AppLauncher.full_scan_computer = _full_scan_computer_37


def _find_in_index_37(query: str) -> Optional[Tuple[str, str, str]]:
    index = read_json(INSTALLED_INDEX_PATH, {})
    if not index:
        return None
    best_key, best_item, best_score = None, None, 0.0
    for key, item in index.items():
        score = max(_score_37(query, key), _score_37(query, item.get("name", "")))
        if score > best_score:
            best_key, best_item, best_score = key, item, score
    if best_item and best_score >= 0.58:
        return best_item.get("target", ""), best_item.get("name", best_key), best_item.get("kind", "unknown")
    return None


# Патч load_config, щоб старі конфіги отримали нові параметри.
_OLD_LOAD_CONFIG_37 = JarvisEngine.load_config
def _load_config_37(self) -> Dict:
    cfg = _OLD_LOAD_CONFIG_37(self)
    for k, v in {
        "mouse_sensitivity": 220,
        "scroll_amount": 6,
        "voice_pause_threshold": 1.25,
        "voice_phrase_time_limit_seconds": 12,
        "tts_rate": "+0%",
        "dictation_after_open": True,
        "scan_all_drives": True,
    }.items():
        cfg.setdefault(k, v)
    return cfg
JarvisEngine.load_config = _load_config_37


# Краща миша: бере значення зі слайдерів/конфіга, не друкує фрази у YouTube.
def _try_mouse_37(self, text: str) -> Optional[CommandResult]:
    mouse_words = ["миша", "мишку", "курсор", "клік", "клик", "клацни", "скрол", "прокрути", "листай"]
    if not any(x in text for x in mouse_words + ["вправо", "вліво", "влево", "вниз", "вгору", "вверх"]):
        return None
    try:
        import pyautogui
    except Exception:
        return CommandResult(False, "Для керування мишею потрібно встановити pyautogui.")
    try:
        base_amount = int(self.config.get("mouse_sensitivity", 220))
    except Exception:
        base_amount = 220
    try:
        scroll_amount = int(self.config.get("scroll_amount", 6))
    except Exception:
        scroll_amount = 6
    nums = re.findall(r"\d+", text)
    amount = min(2500, max(5, int(nums[0]))) if nums else max(5, base_amount)
    duration = 0.10 if amount < 400 else 0.18
    if any(x in text for x in ["подвійний клік", "двойной клик", "два кліки"]):
        pyautogui.doubleClick()
        return CommandResult(True, "Так, виконую подвійний клік.")
    if any(x in text for x in ["клік", "клик", "клацни", "натисни мишкою"]):
        pyautogui.click()
        return CommandResult(True, "Так, натискаю мишкою.")
    if "скрол" in text or "прокрути" in text or "листай" in text:
        steps = min(60, max(1, int(nums[0]))) if nums else max(1, scroll_amount)
        if any(x in text for x in ["вгору", "вверх"]):
            pyautogui.scroll(steps)
            return CommandResult(True, f"Так, прокручую вгору на {steps}.")
        pyautogui.scroll(-steps)
        return CommandResult(True, f"Так, прокручую вниз на {steps}.")
    if any(x in text for x in ["вліво", "влево"]):
        pyautogui.moveRel(-amount, 0, duration=duration)
        return CommandResult(True, f"Так, рухаю мишку вліво на {amount}.")
    if "вправо" in text:
        pyautogui.moveRel(amount, 0, duration=duration)
        return CommandResult(True, f"Так, рухаю мишку вправо на {amount}.")
    if any(x in text for x in ["вгору", "вверх"]):
        pyautogui.moveRel(0, -amount, duration=duration)
        return CommandResult(True, f"Так, рухаю мишку вгору на {amount}.")
    if "вниз" in text:
        pyautogui.moveRel(0, amount, duration=duration)
        return CommandResult(True, f"Так, рухаю мишку вниз на {amount}.")
    return None
JarvisEngine.try_mouse = _try_mouse_37


# Введення тексту і режим диктування після блокнота/калькулятора.
def _paste_text_37(content: str) -> CommandResult:
    try:
        import pyautogui, pyperclip
        pyperclip.copy(content)
        pyautogui.hotkey("ctrl", "v")
        return CommandResult(True, f"Так, записую: {content[:80]}.")
    except Exception as e:
        return CommandResult(False, f"Не можу ввести текст. Встановіть pyautogui і pyperclip. Деталі: {e}")

_OLD_TRY_TYPE_TEXT_37 = JarvisEngine.try_type_text
def _try_type_text_37(self, raw: str, text: str) -> Optional[CommandResult]:
    # Явна команда введення
    explicit = ["введи текст", "введи", "надрукуй текст", "надрукуй", "впиши текст", "впиши", "запиши текст", "запиши", "напечатай текст", "напечатай"]
    for trig in explicit:
        if text.startswith(trig):
            content = text[len(trig):].strip()
            if not content:
                return CommandResult(False, "Скажіть, який текст потрібно записати.")
            return _paste_text_37(content)
    return _OLD_TRY_TYPE_TEXT_37(self, raw, text)
JarvisEngine.try_type_text = _try_type_text_37

_OLD_CONTINUE_CONTEXT_37 = JarvisEngine.continue_context_input
def _continue_context_input_37(self, text: str) -> Optional[CommandResult]:
    if self.input_mode in ["dictation", "calculator_input"] and time.time() <= self.input_expires:
        if self.is_command_like(text):
            return None
        if self.input_mode == "calculator_input":
            expr = text.replace("плюс", "+").replace("мінус", "-").replace("минус", "-").replace("помножити на", "*").replace("умножить на", "*").replace("поділити на", "/").replace("разделить на", "/")
            res = _paste_text_37(expr)
            if res.ok:
                try:
                    import pyautogui
                    pyautogui.press("enter")
                except Exception:
                    pass
                self.set_input_mode("calculator_input")
                res.message = f"Так, вводжу в калькулятор: {expr}."
            return res
        res = _paste_text_37(text)
        if res.ok:
            self.set_input_mode("dictation")
        return res
    return _OLD_CONTINUE_CONTEXT_37(self, text)
JarvisEngine.continue_context_input = _continue_context_input_37


# Краще відкриття: спочатку індекс сканування, потім стара логіка. Після блокнота/калькулятора — режим введення.
_OLD_TRY_OPEN_APP_37 = JarvisEngine.try_open_app
def _try_open_app_37(self, text: str) -> Optional[CommandResult]:
    if not any(x in text for x in ["відкрий", "запусти", "open", "открыть"]):
        return None
    app_text = re.sub(r"^(відкрий|запусти|open|открыть)\s+", "", text).strip()

    # Наприклад: "відкрий блокнот і напиши привіт"
    write_match = re.search(r"(?:і|и)\s+(?:напиши|запиши|введи|надрукуй)\s+(.+)$", app_text)
    text_to_write = write_match.group(1).strip() if write_match else ""
    app_clean = re.sub(r"\s+(?:і|и)\s+(?:напиши|запиши|введи|надрукуй)\s+.+$", "", app_text).strip()

    norm = _normalize_name_37(app_clean)
    if norm in ["notepad", "блокнот", "нотатник"]:
        try:
            subprocess.Popen(["notepad.exe"])
            time.sleep(0.8)
            self.set_input_mode("dictation")
            if text_to_write:
                _paste_text_37(text_to_write)
                return CommandResult(True, f"Так, відкриваю блокнот і записую: {text_to_write[:80]}.")
            return CommandResult(True, "Так, відкриваю блокнот. Можете диктувати текст, я буду записувати.")
        except Exception as e:
            return CommandResult(False, f"Не вдалося відкрити блокнот: {e}")
    if norm in ["calculator", "калькулятор"]:
        try:
            subprocess.Popen(["calc.exe"])
            time.sleep(0.8)
            self.set_input_mode("calculator_input")
            return CommandResult(True, "Так, відкриваю калькулятор. Можете сказати приклад, я введу його.")
        except Exception as e:
            return CommandResult(False, f"Не вдалося відкрити калькулятор: {e}")

    # Спочатку перевіряємо повний індекс, якщо користувач уже натискав сканування.
    found = _find_in_index_37(app_clean)
    if found:
        target, name, kind = found
        try:
            _safe_startfile_37(target)
            self.learned.setdefault("open_memory", {})[app_clean] = {"type": kind, "target": target, "name": name, "time": time.time()}
            self.learned.setdefault("aliases", {})[app_clean] = "open_custom:" + app_clean
            self.save_config()
            return CommandResult(True, f"Так, відкриваю {name}.")
        except Exception as e:
            self.log(f"Знайшов у скануванні, але не зміг відкрити {target}: {e}")
    return _OLD_TRY_OPEN_APP_37(self, text)
JarvisEngine.try_open_app = _try_open_app_37


# Створення папки з назвою з голосу: "створи папку Диплом".
def _create_folder_named_37(self, name: Optional[str] = None) -> CommandResult:
    try:
        if not name:
            name = "Нова папка Джарвіс " + _dt.datetime.now().strftime("%Y-%m-%d %H-%M")
        safe = re.sub(r"[\\/:*?\"<>|]", " ", name).strip() or "Нова папка"
        DEFAULT_FOLDER.mkdir(parents=True, exist_ok=True)
        path = DEFAULT_FOLDER / safe
        path.mkdir(parents=True, exist_ok=True)
        if platform.system().lower() == "windows":
            os.startfile(str(path))  # type: ignore[attr-defined]
        self.learned.setdefault("folders", {})[safe.lower()] = str(path)
        self.save_config()
        return CommandResult(True, f"Так, створюю папку {safe} і відкриваю її.")
    except Exception as e:
        return CommandResult(False, f"Не вдалося створити папку: {e}")

_OLD_EXECUTE_INNER_37 = JarvisEngine._execute_inner
def _execute_inner_37(self, raw_text: str, text: str) -> CommandResult:
    # Створення папки з конкретною назвою до fuzzy-match, щоб не губити назву.
    if text.startswith("створи папку") or text.startswith("створити папку") or text.startswith("создай папку"):
        name = re.sub(r"^(створи папку|створити папку|создай папку)\s*", "", text).strip()
        return _create_folder_named_37(self, name if name else None)
    return _OLD_EXECUTE_INNER_37(self, raw_text, text)
JarvisEngine._execute_inner = _execute_inner_37


# Озвучка edge-tts зі швидкістю з налаштувань.
_OLD_SPEAK_37 = JarvisEngine.speak
def _speak_37(self, text: str, force: bool = False) -> None:
    self.log(f"Джарвіс: {text}")
    if not self.config.get("speak_enabled", True):
        return
    clean_text = str(text).replace("\n", " ").strip()[:450]
    if not clean_text:
        return
    engine = str(self.config.get("tts_engine", "edge_tts")).lower()
    if engine == "edge_tts":
        try:
            import asyncio, tempfile
            import edge_tts
            voice = str(self.config.get("edge_tts_voice", "uk-UA-OstapNeural"))
            rate = str(self.config.get("tts_rate", "+0%"))
            out = Path(tempfile.gettempdir()) / "jarvis_ua_voice.mp3"
            async def _make_voice():
                communicate = edge_tts.Communicate(clean_text, voice, rate=rate)
                await communicate.save(str(out))
            asyncio.run(_make_voice())
            if platform.system().lower() == "windows":
                ms = max(900, min(25000, len(clean_text) * 85))
                ps = (
                    f"Add-Type -AssemblyName presentationCore; "
                    f"$p=New-Object System.Windows.Media.MediaPlayer; $p.Open([Uri]'{out.as_uri()}'); "
                    f"$p.Play(); Start-Sleep -Milliseconds {ms}; $p.Close()"
                )
                subprocess.Popen(["powershell", "-NoProfile", "-Command", ps], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return
        except Exception as e:
            self.log(f"edge-tts не спрацював, пробую системний голос. Деталі: {e}")
    # fallback старої озвучки
    return _OLD_SPEAK_37(self, text, force)
JarvisEngine.speak = _speak_37


# Голосовий worker із паузою/тривалістю з налаштувань, щоб Джарвіс не перебивав користувача.
def _google_worker_run_37(self):
    try:
        import speech_recognition as sr
    except Exception as e:
        self.output_queue.put(("error", f"Не встановлено SpeechRecognition/PyAudio: {e}"))
        return
    self.running = True
    recognizer = sr.Recognizer()
    recognizer.dynamic_energy_threshold = True
    try:
        recognizer.pause_threshold = float(self.engine.config.get("voice_pause_threshold", 1.25))
        recognizer.non_speaking_duration = min(1.0, max(0.3, recognizer.pause_threshold / 2))
    except Exception:
        recognizer.pause_threshold = 1.25
    language = self.engine.config.get("speech_language", "uk-UA")
    timeout = int(self.engine.config.get("voice_timeout_seconds", 5))
    phrase_limit = int(self.engine.config.get("voice_phrase_time_limit_seconds", self.engine.config.get("phrase_time_limit_seconds", 12)))
    try:
        with sr.Microphone() as source:
            self.output_queue.put(("log", "Калібрування мікрофона…"))
            recognizer.adjust_for_ambient_noise(source, duration=0.9)
            self.output_queue.put(("log", f"Авто-голос запущено. Пауза: {recognizer.pause_threshold} c, максимум фрази: {phrase_limit} c."))
            while self.running:
                try:
                    audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_limit)
                    text = recognizer.recognize_google(audio, language=language).strip()
                    if text:
                        self.output_queue.put(("command", text))
                except sr.WaitTimeoutError:
                    continue
                except sr.UnknownValueError:
                    self.output_queue.put(("log", "Мовлення не розпізнано. Повторіть трохи чіткіше."))
                except sr.RequestError as e:
                    self.output_queue.put(("error", f"Google Speech Recognition недоступний. Перевірте інтернет. Деталі: {e}"))
                    break
    except Exception as e:
        self.output_queue.put(("error", f"Помилка голосового режиму: {e}"))
    finally:
        self.running = False
        self.output_queue.put(("log", "Голосовий режим зупинено."))
GoogleSpeechWorker.run = _google_worker_run_37


# GUI: робимо нормальне вікно налаштувань зі слайдерами і кнопку повного сканування.
def _open_settings_window_37(self):
    self.sync_settings_from_ui()
    win = tk.Toplevel(self)
    win.title("Налаштування Джарвіса")
    win.geometry("520x640")
    win.configure(bg="#0f172a")
    canvas = tk.Canvas(win, bg="#0f172a", highlightthickness=0)
    scrollbar = ttk.Scrollbar(win, orient="vertical", command=canvas.yview)
    frame = ttk.Frame(canvas, style="Card.TFrame")
    frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.create_window((0,0), window=frame, anchor="nw", width=490)
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    def label(txt):
        tk.Label(frame, text=txt, bg="#111827", fg="#e5e7eb", font=("Segoe UI", 10, "bold"), wraplength=450, justify="left").pack(anchor="w", padx=16, pady=(12,4))
    def scale_row(key, title, frm, to, step=1):
        label(title)
        var = tk.DoubleVar(value=float(self.engine.config.get(key, frm)))
        val = tk.Label(frame, text=str(var.get()), bg="#111827", fg="#93c5fd")
        val.pack(anchor="w", padx=16)
        sc = ttk.Scale(frame, from_=frm, to=to, orient="horizontal", variable=var, command=lambda _=None: val.config(text=str(round(var.get(),2))))
        sc.pack(fill="x", padx=16, pady=(0,4))
        return var

    mouse_var = scale_row("mouse_sensitivity", "Чутливість миші: скільки пікселів рухати без числа в команді", 20, 900)
    scroll_var = scale_row("scroll_amount", "Прокрутка: скільки кроків вниз/вгору без числа в команді", 1, 30)
    pause_var = scale_row("voice_pause_threshold", "Пауза після мови: більше = Джарвіс довше чекає, поки ви договорите", 0.5, 3.0)
    phrase_var = scale_row("voice_phrase_time_limit_seconds", "Максимальна довжина однієї голосової команди, секунд", 4, 25)

    label("Швидкість української озвучки")
    rate_var = tk.StringVar(value=str(self.engine.config.get("tts_rate", "+0%")))
    ttk.Combobox(frame, textvariable=rate_var, values=["-30%", "-20%", "-10%", "+0%", "+10%", "+20%", "+30%"], state="readonly").pack(fill="x", padx=16, pady=(0,6))

    dict_var = tk.BooleanVar(value=bool(self.engine.config.get("dictation_after_open", True)))
    ttk.Checkbutton(frame, text="Після відкриття блокнота/калькулятора приймати наступну фразу як введення", variable=dict_var).pack(anchor="w", padx=16, pady=8)

    def save():
        self.engine.config["mouse_sensitivity"] = int(mouse_var.get())
        self.engine.config["scroll_amount"] = int(scroll_var.get())
        self.engine.config["voice_pause_threshold"] = round(float(pause_var.get()), 2)
        self.engine.config["voice_phrase_time_limit_seconds"] = int(phrase_var.get())
        self.engine.config["phrase_time_limit_seconds"] = int(phrase_var.get())
        self.engine.config["tts_rate"] = rate_var.get()
        self.engine.config["dictation_after_open"] = bool(dict_var.get())
        self.engine.save_config()
        self.add_log("Налаштування збережено. Якщо змінювали паузу голосу — перезапустіть авто-голос.")
        self.engine.speak("Налаштування збережено.")
    ttk.Button(frame, text="💾 Зберегти налаштування", command=save).pack(fill="x", padx=16, pady=12)

    def scan():
        self.add_log("Починаю повне сканування комп'ютера. Це може зайняти до хвилини…")
        def worker():
            try:
                idx = AppLauncher.full_scan_computer(self.add_log, max_seconds=60.0)
                self.queue.put(("log_status", f"Сканування завершено. Знайдено {len(idx)} програм/ігор. Тепер можна казати: 'відкрий назва'."))
            except Exception as e:
                self.queue.put(("error", f"Помилка сканування: {e}"))
        threading.Thread(target=worker, daemon=True).start()
    ttk.Button(frame, text="🔎 Сканувати весь ПК: ігри та програми", command=scan).pack(fill="x", padx=16, pady=(4,12))

    label("Підказка")
    tk.Label(frame, text="Приклади: 'відкрий блокнот і напиши привіт', 'відкрий калькулятор', потім '2 плюс 2', 'мишку вниз', 'прокрути вниз 12'.", bg="#111827", fg="#cbd5e1", wraplength=450, justify="left").pack(anchor="w", padx=16, pady=(0,16))


def _scan_computer_button_37(self):
    self.add_log("Починаю повне сканування ПК…")
    self.set_status("Сканую ПК…")
    def worker():
        try:
            idx = AppLauncher.full_scan_computer(self.add_log, max_seconds=60.0)
            self.queue.put(("log_status", f"Готово. Знайдено {len(idx)} програм/ігор. Натисніть 'Знайдені ігри/програми' або скажіть 'відкрий ...'."))
        except Exception as e:
            self.queue.put(("error", f"Помилка сканування: {e}"))
    threading.Thread(target=worker, daemon=True).start()


def _show_installed_apps_37(self) -> None:
    index = read_json(INSTALLED_INDEX_PATH, {})
    if not index:
        self.add_log("Індекс порожній. Натисніть 'Сканувати ПК' у налаштуваннях.")
        # показуємо швидкий список старим способом
        try:
            names = AppLauncher.list_installed_games_and_apps(80)
            for name in names[:80]:
                self.add_log("• " + name)
        except Exception:
            pass
        return
    self.add_log(f"Знайдено в індексі {len(index)} програм/ігор. Перші 120:")
    for item in list(index.values())[:120]:
        self.add_log(f"• {item.get('name')}  →  {item.get('kind')}")
    self.add_log("Скажіть: 'відкрий ' + назва, наприклад 'відкрий Roblox'.")


def _open_config_37(self) -> None:
    _open_settings_window_37(self)

JarvisApp.open_config = _open_config_37
JarvisApp.show_installed_apps = _show_installed_apps_37
JarvisApp.scan_computer = _scan_computer_button_37

# Після побудови UI додаємо короткі підказки. Окреме вікно налаштувань має прокрутку збоку.
_OLD_BUILD_UI_37 = JarvisApp._build_ui
def _build_ui_37(self):
    _OLD_BUILD_UI_37(self)
    try:
        self.title("ДЖАРВІС 3.7 — голосове керування ПК")
        self.add_log("Версія 3.7: додано повне сканування ПК, налаштування миші/прокрутки/паузи голосу/швидкості озвучки.")
        self.add_log("Натисніть '⚙ Налаштування', там є прокрутка збоку і кнопка 'Сканувати весь ПК'.")
        self.add_log("Після 'відкрий блокнот' можна просто диктувати — Джарвіс буде записувати текст.")
    except Exception:
        pass
JarvisApp._build_ui = _build_ui_37



if __name__ == "__main__":
    app = JarvisApp()
    app.mainloop()

#!/usr/bin/env python3
"""KRunner DBus runner that surfaces Klipper clipboard history."""

from __future__ import annotations

import configparser
import html
import json
import os
import re
import subprocess
from typing import Dict, List, Optional, Tuple

import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop

try:
    from gi.repository import GLib
except Exception:  # pragma: no cover
    import gobject as GLib

DBUS_INTERFACE = "org.kde.krunner1"
SERVICE_NAME = os.environ.get("KRUNNER_CLIPBOARD_SERVICE", "org.kde.krunner.clipboard")
OBJECT_PATH = os.environ.get("KRUNNER_CLIPBOARD_PATH", "/ClipboardRunner")
CONFIG_PATH = os.path.expanduser("~/.config/krunner-clipboard.ini")
DEFAULT_KEYWORD = "clip"
MAX_RESULTS = 20
RUNNER_ID = "clipboard"
CACHE_PATH = os.path.expanduser("~/.cache/krunner-clipboard-values.json")

KLIPPER_SERVICE = "org.kde.klipper"
KLIPPER_PATH = "/klipper"
KLIPPER_INTERFACE = "org.kde.klipper.klipper"


class ClipboardRunner(dbus.service.Object):
    def __init__(self, bus: dbus.Bus, object_path: str) -> None:
        super().__init__(bus, object_path)
        self._last_values: Dict[str, str] = {}
        self.keywords = self._load_keywords()
        self.primary_keyword = self.keywords[0] if self.keywords else DEFAULT_KEYWORD

    def _load_keywords(self) -> List[str]:
        env_keyword = os.environ.get("KRUNNER_CLIPBOARD_KEYWORD")
        if env_keyword:
            return self._split_keywords(env_keyword)

        krunner_keywords = self._read_krunner_trigger_words()
        if krunner_keywords:
            return krunner_keywords

        config = configparser.ConfigParser()
        if os.path.exists(CONFIG_PATH):
            config.read(CONFIG_PATH)
            if config.has_option("clipboard", "keyword"):
                return self._split_keywords(config.get("clipboard", "keyword"))

        return [DEFAULT_KEYWORD]

    @staticmethod
    def _normalize_keyword(keyword: str) -> str:
        normalized = keyword.strip()
        if normalized.endswith(":"):
            normalized = normalized[:-1].strip()
        return normalized or DEFAULT_KEYWORD

    def _split_keywords(self, raw: str) -> List[str]:
        parts = re.split(r"[,;\t\s]+", raw.strip())
        keywords = []
        for part in parts:
            normalized = self._normalize_keyword(part)
            if normalized:
                keywords.append(normalized)
        return keywords or [DEFAULT_KEYWORD]

    def _read_krunner_trigger_words(self) -> List[str]:
        command = [
            "kreadconfig6",
            "--file",
            "krunnerrc",
            "--group",
            "Runners",
            "--group",
            RUNNER_ID,
        ]

        for key in ("TriggerWords", "triggerWords"):
            try:
                result = subprocess.run(
                    [*command, "--key", key],
                    capture_output=True,
                    text=True,
                    check=False,
                )
            except Exception:
                continue

            value = result.stdout.strip()
            if value:
                return self._split_keywords(value)

        return []

    def _match_prefix(self, query: str) -> Optional[str]:
        q = query.strip()
        if not q:
            return ""

        lowered = q.lower()
        matched_keyword = None
        for keyword in self.keywords:
            if lowered.startswith(keyword.lower()):
                matched_keyword = keyword
                break
        if matched_keyword is None:
            return q

        remainder = q[len(matched_keyword) :].strip()
        if remainder.startswith(":"):
            remainder = remainder[1:].strip()
        return remainder

    @staticmethod
    def _summarize(text: str) -> str:
        collapsed = re.sub(r"\s+", " ", text.strip())
        if not collapsed:
            return "(empty)"
        if len(collapsed) <= 80:
            return collapsed
        return collapsed[:77] + "..."

    @staticmethod
    def _strip_formatting(text: str) -> str:
        if not text:
            return text
        if "<" in text and ">" in text:
            text = re.sub(r"<[^>]+>", "", text)
        text = html.unescape(text)
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        text = re.sub(r"[ \t\f\v]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    def _fetch_history(self) -> List[str]:
        try:
            bus = dbus.SessionBus()
            proxy = bus.get_object(KLIPPER_SERVICE, KLIPPER_PATH)
            iface = dbus.Interface(proxy, KLIPPER_INTERFACE)
            items = iface.getClipboardHistoryMenu()
            return [str(item) for item in items]
        except Exception:
            return []

    @staticmethod
    def _load_cached_values() -> Dict[str, str]:
        try:
            with open(CACHE_PATH, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, dict):
                return {str(k): str(v) for k, v in data.items()}
        except Exception:
            pass
        return {}

    @staticmethod
    def _save_cached_values(values: Dict[str, str]) -> None:
        try:
            os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
            tmp_path = f"{CACHE_PATH}.tmp"
            with open(tmp_path, "w", encoding="utf-8") as handle:
                json.dump(values, handle, ensure_ascii=False)
            os.replace(tmp_path, CACHE_PATH)
        except Exception:
            pass

    @staticmethod
    def _set_clipboard(value: str) -> bool:
        if value is None:
            return False
        try:
            bus = dbus.SessionBus()
            proxy = bus.get_object(KLIPPER_SERVICE, KLIPPER_PATH)
            iface = dbus.Interface(proxy, KLIPPER_INTERFACE)
            iface.setClipboardContents(value)
            return True
        except Exception:
            return False

    def _make_match(
        self,
        match_id: str,
        text: str,
        subtext: str,
        relevance: float,
        match_type: int,
        with_actions: bool = True,
    ) -> Tuple[str, str, str, int, float, dbus.Dictionary]:
        props: Dict[str, object] = {
            "subtext": subtext,
            "category": "Clipboard",
        }

        if with_actions:
            props["actions"] = dbus.Array(["copy", "plain"], signature="s")

        return (
            match_id,
            text,
            "edit-paste",
            match_type,
            relevance,
            dbus.Dictionary(props, signature="sv"),
        )

    @dbus.service.method(DBUS_INTERFACE, out_signature="a(sss)")
    def Actions(self) -> List[Tuple[str, str, str]]:  # noqa: N802
        return [
            ("copy", "Copy", "edit-copy"),
            ("plain", "Paste without formatting", "edit-paste"),
        ]

    @dbus.service.method(DBUS_INTERFACE, in_signature="", out_signature="a{sv}")
    def Config(self) -> dbus.Dictionary:  # noqa: N802
        self.keywords = self._load_keywords()
        self.primary_keyword = self.keywords[0] if self.keywords else DEFAULT_KEYWORD
        config = {
            "MinLetterCount": dbus.Int32(1),
            "TriggerWords": dbus.Array(self.keywords, signature="s"),
        }
        return dbus.Dictionary(config, signature="sv")

    @dbus.service.method(DBUS_INTERFACE, in_signature="ss")
    def Run(self, matchId: str, actionId: str) -> None:  # noqa: N802
        value = self._last_values.get(matchId)
        if value is None:
            cached = self._load_cached_values()
            value = cached.get(matchId)
        if value is None:
            return
        if actionId == "plain":
            value = self._strip_formatting(value)
        self._set_clipboard(value)

    @dbus.service.method(DBUS_INTERFACE)
    def Teardown(self) -> None:  # noqa: N802
        self._last_values.clear()

    @dbus.service.method(DBUS_INTERFACE, in_signature="s", out_signature="a(sssida{sv})")
    def Match(self, query: str):  # noqa: N802
        remainder = self._match_prefix(query)
        if remainder is None:
            return []

        self._last_values.clear()

        history = self._fetch_history()
        if not history:
            return [
                self._make_match(
                    "empty",
                    "Clipboard history is empty",
                    "Copy something to populate Klipper history",
                    relevance=0.3,
                    match_type=10,
                    with_actions=False,
                )
            ]

        search = remainder.lower()
        results: List[Tuple[str, str, str, int, float, dbus.Dictionary]] = []
        seen = set()
        for idx, item in enumerate(history):
            value = str(item)
            if value in seen:
                continue
            seen.add(value)

            if search and search not in value.lower():
                continue

            match_id = f"clip:{idx}"
            summary = self._summarize(value)
            subtext = f"History #{idx + 1}"
            results.append(
                self._make_match(
                    match_id,
                    summary,
                    subtext,
                    relevance=max(0.2, 1.0 - (idx * 0.03)),
                    match_type=30,
                )
            )
            self._last_values[match_id] = value

            if len(results) >= MAX_RESULTS:
                break

        if not results:
            return [
                self._make_match(
                    "noresults",
                    "No clipboard matches",
                    f"Search: {remainder}",
                    relevance=0.3,
                    match_type=10,
                    with_actions=False,
                )
            ]

        self._save_cached_values(self._last_values)
        return results


def main() -> int:
    DBusGMainLoop(set_as_default=True)
    bus = dbus.SessionBus()
    dbus.service.BusName(SERVICE_NAME, bus)
    ClipboardRunner(bus, OBJECT_PATH)

    loop = GLib.MainLoop()
    loop.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

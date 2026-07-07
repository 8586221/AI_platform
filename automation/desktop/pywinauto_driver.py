from __future__ import annotations

import os
import subprocess
import time
from typing import Any

from pywinauto import Desktop
from pywinauto.findbestmatch import MatchError

from automation.desktop.core import DesktopDriver, WindowSpec


class PywinautoDesktopDriver(DesktopDriver):
    def __init__(self, backend: str = "uia") -> None:
        self.backend = backend

    def launch(self, executable_path: str, arguments: str = "") -> None:
        command = [executable_path]
        if arguments.strip():
            command.extend(arguments.split())
        try:
            subprocess.Popen(command)
        except OSError as exc:
            if getattr(exc, "winerror", None) != 740:
                raise
            os.startfile(executable_path, arguments=arguments.strip())

    def wait_for_window(self, window: WindowSpec, timeout: float) -> None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.window_exists(window):
                return
            time.sleep(0.5)
        raise TimeoutError(f"窗口未出现: {window}。当前桌面窗口快照: {self._top_window_snapshot()}")

    def wait_for_window_closed(self, window: WindowSpec, timeout: float) -> None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if not self.window_exists(window):
                return
            time.sleep(0.5)
        raise TimeoutError(f"窗口未关闭: {window}")

    def window_exists(self, window: WindowSpec) -> bool:
        try:
            dialog = self._resolve_window(window)
            dialog.wait("exists ready", timeout=1)
            return True
        except Exception:
            return False

    def click_text(self, window: WindowSpec, text: str) -> None:
        dialog = self._resolve_window(window)
        control = self._find_control(dialog, text)
        self._click_control_with_fallback(dialog, control)

    def click_best_match(self, window: WindowSpec, text: str) -> None:
        dialog = self._resolve_window(window)
        try:
            dialog[text].click_input()
        except Exception:
            self.click_text(window, text)

    def click_relative(self, window: WindowSpec, x_ratio: float, y_ratio: float) -> None:
        dialog = self._resolve_window(window)
        rect = dialog.rectangle()
        x = rect.left + int(rect.width() * x_ratio)
        y = rect.top + int(rect.height() * y_ratio)
        dialog.click_input(coords=(x - rect.left, y - rect.top))

    def click_point(self, window: WindowSpec, x: int, y: int) -> None:
        dialog = self._resolve_window(window)
        dialog.click_input(coords=(x, y))

    def send_keys(self, window: WindowSpec, keys: str) -> None:
        dialog = self._resolve_window(window)
        dialog.set_focus()
        dialog.type_keys(keys, set_foreground=True)

    def wait_for_any_text(self, window: WindowSpec, texts: list[str], timeout: float) -> str:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            dialog = self._resolve_window(window)
            descendants = dialog.descendants()
            visible_texts = [self._safe_window_text(control) for control in descendants]
            for text in texts:
                if any(text in current for current in visible_texts if current):
                    return text
            time.sleep(1)
        raise TimeoutError(f"未找到扫描完成标识: {texts}")

    def _resolve_window(self, window: WindowSpec) -> Any:
        desktop = Desktop(backend=self.backend)
        kwargs: dict[str, Any] = {"title": window.title}
        if window.class_name:
            kwargs["class_name"] = window.class_name
        return desktop.window(**kwargs)

    def _top_window_snapshot(self) -> str:
        snapshots: list[str] = []
        try:
            for window in Desktop(backend=self.backend).windows()[:20]:
                try:
                    title = window.window_text().strip()
                    class_name = window.class_name().strip()
                    if title or class_name:
                        snapshots.append(f"{title or '<no-title>'}/{class_name or '<no-class>'}")
                except Exception:
                    continue
        except Exception:
            return "<snapshot-unavailable>"
        return " | ".join(snapshots) if snapshots else "<no-top-windows>"

    def _find_control(self, dialog: Any, text: str) -> Any:
        candidates = dialog.descendants()
        normalized_target = self._normalize_text(text)
        exact_matches: list[Any] = []
        fuzzy_matches: list[Any] = []

        for control in candidates:
            texts = self._extract_text_candidates(control)
            if not texts:
                continue

            normalized_candidates = [self._normalize_text(item) for item in texts if item.strip()]
            if any(item == normalized_target for item in normalized_candidates):
                exact_matches.append(control)
                continue
            if any(normalized_target in item or item in normalized_target for item in normalized_candidates):
                fuzzy_matches.append(control)

        if exact_matches:
            return exact_matches[0]
        if fuzzy_matches:
            return fuzzy_matches[0]

        try:
            return dialog[text].wrapper_object()
        except Exception:
            try:
                return dialog.child_window(title_re=f".*{text}.*").wrapper_object()
            except (MatchError, Exception) as exc:
                visible_texts = self._visible_text_snapshot(dialog)
                raise RuntimeError(f"未找到控件文本: {text}。当前窗口可见文本: {visible_texts}") from exc

    def _click_control_with_fallback(self, dialog: Any, control: Any) -> None:
        last_error: Exception | None = None
        current = control

        for _ in range(4):
            if current is None:
                break
            try:
                current.click_input()
                return
            except Exception as exc:
                last_error = exc

            try:
                rect = current.rectangle()
                midpoint = rect.mid_point()
                dialog.click_input(coords=(midpoint.x, midpoint.y))
                return
            except Exception as exc:
                last_error = exc

            try:
                current = current.parent()
            except Exception:
                current = None

        if last_error is not None:
            raise last_error

    def _extract_text_candidates(self, control: Any) -> list[str]:
        values: list[str] = []

        for getter in (
            self._safe_window_text,
            self._safe_element_name,
            self._safe_legacy_value,
            self._safe_texts_join,
        ):
            value = getter(control)
            if value and value not in values:
                values.append(value)

        return values

    def _visible_text_snapshot(self, dialog: Any) -> str:
        texts: list[str] = []
        for control in dialog.descendants():
            for value in self._extract_text_candidates(control):
                normalized = value.strip()
                if normalized and normalized not in texts:
                    texts.append(normalized)
            if len(texts) >= 20:
                break
        return " | ".join(texts[:20])

    @staticmethod
    def _normalize_text(value: str) -> str:
        return "".join(value.split()).lower()

    @staticmethod
    def _safe_window_text(control: Any) -> str:
        try:
            return control.window_text().strip()
        except Exception:
            return ""

    @staticmethod
    def _safe_element_name(control: Any) -> str:
        try:
            return str(control.element_info.name).strip()
        except Exception:
            return ""

    @staticmethod
    def _safe_legacy_value(control: Any) -> str:
        try:
            legacy_properties = control.legacy_properties()
            for key in ("Value", "Name"):
                value = legacy_properties.get(key, "")
                if value:
                    return str(value).strip()
        except Exception:
            return ""
        return ""

    @staticmethod
    def _safe_texts_join(control: Any) -> str:
        try:
            texts = [item.strip() for item in control.texts() if item and item.strip()]
            return " ".join(texts)
        except Exception:
            return ""
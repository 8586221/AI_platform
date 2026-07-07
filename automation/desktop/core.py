from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(slots=True)
class WindowSpec:
    title: str
    class_name: str = ""


@dataclass(slots=True)
class ClickPoint:
    x: int | None = None
    y: int | None = None
    x_ratio: float | None = None
    y_ratio: float | None = None


@dataclass(slots=True)
class ControlTexts:
    install_now: str
    force_install_confirm: str
    start_now: str
    diagnosis_now: str
    driver_management: str
    scan_now: str
    uninstall_now: str
    force_uninstall_confirm: str
    farewell: str


@dataclass(slots=True)
class AppPaths:
    installer_executable: str
    main_executable: str
    uninstaller_executable: str
    silent_argument: str = ""
    default_install_dir: str = ""


@dataclass(slots=True)
class ScanOptions:
    timeout_seconds: int
    complete_markers: list[str]


@dataclass(slots=True)
class FallbackClicks:
    install_now: ClickPoint | None = None
    force_install_confirm: ClickPoint | None = None
    start_now: ClickPoint | None = None
    uninstall_now: ClickPoint | None = None
    force_uninstall_confirm: ClickPoint | None = None
    farewell: ClickPoint | None = None


@dataclass(slots=True)
class DesktopAutomationConfig:
    app: AppPaths
    main_window: WindowSpec
    installer_window: WindowSpec
    uninstall_window: WindowSpec
    force_uninstall_dialog: WindowSpec
    controls: ControlTexts
    scan: ScanOptions
    fallback_clicks: FallbackClicks | None = None


class DesktopDriver(Protocol):
    def launch(self, executable_path: str, arguments: str = "") -> None: ...

    def wait_for_window(self, window: WindowSpec, timeout: float) -> None: ...

    def wait_for_window_closed(self, window: WindowSpec, timeout: float) -> None: ...

    def window_exists(self, window: WindowSpec) -> bool: ...

    def click_text(self, window: WindowSpec, text: str) -> None: ...

    def click_best_match(self, window: WindowSpec, text: str) -> None: ...

    def click_relative(self, window: WindowSpec, x_ratio: float, y_ratio: float) -> None: ...

    def click_point(self, window: WindowSpec, x: int, y: int) -> None: ...

    def send_keys(self, window: WindowSpec, keys: str) -> None: ...

    def wait_for_any_text(self, window: WindowSpec, texts: list[str], timeout: float) -> str: ...


def require_existing_path(path_value: str, label: str) -> Path:
    path = Path(path_value)
    if not path.exists():
        raise FileNotFoundError(f"{label} 不存在: {path}")
    return path
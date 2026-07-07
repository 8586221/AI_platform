from __future__ import annotations

from automation.desktop.core import AppPaths, ClickPoint, ControlTexts, DesktopAutomationConfig, FallbackClicks, ScanOptions, WindowSpec
from automation.workflows.core_flows import CoreFlows


class FakeDesktopDriver:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []
        self.closed_windows: set[str] = set()
        self.unavailable_windows: set[str] = set()
        self.raise_for_click_text: set[str] = set()
        self.raise_wait_for_any_text: set[str] = set()
        self.main_window_running = False
        self.main_window_after_start_click = False
        self.uninstall_window_after_farewell_click = False

    def launch(self, executable_path: str, arguments: str = "") -> None:
        self.calls.append(("launch", executable_path if not arguments else f"{executable_path} {arguments}"))

    def wait_for_window(self, window: WindowSpec, timeout: float) -> None:
        if window.title in self.unavailable_windows:
            raise TimeoutError(f"missing window: {window.title}")
        self.calls.append(("wait_for_window", window.title))

    def wait_for_window_closed(self, window: WindowSpec, timeout: float) -> None:
        self.calls.append(("wait_for_window_closed", window.title))
        self.closed_windows.add(window.title)

    def _ensure_window_available(self, window: WindowSpec) -> None:
        if window.title in self.unavailable_windows:
            raise RuntimeError(f"missing window: {window.title}")

    def window_exists(self, window: WindowSpec) -> bool:
        if window.title in self.unavailable_windows:
            return False
        if window.title == "DriverTheLife":
            return (self.main_window_running or self.main_window_after_start_click) and window.title not in self.closed_windows
        if window.title == "驱动人生" and self.uninstall_window_after_farewell_click:
            return False
        return window.title not in self.closed_windows and window.title != "DriverTheLife"

    def click_text(self, window: WindowSpec, text: str) -> None:
        self._ensure_window_available(window)
        if text in self.raise_for_click_text:
            raise RuntimeError(f"missing text: {text}")
        self.calls.append(("click_text", f"{window.title}:{text}"))
        if window.title == "驱动人生" and text == "确定":
            self.main_window_running = False
        if window.title == "驱动人生" and text == "立即体验":
            self.main_window_after_start_click = True
        if window.title == "驱动人生" and text == "有缘再见":
            self.uninstall_window_after_farewell_click = True

    def click_best_match(self, window: WindowSpec, text: str) -> None:
        self._ensure_window_available(window)
        self.calls.append(("click_best_match", f"{window.title}:{text}"))

    def click_relative(self, window: WindowSpec, x_ratio: float, y_ratio: float) -> None:
        self._ensure_window_available(window)
        self.calls.append(("click_relative", f"{window.title}:{x_ratio:.2f},{y_ratio:.2f}"))
        if window.title == "驱动人生" and (round(x_ratio, 2), round(y_ratio, 2)) == (0.50, 0.84):
            self.main_window_after_start_click = True

    def click_point(self, window: WindowSpec, x: int, y: int) -> None:
        self._ensure_window_available(window)
        self.calls.append(("click_point", f"{window.title}:{x},{y}"))
        if window.title == "驱动人生" and (x, y) == (270, 280):
            self.main_window_running = False
        if window.title == "驱动人生" and (x, y) == (300, 220):
            self.main_window_after_start_click = True
        if window.title == "驱动人生" and (x, y) == (300, 250):
            self.uninstall_window_after_farewell_click = True

    def send_keys(self, window: WindowSpec, keys: str) -> None:
        self._ensure_window_available(window)
        self.calls.append(("send_keys", f"{window.title}:{keys}"))
        if window.title == "驱动人生" and keys == "{ENTER}":
            self.main_window_after_start_click = True

    def wait_for_any_text(self, window: WindowSpec, texts: list[str], timeout: float) -> str:
        marker = texts[0]
        if marker in self.raise_wait_for_any_text:
            raise TimeoutError(f"missing marker: {marker}")
        self.calls.append(("wait_for_any_text", f"{window.title}:{marker}"))
        return marker


def build_config() -> DesktopAutomationConfig:
    return DesktopAutomationConfig(
        app=AppPaths(
            installer_executable=__file__,
            main_executable=__file__,
            uninstaller_executable=__file__,
            silent_argument="-Silent",
            default_install_dir="C:/Program Files (x86)/DTLSoft/DriveTheLife",
        ),
        main_window=WindowSpec(title="DriverTheLife", class_name="DriverTheLife10MainWndCls"),
        installer_window=WindowSpec(title="驱动人生", class_name="DriverTheLifeInstUIWndCls"),
        uninstall_window=WindowSpec(title="驱动人生", class_name="DriverTheLifeInstUIWndCls"),
        force_uninstall_dialog=WindowSpec(title="强制卸载", class_name=""),
        controls=ControlTexts(
            install_now="立即安装",
            force_install_confirm="确定",
            start_now="立即体验",
            diagnosis_now="立即诊断",
            driver_management="驱动管理",
            scan_now="立即扫描",
            uninstall_now="卸载",
            force_uninstall_confirm="确定",
            farewell="有缘再见",
        ),
        scan=ScanOptions(timeout_seconds=600, complete_markers=["重新扫描", "发现"]),
        fallback_clicks=None,
    )


def test_install_flow_uses_install_and_experience_buttons() -> None:
    driver = FakeDesktopDriver()
    flow = CoreFlows(driver=driver, config=build_config())

    result = flow.install_application()

    assert result is True
    assert ("click_text", "驱动人生:立即安装") in driver.calls
    assert ("click_text", "驱动人生:立即体验") in driver.calls


def test_install_flow_falls_back_to_enter_for_custom_installer_controls() -> None:
    driver = FakeDesktopDriver()
    driver.raise_for_click_text = {"立即安装", "立即体验"}
    flow = CoreFlows(driver=driver, config=build_config())

    result = flow.install_application()

    assert result is True
    assert ("send_keys", "驱动人生:{ENTER}") in driver.calls


def test_install_flow_can_fall_back_to_relative_clicks_for_custom_drawn_installer() -> None:
    driver = FakeDesktopDriver()
    driver.raise_for_click_text = {"立即安装", "立即体验"}
    config = build_config()
    config.fallback_clicks = FallbackClicks(
        install_now=ClickPoint(x_ratio=0.50, y_ratio=0.84),
        force_install_confirm=ClickPoint(x=270, y=280),
        start_now=ClickPoint(x_ratio=0.50, y_ratio=0.84),
    )
    flow = CoreFlows(driver=driver, config=config)

    result = flow.install_application()

    assert result is True
    assert ("click_relative", "驱动人生:0.50,0.84") in driver.calls


def test_install_flow_can_fall_back_to_window_points_for_custom_drawn_installer() -> None:
    driver = FakeDesktopDriver()
    driver.raise_for_click_text = {"立即安装", "立即体验"}
    config = build_config()
    config.fallback_clicks = FallbackClicks(
        install_now=ClickPoint(x=300, y=260),
        force_install_confirm=ClickPoint(x=270, y=280),
        start_now=ClickPoint(x=300, y=220),
    )
    flow = CoreFlows(driver=driver, config=config)

    result = flow.install_application()

    assert result is True
    assert ("click_point", "驱动人生:300,260") in driver.calls


def test_install_flow_can_click_start_point_even_when_start_text_never_appears() -> None:
    driver = FakeDesktopDriver()
    driver.raise_for_click_text = {"立即安装", "立即体验"}
    driver.raise_wait_for_any_text = {"立即体验"}
    config = build_config()
    config.fallback_clicks = FallbackClicks(
        install_now=ClickPoint(x=300, y=260),
        force_install_confirm=ClickPoint(x=270, y=280),
        start_now=ClickPoint(x=300, y=220),
    )
    flow = CoreFlows(driver=driver, config=config)

    result = flow.install_application()

    assert result is True
    assert ("click_point", "驱动人生:300,220") in driver.calls


def test_install_flow_confirms_overwrite_when_main_program_is_running() -> None:
    driver = FakeDesktopDriver()
    driver.main_window_running = True
    driver.raise_for_click_text = {"立即安装", "确定", "立即体验"}
    config = build_config()
    config.fallback_clicks = FallbackClicks(
        install_now=ClickPoint(x=300, y=260),
        force_install_confirm=ClickPoint(x=270, y=280),
        start_now=ClickPoint(x=300, y=220),
    )
    flow = CoreFlows(driver=driver, config=config)

    result = flow.install_application()

    assert result is True
    assert ("click_point", "驱动人生:270,280") in driver.calls


def test_diagnosis_scan_clicks_diagnosis_and_waits_for_marker() -> None:
    driver = FakeDesktopDriver()
    flow = CoreFlows(driver=driver, config=build_config())

    result = flow.run_diagnosis_scan()

    assert result is False
    assert ("click_text", "DriverTheLife:立即诊断") in driver.calls
    assert ("wait_for_any_text", "DriverTheLife:重新扫描") in driver.calls


def test_driver_scan_opens_driver_management_and_scans() -> None:
    driver = FakeDesktopDriver()
    flow = CoreFlows(driver=driver, config=build_config())

    result = flow.run_driver_scan()

    assert result is False
    assert ("click_text", "DriverTheLife:驱动管理") in driver.calls
    assert ("click_text", "DriverTheLife:立即扫描") in driver.calls


def test_uninstall_flow_confirms_force_uninstall_and_farewell() -> None:
    driver = FakeDesktopDriver()
    flow = CoreFlows(driver=driver, config=build_config())

    result = flow.uninstall_application()

    assert result is True
    assert ("click_best_match", "驱动人生:卸载") in driver.calls
    assert ("click_text", "强制卸载:确定") in driver.calls
    assert ("click_text", "驱动人生:有缘再见") in driver.calls


def test_uninstall_flow_can_finish_with_window_point_when_farewell_text_never_appears() -> None:
    driver = FakeDesktopDriver()
    driver.raise_for_click_text = {"确定", "有缘再见"}
    config = build_config()
    config.fallback_clicks = FallbackClicks(
        uninstall_now=ClickPoint(x=400, y=250),
        force_uninstall_confirm=ClickPoint(x=260, y=270),
        farewell=ClickPoint(x=300, y=250),
    )
    flow = CoreFlows(driver=driver, config=config)

    result = flow.uninstall_application()

    assert result is True
    assert ("click_point", "强制卸载:260,270") in driver.calls
    assert ("click_point", "驱动人生:300,250") in driver.calls


def test_uninstall_flow_can_confirm_with_same_window_when_no_separate_force_dialog_exists() -> None:
    driver = FakeDesktopDriver()
    driver.unavailable_windows = {"强制卸载"}
    driver.raise_for_click_text = {"确定", "有缘再见"}
    config = build_config()
    config.fallback_clicks = FallbackClicks(
        uninstall_now=ClickPoint(x=400, y=250),
        force_uninstall_confirm=ClickPoint(x=260, y=270),
        farewell=ClickPoint(x=300, y=250),
    )
    flow = CoreFlows(driver=driver, config=config)

    result = flow.uninstall_application()

    assert result is True
    assert ("click_point", "驱动人生:260,270") in driver.calls
    assert ("click_point", "驱动人生:300,250") in driver.calls


class SuccessDesktopDriver(FakeDesktopDriver):
    def wait_for_window_closed(self, window: WindowSpec, timeout: float) -> None:
        super().wait_for_window_closed(window, timeout)
        self.closed_windows.add("DriverTheLife")

    def window_exists(self, window: WindowSpec) -> bool:
        if window.title == "驱动人生" and self.uninstall_window_after_farewell_click:
            return False
        if window.title == "DriverTheLife":
            return self.main_window_after_start_click and window.title not in self.closed_windows
        return window.title not in self.closed_windows


def test_daily_smoke_runs_install_then_diagnosis_then_uninstall_by_default() -> None:
    driver = SuccessDesktopDriver()
    flow = CoreFlows(driver=driver, config=build_config())

    results = flow.run_daily_smoke()

    assert results == [
        ("install", True),
        ("diagnosis_scan", True),
        ("uninstall", True),
    ]
    call_names = [call for call in driver.calls if call[0] in {"click_text", "click_best_match"}]
    assert call_names == [
        ("click_text", "驱动人生:立即安装"),
        ("click_text", "驱动人生:立即体验"),
        ("click_text", "DriverTheLife:立即诊断"),
        ("click_best_match", "驱动人生:卸载"),
        ("click_text", "强制卸载:确定"),
        ("click_text", "驱动人生:有缘再见"),
    ]


def test_daily_smoke_can_optionally_include_driver_scan() -> None:
    driver = SuccessDesktopDriver()
    flow = CoreFlows(driver=driver, config=build_config())

    results = flow.run_daily_smoke(include_driver_scan=True)

    assert results == [
        ("install", True),
        ("diagnosis_scan", True),
        ("driver_scan", True),
        ("uninstall", True),
    ]
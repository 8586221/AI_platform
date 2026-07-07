from __future__ import annotations

from dataclasses import dataclass
import time

from automation.desktop.core import ClickPoint, DesktopAutomationConfig, DesktopDriver, WindowSpec, require_existing_path


FLOW_WINDOW_TIMEOUT_SECONDS = 45
CONFIRMATION_TIMEOUT_SECONDS = 15


@dataclass(slots=True)
class CoreFlows:
    driver: DesktopDriver
    config: DesktopAutomationConfig

    def _click_with_fallbacks(self, window: WindowSpec, text: str, click_point: ClickPoint | None = None) -> None:
        try:
            self.driver.click_text(window, text)
            return
        except Exception:
            pass

        if click_point is not None:
            if click_point.x is not None and click_point.y is not None:
                self.driver.click_point(window, click_point.x, click_point.y)
                return
            if click_point.x_ratio is not None and click_point.y_ratio is not None:
                self.driver.click_relative(window, click_point.x_ratio, click_point.y_ratio)
                return

        self.driver.send_keys(window, "{ENTER}")

    def run_daily_smoke(self, include_driver_scan: bool = False) -> list[tuple[str, bool]]:
        results: list[tuple[str, bool]] = []

        install_result = self.install_application()
        results.append(("install", install_result))
        if not install_result:
            return results

        diagnosis_result = self.run_diagnosis_scan()
        results.append(("diagnosis_scan", diagnosis_result))
        if not diagnosis_result:
            return results

        if include_driver_scan:
            driver_scan_result = self.run_driver_scan()
            results.append(("driver_scan", driver_scan_result))
            if not driver_scan_result:
                return results

        uninstall_result = self.uninstall_application()
        results.append(("uninstall", uninstall_result))
        return results

    def install_application(self) -> bool:
        require_existing_path(self.config.app.installer_executable, "安装程序")
        main_was_running = self.driver.window_exists(self.config.main_window)
        self.driver.launch(self.config.app.installer_executable)
        self.driver.wait_for_window(self.config.installer_window, timeout=FLOW_WINDOW_TIMEOUT_SECONDS)
        fallback_clicks = self.config.fallback_clicks
        self._click_with_fallbacks(
            self.config.installer_window,
            self.config.controls.install_now,
            fallback_clicks.install_now if fallback_clicks else None,
        )
        if main_was_running:
            self._confirm_force_install(
                click_point=fallback_clicks.force_install_confirm if fallback_clicks else None,
                timeout_seconds=CONFIRMATION_TIMEOUT_SECONDS,
            )
        self._launch_main_from_installer(
            click_point=fallback_clicks.start_now if fallback_clicks else None,
            timeout_seconds=FLOW_WINDOW_TIMEOUT_SECONDS,
        )
        return self.driver.window_exists(self.config.main_window)

    def _confirm_force_install(self, click_point: ClickPoint | None, timeout_seconds: int) -> None:
        deadline = time.monotonic() + timeout_seconds
        last_error: Exception | None = None

        while time.monotonic() < deadline:
            try:
                self._click_with_fallbacks(
                    self.config.installer_window,
                    self.config.controls.force_install_confirm,
                    click_point,
                )
                return
            except Exception as exc:
                last_error = exc

            time.sleep(1)

        if last_error is not None:
            raise TimeoutError("未能完成覆盖安装确认") from last_error
        raise TimeoutError("未能完成覆盖安装确认")

    def _launch_main_from_installer(self, click_point: ClickPoint | None, timeout_seconds: int) -> None:
        deadline = time.monotonic() + timeout_seconds
        last_error: Exception | None = None

        while time.monotonic() < deadline:
            if self.driver.window_exists(self.config.main_window):
                return

            try:
                self._click_with_fallbacks(
                    self.config.installer_window,
                    self.config.controls.start_now,
                    click_point,
                )
            except Exception as exc:
                last_error = exc

            if self.driver.window_exists(self.config.main_window):
                return

            time.sleep(2)

        if last_error is not None:
            raise TimeoutError("安装完成后未能拉起主程序窗口") from last_error
        raise TimeoutError("安装完成后未能拉起主程序窗口")

    def run_diagnosis_scan(self) -> bool:
        require_existing_path(self.config.app.main_executable, "主程序")
        self.driver.launch(self.config.app.main_executable)
        self.driver.wait_for_window(self.config.main_window, timeout=60)
        self.driver.click_text(self.config.main_window, self.config.controls.diagnosis_now)
        self.driver.wait_for_any_text(
            self.config.main_window,
            self.config.scan.complete_markers,
            timeout=self.config.scan.timeout_seconds,
        )
        return self.driver.window_exists(self.config.main_window)

    def run_driver_scan(self) -> bool:
        require_existing_path(self.config.app.main_executable, "主程序")
        self.driver.launch(self.config.app.main_executable)
        self.driver.wait_for_window(self.config.main_window, timeout=60)
        self.driver.click_text(self.config.main_window, self.config.controls.driver_management)
        self.driver.click_text(self.config.main_window, self.config.controls.scan_now)
        self.driver.wait_for_any_text(
            self.config.main_window,
            self.config.scan.complete_markers,
            timeout=self.config.scan.timeout_seconds,
        )
        return self.driver.window_exists(self.config.main_window)

    def uninstall_application(self) -> bool:
        require_existing_path(self.config.app.uninstaller_executable, "卸载程序")
        self.driver.launch(self.config.app.uninstaller_executable)
        self.driver.wait_for_window(self.config.uninstall_window, timeout=FLOW_WINDOW_TIMEOUT_SECONDS)
        fallback_clicks = self.config.fallback_clicks
        try:
            self.driver.click_best_match(self.config.uninstall_window, self.config.controls.uninstall_now)
        except Exception:
            self._click_with_fallbacks(
                self.config.uninstall_window,
                self.config.controls.uninstall_now,
                fallback_clicks.uninstall_now if fallback_clicks else None,
            )
        self._confirm_force_uninstall(
            click_point=fallback_clicks.force_uninstall_confirm if fallback_clicks else None,
            timeout_seconds=CONFIRMATION_TIMEOUT_SECONDS,
        )
        self._finish_uninstall(
            click_point=fallback_clicks.farewell if fallback_clicks else None,
            timeout_seconds=FLOW_WINDOW_TIMEOUT_SECONDS,
        )
        self.driver.wait_for_window_closed(self.config.main_window, timeout=FLOW_WINDOW_TIMEOUT_SECONDS)
        return not self.driver.window_exists(self.config.main_window)

    def _confirm_force_uninstall(self, click_point: ClickPoint | None, timeout_seconds: int) -> None:
        deadline = time.monotonic() + timeout_seconds
        last_error: Exception | None = None

        while time.monotonic() < deadline:
            for window in (self.config.force_uninstall_dialog, self.config.uninstall_window):
                try:
                    self._click_with_fallbacks(
                        window,
                        self.config.controls.force_uninstall_confirm,
                        click_point,
                    )
                    return
                except Exception as exc:
                    last_error = exc

            time.sleep(1)

        if last_error is not None:
            raise TimeoutError("未能完成强制卸载确认") from last_error
        raise TimeoutError("未能完成强制卸载确认")

    def _finish_uninstall(self, click_point: ClickPoint | None, timeout_seconds: int) -> None:
        deadline = time.monotonic() + timeout_seconds
        last_error: Exception | None = None

        while time.monotonic() < deadline:
            if not self.driver.window_exists(self.config.uninstall_window):
                return

            try:
                self._click_with_fallbacks(
                    self.config.uninstall_window,
                    self.config.controls.farewell,
                    click_point,
                )
            except Exception as exc:
                last_error = exc

            if not self.driver.window_exists(self.config.uninstall_window):
                return

            time.sleep(2)

        if last_error is not None:
            raise TimeoutError("卸载完成后未能关闭卸载窗口") from last_error
        raise TimeoutError("卸载完成后未能关闭卸载窗口")
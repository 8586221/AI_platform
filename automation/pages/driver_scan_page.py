from __future__ import annotations

from .base_page import BasePage


class DriverScanPage(BasePage):
    page_id = "driver_scan"

    def open(self) -> None:
        self.driver.navigate(self.page_id)
        self.wait_until_ready("驱动管理")

    def start_scan(self) -> None:
        self.driver.trigger_driver_scan()

    def result_summary(self) -> str:
        return self.read_text("扫描结果摘要")
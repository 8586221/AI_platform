from __future__ import annotations

from .base_page import BasePage


class SoftwareDetailPage(BasePage):
    def assert_loaded(self, software_name: str) -> None:
        self.wait_until_ready(software_name)
        self.wait_until_ready("安装")

    def start_install(self, software_name: str) -> None:
        self.driver.trigger_install(software_name)

    def status_text(self, software_name: str) -> str:
        return self.driver.get_text(f"status:{software_name}")

    def rating_visible(self) -> bool:
        return self.is_visible("评分")
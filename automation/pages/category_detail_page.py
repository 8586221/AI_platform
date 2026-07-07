from __future__ import annotations

from .base_page import BasePage


class CategoryDetailPage(BasePage):
    def assert_loaded(self, category_name: str) -> None:
        self.wait_until_ready(category_name)
        self.wait_until_ready("软件列表")

    def open_software_detail(self, software_name: str) -> None:
        self.driver.navigate(f"software:{software_name}")

    def trigger_one_click_install(self, category_name: str) -> None:
        self.driver.trigger_batch_install(category_name)
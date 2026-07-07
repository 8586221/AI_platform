from __future__ import annotations

from .base_page import BasePage


class SoftwareLibraryPage(BasePage):
    page_id = "software_library"
    title = "软件宝库"

    def open(self) -> None:
        self.driver.navigate(self.page_id)
        self.wait_until_ready(self.title)

    def has_featured_banner(self) -> bool:
        return self.is_visible("热门精选轮播图")

    def has_category_cards(self) -> bool:
        return self.is_visible("软件分类")

    def open_category(self, category_name: str) -> None:
        self.driver.navigate(f"category:{category_name}")

    def open_software_detail(self, software_name: str) -> None:
        self.driver.navigate(f"software:{software_name}")

    def trigger_install(self, software_name: str) -> None:
        self.driver.trigger_install(software_name)
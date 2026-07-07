from __future__ import annotations

from .base_page import BasePage


class LocalSoftwarePage(BasePage):
    page_id = "local_software"

    def open(self) -> None:
        self.driver.navigate(self.page_id)
        self.wait_until_ready("本机软件")

    def refresh(self) -> None:
        self.click("刷新")

    def installed_count(self) -> str:
        return self.read_text("软件数量")

    def rows(self) -> list[dict[str, str]]:
        return self.driver.list_items("本机软件列表")
from __future__ import annotations

from dataclasses import dataclass

from automation.pages.category_detail_page import CategoryDetailPage
from automation.pages.driver_scan_page import DriverScanPage
from automation.pages.local_software_page import LocalSoftwarePage
from automation.pages.software_detail_page import SoftwareDetailPage
from automation.pages.software_library_page import SoftwareLibraryPage
from automation.pages.base_page import AppDriver


@dataclass(slots=True)
class SoftwareManagementFlow:
    driver: AppDriver

    def open_software_from_home(self, category_name: str, software_name: str) -> str:
        library_page = SoftwareLibraryPage(self.driver)
        category_page = CategoryDetailPage(self.driver)
        detail_page = SoftwareDetailPage(self.driver)

        library_page.open()
        if not library_page.has_featured_banner() or not library_page.has_category_cards():
            raise AssertionError("软件宝库首页未正确加载")

        library_page.open_category(category_name)
        category_page.assert_loaded(category_name)
        category_page.open_software_detail(software_name)
        detail_page.assert_loaded(software_name)
        return detail_page.status_text(software_name)

    def install_single_software(self, category_name: str, software_name: str) -> list[str]:
        detail_page = SoftwareDetailPage(self.driver)

        self.open_software_from_home(category_name, software_name)
        detail_page.start_install(software_name)
        return self.driver.list_items(f"status_history:{software_name}")

    def trigger_one_click_install(self, category_name: str) -> list[str]:
        library_page = SoftwareLibraryPage(self.driver)
        category_page = CategoryDetailPage(self.driver)

        library_page.open()
        library_page.open_category(category_name)
        category_page.assert_loaded(category_name)
        category_page.trigger_one_click_install(category_name)
        return self.driver.list_items(f"batch_install:{category_name}")

    def verify_local_software_page(self) -> tuple[str, int]:
        local_page = LocalSoftwarePage(self.driver)
        local_page.open()
        local_page.refresh()
        rows = local_page.rows()
        return local_page.installed_count(), len(rows)

    def run_driver_scan(self) -> str:
        scan_page = DriverScanPage(self.driver)
        scan_page.open()
        scan_page.start_scan()
        return scan_page.result_summary()
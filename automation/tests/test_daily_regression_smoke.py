from __future__ import annotations

from automation.tests.fakes import FakeAppDriver
from automation.workflows.software_management_flow import SoftwareManagementFlow


def test_local_software_page_loads_and_refreshes() -> None:
    flow = SoftwareManagementFlow(FakeAppDriver())

    installed_count, row_count = flow.verify_local_software_page()

    assert installed_count == "3"
    assert row_count == 3


def test_driver_scan_returns_summary() -> None:
    flow = SoftwareManagementFlow(FakeAppDriver())

    summary = flow.run_driver_scan()

    assert "驱动问题" in summary
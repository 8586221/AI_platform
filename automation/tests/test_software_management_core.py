from __future__ import annotations

from automation.tests.fakes import FakeAppDriver
from automation.workflows.software_management_flow import SoftwareManagementFlow


def test_can_open_software_detail_from_software_library() -> None:
    flow = SoftwareManagementFlow(FakeAppDriver())

    status = flow.open_software_from_home("装机必备", "WPS Office")

    assert status == "安装"


def test_single_software_install_has_expected_status_flow() -> None:
    flow = SoftwareManagementFlow(FakeAppDriver())

    history = flow.install_single_software("装机必备", "WPS Office")

    assert history == ["下载中", "安装中", "已安装"]


def test_one_click_install_enqueues_multiple_softwares() -> None:
    flow = SoftwareManagementFlow(FakeAppDriver())

    batch = flow.trigger_one_click_install("装机必备")

    assert batch == ["WPS Office", "QQ音乐", "Edge"]
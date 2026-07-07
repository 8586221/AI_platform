from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys

import ctypes

import yaml

from automation.desktop.core import AppPaths, ClickPoint, ControlTexts, DesktopAutomationConfig, FallbackClicks, ScanOptions, WindowSpec
from automation.desktop.pywinauto_driver import PywinautoDesktopDriver
from automation.workflows.core_flows import CoreFlows


def _is_running_as_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def _flow_requires_elevation(flow: str) -> bool:
    return flow in {"install", "uninstall", "daily_smoke"}


def _to_powershell_single_quoted(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _relaunch_elevated(argv: list[str]) -> int:
    argument_list = ", ".join(_to_powershell_single_quoted(arg) for arg in argv)
    script = (
        "$ErrorActionPreference = 'Stop'; "
        f"$argList = @({argument_list}); "
        f"$p = Start-Process -FilePath {_to_powershell_single_quoted(sys.executable)} "
        "-ArgumentList $argList -Verb RunAs -PassThru -Wait; "
        "exit $p.ExitCode"
    )
    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command", script],
        check=False,
    )
    return result.returncode


def _load_click_point(raw: dict[str, float] | None) -> ClickPoint | None:
    if not raw:
        return None
    return ClickPoint(
        x=raw.get("x"),
        y=raw.get("y"),
        x_ratio=raw.get("x_ratio"),
        y_ratio=raw.get("y_ratio"),
    )


def _load_fallback_clicks(raw: dict | None) -> FallbackClicks | None:
    if not raw:
        return None
    return FallbackClicks(
        install_now=_load_click_point(raw.get("install_now")),
        force_install_confirm=_load_click_point(raw.get("force_install_confirm")),
        start_now=_load_click_point(raw.get("start_now")),
        uninstall_now=_load_click_point(raw.get("uninstall_now")),
        force_uninstall_confirm=_load_click_point(raw.get("force_uninstall_confirm")),
        farewell=_load_click_point(raw.get("farewell")),
    )


def load_config(config_path: Path) -> DesktopAutomationConfig:
    with config_path.open("r", encoding="utf-8") as file:
        raw = yaml.safe_load(file)

    return DesktopAutomationConfig(
        app=AppPaths(**raw["app"]),
        main_window=WindowSpec(**raw["windows"]["main"]),
        installer_window=WindowSpec(**raw["windows"]["installer"]),
        uninstall_window=WindowSpec(**raw["windows"]["uninstall"]),
        force_uninstall_dialog=WindowSpec(**raw["windows"]["force_uninstall_dialog"]),
        controls=ControlTexts(**raw["controls"]),
        scan=ScanOptions(**raw["scan"]),
        fallback_clicks=_load_fallback_clicks(raw.get("fallback_clicks")),
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run QDRS10 core UI automation flows.")
    parser.add_argument("--config", required=True, help="Path to desktop automation yaml config")
    parser.add_argument(
        "--flow",
        required=True,
        choices=["install", "diagnosis_scan", "driver_scan", "uninstall", "daily_smoke"],
        help="Core flow to execute",
    )
    parser.add_argument(
        "--include-driver-scan",
        action="store_true",
        help="When used with --flow daily_smoke, insert driver_scan before uninstall.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if _flow_requires_elevation(args.flow) and not _is_running_as_admin():
        return _relaunch_elevated(["-m", "automation.run_core_flows", *sys.argv[1:]])

    config = load_config(Path(args.config))
    flows = CoreFlows(driver=PywinautoDesktopDriver(), config=config)

    if args.flow == "daily_smoke":
        results = flows.run_daily_smoke(include_driver_scan=args.include_driver_scan)
        for flow_name, success in results:
            print(f"{flow_name}: {'PASS' if success else 'FAIL'}")
        return 0 if results and all(success for _, success in results) else 1

    action_map = {
        "install": flows.install_application,
        "diagnosis_scan": flows.run_diagnosis_scan,
        "driver_scan": flows.run_driver_scan,
        "uninstall": flows.uninstall_application,
    }
    success = action_map[args.flow]()
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
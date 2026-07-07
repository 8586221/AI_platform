from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol


class AppDriver(Protocol):
    def click(self, target: str) -> None: ...

    def exists(self, target: str) -> bool: ...

    def get_text(self, target: str) -> str: ...

    def set_text(self, target: str, value: str) -> None: ...

    def wait_for(self, target: str, timeout: float) -> None: ...

    def navigate(self, page_name: str) -> None: ...

    def trigger_install(self, software_name: str) -> None: ...

    def trigger_batch_install(self, category_name: str) -> None: ...

    def trigger_driver_scan(self) -> None: ...

    def list_items(self, target: str) -> list[dict[str, Any]]: ...


@dataclass(slots=True)
class BasePage:
    driver: AppDriver
    default_timeout: float = 10.0

    def wait_until_ready(self, target: str) -> None:
        self.driver.wait_for(target, self.default_timeout)

    def is_visible(self, target: str) -> bool:
        return self.driver.exists(target)

    def read_text(self, target: str) -> str:
        return self.driver.get_text(target)

    def click(self, target: str) -> None:
        self.driver.click(target)
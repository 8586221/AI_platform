from __future__ import annotations

from collections import defaultdict
from typing import Any


class FakeAppDriver:
    def __init__(self) -> None:
        self.current_page = "home"
        self.visible_targets = {
            "软件宝库": True,
            "热门精选轮播图": True,
            "软件分类": True,
            "软件列表": True,
            "安装": True,
            "评分": True,
            "本机软件": True,
            "驱动管理": True,
        }
        self.texts = {
            "软件数量": "3",
            "扫描结果摘要": "发现 2 个驱动问题需要处理",
        }
        self.status_history: dict[str, list[str]] = defaultdict(list)
        self.batch_history: dict[str, list[str]] = defaultdict(list)
        self.rows = [
            {
                "name": "WPS Office",
                "size": "125.50 MB",
                "install_time": "2026-07-01",
                "last_used": "1天前",
                "action": "卸载",
            },
            {
                "name": "QQ音乐",
                "size": "85.12 MB",
                "install_time": "2026-06-30",
                "last_used": "3小时前",
                "action": "打开",
            },
            {
                "name": "Edge",
                "size": "230.20 MB",
                "install_time": "2026-06-25",
                "last_used": "刚刚",
                "action": "打开",
            },
        ]

    def click(self, target: str) -> None:
        if target == "刷新":
            self.texts["软件数量"] = str(len(self.rows))

    def exists(self, target: str) -> bool:
        return self.visible_targets.get(target, True)

    def get_text(self, target: str) -> str:
        return self.texts.get(target, target)

    def set_text(self, target: str, value: str) -> None:
        self.texts[target] = value

    def wait_for(self, target: str, timeout: float) -> None:
        if not self.exists(target):
            raise TimeoutError(f"target not visible: {target}, timeout={timeout}")

    def navigate(self, page_name: str) -> None:
        self.current_page = page_name
        if page_name.startswith("category:"):
            category_name = page_name.split(":", 1)[1]
            self.texts[category_name] = category_name
        elif page_name.startswith("software:"):
            software_name = page_name.split(":", 1)[1]
            self.texts[software_name] = software_name
            self.texts[f"status:{software_name}"] = self.status_history.get(software_name, ["安装"])[-1] if self.status_history.get(software_name) else "安装"

    def trigger_install(self, software_name: str) -> None:
        history = ["下载中", "安装中", "已安装"]
        self.status_history[software_name] = history
        self.texts[f"status:{software_name}"] = history[-1]

    def trigger_batch_install(self, category_name: str) -> None:
        self.batch_history[category_name] = ["WPS Office", "QQ音乐", "Edge"]

    def trigger_driver_scan(self) -> None:
        self.texts["扫描结果摘要"] = "发现 2 个驱动问题需要处理"

    def list_items(self, target: str) -> list[Any]:
        if target == "本机软件列表":
            return self.rows
        if target.startswith("status_history:"):
            software_name = target.split(":", 1)[1]
            return self.status_history[software_name]
        if target.startswith("batch_install:"):
            category_name = target.split(":", 1)[1]
            return self.batch_history[category_name]
        return []
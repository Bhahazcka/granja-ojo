"""Configuración de la aplicación."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional


CONFIG_DIR = Path.home() / ".android_control_center"
CONFIG_FILE = CONFIG_DIR / "config.json"
DEFAULT_BACKEND_URL = "https://regissynkai.store"
LOCAL_BACKEND_URLS = {
    "http://127.0.0.1:8000",
    "http://localhost:8000",
    "http://127.0.0.1:8000/",
    "http://localhost:8000/",
}


@dataclass
class ScrcpyOptions:
    max_size: int = 1280
    bit_rate: str = "4M"
    always_on_top: bool = False
    stay_awake: bool = True
    turn_screen_off: bool = False

    def to_args(self) -> List[str]:
        # -b / --max-size son compatibles con scrcpy 1.x y 2.x
        args = [
            "--max-size",
            str(self.max_size),
            "-b",
            self.bit_rate,
        ]
        if self.always_on_top:
            args.append("--always-on-top")
        if self.stay_awake:
            args.append("--stay-awake")
        if self.turn_screen_off:
            args.append("--turn-screen-off")
        return args


@dataclass
class SalesOptions:
    enabled: bool = True
    backend_url: str = DEFAULT_BACKEND_URL
    farm_api_key: str = "farm-dev-key"
    tiktok_usernames: Dict[str, str] = field(default_factory=dict)


@dataclass
class AppConfig:
    adb_path: Optional[str] = None
    scrcpy_path: Optional[str] = None
    remote_default_dir: str = "/sdcard/Download"
    auto_refresh_seconds: int = 5
    scrcpy: ScrcpyOptions = field(default_factory=ScrcpyOptions)
    sales: SalesOptions = field(default_factory=SalesOptions)

    @classmethod
    def load(cls) -> "AppConfig":
        if not CONFIG_FILE.exists():
            return cls()
        try:
            raw = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return cls()

        scrcpy_raw = raw.pop("scrcpy", {}) or {}
        sales_raw = raw.pop("sales", {}) or {}
        cfg = cls(**{k: v for k, v in raw.items() if k in cls.__dataclass_fields__})
        cfg.scrcpy = ScrcpyOptions(
            **{k: v for k, v in scrcpy_raw.items() if k in ScrcpyOptions.__dataclass_fields__}
        )
        usernames = sales_raw.get("tiktok_usernames") or {}
        cfg.sales = SalesOptions(
            enabled=bool(sales_raw.get("enabled", True)),
            backend_url=sales_raw.get("backend_url") or DEFAULT_BACKEND_URL,
            farm_api_key=sales_raw.get("farm_api_key") or "farm-dev-key",
            tiktok_usernames={str(k): str(v) for k, v in usernames.items()},
        )
        return cfg

    def save(self) -> None:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        payload = asdict(self)
        CONFIG_FILE.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

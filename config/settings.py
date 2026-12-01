import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    mode: str = "simulation"
    serial_port: str = "COM3"
    serial_baud: int = 115200
    sensor_mount_height_cm: float = 220.0

    @classmethod
    def load(cls, path: str | Path = "config/settings.json") -> "Settings":
        config_path = Path(path)
        if not config_path.exists():
            return cls()

        data = json.loads(config_path.read_text(encoding="utf-8"))
        return cls(
            mode=data.get("mode", "simulation"),
            serial_port=data.get("serial_port", "COM3"),
            serial_baud=int(data.get("serial_baud", 115200)),
            sensor_mount_height_cm=float(
                data.get("sensor_mount_height_cm", 220.0)
            ),
        )

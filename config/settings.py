import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal


Mode = Literal["simulation", "hardware"]


@dataclass(frozen=True)
class Settings:
    mode: Mode = "simulation"
    serial_port: str = "COM3"
    serial_baud: int = 115200
    sensor_mount_height_cm: float = 220.0

    def __post_init__(self) -> None:
        if self.mode not in ("simulation", "hardware"):
            raise ValueError("El modo debe ser 'simulation' o 'hardware'.")
        if not self.serial_port.strip():
            raise ValueError("El puerto serial no puede estar vacío.")
        if self.serial_baud <= 0:
            raise ValueError("La velocidad serial debe ser mayor que cero.")
        if self.sensor_mount_height_cm <= 0:
            raise ValueError("La altura de montaje debe ser mayor que cero.")

    @classmethod
    def load(cls, path: str | Path | None = None) -> "Settings":
        config_path = Path(path) if path else Path(__file__).with_name("settings.json")
        if not config_path.exists():
            raise FileNotFoundError(f"No se encontró la configuración: {config_path}")
        data = json.loads(config_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("La configuración debe ser un objeto JSON.")
        return cls(
            mode=data.get("mode", "simulation"),
            serial_port=data.get("serial_port", "COM3"),
            serial_baud=int(data.get("serial_baud", 115200)),
            sensor_mount_height_cm=float(
                data.get("sensor_mount_height_cm", 220.0)
            ),
        )

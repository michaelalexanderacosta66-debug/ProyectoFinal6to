import json

import pytest

from config.settings import Settings


def test_settings_load_from_file(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text(
        json.dumps(
            {
                "mode": "hardware",
                "serial_port": "COM7",
                "serial_baud": 9600,
                "sensor_mount_height_cm": 215.0,
            }
        ),
        encoding="utf-8",
    )

    settings = Settings.load(path)

    assert settings.mode == "hardware"
    assert settings.serial_port == "COM7"
    assert settings.sensor_mount_height_cm == 215.0


@pytest.mark.parametrize(
    "values",
    [
        {"mode": "remote"},
        {"serial_port": " "},
        {"serial_baud": 0},
        {"sensor_mount_height_cm": 0},
    ],
)
def test_settings_reject_invalid_values(values):
    with pytest.raises(ValueError):
        Settings(**values)

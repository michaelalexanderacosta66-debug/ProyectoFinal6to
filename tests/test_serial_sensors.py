import pytest

import hardware.serial_sensors as serial_sensors
from hardware.serial_sensors import (
    SerialHeightSensor,
    SerialSensor,
    SerialSensorError,
    SerialWeightSensor,
)


class FakeSerial:
    def __init__(self, _port, _baud, timeout):
        self.port = _port
        self.baud = _baud
        self.timeout = timeout
        self.is_open = True
        self.writes = []
        self.responses = [
            b'{"type":"WEIGHT_RESULT","value":72.4}\n',
            b'{"type":"DISTANCE_RESULT","value":47.5}\n',
        ]

    def write(self, data):
        self.writes.append(data)

    def readline(self):
        return self.responses.pop(0)

    def close(self):
        self.is_open = False


def test_serial_sensors_request_and_convert_height(monkeypatch):
    monkeypatch.setattr(serial_sensors.serial, "Serial", FakeSerial)
    controller = SerialSensor("COM4")
    weight = SerialWeightSensor(controller)
    height = SerialHeightSensor(controller, mount_height_cm=220)

    assert weight.measure() == 72.4
    assert height.measure() == 172.5
    assert controller.connection.writes == [
        b'{"type":"MEASURE_WEIGHT"}\n',
        b'{"type":"MEASURE_DISTANCE"}\n',
    ]


def test_serial_sensor_reports_timeout(monkeypatch):
    class NoReplySerial(FakeSerial):
        def readline(self):
            return b""

    monkeypatch.setattr(serial_sensors.serial, "Serial", NoReplySerial)
    with pytest.raises(SerialSensorError, match="timeout"):
        SerialSensor("COM4").request("WEIGHT")

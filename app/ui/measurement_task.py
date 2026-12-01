from PySide6.QtCore import QObject, QRunnable, Signal

from hardware.contracts import HeightSensor, WeightSensor


class MeasurementSignals(QObject):
    succeeded = Signal(float, float)
    failed = Signal(str)


class MeasurementTask(QRunnable):
    def __init__(self, weight_sensor: WeightSensor, height_sensor: HeightSensor):
        super().__init__()
        self.weight_sensor = weight_sensor
        self.height_sensor = height_sensor
        self.signals = MeasurementSignals()

    def run(self) -> None:
        try:
            weight = self.weight_sensor.measure()
            height = self.height_sensor.measure()
            self.signals.succeeded.emit(weight, height)
        except (RuntimeError, ValueError, OSError) as error:
            self.signals.failed.emit(str(error))

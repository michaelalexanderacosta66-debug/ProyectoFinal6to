import random

from hardware.contracts import HeightSensor, IdentifierReader, WeightSensor


class SimulatedWeightSensor(WeightSensor):
    def measure(self) -> float:
        return round(random.uniform(48.0, 95.0), 2)


class SimulatedHeightSensor(HeightSensor):
    def measure(self) -> float:
        return round(random.uniform(150.0, 185.0), 1)


class SimulatedIdentifierReader(IdentifierReader):
    def read_identifier(self) -> str:
        return "DEMO-ESTUDIANTE-01"

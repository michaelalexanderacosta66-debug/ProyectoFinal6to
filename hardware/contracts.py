from abc import ABC, abstractmethod


class WeightSensor(ABC):
    @abstractmethod
    def measure(self) -> float:
        """Devuelve peso en kg."""

    def close(self) -> None:
        pass


class HeightSensor(ABC):
    @abstractmethod
    def measure(self) -> float:
        """Devuelve estatura en cm."""

    def close(self) -> None:
        pass


class IdentifierReader(ABC):
    @abstractmethod
    def read_identifier(self) -> str:
        """Devuelve el código o carnet identificado."""

    def close(self) -> None:
        pass

try:
    import serial
except ImportError:
    serial = None

from hardware.contracts import HeightSensor, WeightSensor
from hardware.protocol import ProtocolMessage


class SerialSensorError(RuntimeError):
    pass


class SerialSensor:
    def __init__(self, port: str, baud: int = 115200, timeout: float = 2.0):
        self.port = port
        self.baud = baud
        self.timeout = timeout
        self.connection = None

    def open(self) -> None:
        if serial is None:
            raise SerialSensorError("PySerial no está instalado.")
        if self.connection is not None and self.connection.is_open:
            return
        try:
            self.connection = serial.Serial(
                self.port, self.baud, timeout=self.timeout
            )
        except serial.SerialException as exc:
            raise SerialSensorError(
                f"No se pudo abrir el puerto serial {self.port}: {exc}"
            ) from exc

    def request(self, sensor_type: str) -> float:
        self.open()
        request = ProtocolMessage(type=f"MEASURE_{sensor_type.upper()}").encode()
        try:
            self.connection.write((request + "\n").encode("utf-8"))
            line = self.connection.readline().decode("utf-8").strip()
        except (serial.SerialException, UnicodeDecodeError) as exc:
            raise SerialSensorError(
                f"Falló la comunicación serial: {exc}"
            ) from exc
        if not line:
            raise SerialSensorError("El controlador no respondió antes del timeout.")
        response = ProtocolMessage.decode(line)
        if response.type == "ERROR":
            raise SerialSensorError(response.error or "Error de sensor.")
        if response.type != f"{sensor_type.upper()}_RESULT":
            raise SerialSensorError("Respuesta inesperada del controlador.")
        if not isinstance(response.value, (int, float)):
            raise SerialSensorError("La medición recibida no es numérica.")
        return float(response.value)

    def close(self) -> None:
        if self.connection is not None:
            self.connection.close()
            self.connection = None


class SerialWeightSensor(WeightSensor):
    def __init__(self, sensor: SerialSensor):
        self.sensor = sensor

    def measure(self) -> float:
        return self.sensor.request("WEIGHT")

    def close(self) -> None:
        self.sensor.close()


class SerialHeightSensor(HeightSensor):
    def __init__(self, sensor: SerialSensor, mount_height_cm: float):
        self.sensor = sensor
        self.mount_height_cm = mount_height_cm

    def measure(self) -> float:
        distance_cm = self.sensor.request("DISTANCE")
        return self.mount_height_cm - distance_cm

    def close(self) -> None:
        self.sensor.close()

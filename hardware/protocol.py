import json
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ProtocolMessage:
    type: str
    value: float | str | None = None
    error: str | None = None

    def encode(self) -> str:
        payload: dict[str, Any] = {"type": self.type}
        if self.value is not None:
            payload["value"] = self.value
        if self.error is not None:
            payload["error"] = self.error
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))

    @classmethod
    def decode(cls, line: str) -> "ProtocolMessage":
        payload = json.loads(line)
        if not isinstance(payload, dict) or "type" not in payload:
            raise ValueError("Mensaje serial inválido.")
        value = payload.get("value")
        error = payload.get("error")
        if value is not None and not isinstance(value, (int, float, str)):
            raise ValueError("El valor de la respuesta no tiene un tipo válido.")
        if error is not None and not isinstance(error, str):
            raise ValueError("El error de la respuesta no tiene un tipo válido.")
        return cls(
            type=str(payload["type"]),
            value=value,
            error=error,
        )

import pytest

from hardware.protocol import ProtocolMessage


def test_protocol_round_trip():
    encoded = ProtocolMessage(type="WEIGHT_RESULT", value=72.4).encode()
    decoded = ProtocolMessage.decode(encoded)
    assert decoded.type == "WEIGHT_RESULT"
    assert decoded.value == 72.4


def test_protocol_rejects_invalid_json():
    with pytest.raises(ValueError):
        ProtocolMessage.decode("not-json")

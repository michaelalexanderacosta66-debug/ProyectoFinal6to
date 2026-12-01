import pytest

from core.health import (
    calculate_bmi,
    interpret_adult_bmi,
    validate_height,
    validate_weight,
)


def test_calculate_bmi():
    assert calculate_bmi(70, 175) == 22.9


@pytest.mark.parametrize("weight", [0, 19.9, 300.1])
def test_invalid_weight(weight):
    with pytest.raises(ValueError):
        validate_weight(weight)


@pytest.mark.parametrize("height", [49.9, 230.1])
def test_invalid_height(height):
    with pytest.raises(ValueError):
        validate_height(height)


@pytest.mark.parametrize(
    ("bmi", "label"),
    [(18.4, "Bajo peso"), (24.9, "Rango de referencia"),
     (29.9, "Sobrepeso"), (30, "Obesidad")],
)
def test_adult_bmi_categories(bmi, label):
    assert interpret_adult_bmi(bmi) == label

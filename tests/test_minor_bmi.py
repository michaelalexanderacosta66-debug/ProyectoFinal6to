from datetime import date

from core.health import interpret_bmi_for_age


def test_minor_does_not_use_adult_category():
    birth_date = date(date.today().year - 16, date.today().month, date.today().day)
    result = interpret_bmi_for_age(22.0, birth_date, "unspecified")
    assert "Menor de 18 años" in result
    assert "OMS" in result

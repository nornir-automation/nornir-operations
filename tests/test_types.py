import pytest
from pydantic import ValidationError

from nornir_operations._models import OperationModel
from nornir_operations._types import MacAddress, Percent, Text


class Sample(OperationModel):
    text: Text | None = None
    mac: MacAddress | None = None
    percent: Percent | None = None
    names: dict[Text, int] = {}  # noqa: RUF012 - the model is frozen


@pytest.mark.parametrize("value", ["", " ", "\n"])
def test_text_rejects_empty_or_blank(value):
    with pytest.raises(ValidationError, match="must not be empty or blank"):
        Sample(text=value)


def test_text_keeps_the_value_unchanged():
    assert Sample(text=" Gi0/1 ").text == " Gi0/1 "


@pytest.mark.parametrize("key", ["", "  "])
def test_blank_dictionary_key_is_rejected(key):
    with pytest.raises(ValidationError):
        Sample(names={key: 1})


@pytest.mark.parametrize("mac", ["fa:16:3e:57:33:61", "FA16.3E57.3361", "FA:16:3E:57:33", ""])
def test_mac_address_rejects_other_formats(mac):
    with pytest.raises(ValidationError):
        Sample(mac=mac)


def test_mac_address_accepts_the_napalm_format():
    assert Sample(mac="FA:16:3E:57:33:61").mac == "FA:16:3E:57:33:61"


@pytest.mark.parametrize("percent", [-0.1, 100.1])
def test_percent_rejects_out_of_range(percent):
    with pytest.raises(ValidationError):
        Sample(percent=percent)


@pytest.mark.parametrize("percent", [0, 100])
def test_percent_accepts_the_bounds(percent):
    assert Sample(percent=percent).percent == percent

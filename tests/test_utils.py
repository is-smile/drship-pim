import pytest

from core.utils import (
    brand_code, clean_filename, compact_ranges, extract_number, is_valid_ranges,
    label_equal, parse_ranges, slugify,
)


@pytest.mark.parametrize("text,expected", [
    ("1-3, 5", [1, 2, 3, 5]),
    ("16-17", [16, 17]),
    ("5", [5]),
    (" 1 - 3 ,5 ", [1, 2, 3, 5]),
    ("", []),
    (None, []),
    ("16.0", [16]),
    ("3, 3, 1-2", [1, 2, 3]),
])
def test_parse_ranges_valid(text, expected):
    assert parse_ranges(text) == expected


@pytest.mark.parametrize("text", ["1-", "3-1", "a", "1-a", "0", "1,,x", "-2"])
def test_parse_ranges_invalid(text):
    with pytest.raises(ValueError):
        parse_ranges(text)
    assert not is_valid_ranges(text)


def test_compact_ranges():
    assert compact_ranges([1, 2, 3, 4, 6]) == "1-4, 6"
    assert compact_ranges([]) == ""
    assert compact_ranges([5]) == "5"


@pytest.mark.parametrize("name,expected", [
    ("Design 5.png", 5),
    ("03.webp", 3),
    ("Design 6 copy.jpg", 6),
    ("logo.png", None),
    ("Ảnh 12 (1).jpg", 12),
    ("folder/Design 7.jpg", 7),
])
def test_extract_number(name, expected):
    assert extract_number(name) == expected


@pytest.mark.parametrize("text,expected", [
    ("Máy rửa chén băng chuyền", "may-rua-chen-bang-chuyen"),
    ("Đèn  LED -- Đẹp!", "den-led-dep"),
    ("  SK-2030 Pro  ", "sk-2030-pro"),
    ("Ơ ư Â", "o-u-a"),
])
def test_slugify(text, expected):
    assert slugify(text) == expected


def test_brand_code_and_clean_filename():
    assert brand_code("Sun Kyung") == "sun_kyung"
    assert brand_code("Đại Nam!") == "dai_nam"
    assert clean_filename('Máy "A"/B:1?') == "Máy AB1"


def test_label_equal():
    assert label_equal("  Máy  sấy tay ", "máy sấy tay")
    assert not label_equal("Tủ lạnh", "Tủ lạnh đứng")
    assert not label_equal("May say tay", "Máy sấy tay")  # giữ dấu

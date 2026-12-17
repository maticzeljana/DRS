import pytest
from marshmallow import ValidationError

from backend.api.locations.schemas import location_in


def payload(**override):
    body = {
        "name": "Dunav kod Novog Sada",
        "latitude": 45.25,
        "longitude": 19.85,
        "water_type": "reka",
        "target_fish": ["som"],
        "season": "leto",
        "time_of_day": "zora",
        "duration": "3 sata",
        "difficulty": "beginner",
        "anglers_count": 2,
        "equipment": "Štap",
        "technique": "Plovak",
        "tags": ["besplatno"],
    }
    body.update(override)
    return body


def errors_for(**override):
    with pytest.raises(ValidationError) as exc:
        location_in.load(payload(**override))
    return exc.value.messages


def test_valid_payload_loads():
    assert location_in.load(payload())["name"] == "Dunav kod Novog Sada"


def test_tags_are_optional():
    body = payload()
    del body["tags"]
    assert location_in.load(body)["tags"] == []


def test_unknown_fields_are_ignored():
    data = location_in.load(payload(id=5, image_url="x", author_id=9))
    assert "id" not in data and "image_url" not in data and "author_id" not in data


def test_text_is_stripped():
    assert location_in.load(payload(name="  Dunav  "))["name"] == "Dunav"


@pytest.mark.parametrize("lat", [-90.1, 90.1, 95])
def test_latitude_out_of_range(lat):
    assert "latitude" in errors_for(latitude=lat)


@pytest.mark.parametrize("lng", [-180.1, 180.1, 200])
def test_longitude_out_of_range(lng):
    assert "longitude" in errors_for(longitude=lng)


def test_coordinate_limits_are_allowed():
    data = location_in.load(payload(latitude=-90, longitude=180))
    assert data["latitude"] == -90.0 and data["longitude"] == 180.0


@pytest.mark.parametrize("value", ["abc", "45", None, True])
def test_coordinates_must_be_numbers(value):
    assert "latitude" in errors_for(latitude=value)


@pytest.mark.parametrize("name", ["", "   ", "a", "a" * 151])
def test_bad_name(name):
    assert "name" in errors_for(name=name)


def test_bad_difficulty():
    assert "difficulty" in errors_for(difficulty="easy")


@pytest.mark.parametrize("value", [0, -1, 1.5, True, "2", 101])
def test_bad_anglers_count(value):
    assert "anglers_count" in errors_for(anglers_count=value)


@pytest.mark.parametrize("value", [[], "som", [""], [1]])
def test_bad_target_fish(value):
    assert "target_fish" in errors_for(target_fish=value)


def test_unknown_tag():
    assert "tags" in errors_for(tags=["nesto"])


def test_missing_required_field():
    body = payload()
    del body["equipment"]
    with pytest.raises(ValidationError) as exc:
        location_in.load(body)
    assert "equipment" in exc.value.messages


def test_all_errors_reported_together():
    errors = errors_for(name="", latitude=500)
    assert "name" in errors and "latitude" in errors
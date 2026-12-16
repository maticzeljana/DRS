import pytest

from backend.services.location_service import InvalidLocationData, validate_location_data


def valid_data(**changes):
    data = {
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
    data.update(changes)
    return data


def errors_for(**changes):
    with pytest.raises(InvalidLocationData) as exc:
        validate_location_data(valid_data(**changes))
    return exc.value.errors


def test_valid_data_passes():
    assert validate_location_data(valid_data())["name"] == "Dunav kod Novog Sada"


def test_tags_are_optional():
    data = valid_data()
    del data["tags"]
    assert validate_location_data(data)["tags"] == []


@pytest.mark.parametrize("lat", [-90.1, 90.1, 95])
def test_latitude_out_of_range(lat):
    assert "latitude" in errors_for(latitude=lat)


@pytest.mark.parametrize("lng", [-180.1, 180.1, 200])
def test_longitude_out_of_range(lng):
    assert "longitude" in errors_for(longitude=lng)


def test_coordinate_limits_are_allowed():
    cleaned = validate_location_data(valid_data(latitude=-90, longitude=180))
    assert cleaned["latitude"] == -90.0 and cleaned["longitude"] == 180.0


@pytest.mark.parametrize("value", ["45", None, True])
def test_coordinates_must_be_numbers(value):
    assert "latitude" in errors_for(latitude=value)


def test_required_text_missing():
    assert "name" in errors_for(name="   ")


def test_name_too_long():
    assert "name" in errors_for(name="a" * 151)


def test_bad_difficulty():
    assert "difficulty" in errors_for(difficulty="easy")


@pytest.mark.parametrize("value", [0, -1, 1.5, True, "2"])
def test_bad_anglers_count(value):
    assert "anglers_count" in errors_for(anglers_count=value)


@pytest.mark.parametrize("value", [[], "som", [""], [1]])
def test_bad_target_fish(value):
    assert "target_fish" in errors_for(target_fish=value)


def test_unknown_tag():
    assert "tags" in errors_for(tags=["nesto"])


def test_body_must_be_object():
    with pytest.raises(InvalidLocationData):
        validate_location_data(None)


def test_all_errors_reported_together():
    errors = errors_for(name="", latitude=500)
    assert "name" in errors and "latitude" in errors
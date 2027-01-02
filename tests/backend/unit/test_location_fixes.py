import pytest
from marshmallow import ValidationError

from backend.api.locations.schemas import location_in, rating_in
from backend.domain import NotFoundError
from backend.services import rating_service

VALID = {
    "name": "Dunav", "latitude": 45.0, "longitude": 20.0, "water_type": "reka",
    "target_fish": ["som"], "season": "leto", "time_of_day": "zora", "duration": "3h",
    "difficulty": "beginner", "anglers_count": 2, "equipment": "štap", "technique": "dno",
    "tags": [],
}


@pytest.mark.parametrize(
    "call",
    [
        lambda i: rating_service.set_rating(i, 1, 5),
        lambda i: rating_service.remove_rating(i, 1),
        lambda i: rating_service.add_favorite(i, 1),
        lambda i: rating_service.remove_favorite(i, 1),
    ],
)
def test_too_big_location_id_is_not_found(call):
    # Ne sme ni da stigne do baze (zato test radi i bez aplikacije).
    with pytest.raises(NotFoundError):
        call(99_999_999_999)


def test_blank_fish_is_rejected():
    with pytest.raises(ValidationError) as error:
        location_in.load({**VALID, "target_fish": ["   "]})
    assert "target_fish" in error.value.messages


def test_fish_names_are_trimmed():
    assert location_in.load({**VALID, "target_fish": ["  som "]})["target_fish"] == ["som"]


def test_messages_are_in_serbian():
    with pytest.raises(ValidationError) as error:
        location_in.load({**VALID, "name": "    ", "latitude": 91, "anglers_count": 0})
    messages = error.value.messages
    assert messages["name"] == ["Dozvoljeno je 2 do 150 karaktera."]
    assert messages["latitude"] == ["Dozvoljene vrednosti: od -90 do 90."]
    assert messages["anglers_count"] == ["Dozvoljene vrednosti: od 1 do 100."]


def test_rating_message_is_in_serbian():
    with pytest.raises(ValidationError) as error:
        rating_in.load({"value": 6})
    assert error.value.messages["value"] == ["Ocena mora biti od 1 do 5."]

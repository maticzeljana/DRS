from unittest.mock import Mock

import pytest

from backend.infra.redis import RedisError, set_redis
from backend.infra.redis.cache import get_or_load, invalidate


def test_second_read_comes_from_cache():
    loader = Mock(return_value=[{"id": 1}])

    assert get_or_load("popular", "10", 60, loader) == [{"id": 1}]
    assert get_or_load("popular", "10", 60, loader) == [{"id": 1}]
    loader.assert_called_once()


def test_entry_has_ttl(fake_redis):
    get_or_load("popular", "10", 60, lambda: [1])

    assert 0 < fake_redis.ttl("cache:popular:v0:10") <= 60


def test_empty_result_is_cached_too():
    loader = Mock(return_value=[])

    get_or_load("popular", "10", 60, loader)
    get_or_load("popular", "10", 60, loader)
    loader.assert_called_once()


def test_invalidate_clears_only_its_namespace():
    popular = Mock(side_effect=[["staro"], ["novo"]])
    authors = Mock(return_value=["autor"])
    get_or_load("popular", "10", 60, popular)
    get_or_load("top_authors", "5", 60, authors)

    invalidate("popular")

    assert get_or_load("popular", "10", 60, popular) == ["novo"]
    get_or_load("top_authors", "5", 60, authors)
    authors.assert_called_once()


def test_invalidation_during_load_does_not_leave_stale_data():
    def slow_loader():
        invalidate("popular")  # neko je u međuvremenu izmenio podatke
        return ["staro"]

    get_or_load("popular", "10", 60, slow_loader)

    assert get_or_load("popular", "10", 60, lambda: ["novo"]) == ["novo"]


def test_corrupted_entry_is_reloaded(fake_redis):
    fake_redis.set("cache:popular:v0:10", "{nije json")

    assert get_or_load("popular", "10", 60, lambda: [1]) == [1]


def test_works_without_redis():
    broken = Mock()
    broken.get.side_effect = RedisError("down")
    broken.incr.side_effect = RedisError("down")
    set_redis(broken)

    assert get_or_load("popular", "10", 60, lambda: [1]) == [1]
    invalidate("popular")  # ne sme da baci grešku


def test_set_error_does_not_break_loader_result():
    broken = Mock()
    broken.get.side_effect = [None, None]
    broken.set.side_effect = RedisError("down")
    set_redis(broken)

    loader = Mock(return_value=[{"id": 1}])
    assert get_or_load("popular", "10", 60, loader) == [{"id": 1}]
    broken.set.assert_called_once()


def test_loader_error_is_not_hidden():
    def failing():
        raise RuntimeError("baza")

    with pytest.raises(RuntimeError):
        get_or_load("popular", "10", 60, failing)


def test_ttl_must_be_positive():
    with pytest.raises(ValueError):
        get_or_load("popular", "10", 0, lambda: [])

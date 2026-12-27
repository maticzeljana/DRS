from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy.exc import SQLAlchemyError

from backend.domain import NotFoundError
from backend.infra.persistence.models import Follow
from backend.services import follow_service


@pytest.fixture
def dependencies():
    with (
        patch.object(follow_service, "db") as mock_db,
        patch.object(follow_service.location_service, "get") as get_location,
    ):
        yield mock_db.session, get_location


def test_follow_location_success(dependencies):
    session, get_location = dependencies

    follow_service.follow_location(10, 1)

    get_location.assert_called_once_with(10)
    session.execute.assert_called_once()
    session.commit.assert_called_once()
    session.rollback.assert_not_called()


def test_unfollow_location_success(dependencies):
    session, get_location = dependencies

    follow_service.unfollow_location(10, 1)

    get_location.assert_called_once_with(10)
    session.execute.assert_called_once()
    session.commit.assert_called_once()
    session.rollback.assert_not_called()


def test_is_following_returns_true(dependencies):
    session, get_location = dependencies
    session.get.return_value = MagicMock()

    result = follow_service.is_following(10, 1)

    assert result is True
    get_location.assert_called_once_with(10)
    session.get.assert_called_once_with(Follow, (1, 10))
    session.commit.assert_not_called()


def test_is_following_returns_false(dependencies):
    session, get_location = dependencies
    session.get.return_value = None

    result = follow_service.is_following(10, 1)

    assert result is False
    session.get.assert_called_once_with(Follow, (1, 10))
    session.commit.assert_not_called()


@pytest.mark.parametrize(
    "operation",
    [
        follow_service.follow_location,
        follow_service.unfollow_location,
        follow_service.is_following,
    ],
)
def test_missing_location_raises_not_found(
    dependencies,
    operation,
):
    session, get_location = dependencies
    get_location.side_effect = NotFoundError(
        "Lokacija ne postoji."
    )

    with pytest.raises(NotFoundError):
        operation(999, 1)

    session.execute.assert_not_called()
    session.get.assert_not_called()
    session.commit.assert_not_called()


@pytest.mark.parametrize(
    "operation",
    [
        follow_service.follow_location,
        follow_service.unfollow_location,
    ],
)
@pytest.mark.parametrize("failure_point", ["execute", "commit"])
def test_database_error_triggers_rollback(
    dependencies,
    operation,
    failure_point,
):
    session, _ = dependencies

    getattr(session, failure_point).side_effect = SQLAlchemyError(
        "Database error"
    )

    with pytest.raises(SQLAlchemyError):
        operation(10, 1)

    session.rollback.assert_called_once()

    if failure_point == "execute":
        session.commit.assert_not_called()


@pytest.mark.parametrize(
    "operation",
    [
        follow_service.follow_location,
        follow_service.unfollow_location,
        follow_service.is_following,
    ],
)
def test_oversized_location_id(operation):
    with pytest.raises(NotFoundError):
        operation(2_147_483_648, 1)
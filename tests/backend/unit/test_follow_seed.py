from unittest.mock import patch

import pytest
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import SQLAlchemyError

from backend.infra.persistence.seeds import follows


@pytest.fixture
def session():
    with patch.object(follows, "db") as mock_db:
        yield mock_db.session


def test_follow_seed_order():
    assert follows.ORDER > 10


def test_follow_seed_contains_expected_records():
    assert set(follows.SEED_FOLLOWS) == {
        ("angler@fishing.local", "Dunav kod Banatske Palanke"),
        ("angler@fishing.local", "Srebrno jezero"),
        ("admin@fishing.local", "Dunav kod Banatske Palanke"),
        ("author@fishing.local", "Palićko jezero"),
    }


def test_follow_seed_contains_no_duplicate_definitions():
    assert len(follows.SEED_FOLLOWS) == len(
        set(follows.SEED_FOLLOWS)
    )


def test_seed_inserts_all_expected_follows(session):
    session.scalar.side_effect = [
        2,
        1, 10,
        1, 11,
        3, 10,
        2, 12,
    ]

    follows.seed()

    assert session.execute.call_count == 4

    expected = [
        (1, 10),
        (1, 11),
        (3, 10),
        (2, 12),
    ]

    for invocation, (user_id, location_id) in zip(
        session.execute.call_args_list,
        expected,
    ):
        statement = invocation.args[0]
        compiled = statement.compile(
            dialect=postgresql.dialect()
        )

        assert compiled.params["user_id"] == user_id
        assert compiled.params["location_id"] == location_id


def test_seed_skips_when_author_missing(session):
    session.scalar.return_value = None

    with patch.object(follows.logger, "warning") as warning:
        follows.seed()

    session.execute.assert_not_called()
    warning.assert_called_once()


def test_seed_skips_missing_user_and_continues(session):
    session.scalar.side_effect = [
        2,
        None,
        1, 11,
        3, 10,
        2, 12,
    ]

    with patch.object(follows.logger, "warning") as warning:
        follows.seed()

    assert session.execute.call_count == 3
    warning.assert_called_once()


def test_seed_skips_missing_location_and_continues(session):
    session.scalar.side_effect = [
        2,
        1, None,
        1, 11,
        3, 10,
        2, 12,
    ]

    with patch.object(follows.logger, "warning") as warning:
        follows.seed()

    assert session.execute.call_count == 3
    warning.assert_called_once()


def test_seed_handles_all_missing_users(session):
    session.scalar.side_effect = [
        2,
        None,
        None,
        None,
        None,
    ]

    with patch.object(follows.logger, "warning") as warning:
        follows.seed()

    session.execute.assert_not_called()

    assert warning.call_count == 4


def test_seed_handles_all_missing_locations(session):
    session.scalar.side_effect = [
        2,
        1, None,
        1, None,
        3, None,
        2, None,
    ]

    with patch.object(follows.logger, "warning") as warning:
        follows.seed()

    session.execute.assert_not_called()

    assert warning.call_count == 4


def test_seed_uses_conflict_protection(session):
    session.scalar.return_value = 1

    follows.seed()

    for invocation in session.execute.call_args_list:
        statement = invocation.args[0]

        sql = str(
            statement.compile(dialect=postgresql.dialect())
        )

        assert "ON CONFLICT" in sql
        assert "DO NOTHING" in sql


def test_seed_does_not_commit_independently(session):
    session.scalar.return_value = 1

    follows.seed()

    session.commit.assert_not_called()
    session.rollback.assert_not_called()


def test_seed_propagates_database_read_errors(session):
    session.scalar.side_effect = SQLAlchemyError(
        "Database unavailable"
    )

    with pytest.raises(SQLAlchemyError):
        follows.seed()

    session.execute.assert_not_called()
    session.commit.assert_not_called()


def test_seed_propagates_database_insert_errors(session):
    session.scalar.return_value = 1
    session.execute.side_effect = SQLAlchemyError(
        "Insert failed"
    )

    with pytest.raises(SQLAlchemyError):
        follows.seed()

    session.commit.assert_not_called()


def test_empty_seed_configuration(session, monkeypatch):
    monkeypatch.setattr(follows, "SEED_FOLLOWS", [])

    session.scalar.return_value = 2

    follows.seed()

    session.execute.assert_not_called()
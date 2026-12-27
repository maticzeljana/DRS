import os

import pytest
from flask import Flask
from sqlalchemy import text

from backend.bootstrap.extensions import db
from backend.infra.persistence.seeds import follows


POSTGRES_URL = os.getenv("DRS_TEST_POSTGRES_URL")

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Requires an explicitly configured PostgreSQL test database.",
)


@pytest.fixture
def app():
    app = Flask(__name__)

    app.config.update(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI=POSTGRES_URL,
    )

    db.init_app(app)

    with app.app_context():
        assert db.engine.dialect.name == "postgresql"

        allowed_databases = {"fishing_test"}

        if os.getenv("GITHUB_ACTIONS") == "true":
            allowed_databases.add("ci")

        if db.engine.url.database not in allowed_databases:
            pytest.fail("Requires an isolated test database.")

        try:
            db.session.execute(text("""
                CREATE TEMP TABLE users (
                    id INTEGER PRIMARY KEY,
                    email VARCHAR(120) UNIQUE NOT NULL
                ) ON COMMIT DROP
            """))

            db.session.execute(text("""
                CREATE TEMP TABLE locations (
                    id INTEGER PRIMARY KEY,
                    name VARCHAR(150) NOT NULL,
                    author_id INTEGER NOT NULL
                        REFERENCES users(id)
                ) ON COMMIT DROP
            """))

            db.session.execute(text("""
                CREATE TEMP TABLE follows (
                    user_id INTEGER NOT NULL
                        REFERENCES users(id),
                    location_id INTEGER NOT NULL
                        REFERENCES locations(id),
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    PRIMARY KEY (user_id, location_id)
                ) ON COMMIT DROP
            """))

            db.session.execute(text("""
                INSERT INTO users (id, email)
                VALUES
                    (1, 'angler@fishing.local'),
                    (2, 'author@fishing.local'),
                    (3, 'admin@fishing.local'),
                    (4, 'other@example.com')
            """))

            db.session.execute(text("""
                INSERT INTO locations (id, name, author_id)
                VALUES
                    (10, 'Dunav kod Banatske Palanke', 2),
                    (11, 'Srebrno jezero', 2),
                    (12, 'Palićko jezero', 2)
            """))

            yield app

        finally:
            db.session.rollback()
            db.session.remove()
            db.engine.dispose()


def get_follows():
    rows = db.session.execute(text("""
        SELECT user_id, location_id
        FROM follows
    """)).all()

    return {(row.user_id, row.location_id) for row in rows}


def test_seed_creates_expected_follows(app):
    follows.seed()

    assert get_follows() == {
        (1, 10),
        (1, 11),
        (3, 10),
        (2, 12),
    }


def test_seed_is_idempotent(app):
    follows.seed()
    first_result = get_follows()

    follows.seed()
    second_result = get_follows()

    assert first_result == second_result
    assert len(second_result) == 4


def test_repeated_seed_does_not_create_duplicates(app):
    for _ in range(5):
        follows.seed()

    count = db.session.scalar(
        text("SELECT COUNT(*) FROM follows")
    )

    assert count == 4


def test_seed_preserves_existing_custom_follows(app):
    db.session.execute(text("""
        INSERT INTO follows (user_id, location_id)
        VALUES (4, 12)
    """))

    follows.seed()

    result = get_follows()

    assert (4, 12) in result
    assert len(result) == 5


def test_seed_preserves_existing_follow_timestamp(app):
    db.session.execute(text("""
        INSERT INTO follows (user_id, location_id, created_at)
        VALUES (1, 10, '2025-01-01 12:00:00+00')
    """))

    before = db.session.scalar(text("""
        SELECT created_at FROM follows
        WHERE user_id = 1 AND location_id = 10
    """))

    follows.seed()

    after = db.session.scalar(text("""
        SELECT created_at FROM follows
        WHERE user_id = 1 AND location_id = 10
    """))

    assert before == after
    assert len(get_follows()) == 4


def test_seed_restores_missing_predefined_follow(app):
    follows.seed()

    db.session.execute(text("""
        DELETE FROM follows
        WHERE user_id = 1 AND location_id = 10
    """))

    assert len(get_follows()) == 3

    follows.seed()

    assert (1, 10) in get_follows()
    assert len(get_follows()) == 4


def test_seed_skips_missing_location(app):
    db.session.execute(
        text("DELETE FROM locations WHERE id = 12")
    )

    follows.seed()

    assert get_follows() == {
        (1, 10),
        (1, 11),
        (3, 10),
    }


def test_seed_skips_missing_user(app):
    db.session.execute(
        text("DELETE FROM users WHERE id = 3")
    )

    follows.seed()

    assert get_follows() == {
        (1, 10),
        (1, 11),
        (2, 12),
    }


def test_seed_skips_when_demo_author_missing(app):
    db.session.execute(text("""
        UPDATE users
        SET email = 'different-author@example.com'
        WHERE id = 2
    """))

    follows.seed()

    assert get_follows() == set()


def test_seed_ignores_same_location_name_from_other_author(app):
    db.session.execute(text("""
        INSERT INTO locations (id, name, author_id)
        VALUES (99, 'Dunav kod Banatske Palanke', 4)
    """))

    follows.seed()

    result = get_follows()

    assert (1, 99) not in result
    assert (3, 99) not in result
    assert (1, 10) in result
    assert (3, 10) in result
    assert len(result) == 4


def test_seed_does_not_follow_unrelated_locations(app):
    db.session.execute(text("""
        INSERT INTO locations (id, name, author_id)
        VALUES (50, 'Druga lokacija', 2)
    """))

    follows.seed()

    assert all(
        location_id != 50
        for _, location_id in get_follows()
    )


def test_seed_does_not_modify_existing_users_or_locations(app):
    users_before = db.session.execute(
        text("SELECT * FROM users ORDER BY id")
    ).all()

    locations_before = db.session.execute(
        text("SELECT * FROM locations ORDER BY id")
    ).all()

    follows.seed()

    users_after = db.session.execute(
        text("SELECT * FROM users ORDER BY id")
    ).all()

    locations_after = db.session.execute(
        text("SELECT * FROM locations ORDER BY id")
    ).all()

    assert users_before == users_after
    assert locations_before == locations_after
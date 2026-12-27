import os
from datetime import date
from uuid import uuid4

import pytest
from flask import Flask
from flask_jwt_extended import create_access_token
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError

from backend.api import api
from backend.bootstrap.extensions import db, jwt
from backend.domain import Difficulty, UserRole
from backend.infra.persistence.models import Follow, Location, User
from backend.infra.security.auth import register_jwt_handlers

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from unittest.mock import patch

from backend.infra.persistence.models.catch import Catch
from backend.services import catch_service
from backend.services import follower_notification_service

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
        JWT_SECRET_KEY="test-secret-test-secret-test-secret-12",
    )

    db.init_app(app)
    jwt.init_app(app)
    register_jwt_handlers(jwt)
    app.register_blueprint(api)

    with app.app_context():
        assert db.engine.dialect.name == "postgresql"

        allowed_databases = {"fishing_test"}

        if os.getenv("GITHUB_ACTIONS") == "true":
            allowed_databases.add("ci")

        if db.engine.url.database not in allowed_databases:
            pytest.fail(
                "Follow integration tests require an isolated "
                "PostgreSQL test database."
            )

    yield app

    with app.app_context():
        db.session.remove()
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def records(app):
    unique_id = uuid4().hex

    with app.app_context():

        def create_user(name, role):
            user = User(
                first_name=name,
                last_name="Test",
                email=f"{name}-{unique_id}@example.com",
                password_hash="test-password-hash",
                birth_date=date(2000, 1, 1),
                gender="female",
                country="Srbija",
                street="Test ulica",
                street_number="1",
                role=role.value,
            )

            db.session.add(user)
            db.session.flush()

            return user.id

        angler = create_user("Angler", UserRole.ANGLER)
        other = create_user("Other", UserRole.ANGLER)
        author = create_user("Author", UserRole.AUTHOR)
        admin = create_user("Admin", UserRole.ADMIN)

        def create_location(name):
            location = Location(
                author_id=author,
                name=name,
                latitude=45.25,
                longitude=19.83,
                water_type="river",
                target_fish=["Šaran"],
                season="summer",
                time_of_day="morning",
                duration="2h",
                difficulty=next(iter(Difficulty)).value,
                anglers_count=2,
                equipment="Štap",
                technique="Plovak",
                tags=[],
            )

            db.session.add(location)
            db.session.flush()

            return location.id

        location = create_location("Test Dunav")
        second_location = create_location("Test Tisa")

        db.session.commit()

        data = {
            "angler": angler,
            "other": other,
            "author": author,
            "admin": admin,
            "location": location,
            "second_location": second_location,
        }

    yield data

    with app.app_context():
        db.session.rollback()

        db.session.execute(
            delete(Location).where(
                Location.id.in_([location, second_location])
            )
        )

        db.session.execute(
            delete(User).where(
                User.id.in_([angler, other, author, admin])
            )
        )

        db.session.commit()


def headers(app, user_id):
    with app.app_context():
        token = create_access_token(identity=str(user_id))

    return {"Authorization": f"Bearer {token}"}


def url(location_id):
    return f"/api/locations/{location_id}/follow"


def follow_count(app, location_id):
    with app.app_context():
        return db.session.scalar(
            select(func.count())
            .select_from(Follow)
            .where(Follow.location_id == location_id)
        )


def test_initial_status_is_false(client, app, records):
    response = client.get(
        url(records["location"]),
        headers=headers(app, records["angler"]),
    )

    assert response.status_code == 200
    assert response.get_json() == {"following": False}


@pytest.mark.parametrize("role", ["angler", "author", "admin"])
def test_authenticated_user_can_follow(
    client,
    app,
    records,
    role,
):
    response = client.put(
        url(records["location"]),
        headers=headers(app, records[role]),
    )

    assert response.status_code == 200
    assert response.get_json() == {"following": True}

    with app.app_context():
        follow = db.session.get(
            Follow,
            (records[role], records["location"]),
        )

        assert follow is not None
        assert follow.created_at is not None


def test_follow_status_after_following(client, app, records):
    endpoint = url(records["location"])
    auth = headers(app, records["angler"])

    assert client.put(endpoint, headers=auth).status_code == 200

    response = client.get(endpoint, headers=auth)

    assert response.status_code == 200
    assert response.get_json() == {"following": True}


def test_duplicate_follow_is_idempotent(client, app, records):
    endpoint = url(records["location"])
    auth = headers(app, records["angler"])

    first = client.put(endpoint, headers=auth)
    second = client.put(endpoint, headers=auth)

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.get_json() == {"following": True}

    assert follow_count(app, records["location"]) == 1


def test_user_can_unfollow(client, app, records):
    endpoint = url(records["location"])
    auth = headers(app, records["angler"])

    assert client.put(endpoint, headers=auth).status_code == 200

    response = client.delete(endpoint, headers=auth)

    assert response.status_code == 200
    assert response.get_json() == {"following": False}

    assert follow_count(app, records["location"]) == 0

    status = client.get(endpoint, headers=auth)

    assert status.get_json() == {"following": False}


def test_unfollow_without_following(client, app, records):
    response = client.delete(
        url(records["location"]),
        headers=headers(app, records["angler"]),
    )

    assert response.status_code == 200
    assert response.get_json() == {"following": False}


def test_user_can_follow_again(client, app, records):
    endpoint = url(records["location"])
    auth = headers(app, records["angler"])

    assert client.put(endpoint, headers=auth).status_code == 200
    assert client.delete(endpoint, headers=auth).status_code == 200

    response = client.put(endpoint, headers=auth)

    assert response.status_code == 200
    assert response.get_json() == {"following": True}
    assert follow_count(app, records["location"]) == 1


def test_multiple_users_can_follow_same_location(
    client,
    app,
    records,
):
    endpoint = url(records["location"])

    for user in ["angler", "other"]:
        response = client.put(
            endpoint,
            headers=headers(app, records[user]),
        )

        assert response.status_code == 200

    assert follow_count(app, records["location"]) == 2


def test_user_can_follow_multiple_locations(client, app, records):
    auth = headers(app, records["angler"])

    for location in ["location", "second_location"]:
        response = client.put(
            url(records[location]),
            headers=auth,
        )

        assert response.status_code == 200
        assert follow_count(app, records[location]) == 1


def test_follow_status_is_user_specific(client, app, records):
    endpoint = url(records["location"])

    client.put(
        endpoint,
        headers=headers(app, records["angler"]),
    )

    response = client.get(
        endpoint,
        headers=headers(app, records["other"]),
    )

    assert response.status_code == 200
    assert response.get_json() == {"following": False}


def test_user_cannot_unfollow_another_user(
    client,
    app,
    records,
):
    endpoint = url(records["location"])

    first_auth = headers(app, records["angler"])
    second_auth = headers(app, records["other"])

    assert client.put(endpoint, headers=first_auth).status_code == 200

    response = client.delete(
        endpoint,
        headers=second_auth,
        json={"user_id": records["angler"]},
    )

    assert response.status_code == 200

    status = client.get(endpoint, headers=first_auth)

    assert status.get_json() == {"following": True}
    assert follow_count(app, records["location"]) == 1


def test_cannot_follow_on_behalf_of_another_user(
    client,
    app,
    records,
):
    response = client.put(
        url(records["location"]),
        headers=headers(app, records["angler"]),
        json={"user_id": records["other"]},
    )

    assert response.status_code == 200

    with app.app_context():
        assert db.session.get(
            Follow,
            (records["angler"], records["location"]),
        ) is not None

        assert db.session.get(
            Follow,
            (records["other"], records["location"]),
        ) is None


@pytest.mark.parametrize("method", ["get", "put", "delete"])
def test_authentication_required(client, records, method):
    response = getattr(client, method)(
        url(records["location"])
    )

    assert response.status_code == 401


@pytest.mark.parametrize("method", ["get", "put", "delete"])
def test_invalid_token_rejected(client, records, method):
    response = getattr(client, method)(
        url(records["location"]),
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code in (401, 422)


@pytest.mark.parametrize("method", ["get", "put", "delete"])
@pytest.mark.parametrize(
    "location_id",
    [0, 2_147_483_648, 99999999999999999999],
)
def test_invalid_location_id(
    client,
    app,
    records,
    method,
    location_id,
):
    response = getattr(client, method)(
        url(location_id),
        headers=headers(app, records["angler"]),
    )

    assert response.status_code == 404


@pytest.mark.parametrize("method", ["get", "put", "delete"])
def test_deleted_location_returns_not_found(
    client,
    app,
    records,
    method,
):
    with app.app_context():
        db.session.execute(
            delete(Location).where(
                Location.id == records["location"]
            )
        )
        db.session.commit()

    response = getattr(client, method)(
        url(records["location"]),
        headers=headers(app, records["angler"]),
    )

    assert response.status_code == 404


def test_database_prevents_duplicate_follows(app, records):
    with app.app_context():
        values = {
            "user_id": records["angler"],
            "location_id": records["location"],
        }

        db.session.add(Follow(**values))
        db.session.commit()

        db.session.add(Follow(**values))

        with pytest.raises(IntegrityError):
            db.session.commit()

        db.session.rollback()

    assert follow_count(app, records["location"]) == 1


def test_deleting_user_removes_follows(app, records):
    with app.app_context():
        db.session.add(
            Follow(
                user_id=records["angler"],
                location_id=records["location"],
            )
        )
        db.session.commit()

        db.session.execute(
            delete(User).where(User.id == records["angler"])
        )
        db.session.commit()

    assert follow_count(app, records["location"]) == 0


def test_deleting_location_removes_follows(app, records):
    with app.app_context():
        db.session.add(
            Follow(
                user_id=records["angler"],
                location_id=records["location"],
            )
        )
        db.session.commit()

        db.session.execute(
            delete(Location).where(
                Location.id == records["location"]
            )
        )
        db.session.commit()

    assert follow_count(app, records["location"]) == 0

def run_concurrent_requests(app, requests):
    """Execute HTTP requests concurrently using separate clients."""

    barrier = Barrier(len(requests))

    def execute_request(request_data):
        method, endpoint, auth = request_data

        with app.test_client() as client:
            barrier.wait(timeout=10)

            response = getattr(client, method)(
                endpoint,
                headers=auth,
            )

            return response.status_code, response.get_json()

    with ThreadPoolExecutor(max_workers=len(requests)) as executor:
        futures = [
            executor.submit(execute_request, request_data)
            for request_data in requests
        ]

        return [
            future.result(timeout=30)
            for future in futures
        ]


@pytest.mark.parametrize("request_count", [2, 5, 10])
def test_concurrent_duplicate_follows(
    app,
    records,
    request_count,
):
    endpoint = url(records["location"])
    auth = headers(app, records["angler"])

    requests = [
        ("put", endpoint, auth)
        for _ in range(request_count)
    ]

    results = run_concurrent_requests(app, requests)

    for status_code, body in results:
        assert status_code == 200
        assert body == {"following": True}

    assert follow_count(app, records["location"]) == 1


@pytest.mark.parametrize("request_count", [2, 5, 10])
def test_concurrent_duplicate_unfollows(
    client,
    app,
    records,
    request_count,
):
    endpoint = url(records["location"])
    auth = headers(app, records["angler"])

    response = client.put(endpoint, headers=auth)

    assert response.status_code == 200
    assert follow_count(app, records["location"]) == 1

    requests = [
        ("delete", endpoint, auth)
        for _ in range(request_count)
    ]

    results = run_concurrent_requests(app, requests)

    for status_code, body in results:
        assert status_code == 200
        assert body == {"following": False}

    assert follow_count(app, records["location"]) == 0


def test_concurrent_follows_by_different_users(app, records):
    endpoint = url(records["location"])

    users = ["angler", "other", "author", "admin"]

    requests = [
        ("put", endpoint, headers(app, records[user]))
        for user in users
    ]

    results = run_concurrent_requests(app, requests)

    for status_code, body in results:
        assert status_code == 200
        assert body == {"following": True}

    assert follow_count(app, records["location"]) == 4

    with app.app_context():
        for user in users:
            follow = db.session.get(
                Follow,
                (records[user], records["location"]),
            )

            assert follow is not None


def test_concurrent_follows_on_different_locations(
    app,
    records,
):
    auth = headers(app, records["angler"])

    requests = [
        ("put", url(records["location"]), auth),
        ("put", url(records["second_location"]), auth),
    ]

    results = run_concurrent_requests(app, requests)

    for status_code, body in results:
        assert status_code == 200
        assert body == {"following": True}

    assert follow_count(app, records["location"]) == 1
    assert follow_count(app, records["second_location"]) == 1


def test_concurrent_follow_and_unfollow_different_users(
    client,
    app,
    records,
):
    endpoint = url(records["location"])

    first_auth = headers(app, records["angler"])
    second_auth = headers(app, records["other"])

    response = client.put(endpoint, headers=first_auth)

    assert response.status_code == 200

    requests = [
        ("delete", endpoint, first_auth),
        ("put", endpoint, second_auth),
    ]

    results = run_concurrent_requests(app, requests)

    assert results[0] == (200, {"following": False})
    assert results[1] == (200, {"following": True})

    assert follow_count(app, records["location"]) == 1

    with app.app_context():
        assert db.session.get(
            Follow,
            (records["angler"], records["location"]),
        ) is None

        assert db.session.get(
            Follow,
            (records["other"], records["location"]),
        ) is not None


@pytest.mark.parametrize("initially_following", [True, False])
def test_concurrent_follow_and_unfollow_same_user(
    client,
    app,
    records,
    initially_following,
):
    endpoint = url(records["location"])
    auth = headers(app, records["angler"])

    if initially_following:
        response = client.put(endpoint, headers=auth)
        assert response.status_code == 200

    requests = [
        ("put", endpoint, auth),
        ("delete", endpoint, auth),
    ]

    results = run_concurrent_requests(app, requests)

    assert results[0] == (200, {"following": True})
    assert results[1] == (200, {"following": False})

    count = follow_count(app, records["location"])

    assert count in (0, 1)

    response = client.get(endpoint, headers=auth)

    assert response.status_code == 200
    assert response.get_json() == {
        "following": count == 1
    }

@pytest.fixture
def catch_data():
    return {
        "species": "Šaran",
        "weight_kg": 4.5,
        "length_cm": 62.0,
        "caught_on": date(2026, 1, 15),
    }


@pytest.fixture
def notification_records(app, records):
    yield records

    with app.app_context():
        db.session.rollback()

        db.session.execute(
            delete(Catch).where(
                Catch.location_id.in_(
                    [
                        records["location"],
                        records["second_location"],
                    ]
                )
            )
        )

        db.session.commit()


@pytest.fixture
def emit_notification():
    with patch.object(
        follower_notification_service,
        "emit_to_user",
    ) as emit:
        yield emit


def add_follows(location_id, *user_ids):
    for user_id in user_ids:
        db.session.add(
            Follow(
                user_id=user_id,
                location_id=location_id,
            )
        )

    db.session.commit()


def test_new_catch_notifies_follower(
    app,
    notification_records,
    catch_data,
    emit_notification,
):
    records = notification_records

    with app.app_context():
        add_follows(
            records["location"],
            records["other"],
        )

        catch = catch_service.create(
            records["angler"],
            records["location"],
            catch_data,
        )

        emit_notification.assert_called_once()

        user_id, event, payload = emit_notification.call_args.args

        assert user_id == records["other"]
        assert event == "new_catch"
        assert payload["catch_id"] == catch.id
        assert payload["location_id"] == records["location"]
        assert payload["location_name"] == "Test Dunav"
        assert payload["species"] == "Šaran"
        assert payload["weight_kg"] == 4.5
        assert payload["length_cm"] == 62.0


def test_catch_creator_does_not_receive_notification(
    app,
    notification_records,
    catch_data,
    emit_notification,
):
    records = notification_records

    with app.app_context():
        add_follows(
            records["location"],
            records["angler"],
            records["other"],
        )

        catch_service.create(
            records["angler"],
            records["location"],
            catch_data,
        )

        emit_notification.assert_called_once()

        assert (
            emit_notification.call_args.args[0]
            == records["other"]
        )


def test_no_notification_when_only_creator_follows(
    app,
    notification_records,
    catch_data,
    emit_notification,
):
    records = notification_records

    with app.app_context():
        add_follows(
            records["location"],
            records["angler"],
        )

        catch_service.create(
            records["angler"],
            records["location"],
            catch_data,
        )

        emit_notification.assert_not_called()


def test_new_catch_notifies_all_other_followers(
    app,
    notification_records,
    catch_data,
    emit_notification,
):
    records = notification_records

    with app.app_context():
        add_follows(
            records["location"],
            records["angler"],
            records["other"],
            records["author"],
            records["admin"],
        )

        catch_service.create(
            records["angler"],
            records["location"],
            catch_data,
        )

        assert emit_notification.call_count == 3

        recipients = {
            invocation.args[0]
            for invocation in emit_notification.call_args_list
        }

        assert recipients == {
            records["other"],
            records["author"],
            records["admin"],
        }

        assert records["angler"] not in recipients


def test_no_notification_for_different_location(
    app,
    notification_records,
    catch_data,
    emit_notification,
):
    records = notification_records

    with app.app_context():
        add_follows(
            records["second_location"],
            records["other"],
        )

        catch_service.create(
            records["angler"],
            records["location"],
            catch_data,
        )

        emit_notification.assert_not_called()


def test_no_notification_without_followers(
    app,
    notification_records,
    catch_data,
    emit_notification,
):
    records = notification_records

    with app.app_context():
        catch = catch_service.create(
            records["angler"],
            records["location"],
            catch_data,
        )

        assert catch.id is not None
        emit_notification.assert_not_called()


def test_unfollowed_user_does_not_receive_notification(
    app,
    notification_records,
    catch_data,
    emit_notification,
):
    records = notification_records

    with app.app_context():
        add_follows(
            records["location"],
            records["other"],
        )

        db.session.execute(
            delete(Follow).where(
                Follow.user_id == records["other"],
                Follow.location_id == records["location"],
            )
        )

        db.session.commit()

        catch_service.create(
            records["angler"],
            records["location"],
            catch_data,
        )

        emit_notification.assert_not_called()


def test_missing_catch_sends_no_notification(
    app,
    notification_records,
    emit_notification,
):
    with app.app_context():
        follower_notification_service.notify_followers(-1)

        emit_notification.assert_not_called()


def test_notification_failure_preserves_saved_catch(
    app,
    notification_records,
    catch_data,
    emit_notification,
):
    records = notification_records

    emit_notification.side_effect = RuntimeError(
        "WebSocket unavailable"
    )

    with app.app_context():
        add_follows(
            records["location"],
            records["other"],
        )

        catch = catch_service.create(
            records["angler"],
            records["location"],
            catch_data,
        )

        catch_id = catch.id

        db.session.remove()

        saved_catch = db.session.get(Catch, catch_id)

        assert saved_catch is not None
        assert saved_catch.species == "Šaran"

        emit_notification.assert_called_once()


def test_multiple_catches_generate_separate_notifications(
    app,
    notification_records,
    catch_data,
    emit_notification,
):
    records = notification_records

    with app.app_context():
        add_follows(
            records["location"],
            records["other"],
        )

        first = catch_service.create(
            records["angler"],
            records["location"],
            catch_data,
        )

        second = catch_service.create(
            records["angler"],
            records["location"],
            {**catch_data, "species": "Štuka"},
        )

        assert emit_notification.call_count == 2

        catch_ids = [
            invocation.args[2]["catch_id"]
            for invocation in emit_notification.call_args_list
        ]

        assert catch_ids == [first.id, second.id]


def test_updating_existing_catch_does_not_notify_followers(
    app,
    notification_records,
    catch_data,
    emit_notification,
):
    records = notification_records

    with app.app_context():
        add_follows(
            records["location"],
            records["other"],
        )

        catch = catch_service.create(
            records["angler"],
            records["location"],
            catch_data,
        )

        emit_notification.reset_mock()

        catch_service.update(
            catch.id,
            records["angler"],
            {"weight_kg": 6.0},
        )

        emit_notification.assert_not_called()


def test_deleting_existing_catch_does_not_notify_followers(
    app,
    notification_records,
    catch_data,
    emit_notification,
):
    records = notification_records

    with app.app_context():
        add_follows(
            records["location"],
            records["other"],
        )

        catch = catch_service.create(
            records["angler"],
            records["location"],
            catch_data,
        )

        emit_notification.reset_mock()

        catch_service.delete(
            catch.id,
            records["angler"],
        )

        emit_notification.assert_not_called()
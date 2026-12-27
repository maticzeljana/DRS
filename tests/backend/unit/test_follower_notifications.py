from types import SimpleNamespace
from unittest.mock import MagicMock, call, patch

import pytest
from sqlalchemy.exc import SQLAlchemyError

from backend.services import follower_notification_service as service
from backend.services import catch_service


@pytest.fixture
def dependencies():
    with (
        patch.object(service, "db") as mock_db,
        patch.object(service, "emit_to_user") as emit,
    ):
        connection = (
            mock_db.engine.connect.return_value
            .__enter__.return_value
        )

        yield connection, emit


def make_follower(user_id):
    return SimpleNamespace(
        user_id=user_id,
        location_id=10,
        location_name="Dunav",
        species="Šaran",
        weight_kg=4.5,
        length_cm=62.0,
    )


def test_notifies_single_follower(dependencies):
    connection, emit = dependencies

    connection.execute.return_value.all.return_value = [
        make_follower(1)
    ]

    service.notify_followers(42)

    emit.assert_called_once_with(
        1,
        "new_catch",
        {
            "catch_id": 42,
            "location_id": 10,
            "location_name": "Dunav",
            "species": "Šaran",
            "weight_kg": 4.5,
            "length_cm": 62.0,
            "message": "Novi ulov na lokaciji Dunav: Šaran (4.5 kg).",
        },
    )


@pytest.mark.parametrize("count", [2, 5, 10, 100])
def test_notifies_all_followers(dependencies, count):
    connection, emit = dependencies

    followers = [
        make_follower(user_id)
        for user_id in range(1, count + 1)
    ]

    connection.execute.return_value.all.return_value = followers

    service.notify_followers(42)

    assert emit.call_count == count

    notified_users = {
        invocation.args[0]
        for invocation in emit.call_args_list
    }

    assert notified_users == set(range(1, count + 1))


def test_no_followers_sends_no_notifications(dependencies):
    connection, emit = dependencies

    connection.execute.return_value.all.return_value = []

    service.notify_followers(42)

    emit.assert_not_called()


def test_uses_single_database_query(dependencies):
    connection, emit = dependencies

    connection.execute.return_value.all.return_value = [
        make_follower(i)
        for i in range(1, 51)
    ]

    service.notify_followers(42)

    connection.execute.assert_called_once()
    assert emit.call_count == 50


def test_database_error_does_not_propagate(dependencies):
    connection, emit = dependencies

    connection.execute.side_effect = SQLAlchemyError(
        "Database unavailable"
    )

    with patch.object(service.logger, "exception") as log_error:
        service.notify_followers(42)

    log_error.assert_called_once()
    emit.assert_not_called()


def test_database_connection_failure_is_handled():
    with (
        patch.object(service, "db") as mock_db,
        patch.object(service, "emit_to_user") as emit,
        patch.object(service.logger, "exception") as log_error,
    ):
        mock_db.engine.connect.side_effect = SQLAlchemyError(
            "Connection failed"
        )

        service.notify_followers(42)

        emit.assert_not_called()
        log_error.assert_called_once()


def test_failed_notification_does_not_stop_remaining_followers(
    dependencies,
):
    connection, emit = dependencies

    connection.execute.return_value.all.return_value = [
        make_follower(1),
        make_follower(2),
        make_follower(3),
    ]

    emit.side_effect = [
        None,
        RuntimeError("WebSocket error"),
        None,
    ]

    with patch.object(service.logger, "exception") as log_error:
        service.notify_followers(42)

    assert emit.call_count == 3
    log_error.assert_called_once()

    assert [
        invocation.args[0]
        for invocation in emit.call_args_list
    ] == [1, 2, 3]


def test_all_notification_failures_are_handled(dependencies):
    connection, emit = dependencies

    connection.execute.return_value.all.return_value = [
        make_follower(1),
        make_follower(2),
    ]

    emit.side_effect = RuntimeError("WebSocket unavailable")

    with patch.object(service.logger, "exception") as log_error:
        service.notify_followers(42)

    assert emit.call_count == 2
    assert log_error.call_count == 2


def test_notification_uses_correct_event_name(dependencies):
    connection, emit = dependencies

    connection.execute.return_value.all.return_value = [
        make_follower(1),
        make_follower(2),
    ]

    service.notify_followers(42)

    for invocation in emit.call_args_list:
        assert invocation.args[1] == "new_catch"


def test_notification_supports_serbian_characters(dependencies):
    connection, emit = dependencies

    follower = make_follower(1)
    follower.location_name = "Đerdapsko jezero"
    follower.species = "Štuka"

    connection.execute.return_value.all.return_value = [follower]

    service.notify_followers(42)

    payload = emit.call_args.args[2]

    assert "Đerdapsko jezero" in payload["message"]
    assert "Štuka" in payload["message"]


def test_notification_does_not_expose_private_user_data(
    dependencies,
):
    connection, emit = dependencies

    connection.execute.return_value.all.return_value = [
        make_follower(1)
    ]

    service.notify_followers(42)

    payload = emit.call_args.args[2]

    assert set(payload) == {
        "catch_id",
        "location_id",
        "location_name",
        "species",
        "weight_kg",
        "length_cm",
        "message",
    }


def test_database_connection_closed_before_emitting():
    with (
        patch.object(service, "db") as mock_db,
        patch.object(service, "emit_to_user") as emit,
    ):
        context = mock_db.engine.connect.return_value
        connection = context.__enter__.return_value

        connection.execute.return_value.all.return_value = [
            make_follower(1)
        ]

        def check_connection_closed(*args):
            context.__exit__.assert_called_once()

        emit.side_effect = check_connection_closed

        with patch.object(service.logger, "exception") as log_error:
            service.notify_followers(42)

        emit.assert_called_once()
        log_error.assert_not_called()


def test_create_catch_notifies_after_commit():
    with (
        patch.object(catch_service, "db") as mock_db,
        patch.object(catch_service, "Catch") as mock_catch,
        patch.object(
            catch_service,
            "_location_exists",
            return_value=True,
        ),
        patch.object(catch_service, "notify_followers") as notify,
    ):
        catch = MagicMock()
        catch.id = 42
        mock_catch.return_value = catch

        manager = MagicMock()
        manager.attach_mock(mock_db.session.flush, "flush")
        manager.attach_mock(mock_db.session.commit, "commit")
        manager.attach_mock(notify, "notify")

        result = catch_service.create(
            user_id=1,
            location_id=10,
            data={"species": "Šaran"},
        )

        assert result is catch

        assert manager.mock_calls == [
            call.flush(),
            call.commit(),
            call.notify(42),
        ]


@pytest.mark.parametrize("failure_point", ["flush", "commit"])
def test_failed_catch_creation_does_not_notify(failure_point):
    with (
        patch.object(catch_service, "db") as mock_db,
        patch.object(catch_service, "Catch"),
        patch.object(
            catch_service,
            "_location_exists",
            return_value=True,
        ),
        patch.object(catch_service, "notify_followers") as notify,
    ):
        getattr(
            mock_db.session,
            failure_point,
        ).side_effect = SQLAlchemyError("Database error")

        with pytest.raises(SQLAlchemyError):
            catch_service.create(
                user_id=1,
                location_id=10,
                data={"species": "Šaran"},
            )

        notify.assert_not_called()


def test_missing_location_does_not_notify():
    with (
        patch.object(
            catch_service,
            "_location_exists",
            return_value=False,
        ),
        patch.object(catch_service, "notify_followers") as notify,
        patch.object(catch_service, "db") as mock_db,
    ):
        with pytest.raises(catch_service.LocationNotFound):
            catch_service.create(
                user_id=1,
                location_id=999,
                data={"species": "Šaran"},
            )

        notify.assert_not_called()
        mock_db.session.commit.assert_not_called()


def test_updating_catch_does_not_notify():
    with (
        patch.object(catch_service, "db"),
        patch.object(catch_service, "get_own"),
        patch.object(catch_service, "notify_followers") as notify,
    ):
        catch_service.update(
            42,
            1,
            {"species": "Štuka"},
        )

        notify.assert_not_called()


def test_deleting_catch_does_not_notify():
    with (
        patch.object(catch_service, "db"),
        patch.object(catch_service, "get_own"),
        patch.object(catch_service, "notify_followers") as notify,
    ):
        catch_service.delete(42, 1)

        notify.assert_not_called()
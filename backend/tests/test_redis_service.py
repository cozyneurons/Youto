"""Redis client: bounded socket timeouts and lazy reconnect (COR-7)."""

import time

import pytest
import redis

from app.services import redis_service


class FakeClient:
    def __init__(self, fail=False):
        self.fail = fail
        self.store = {}

    def ping(self):
        if self.fail:
            raise redis.ConnectionError("down")
        return True

    def get(self, key):
        return self.store.get(key)


@pytest.fixture()
def from_url(monkeypatch):
    calls = []
    state = {"fail": False}

    def fake_from_url(url, **kwargs):
        calls.append(kwargs)
        return FakeClient(fail=state["fail"])

    monkeypatch.setattr(redis, "from_url", fake_from_url)
    # Restore the module's real client/state after each test.
    monkeypatch.setattr(redis_service, "_redis", redis_service._redis)
    monkeypatch.setattr(redis_service, "_last_connect_attempt", redis_service._last_connect_attempt)
    return calls, state


def test_client_has_bounded_socket_timeouts(from_url):
    calls, _ = from_url
    redis_service._connect()
    assert calls[-1]["socket_timeout"] == redis_service.SOCKET_TIMEOUT_SECONDS
    assert calls[-1]["socket_connect_timeout"] == redis_service.SOCKET_TIMEOUT_SECONDS
    assert redis_service.SOCKET_TIMEOUT_SECONDS <= 2


def test_reconnects_after_startup_failure_once_interval_passed(from_url):
    calls, state = from_url
    state["fail"] = True
    redis_service._connect()
    assert redis_service.get_client() is None
    assert len(calls) == 1, "no retry inside the reconnect interval"

    state["fail"] = False
    redis_service._last_connect_attempt = (
        time.monotonic() - redis_service.RECONNECT_INTERVAL_SECONDS - 1
    )
    client = redis_service.get_client()
    assert isinstance(client, FakeClient)
    assert len(calls) == 2
    # Cache helpers use the recovered client.
    client.store["k"] = '{"a": 1}'
    assert redis_service.get_cached_curriculum("k") == {"a": 1}


def test_connected_client_is_reused(from_url):
    calls, _ = from_url
    redis_service._connect()
    first = redis_service.get_client()
    assert redis_service.get_client() is first
    assert len(calls) == 1

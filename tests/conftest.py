import socket

import pytest


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Every test runs with networking disabled: any attempt to connect raises."""
    def deny(*a, **k):
        raise RuntimeError("network access attempted during a mock test")
    monkeypatch.setattr(socket.socket, "connect", deny)
    monkeypatch.setattr(socket, "create_connection", deny)
    monkeypatch.delenv("AUDIT_ALLOW_API", raising=False)

from __future__ import annotations

import socket
from typing import Any

import pytest


class NetworkAccessBlocked(BaseException):
    """Raised when a unit test attempts live network access."""


@pytest.fixture(autouse=True)
def block_live_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def blocked(*_args: Any, **_kwargs: Any) -> None:
        raise NetworkAccessBlocked("Live network access is disabled in tests; mock external I/O.")

    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket.socket, "connect_ex", blocked)


@pytest.fixture
def network_access_blocked_error() -> type[NetworkAccessBlocked]:
    return NetworkAccessBlocked

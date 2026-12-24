import logging
import uuid
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from threading import Condition
from typing import Any, Self

log = logging.getLogger(__name__)


class DispatchLifecycle:
    """
    Logs the start and the end of the request a dispatched tool sends to Archicad.

    Scoped to the call itself, so the two timestamps bracket Archicad's work and
    nothing else - not the registry lookup, the argument validation or the
    connection lookup that precede it. Both lines carry the same short request
    id, so a start can be paired with its end when calls overlap.

    A job handle can identify the same dispatch across polling requests.
    """

    def __init__(self, tool_name: str, port: int, job_handle: str | None = None):
        self.tool_name = tool_name
        self.port = port
        self.request_id = job_handle or uuid.uuid4().hex[:8]

    def __enter__(self) -> Self:
        log.info(f"[{self.request_id}] Request start: '{self.tool_name}' on port {self.port}")
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        outcome = "ok" if exc_type is None else f"failed with {exc_type.__name__}"
        log.info(f"[{self.request_id}] Request end: '{self.tool_name}' on port {self.port} - {outcome}")


class ArchicadGate:
    """Keeps other commands of this server away from an Archicad while it answers a read in parts.

    They would have to wait in Archicad's own queue anyway. There, a small command can overtake a large one that is
    still being sent, and change the model between two parts.
    """

    def __init__(self) -> None:
        self._changed = Condition()
        self._running: Counter[int] = Counter()
        self._closed: set[int] = set()

    @contextmanager
    def shared(self, port: int) -> Iterator[None]:
        """For a normal command. Any number of them can be sent at the same time."""
        with self._changed:
            self._changed.wait_for(lambda: port not in self._closed)
            self._running[port] += 1
        try:
            yield
        finally:
            with self._changed:
                self._running[port] -= 1
                self._changed.notify_all()

    @contextmanager
    def alone(self, port: int) -> Iterator[None]:
        """For a read in parts. It lets the commands before it finish, and new ones wait."""
        with self._changed:
            self._changed.wait_for(lambda: port not in self._closed)
            self._closed.add(port)
        try:
            with self._changed:
                self._changed.wait_for(lambda: not self._running[port])
            yield
        finally:
            with self._changed:
                self._closed.discard(port)
                self._changed.notify_all()


archicad_gate = ArchicadGate()

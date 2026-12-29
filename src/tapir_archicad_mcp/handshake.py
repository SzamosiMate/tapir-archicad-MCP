"""Lets Claude Desktop call tools although it mixes two versions of the MCP protocol.

It opens the connection with the `initialize` handshake of the older protocol, but then puts the version key of the
2026-07-28 protocol on its requests. The SDK refuses these: "this connection serves the handshake protocol era".
https://github.com/SzamosiMate/tapir-archicad-MCP/issues/89

Remove this module when the SDK accepts such requests, or when Claude Desktop no longer sends them.
"""

from collections.abc import AsyncIterator
from contextvars import Context
from types import TracebackType
from typing import Any, Self

from mcp.shared.message import SessionMessage
from mcp.types import PROTOCOL_VERSION_META_KEY, JSONRPCRequest


class HandshakeReadStream:
    """Drops the version key from the requests of a connection that was opened with `initialize`.

    Without the key, the SDK serves them in the older protocol, which the client chose. Other connections are unchanged.
    """

    def __init__(self, stream: Any):
        self._stream = stream
        # Unknown until the first request, which decides the protocol of the whole connection for the SDK too.
        self._opened_with_handshake: bool | None = None

    @property
    def last_context(self) -> Context | None:
        """The SDK runs each request in the context it was sent from."""
        return getattr(self._stream, "last_context", None)

    async def receive(self) -> SessionMessage | Exception:
        return self._accept(await self._stream.receive())

    def __aiter__(self) -> AsyncIterator[SessionMessage | Exception]:
        return self

    async def __anext__(self) -> SessionMessage | Exception:
        return self._accept(await self._stream.__anext__())

    def _accept(self, item: SessionMessage | Exception) -> SessionMessage | Exception:
        if isinstance(item, SessionMessage) and isinstance(item.message, JSONRPCRequest):
            request = item.message
            if self._opened_with_handshake is None:
                self._opened_with_handshake = request.method == "initialize"
            meta = (request.params or {}).get("_meta")
            if self._opened_with_handshake and isinstance(meta, dict):
                meta.pop(PROTOCOL_VERSION_META_KEY, None)
        return item

    async def aclose(self) -> None:
        await self._stream.aclose()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self, exc_type: type[BaseException] | None, exc: BaseException | None, traceback: TracebackType | None
    ) -> None:
        await self.aclose()

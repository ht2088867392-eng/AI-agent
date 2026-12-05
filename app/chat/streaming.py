"""SSE transport with heartbeats and cancellation-safe generator cleanup."""
from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import suppress

import anyio

from app.chat.schemas import ChatStreamEvent


async def event_stream(
    events: AsyncIterator[ChatStreamEvent],
    *,
    heartbeat_seconds: float = 15,
) -> AsyncIterator[str]:
    pending = None
    try:
        while True:
            if pending is None:
                pending = asyncio.create_task(anext(events))
            ready, _ = await asyncio.wait({pending}, timeout=heartbeat_seconds)
            if not ready:
                yield ": keep-alive\n\n"
                continue
            try:
                event = pending.result()
            except StopAsyncIteration:
                return
            finally:
                pending = None
            yield f"data: {event.model_dump_json(exclude_none=True)}\n\n"
    finally:
        # Client disconnects must not leave an orphan next-event task running.
        with anyio.CancelScope(shield=True):
            if pending is not None:
                pending.cancel()
                with suppress(asyncio.CancelledError):
                    await pending
            await events.aclose()

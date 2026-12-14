"""Supervise application workers without retrying cancelled tasks or individual actions."""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from .logging_config import get_logger

logger = get_logger(__name__)
_RETRY_DELAYS = (1, 5, 30)


@dataclass
class Worker:
    name: str
    start: Callable[[], Awaitable[None]]
    once: bool = False
    state: str = "starting"
    retries: int = 0
    last_error: str | None = None

    async def run(self) -> None:
        try:
            while True:
                self.state = "running"
                try:
                    await self.start()
                    if self.once:
                        self.state = "finished"
                        return
                    self.last_error = "UnexpectedExit"
                except Exception as exc:
                    self.last_error = type(exc).__name__

                if self.retries >= len(_RETRY_DELAYS):
                    self.state = "failed"
                    logger.error(
                        "Worker %s exhausted retries (%s)", self.name, self.last_error
                    )
                    return
                delay = _RETRY_DELAYS[self.retries]
                self.retries += 1
                self.state = "retrying"
                logger.warning(
                    "Worker %s stopped (%s), retry %d in %ds",
                    self.name,
                    self.last_error,
                    self.retries,
                    delay,
                )
                await asyncio.sleep(delay)
        except asyncio.CancelledError:
            self.state = "cancelled"
            raise

from __future__ import annotations

from contextlib import contextmanager

from rich.console import Console
from rich.status import Status


@contextmanager
def progress_status(console: Console, message: str):
    with console.status(message) as status:
        yield status

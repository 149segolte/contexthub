from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from filelock import FileLock, Timeout


class ContextHubLockError(RuntimeError):
    """Raised when a project-level mutation lock cannot be acquired."""


@contextmanager
def project_index_lock(lock_dir: Path, timeout: float = 0, blocking: bool = False) -> Iterator[None]:
    lock_path = lock_dir / "index.lock"
    lock = FileLock(str(lock_path), timeout=timeout if blocking else 0)
    try:
        lock.acquire()
    except Timeout as exc:
        raise ContextHubLockError(
            f"Project index is busy. Lock file: {lock_path}"
        ) from exc
    try:
        yield
    finally:
        lock.release()

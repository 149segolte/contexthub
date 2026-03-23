from __future__ import annotations

from contexthub.models import utc_now


def get_generation(metadata_repo) -> int:
    return metadata_repo.get_app_state_int("index_generation", default=1)


def bump_generation(metadata_repo) -> int:
    next_generation = get_generation(metadata_repo) + 1
    metadata_repo.set_app_state(
        "index_generation", str(next_generation), utc_now())
    return next_generation

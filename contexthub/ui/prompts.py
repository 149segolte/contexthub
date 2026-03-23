from __future__ import annotations

import questionary


def choose_dependencies(candidates: list[dict]) -> list[dict]:
    if not candidates:
        return []
    choices = [
        questionary.Choice(
            title=f"{item['package_name']}@{item.get('declared_version') or 'unknown'} [{item['ecosystem']}]",
            value=item,
        )
        for item in candidates
    ]
    return questionary.checkbox("Select dependencies to index", choices=choices).ask() or []


def choose_dependency_source_strategy(dependency: dict) -> str | None:
    package_name = dependency["package_name"]
    declared_version = dependency.get("declared_version") or "unknown"
    return questionary.text(
        f"Source URL or git repo for {package_name}@{declared_version} (leave blank to skip)",
        default=f"https://www.npmjs.com/package/{package_name}",
    ).ask()

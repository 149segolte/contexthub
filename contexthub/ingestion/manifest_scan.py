from __future__ import annotations

import json
from pathlib import Path


def scan_manifests(project_root: Path) -> list[dict]:
    dependencies: list[dict] = []
    package_json = project_root / "package.json"
    if package_json.exists():
        payload = json.loads(package_json.read_text(encoding="utf-8"))
        for dependency_type, packages in (
            ("prod", payload.get("dependencies", {})),
            ("dev", payload.get("devDependencies", {})),
        ):
            for name, version in packages.items():
                dependencies.append(
                    {
                        "package_name": name,
                        "declared_version": version,
                        "ecosystem": "npm",
                        "dependency_type": dependency_type,
                        "manifest_path": "package.json",
                    }
                )
    requirements = project_root / "requirements.txt"
    if requirements.exists():
        for raw_line in requirements.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            package_name, _, version = line.partition("==")
            dependencies.append(
                {
                    "package_name": package_name.strip(),
                    "declared_version": version.strip() or None,
                    "ecosystem": "python",
                    "dependency_type": "prod",
                    "manifest_path": "requirements.txt",
                }
            )
    return dependencies

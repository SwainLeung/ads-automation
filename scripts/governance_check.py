"""Deterministic local bridge check for the Ads Automation governance contract."""
from __future__ import annotations

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ("AGENTS.md", "AGENT.md", "README.md", "CHANGELOG.md", "CHECKLIST.md", "VERSIONING.md", "WORKFLOW.md", "governance/ssot-manifest.json", "governance/SSOT.md", "src/ads_automation/main.py", "scripts/export_dashboard.py")
IGNORE_REQUIRED = (".agent-manager/", ".governance/", "input/", "output/")


def main() -> int:
    errors, warnings = [], []
    for item in REQUIRED:
        if not (ROOT / item).is_file():
            errors.append(f"missing required contract: {item}")
    manifest_path = ROOT / "governance" / "ssot-manifest.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"invalid SSOT manifest: {exc}")
        manifest = {}
    for key in ("schema_version", "project_id", "canonical_sources", "project_authority", "runtime_boundaries", "central_registration"):
        if key not in manifest:
            errors.append(f"SSOT manifest missing {key}")
    for label, value in manifest.get("canonical_sources", {}).items():
        if not Path(value).is_file():
            warnings.append(f"canonical source unavailable: {label} -> {value}")
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8") if (ROOT / ".gitignore").exists() else ""
    for item in IGNORE_REQUIRED:
        if item not in ignored:
            errors.append(f".gitignore must include {item}")
    settings = ROOT / "config" / "settings.json"
    if settings.exists() and '"mode": "LIVE"' in settings.read_text(encoding="utf-8"):
        errors.append("LIVE mode is prohibited without a separately reviewed executor")
    print(json.dumps({"project": manifest.get("project_id", "unknown"), "status": "fail" if errors else "pass", "errors": errors, "warnings": warnings, "central_registration": manifest.get("central_registration", {}).get("status", "unknown")}, ensure_ascii=False, indent=2))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())

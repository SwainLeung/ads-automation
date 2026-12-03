# -*- coding: utf-8 -*-
"""Spec Kit 风格 SDD 产物自检（不依赖 specify CLI）。"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FEATURE_FILES = ["spec.md", "plan.md", "tasks.md", "checklists/requirements.md"]


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []
    checks = 0

    def check(condition: bool, message: str, *, warn: bool = False) -> None:
        nonlocal checks
        checks += 1
        if condition:
            return
        (warnings if warn else errors).append(message)

    constitution = ROOT / ".specify" / "memory" / "constitution.md"
    check(constitution.is_file(), "缺少 .specify/memory/constitution.md")
    if constitution.is_file():
        text = constitution.read_text(encoding="utf-8")
        check(bool(re.search(r"^Version:\s*\d+\.\d+\.\d+", text, re.M)), "constitution 缺少 Version")
        check("Ratified:" in text, "constitution 缺少 Ratified")
        check("Core Principles" in text, "constitution 缺少 Core Principles")

    features = sorted(p for p in (ROOT / "specs").glob("*") if p.is_dir()) if (ROOT / "specs").is_dir() else []
    check(bool(features), "specs/ 下没有 feature")
    for feature in features:
        tag = feature.name
        for rel in FEATURE_FILES:
            check((feature / rel).is_file(), f"{tag}: 缺少 {rel}")
        spec_path = feature / "spec.md"
        if not spec_path.is_file():
            continue
        spec = spec_path.read_text(encoding="utf-8")
        check("NEEDS CLARIFICATION" not in spec, f"{tag}: spec 仍有 NEEDS CLARIFICATION")
        check("Acceptance" in spec or "验收" in spec, f"{tag}: spec 缺少验收场景")
        check(bool(re.findall(r"FR-\d{3}", spec)), f"{tag}: spec 缺少 FR 编号")
        check("User Story" in spec or "用户故事" in spec, f"{tag}: spec 缺少用户故事")

        plan_path = feature / "plan.md"
        if plan_path.is_file():
            plan = plan_path.read_text(encoding="utf-8")
            check("Constitution Check" in plan, f"{tag}: plan 缺少 Constitution Check")
            check(len(plan.strip()) > 200, f"{tag}: plan 内容过短")

        tasks_path = feature / "tasks.md"
        if tasks_path.is_file():
            tasks = tasks_path.read_text(encoding="utf-8")
            ids = re.findall(r"- \[[ xX]\] (T\d{3})", tasks)
            check(len(ids) >= 5, f"{tag}: tasks 少于 5 项")
            check(len(ids) == len(set(ids)), f"{tag}: tasks 编号重复")
            unchecked = len(re.findall(r"- \[ \]", tasks))
            check(unchecked == 0, f"{tag}: 仍有 {unchecked} 个未完成任务", warn=True)
            check("FR-001" in tasks, f"{tag}: tasks 未映射 FR-001")

        checklist = feature / "checklists" / "requirements.md"
        if checklist.is_file():
            text = checklist.read_text(encoding="utf-8")
            check("[ ]" not in text, f"{tag}: requirements checklist 仍有未勾选项")

    print(json.dumps({"checks": checks, "features": len(features), "errors": errors, "warnings": warnings}, ensure_ascii=False, indent=2))
    if errors:
        print(f"FAIL: {len(errors)} error(s), {len(warnings)} warning(s)", file=sys.stderr)
        return 1
    print(f"PASS: {checks} checks, features={len(features)}, warnings={len(warnings)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

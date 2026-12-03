# -*- coding: utf-8 -*-
"""Ads automation 方法栈自检：产物、分级、BDD 映射、TDD 哈希、trace 覆盖。"""

from __future__ import annotations

import ast
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ["manifest.json", "spec.json", "ddd.json", "tasks.json", "trace.json", "evidence/tdd.json"]


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path: Path) -> str:
    # Normalize line endings so Windows CRLF and Linux LF produce the same evidence hash.
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def test_index() -> tuple[set[str], dict[str, str]]:
    names: set[str] = set()
    hashes: dict[str, str] = {}
    for path in sorted((ROOT / "tests").glob("test_*.py")):
        hashes[path.name] = sha(path)
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                names.add(node.name)
    return names, hashes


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

    status_path = ROOT / "STATUS.json"
    check(status_path.is_file(), "缺少 STATUS.json")
    if status_path.is_file():
        status = load(status_path)
        for key in ("schema_version", "project_id", "status", "generated_at", "freshness_ttl_hours"):
            check(key in status, f"STATUS 缺少字段 {key}")
        try:
            age = (datetime.now(timezone.utc) - parse_time(status["generated_at"])).total_seconds() / 3600
            check(age <= float(status.get("freshness_ttl_hours", 24)), f"STATUS 已过期 {age:.1f}h", warn=True)
        except (KeyError, ValueError) as exc:
            errors.append(f"STATUS 时间解析失败: {exc}")

    names, hashes = test_index()
    check(bool(names), "未发现 tests/test_*.py")

    packages = sorted(p for p in (ROOT / "governance" / "changes").glob("*") if (p / "manifest.json").is_file())
    check(bool(packages), "governance/changes 下没有变更包")
    for pkg in packages:
        tag = pkg.name
        for rel in REQUIRED:
            check((pkg / rel).is_file(), f"{tag}: 缺少 {rel}")
        feature_files = sorted((pkg / "features").glob("*.feature"))
        check(bool(feature_files), f"{tag}: 缺少 features/*.feature")

        if not (pkg / "manifest.json").is_file() or not (pkg / "spec.json").is_file():
            continue
        manifest, spec = load(pkg / "manifest.json"), load(pkg / "spec.json")
        tier = manifest.get("declared_tier")
        check(tier in {"T0", "T1", "T2"}, f"{tag}: declared_tier 非法 {tier!r}")
        level = spec.get("level", "L1")
        if tier in {"T1", "T2"}:
            check(level in {"L2", "L3"}, f"{tag}: {tier} 需要 L2+，当前 {level}")
        if tier == "T2":
            check((pkg / "oracle").is_dir(), f"{tag}: T2 缺少 oracle/")
            check((pkg / "mutants.json").is_file(), f"{tag}: T2 缺少 mutants.json")

        req_ids = {r.get("id") for r in spec.get("requirements", []) if r.get("id")}
        check(bool(req_ids), f"{tag}: spec 没有 REQ")

        mapped: set[str] = set()
        for feature in feature_files:
            text = feature.read_text(encoding="utf-8")
            check("@req:" in text, f"{tag}: {feature.name} 缺少 @req")
            for line in text.splitlines():
                if "@test:" in line:
                    name = line.split("@test:", 1)[1].split()[0].strip()
                    mapped.add(name)
                    check(name in names, f"{tag}: @test {name} 不存在")
        check(bool(mapped), f"{tag}: 没有 @test 映射")

        tdd_path = pkg / "evidence" / "tdd.json"
        if tdd_path.is_file():
            tdd = load(tdd_path)
            entries = tdd.get("entries") or []
            check(bool(entries), f"{tag}: tdd.json 没有 entries")
            for entry in entries:
                test = entry.get("test", "")
                check(test in names, f"{tag}: tdd 测试 {test} 不存在")
                red, green = entry.get("red") or {}, entry.get("green") or {}
                check(red.get("exit_code") == 1, f"{tag}: {test} RED 退出码应为 1")
                check(green.get("exit_code") == 0, f"{tag}: {test} GREEN 退出码应为 0")
                check(red.get("test_sha256") == green.get("test_sha256"), f"{tag}: {test} 红绿哈希不一致")
                check(red.get("test_sha256") in hashes.values(), f"{tag}: {test} 测试哈希与当前测试文件不一致")
                try:
                    check(parse_time(red["at"]) < parse_time(green["at"]), f"{tag}: {test} RED 必须早于 GREEN")
                except (KeyError, ValueError):
                    errors.append(f"{tag}: {test} 时间缺失或格式错误")

        if (pkg / "trace.json").is_file():
            trace = load(pkg / "trace.json")
            covered = {link.get("req") for link in trace.get("links", [])}
            missing = req_ids - covered
            check(not missing, f"{tag}: trace 未覆盖 REQ {sorted(missing)}")
            for link in trace.get("links", []):
                for file_name in link.get("files", []):
                    check((ROOT / file_name).is_file(), f"{tag}: trace 文件不存在 {file_name}")

    print(json.dumps({"checks": checks, "packages": len(packages), "errors": errors, "warnings": warnings}, ensure_ascii=False, indent=2))
    if errors:
        print(f"FAIL: {len(errors)} error(s), {len(warnings)} warning(s)", file=sys.stderr)
        return 1
    print(f"PASS: {checks} checks, packages={len(packages)}, warnings={len(warnings)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

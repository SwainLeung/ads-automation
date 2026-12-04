# -*- coding: utf-8 -*-
"""执行 Gherkin 场景：每个 @test 标签绑定一个 unittest 测试。

不是 step-level DSL；场景通过 = 绑定的测试通过。用于让 BDD 进入 CI。
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import io
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEST_TAG = re.compile(r"@test:([A-Za-z_][A-Za-z0-9_]*)")
REQ_TAG = re.compile(r"@req:([A-Za-z0-9_-]+)")
SCENARIO = re.compile(r"^\s*(场景|Scenario)\s*:\s*(.+)$", re.I)
FEATURE = re.compile(r"^\s*(功能|Feature)\s*:\s*(.+)$", re.I)


def parse_features(root: Path) -> list[dict]:
    scenarios: list[dict] = []
    for path in sorted(root.rglob("*.feature")):
        if any(part in {".git", "node_modules", "__pycache__", ".venv", "templates"} for part in path.parts):
            continue
        feature_name = ""
        pending_tags: list[str] = []
        current: dict | None = None
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            stripped = line.strip()
            if FEATURE.match(line):
                feature_name = FEATURE.match(line).group(2).strip()  # type: ignore[union-attr]
                continue
            if stripped.startswith("@"):
                pending_tags = stripped.split()
                continue
            match = SCENARIO.match(line)
            if match:
                tests = []
                reqs = []
                for tag in pending_tags:
                    tests.extend(TEST_TAG.findall(tag))
                    reqs.extend(REQ_TAG.findall(tag))
                current = {
                    "feature": feature_name,
                    "scenario": match.group(2).strip(),
                    "file": str(path.relative_to(root)).replace("\\", "/"),
                    "req": reqs[0] if reqs else "",
                    "test": tests[0] if tests else "",
                }
                scenarios.append(current)
                pending_tags = []
                continue
            if current is not None and stripped and not stripped.startswith("#"):
                current.setdefault("steps", 0)
                current["steps"] += 1
    return scenarios


def discover_tests(root: Path) -> unittest.TestSuite:
    start = root / "tests"
    if not start.is_dir():
        start = root
    suite = unittest.TestSuite()
    for path in sorted(start.glob("test_*.py")):
        module_name = f"_bdd_{path.stem}_{hashlib.sha1(str(path).encode()).hexdigest()[:8]}"
        spec = importlib.util.spec_from_file_location(module_name, path)
        if spec is None or spec.loader is None:
            continue
        module = importlib.util.module_from_spec(spec)
        sys.path.insert(0, str(root))
        try:
            spec.loader.exec_module(module)
        finally:
            sys.path.pop(0)
        suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(module))
    return suite


def find_test(suite: unittest.TestSuite, name: str) -> unittest.TestCase | None:
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            found = find_test(item, name)
            if found is not None:
                return found
        elif item._testMethodName == name:
            return item  # type: ignore[return-value]
    return None


def run(root: Path) -> dict:
    root = root.resolve()
    scenarios = parse_features(root)
    suite = discover_tests(root)
    results = []
    for scenario in scenarios:
        test_name = scenario["test"]
        if not test_name:
            results.append({**scenario, "status": "missing_tag"})
            continue
        case = find_test(suite, test_name)
        if case is None:
            results.append({**scenario, "status": "missing_test"})
            continue
        stream = io.StringIO()
        result = unittest.TextTestRunner(stream=stream, verbosity=0).run(case)
        ok = result.wasSuccessful()
        results.append({**scenario, "status": "passed" if ok else "failed", "detail": stream.getvalue().strip().splitlines()[-1] if stream.getvalue().strip() else ""})
    summary = {
        "total": len(results),
        "passed": sum(1 for r in results if r["status"] == "passed"),
        "failed": sum(1 for r in results if r["status"] == "failed"),
        "missing": sum(1 for r in results if r["status"].startswith("missing")),
    }
    return {"root": str(root), "scenarios": results, "summary": summary}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Gherkin scenarios bound to unittest tests.")
    parser.add_argument("--root", default=".")
    args = parser.parse_args(argv)
    report = run(Path(args.root))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["summary"]["failed"] == 0 and report["summary"]["missing"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

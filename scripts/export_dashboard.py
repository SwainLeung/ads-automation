"""Create a standalone HTML decision dashboard from one Ads Automation run."""
from __future__ import annotations

import argparse
import html
import json
from datetime import datetime, timezone
from pathlib import Path


def newest_run(output_root: Path) -> Path:
    candidates = [p for p in output_root.iterdir() if p.is_dir() and (p / "actions.json").exists()]
    if not candidates:
        raise FileNotFoundError("No run containing actions.json was found under output/.")
    return max(candidates, key=lambda p: p.name)


def build_payload(run_dir: Path) -> dict:
    actions_path = run_dir / "actions.json"
    validation_path = run_dir / "validation.json"
    report_path = run_dir / "daily_report.md"
    actions = json.loads(actions_path.read_text(encoding="utf-8"))
    validation = json.loads(validation_path.read_text(encoding="utf-8")) if validation_path.exists() else {}
    by_rule, by_status, by_priority = {}, {}, {}
    for item in actions:
        for bucket, value in ((by_rule, item.get("rule_id", "UNKNOWN")), (by_status, item.get("status", "UNKNOWN")), (by_priority, item.get("priority", "UNKNOWN"))):
            bucket[value] = bucket.get(value, 0) + 1
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "run": run_dir.name,
        "validation": validation,
        "summary": {"total": len(actions), "by_rule": by_rule, "by_status": by_status, "by_priority": by_priority},
        "actions": actions,
        "daily_report": report_path.read_text(encoding="utf-8") if report_path.exists() else "",
        "operation_plan": operation_plan(actions),
    }


def operation_plan(actions: list[dict]) -> dict:
    """Return the only allowed review/execution sequence; it never executes actions."""
    rank = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
    ready = [a for a in actions if a.get("status") not in {"REJECTED", "PENDING_APPROVAL"}]
    ready.sort(key=lambda a: (rank.get(a.get("priority"), 9), a.get("rule_id", ""), a.get("action_id", "")))
    stages = [{"order": 0, "kind": "PRECHECK", "title": "数据门禁", "gate": "确认数据窗口截至 T-7、validation.json 无阻断告警且库存快照不超过 3 天。", "actions": []}]
    for priority, title, gate in (
        ("P0", "库存熔断", "先处理断货 / 低库存。完成前不得执行任何放量动作。"),
        ("P1", "效率止损", "核实搜索词、CVR 与出价证据；同一实体每日操作数受护栏限制。"),
        ("P2", "放量与结构优化", "仅在 P0/P1 无冲突后处理预算、广告位和健康检查。"),
    ):
        stages.append({"order": len(stages), "kind": priority, "title": title, "gate": gate, "actions": [a for a in ready if a.get("priority") == priority]})
    stages.append({"order": len(stages), "kind": "APPROVAL", "title": "人工审批队列", "gate": "新建组、拓词、捡漏、品牌词或其他待审批项必须获运营批准后，才可交给外部执行器。", "actions": [a for a in actions if a.get("status") == "PENDING_APPROVAL"]})
    stages.append({"order": len(stages), "kind": "BLOCKED", "title": "阻止执行", "gate": "被护栏拒绝的项仅保留审计记录；先修复触发护栏的原因。", "actions": [a for a in actions if a.get("status") == "REJECTED"]})
    return {"policy": "PRECHECK → P0 → P1 → P2 → APPROVAL; BLOCKED never executes", "stages": stages}


def render(template: Path, payload: dict) -> str:
    content = template.read_text(encoding="utf-8")
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    if "/*__DASHBOARD_DATA__*/" not in content:
        raise ValueError("Dashboard template marker is missing.")
    return content.replace("/*__DASHBOARD_DATA__*/", data)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", help="Run folder containing actions.json; defaults to newest output run.")
    parser.add_argument("--empty", action="store_true", help="Create an empty-state dashboard without a completed run.")
    parser.add_argument("--output-root", default="output")
    parser.add_argument("--template", default="web/agent_decision_center.html")
    parser.add_argument("--destination", help="Output HTML path; defaults to <run>/agent_decision_center.html")
    args = parser.parse_args()
    run_dir = None if args.empty else (Path(args.run) if args.run else newest_run(Path(args.output_root)))
    payload = {"generated_at": datetime.now(timezone.utc).isoformat(), "run": "未加载运行数据", "validation": {"alerts": ["尚未导入广告报表；请先执行 scripts/run_daily.ps1。"]}, "summary": {"total": 0, "by_rule": {}, "by_status": {}, "by_priority": {}}, "actions": [], "daily_report": "", "operation_plan": operation_plan([])} if args.empty else build_payload(run_dir)
    destination = Path(args.destination) if args.destination else (run_dir / "agent_decision_center.html" if run_dir else Path("agent_decision_center.html"))
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(render(Path(args.template), payload), encoding="utf-8")
    (destination.with_suffix(".json")).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"html": str(destination), "data": str(destination.with_suffix('.json')), "actions": payload["summary"]["total"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()

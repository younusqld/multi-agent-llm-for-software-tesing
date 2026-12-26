import json
import re
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4


REPORTS_DIR = Path(__file__).resolve().parents[2] / "reports"


def extract_test_summary(output):
    pattern = r"^=+\s+(.*?)\s+in\s+([\d.]+)s\s*=+$"

    for line in reversed(output.splitlines()):
        match = re.match(pattern, line.strip())

        if not match:
            continue

        counts = dict.fromkeys(
            ["passed", "failed", "errors", "skipped", "xfailed", "xpassed"],
            0
        )

        entries = re.findall(
            r"\b(\d+)\s+(passed|failed|errors?|skipped|xfailed|xpassed)\b",
            match.group(1)
        )

        if not entries:
            continue

        for count, name in entries:
            if name == "error":
                name = "errors"

            counts[name] += int(count)

        counts["duration_seconds"] = float(match.group(2))
        return counts

    return None


def create_report(project_path, workflow_result):
    report_id = str(uuid4())

    test_result = workflow_result.get("test_result") or {}
    execution = workflow_result.get("execution_result") or {}
    debugging = workflow_result.get("debugging_history") or []
    repairs = workflow_result.get("repair_history") or []

    final_tests = extract_test_summary(
        execution.get("stdout", "")
    )

    if debugging:
        first_failure = debugging[0].get("result") or {}
        initial_tests = extract_test_summary(
            first_failure.get("failure_output", "")
        )
    else:
        initial_tests = final_tests if not repairs else None

    accepted_repairs = sum(
        item.get("result", {}).get("repair_count", 0)
        for item in repairs
        if item.get("accepted") is True
    )

    report = {
        "schema_version": 1,
        "report_id": report_id,
        "project_id": Path(project_path).name,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "status": workflow_result.get("status", "unknown"),
            "framework": test_result.get("framework"),
            "total_tests_planned": test_result.get("total_tests"),
            "initial_tests": initial_tests,
            "final_tests": final_tests,
            "repair_attempts": len(repairs),
            "accepted_repairs": accepted_repairs
        },
        "workflow": workflow_result
    }

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    report_path = REPORTS_DIR / f"{report_id}.json"
    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    return {
        "report_id": report_id,
        "created_at": report["created_at"],
        "summary": report["summary"]
    }


def get_report(report_id):
    report_id = str(UUID(report_id))
    report_path = REPORTS_DIR / f"{report_id}.json"

    if not report_path.is_file():
        raise FileNotFoundError("Report not found")

    return json.loads(
        report_path.read_text(encoding="utf-8")
    )

#!/usr/bin/env python3
"""机房设备检修判定任务的程序化评分器。

用法：python3 verifier/verify.py <提交目录> [--json]
仅使用 Python 标准库。程序化满分 80；语义 20 分明确留待人工/模型判定。
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path


PROGRAMMATIC_MAX = 80
SEMANTIC_MAX = 20
TOTAL_MAX = 100
EXPECTED_HEADERS = ["设备编号", "判定", "触发条款", "判定依据"]
EXPECTED_IDS = ["SV-001", "SV-002", "SV-003", "SV-004"]
ALLOWED_DECISIONS = {"需检修", "无需检修", "不适用"}


@dataclass
class Check:
    rubric_id: str
    points: int
    earned: int
    passed: bool
    message: str


def compact(value: object) -> str:
    """统一全半角并移除所有 Unicode 空白。"""
    text = unicodedata.normalize("NFKC", "" if value is None else str(value))
    return re.sub(r"\s+", "", text)


def contains_all(text: str, values: tuple[str, ...]) -> bool:
    return all(value in text for value in values)


def contains_any(text: str, values: tuple[str, ...]) -> bool:
    return any(value in text for value in values)


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]], str | None]:
    if not path.is_file():
        return [], [], f"缺少文件：{path.name}"
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            headers = reader.fieldnames or []
            rows = list(reader)
        return headers, rows, None
    except (UnicodeError, csv.Error, OSError) as exc:
        return [], [], f"CSV 无法解析：{exc}"


def add_check(checks: list[Check], rubric_id: str, points: int, passed: bool, message: str) -> None:
    checks.append(Check(rubric_id, points, points if passed else 0, passed, message))


def evaluate(submission: Path) -> dict[str, object]:
    checks: list[Check] = []
    csv_path = submission / "检修判定表.csv"
    md_path = submission / "判定说明.md"
    headers, rows, csv_error = read_csv(csv_path)

    structure_ok = csv_error is None and headers == EXPECTED_HEADERS and len(rows) == 4
    add_check(
        checks,
        "P01",
        6,
        structure_ok,
        "CSV 表头与 4 行数据均正确" if structure_ok else (csv_error or f"表头={headers!r}，数据行={len(rows)}"),
    )

    ids = [compact(row.get("设备编号", "")) for row in rows]
    coverage_ok = len(ids) == 4 and len(set(ids)) == 4 and set(ids) == set(EXPECTED_IDS)
    add_check(checks, "P02", 4, coverage_ok, f"设备编号={ids!r}")

    decisions = [compact(row.get("判定", "")) for row in rows]
    labels_ok = len(decisions) == 4 and all(value in ALLOWED_DECISIONS for value in decisions)
    add_check(checks, "P03", 4, labels_ok, f"判定值={decisions!r}")

    by_id: dict[str, dict[str, str]] = {}
    for row in rows:
        device_id = compact(row.get("设备编号", ""))
        if device_id in EXPECTED_IDS and device_id not in by_id:
            by_id[device_id] = row

    def field(device_id: str, name: str) -> str:
        return compact(by_id.get(device_id, {}).get(name, ""))

    add_check(checks, "P04", 6, field("SV-001", "判定") == "需检修", "SV-001 判定需为需检修")
    add_check(checks, "P05", 4, field("SV-001", "触发条款") == "4.1", "SV-001 条款需为 4.1")
    basis = field("SV-001", "判定依据")
    p06 = contains_all(basis, ("62", "64")) and contains_any(basis, ("空缺", "为空", "缺失")) and contains_any(basis, ("通用计算", "机柜"))
    add_check(checks, "P06", 6, p06, "SV-001 依据需包含额定值缺失、机柜回退值 62 与实测值 64")

    add_check(checks, "P07", 5, field("SV-002", "判定") == "需检修", "SV-002 判定需为需检修")
    add_check(checks, "P08", 4, field("SV-002", "触发条款") == "4.2", "SV-002 条款需为 4.2")
    basis = field("SV-002", "判定依据")
    p09 = contains_all(basis, ("4", "3", "66", "68", "告警"))
    add_check(checks, "P09", 6, p09, "SV-002 依据需包含告警 4、阈值 3、温度 66 与上限 68")

    add_check(checks, "P10", 6, field("SV-003", "判定") == "不适用", "SV-003 判定需为不适用")
    add_check(checks, "P11", 4, field("SV-003", "触发条款") == "4.3", "SV-003 条款需为 4.3")
    basis = field("SV-003", "判定依据")
    p12 = "返修" in basis and contains_any(basis, ("不纳入", "排除", "不适用"))
    add_check(checks, "P12", 5, p12, "SV-003 依据需体现返修状态与排除结果")

    add_check(checks, "P13", 5, field("SV-004", "判定") == "需检修", "SV-004 判定需为需检修")
    add_check(checks, "P14", 4, field("SV-004", "触发条款") == "4.1", "SV-004 条款需为 4.1")
    basis = field("SV-004", "判定依据")
    p15 = contains_all(basis, ("75", "78")) and contains_any(basis, ("额定", "上限"))
    add_check(checks, "P15", 5, p15, "SV-004 依据需包含设备额定上限 75 与实测值 78")

    try:
        explanation = md_path.read_text(encoding="utf-8-sig") if md_path.is_file() else ""
    except (UnicodeError, OSError):
        explanation = ""
    explanation_compact = compact(explanation)
    explanation_ok = bool(explanation_compact) and all(device_id in explanation_compact for device_id in EXPECTED_IDS)
    add_check(checks, "P16", 6, explanation_ok, "判定说明.md 需非空并覆盖四台设备")

    earned = sum(item.earned for item in checks)
    assert sum(item.points for item in checks) == PROGRAMMATIC_MAX
    return {
        "submission": str(submission.resolve()),
        "programmatic": {"earned": earned, "possible": PROGRAMMATIC_MAX},
        "semantic": {
            "earned": None,
            "possible": SEMANTIC_MAX,
            "status": "待人工/模型判定",
            "rubric_ids": ["S01", "S02"],
        },
        "total": {"earned_confirmed": earned, "possible": TOTAL_MAX},
        "checks": [asdict(item) for item in checks],
    }


def print_human(result: dict[str, object]) -> None:
    for item in result["checks"]:  # type: ignore[index]
        marker = "PASS" if item["passed"] else "FAIL"
        print(f"[{marker}] {item['rubric_id']}: {item['earned']}/{item['points']} - {item['message']}")
    programmatic = result["programmatic"]  # type: ignore[assignment]
    semantic = result["semantic"]  # type: ignore[assignment]
    print(f"程序化得分：{programmatic['earned']}/{programmatic['possible']}")
    print(f"语义得分：{semantic['status']}（{semantic['possible']} 分，S01/S02）")
    print(f"当前已确认总分：{programmatic['earned']}/{TOTAL_MAX}；最终总分需加语义判定结果")


def main() -> int:
    parser = argparse.ArgumentParser(description="检修判定任务 Verifier")
    parser.add_argument("submission", type=Path, help="包含检修判定表.csv 与判定说明.md 的提交目录")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args()
    result = evaluate(args.submission)
    if args.json:
        json.dump(result, sys.stdout, ensure_ascii=False, indent=2)
        print()
    else:
        print_human(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

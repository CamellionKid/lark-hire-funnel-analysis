#!/usr/bin/env python3
"""Validate analytical invariants and rendered Lark Hire report artifacts."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _close(left: Any, right: Any, tolerance: float = 1e-9) -> bool:
    if left is None or right is None:
        return left is right
    return math.isclose(float(left), float(right), abs_tol=tolerance)


def _validate_analysis(analysis: dict[str, Any]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    required_sections = {
        "meta",
        "coverage",
        "activity",
        "cohort",
        "rounds",
        "inventory",
        "exceptions",
        "attribution",
        "evidence",
        "insights",
        "quality",
    }
    missing_sections = sorted(required_sections - set(analysis))
    if missing_sections:
        errors.append(f"analysis missing sections: {', '.join(missing_sections)}")
        return errors, warnings

    activity = analysis["activity"]
    cohort = analysis["cohort"]
    if activity.get("is_same_cohort") is not False:
        errors.append("activity.is_same_cohort must be false")
    if cohort.get("is_same_cohort") is not True:
        errors.append("cohort.is_same_cohort must be true")

    rounds = analysis.get("rounds", {})
    for round_number, values in rounds.items():
        arranged = int(values.get("arranged") or 0)
        elapsed = int(values.get("elapsed") or 0)
        explicit = int(values.get("explicit_results") or 0)
        passed = int(values.get("passed") or 0)
        failed = int(values.get("failed") or 0)
        if explicit > elapsed or elapsed > arranged:
            errors.append(
                f"round {round_number}: explicit_results <= elapsed <= arranged violated"
            )
        if passed + failed != explicit:
            errors.append(
                f"round {round_number}: passed + failed must equal explicit_results"
            )
        state_sum = sum(
            int(values.get(field) or 0)
            for field in (
                "passed",
                "failed",
                "awaiting_feedback",
                "partial_feedback",
                "conflict",
                "future",
                "in_progress",
                "no_show",
                "cancelled",
            )
        )
        if state_sum != arranged:
            errors.append(
                f"round {round_number}: status counts must reconcile to arranged"
            )
        expected_pass_rate = passed / explicit if explicit else None
        if not _close(values.get("pass_rate"), expected_pass_rate):
            errors.append(
                f"round {round_number}: pass_rate must use passed/(passed+failed)"
            )
        expected_closure = explicit / elapsed if elapsed else None
        if not _close(values.get("closure_rate"), expected_closure):
            errors.append(
                f"round {round_number}: closure_rate must use explicit_results/elapsed"
            )
        expected_attendance = (
            (elapsed - int(values.get("no_show") or 0)) / elapsed
            if elapsed
            else None
        )
        if not _close(values.get("attendance_rate"), expected_attendance):
            errors.append(
                f"round {round_number}: attendance_rate is inconsistent"
            )
        next_round_arranged = int(values.get("next_round_arranged") or 0)
        next_round_applicable = values.get("next_round_applicable")
        if next_round_applicable is False:
            if (
                next_round_arranged
                or values.get("next_round_arrangement_rate") is not None
            ):
                errors.append(
                    f"round {round_number}: final round must not report next-round conversion"
                )
            continue
        next_round_visibility_unknown = int(
            values.get("next_round_visibility_unknown") or 0
        )
        if next_round_visibility_unknown > passed:
            errors.append(
                f"round {round_number}: next-round unknown visibility exceeds passed"
            )
        next_round_denominator = passed - next_round_visibility_unknown
        if next_round_arranged > next_round_denominator:
            errors.append(
                f"round {round_number}: next_round_arranged exceeds known eligible passed"
            )
        expected_next_rate = (
            next_round_arranged / next_round_denominator
            if next_round_denominator
            else None
        )
        if not _close(
            values.get("next_round_arrangement_rate"),
            expected_next_rate,
        ):
            errors.append(
                f"round {round_number}: next_round_arrangement_rate is inconsistent"
            )

    validated_value = analysis["coverage"].get("validated_candidates")
    if validated_value is None:
        validated = None
        if analysis["coverage"].get("validated_coverage_per_hc") is not None:
            errors.append(
                "coverage.validated_coverage_per_hc must be null when evidence is unknown"
            )
        if "interviews" not in analysis.get("quality", {}).get(
            "missing_fields",
            [],
        ):
            errors.append(
                "unknown validated coverage must report interviews as missing"
            )
    else:
        validated = int(validated_value)
    raw_coverage = int(
        analysis["coverage"].get("raw_interview_stage_candidates") or 0
    )
    hc = analysis["coverage"].get("hc")
    raw_ratio = analysis["coverage"].get("raw_coverage_per_hc")
    validated_ratio = analysis["coverage"].get("validated_coverage_per_hc")
    if hc:
        if not _close(raw_ratio, raw_coverage / int(hc)):
            errors.append("coverage.raw_coverage_per_hc is inconsistent")
        if validated is not None:
            if not _close(validated_ratio, validated / int(hc)):
                errors.append(
                    "coverage.validated_coverage_per_hc is inconsistent"
                )
    elif raw_ratio is not None or validated_ratio is not None:
        errors.append("coverage ratios must be null when HC is unavailable or zero")

    quality = analysis.get("quality", {})
    if "missing_fields" not in quality:
        errors.append("quality.missing_fields must be reported")
    if "warnings" not in quality:
        errors.append("quality.warnings must be reported")
    if quality.get("missing_fields"):
        warnings.append("analysis contains missing source fields")
    if not analysis.get("insights"):
        warnings.append("analysis contains no structured insights")

    evidence = analysis.get("evidence", {})
    unknown_visibility_by_previous_round: dict[str, int] = {}
    passed_evidence_by_round = {
        str(round_number): {
            str(item.get("talent_id") or "")
            for item in values.get("passed", [])
        }
        for round_number, values in evidence.get("rounds", {}).items()
    }
    for item in evidence.get("unknown_interview_visibility", []):
        target_round = int(item.get("round") or 0)
        talent_id = str(item.get("talent_id") or "")
        previous_round = str(target_round - 1)
        if (
            target_round > 1
            and talent_id
            in passed_evidence_by_round.get(previous_round, set())
        ):
            unknown_visibility_by_previous_round[previous_round] = (
                unknown_visibility_by_previous_round.get(
                    previous_round,
                    0,
                )
                + 1
            )
        if not item.get("talent_id") or not item.get("application_id"):
            errors.append(
                "unknown interview visibility evidence lacks stable IDs"
            )
    for round_number, values in rounds.items():
        expected_unknown = unknown_visibility_by_previous_round.get(
            str(round_number),
            0,
        )
        if int(values.get("next_round_visibility_unknown") or 0) != (
            expected_unknown
        ):
            errors.append(
                f"round {round_number}: next-round unknown visibility evidence is inconsistent"
            )
        if expected_unknown and values.get("next_round_applicable") is False:
            errors.append(
                f"round {round_number}: unknown next-round visibility cannot be final"
            )
    validated_evidence = evidence.get("validated_candidates", [])
    if validated is None:
        if validated_evidence:
            errors.append(
                "unknown validated coverage must not have validated evidence rows"
            )
    elif len(validated_evidence) != validated:
        errors.append(
            "coverage.validated_candidates does not match candidate-level passed evidence"
        )
    talent_ids = [
        str(item.get("talent_id") or "") for item in validated_evidence
    ]
    if any(not value for value in talent_ids) or len(set(talent_ids)) != len(
        talent_ids
    ):
        errors.append("validated candidate evidence must have unique talent_id")
    if any(item.get("status") != "passed" for item in validated_evidence):
        errors.append(
            "coverage.validated_candidates evidence must be explicit passed records"
        )
    for round_number, values in rounds.items():
        evidence_values = evidence.get("rounds", {}).get(
            str(round_number),
            {},
        )
        for status in (
            "passed",
            "failed",
            "awaiting_feedback",
            "partial_feedback",
            "conflict",
            "future",
            "in_progress",
            "no_show",
            "cancelled",
        ):
            rows = evidence_values.get(status, [])
            if len(rows) != int(values.get(status) or 0):
                errors.append(
                    f"round {round_number}: {status} evidence count is inconsistent"
                )
            if any(
                not item.get("application_id") or not item.get("talent_id")
                for item in rows
            ):
                errors.append(
                    f"round {round_number}: {status} evidence lacks stable IDs"
                )
    activity_evidence = evidence.get("activity", {})
    activity_expectations = {
        "applications_created": len(
            activity_evidence.get("applications_created", [])
        ),
        "first_interviews_completed": sum(
            int(item.get("round") or 0) == 1
            for item in activity_evidence.get("interviews_completed", [])
        ),
        "second_interviews_completed": sum(
            int(item.get("round") or 0) == 2
            for item in activity_evidence.get("interviews_completed", [])
        ),
        "offers_created": len(activity_evidence.get("offers_created", [])),
        "resume_evaluations": len(
            activity_evidence.get("resume_evaluations", [])
        ),
    }
    for field, evidence_count in activity_expectations.items():
        if evidence_count != int(activity.get(field) or 0):
            errors.append(
                f"activity.{field} does not match action-level evidence"
            )
    if any(
        not item.get("application_id")
        for field in (
            "applications_created",
            "interviews_completed",
            "offers_created",
            "resume_evaluations",
        )
        for item in activity_evidence.get(field, [])
    ):
        errors.append("activity evidence lacks stable application_id")

    cohort_evidence = evidence.get("cohort", {})
    for field in (
        "created_candidates",
        "resume_evaluated",
        "first_arranged",
        "first_explicit",
        "first_passed",
        "second_arranged",
        "second_explicit",
        "second_passed",
        "offers",
    ):
        rows = cohort_evidence.get(field, [])
        if len(rows) != int(cohort.get(field) or 0):
            errors.append(
                f"cohort.{field} does not match candidate-level evidence"
            )
        cohort_talent_ids = [
            str(item.get("talent_id") or "") for item in rows
        ]
        if (
            any(not value for value in cohort_talent_ids)
            or len(set(cohort_talent_ids)) != len(cohort_talent_ids)
        ):
            errors.append(
                f"cohort.{field} evidence must have unique talent_id"
            )
    for field, total_field in (
        ("applications", "applications_created"),
        ("interviews", None),
        ("offers", "offers_created"),
    ):
        bucket_total = sum(
            int(bucket.get(field) or 0)
            for bucket in activity.get("buckets", [])
        )
        expected_total = (
            int(activity.get(total_field) or 0)
            if total_field
            else int(activity.get("first_interviews_completed") or 0)
            + int(activity.get("second_interviews_completed") or 0)
            + sum(
                int(item.get("round") or 0) > 2
                for item in activity_evidence.get(
                    "interviews_completed",
                    [],
                )
            )
        )
        if bucket_total != expected_total:
            errors.append(
                f"activity buckets {field} total does not match period activity"
            )
    return errors, warnings


def _validate_report(
    path: Path,
    analysis: dict[str, Any],
) -> list[str]:
    errors: list[str] = []
    if not path.exists():
        return [f"report missing: {path}"]
    text = path.read_text(encoding="utf-8")
    if "{{" in text or "}}" in text:
        errors.append("report contains unresolved template placeholders")
    required_text = [
        "周期动作",
        "面试轮次",
        "异常",
        "创建人",
        "数据质量",
        "HC",
        "原始覆盖",
        "已验证覆盖",
        "通过率分母",
    ]
    for phrase in required_text:
        if phrase not in text:
            errors.append(f"report missing required section: {phrase}")
    try:
        ET.fromstring(f"<root>{text}</root>")
    except ET.ParseError as exc:
        errors.append(f"report XML is not well formed: {exc}")
    if path.stat().st_size <= 500:
        errors.append("report XML is unexpectedly small")
    if text.count("<whiteboard ") != 2:
        errors.append("report must contain exactly two whiteboard placeholders")
    has_rate_denominator = any(
        int(values.get("elapsed") or 0) > 0
        for values in analysis.get("rounds", {}).values()
    )
    if has_rate_denominator and not re.search(r"\d+/\d+\s*\(", text):
        errors.append("report rate metrics must show numerator and denominator")
    return errors


def _validate_svg(path: Path) -> list[str]:
    errors: list[str] = []
    if not path.exists():
        return [f"SVG missing: {path}"]
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        return [f"SVG is not well formed ({path.name}): {exc}"]
    if not root.tag.endswith("svg"):
        errors.append(f"{path.name} root element is not svg")
    text = path.read_text(encoding="utf-8")
    if "<text" not in text or not any(
        mark in text for mark in ("<rect", "<polygon", "<polyline")
    ):
        errors.append(f"{path.name} lacks visible chart marks or labels")
    if path.stat().st_size <= 500:
        errors.append(f"{path.name} is unexpectedly small")
    return errors


def _validate_publish_evidence(
    path: Path,
    analysis: dict[str, Any],
    report_path: Path | None,
) -> list[str]:
    errors: list[str] = []
    evidence = _load_json(path)
    if not evidence.get("document_id"):
        errors.append("publish evidence must bind a document_id")
    for field in ("job_id", "period_start", "period_end"):
        expected = (
            analysis["meta"].get(field)
            if field != "job_id"
            else analysis["meta"].get("job_id")
        )
        if evidence.get(field) != expected:
            errors.append(f"publish evidence {field} does not match analysis")
    if report_path is None:
        errors.append("publish evidence validation requires the report artifact")
    else:
        report_hash = hashlib.sha256(report_path.read_bytes()).hexdigest()
        if evidence.get("report_sha256") != report_hash:
            errors.append("publish evidence report_sha256 does not match report")
    document_checks = evidence.get("document_checks", {})
    for field in (
        "title_ok",
        "scope_ok",
        "tables_non_placeholder",
        "coverage_labels_ok",
        "rounds_ok",
        "exceptions_ok",
        "data_quality_ok",
    ):
        if document_checks.get(field) is not True:
            errors.append(f"document readback check is not verified: {field}")
    boards = evidence.get("boards") or []
    if len(boards) != 2:
        errors.append("publish evidence must include exactly two boards")
    expected_board_names = (
        "周期动作漏斗",
        "面试轮次或周期趋势",
    )
    for index, board in enumerate(boards, start=1):
        if (
            index <= len(expected_board_names)
            and board.get("name") != expected_board_names[index - 1]
        ):
            errors.append(
                f"board {index}: name must be {expected_board_names[index - 1]}"
            )
        if board.get("fallback") == "image":
            if board.get("upload_ok") is not True:
                errors.append(f"board {index}: fallback image upload is not verified")
            if board.get("document_fetch_visible") is not True:
                errors.append(
                    f"board {index}: fallback image is not visible in document fetch"
                )
        else:
            if board.get("update_ok") is not True:
                errors.append(f"board {index}: whiteboard update is not verified")
            if board.get("query_ok") is not True:
                errors.append(f"board {index}: whiteboard query is not verified")
        if int(board.get("image_bytes") or 0) <= 0:
            errors.append(f"board {index}: query returned no image")
        if board.get("visual_checked") is not True:
            errors.append(f"board {index}: returned image was not visually checked")
    if evidence.get("document_fetch_ok") is not True:
        errors.append("published document was not fetched back")
    if evidence.get("document_opened") is not True:
        errors.append("published document was not left open")
    return errors


def validate_artifacts(
    analysis_path: Path,
    report_path: Path | None = None,
    svg_paths: list[Path] | None = None,
    publish_evidence_path: Path | None = None,
) -> dict[str, Any]:
    """Return a machine-readable validation result without mutating artifacts."""
    analysis = _load_json(analysis_path)
    errors, warnings = _validate_analysis(analysis)
    if report_path is not None:
        errors.extend(_validate_report(report_path, analysis))
    for svg_path in svg_paths or []:
        errors.extend(_validate_svg(svg_path))
    if publish_evidence_path is not None:
        errors.extend(
            _validate_publish_evidence(
                publish_evidence_path,
                analysis,
                report_path,
            )
        )
    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "checked": {
            "analysis": str(analysis_path),
            "report": str(report_path) if report_path else None,
            "svgs": [str(path) for path in svg_paths or []],
            "publish_evidence": (
                str(publish_evidence_path) if publish_evidence_path else None
            ),
        },
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate Lark Hire funnel analysis and rendered artifacts."
    )
    parser.add_argument("--analysis", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--svg", type=Path, action="append", default=[])
    parser.add_argument("--publish-evidence", type=Path)
    parser.add_argument(
        "--analysis-only",
        action="store_true",
        help="Validate only analysis.json; explicitly skips delivery artifacts.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if not args.analysis_only and (
        args.report is None or len(args.svg) != 2
    ):
        print(
            json.dumps(
                {
                    "ok": False,
                    "errors": [
                        "delivery validation requires --report and exactly two --svg arguments"
                    ],
                    "warnings": [],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 2
    result = validate_artifacts(
        args.analysis,
        args.report,
        args.svg,
        args.publish_evidence,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Normalize a read-only Lark Hire export and compute auditable funnel metrics."""

from __future__ import annotations

import argparse
import copy
import json
import statistics
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any, Iterable
from zoneinfo import ZoneInfo


DEFAULT_CONFIG: dict[str, Any] = {
    "timezone": "Asia/Shanghai",
    "sla_hours": {
        "resume_screen": 48,
        "interview_feedback": 24,
        "decision_after_feedback": 24,
    },
    "next_round_business_days": 2,
    "stage_type_names": {
        "1": "筛选",
        "2": "简历评估",
        "3": "笔试",
        "4": "面试",
        "5": "Offer",
        "6": "待入职",
        "7": "已入职",
        "8": "其他",
        "255": "系统阶段",
    },
    "round_aliases": {
        "1": [
            "一面",
            "1面",
            "第一轮",
            "初试",
            "专业初试",
            "专业面试",
            "技术一面",
            "技术初试",
        ],
        "2": [
            "二面",
            "2面",
            "第二轮",
            "复试",
            "主管复试",
            "综合面试",
            "综合二面",
        ],
        "3": [
            "三面",
            "3面",
            "第三轮",
            "总监面",
            "终面",
        ],
    },
}


SUMMARY_STATUS = {
    2: "scheduled",
    3: "awaiting_feedback",
    4: "passed",
    5: "failed",
    6: "no_show",
    7: "partial_feedback",
    8: "conflict",
    9: "partial_feedback",
    10: "conflict",
    11: "partial_feedback",
    12: "partial_feedback",
    13: "partial_feedback",
    14: "conflict",
    15: "partial_feedback",
    16: "partial_feedback",
    17: "partial_feedback",
    18: "conflict",
}


def classify_period(days: int) -> str:
    """Select one and only one period analysis strategy."""
    if days < 1:
        raise ValueError("period must include at least one day")
    if days <= 10:
        return "weekly"
    if days <= 22:
        return "biweekly"
    if days <= 45:
        return "monthly"
    return "monthly_blocks"


def _merge_dict(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge_dict(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_config(path: Path | None) -> dict[str, Any]:
    if path is None:
        return copy.deepcopy(DEFAULT_CONFIG)
    return _merge_dict(
        DEFAULT_CONFIG,
        json.loads(path.read_text(encoding="utf-8")),
    )


def _numeric_time(value: int | float) -> datetime:
    seconds = float(value)
    if seconds > 10_000_000_000:
        seconds /= 1000
    return datetime.fromtimestamp(seconds, tz=ZoneInfo("UTC"))


def parse_datetime(value: Any, timezone_name: str) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        return _numeric_time(value).astimezone(ZoneInfo(timezone_name))
    text = str(value).strip()
    if text.isdigit():
        return _numeric_time(int(text)).astimezone(ZoneInfo(timezone_name))
    parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=ZoneInfo(timezone_name))
    return parsed.astimezone(ZoneInfo(timezone_name))


def _date_bounds(
    start: str,
    end: str,
    timezone_name: str,
) -> tuple[datetime, datetime, int]:
    start_date = date.fromisoformat(start)
    end_date = date.fromisoformat(end)
    if end_date < start_date:
        raise ValueError("period end must be on or after period start")
    timezone = ZoneInfo(timezone_name)
    start_at = datetime.combine(start_date, time.min, timezone)
    end_at = datetime.combine(end_date, time.max, timezone)
    return start_at, end_at, (end_date - start_date).days + 1


def _in_period(value: Any, start_at: datetime, end_at: datetime, timezone_name: str) -> bool:
    parsed = parse_datetime(value, timezone_name)
    return parsed is not None and start_at <= parsed <= end_at


def _time_sort_value(application: dict[str, Any]) -> float:
    for field in ("modify_time", "update_time", "create_time"):
        value = application.get(field)
        if value not in (None, ""):
            try:
                number = float(value)
                return number / 1000 if number > 10_000_000_000 else number
            except (TypeError, ValueError):
                parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
                return parsed.timestamp()
    return 0.0


def _application_key(application: dict[str, Any]) -> tuple[str, str]:
    return (
        str(application.get("job_id") or ""),
        str(application.get("talent_id") or application.get("id") or ""),
    )


def dedupe_applications(
    applications: Iterable[dict[str, Any]],
) -> tuple[list[dict[str, Any]], int]:
    """Keep the latest active application for each job and talent."""
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for application in applications:
        grouped[_application_key(application)].append(application)
    kept: list[dict[str, Any]] = []
    duplicate_count = 0
    for group in grouped.values():
        duplicate_count += max(0, len(group) - 1)
        kept.append(
            max(
                group,
                key=lambda item: (
                    1 if int(item.get("active_status") or 0) == 1 else 0,
                    _time_sort_value(item),
                ),
            )
        )
    return sorted(kept, key=lambda item: str(item.get("id") or "")), duplicate_count


def _localized_name(value: Any) -> str:
    if isinstance(value, str):
        return value.strip()
    if not isinstance(value, dict):
        return ""
    if "name" in value:
        nested = _localized_name(value["name"])
        if nested:
            return nested
    for field in ("zh_cn", "en_us", "name"):
        candidate = value.get(field)
        if isinstance(candidate, str) and candidate.strip():
            return candidate.strip()
    return ""


def _normalize_alias(value: str) -> str:
    return (
        value.lower()
        .replace(" ", "")
        .replace("-", "")
        .replace("_", "")
        .replace("/", "")
    )


def _round_name(interview: dict[str, Any]) -> str:
    for field in ("interview_round_type", "round_type", "stage"):
        name = _localized_name(interview.get(field))
        if name:
            return name
    return ""


def _process_round_order(
    processes: Iterable[dict[str, Any]],
) -> dict[str, int]:
    mapping: dict[str, int] = {}
    list_fields = (
        "interview_round_type_list",
        "interview_round_types",
        "round_type_list",
        "round_types",
    )
    for process in processes:
        process_id = str(
            process.get("id")
            or process.get("process_id")
            or "__default__"
        )
        round_types: list[dict[str, Any]] = []
        for field in list_fields:
            values = process.get(field)
            if isinstance(values, list):
                round_types.extend(
                    value for value in values if isinstance(value, dict)
                )
        for stage in process.get("stages") or process.get("stage_list") or []:
            if int(stage.get("type") or 0) != 4:
                continue
            for field in list_fields:
                values = stage.get(field)
                if isinstance(values, list):
                    round_types.extend(
                        value for value in values if isinstance(value, dict)
                    )
        ordered = sorted(
            enumerate(round_types),
            key=lambda pair: (
                float(
                    pair[1].get("order")
                    if pair[1].get("order") is not None
                    else pair[1].get("sequence")
                    if pair[1].get("sequence") is not None
                    else pair[0]
                ),
                pair[0],
            ),
        )
        for canonical_round, (_, round_type) in enumerate(ordered, start=1):
            round_type_id = str(
                round_type.get("id")
                or round_type.get("round_type_id")
                or ""
            )
            name = _normalize_alias(_localized_name(round_type))
            if round_type_id:
                mapping[
                    f"{process_id}|id:{round_type_id}"
                ] = canonical_round
                mapping.setdefault(f"id:{round_type_id}", canonical_round)
            if name:
                mapping[f"{process_id}|name:{name}"] = canonical_round
                mapping.setdefault(f"name:{name}", canonical_round)
    return mapping


def normalize_interview_rounds(
    interviews: Iterable[dict[str, Any]],
    config: dict[str, Any],
    processes: Iterable[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    interviews = [copy.deepcopy(item) for item in interviews]

    def process_key(interview: dict[str, Any]) -> str:
        return str(
            interview.get("process_id")
            or interview.get("interview_process_id")
            or interview.get("job_process_id")
            or interview.get("stage_id")
            or "__default__"
        )

    numeric_by_process: dict[str, list[int]] = defaultdict(list)
    for item in interviews:
        if str(item.get("round", "")).lstrip("-").isdigit():
            numeric_by_process[process_key(item)].append(int(item["round"]))
    zero_based_by_process = {
        key: 0 in values for key, values in numeric_by_process.items()
    }
    aliases = {
        int(round_number): [_normalize_alias(alias) for alias in values]
        for round_number, values in config.get("round_aliases", {}).items()
    }
    process_order = _process_round_order(processes or [])
    for interview in interviews:
        normalized_name = _normalize_alias(_round_name(interview))
        canonical_round: int | None = None
        round_source = "default"
        round_warning: str | None = None
        if normalized_name:
            for round_number, round_aliases in aliases.items():
                if any(alias and alias in normalized_name for alias in round_aliases):
                    canonical_round = round_number
                    round_source = "name"
                    break
        if canonical_round is None:
            round_type = (
                interview.get("interview_round_type")
                or interview.get("round_type")
                or {}
            )
            round_type_id = (
                str(
                    round_type.get("id")
                    or round_type.get("round_type_id")
                    or ""
                )
                if isinstance(round_type, dict)
                else ""
            )
            interview_process = process_key(interview)
            for key in (
                (
                    f"{interview_process}|id:{round_type_id}"
                    if round_type_id
                    else ""
                ),
                (
                    f"{interview_process}|name:{normalized_name}"
                    if normalized_name
                    else ""
                ),
                f"id:{round_type_id}" if round_type_id else "",
                f"name:{normalized_name}" if normalized_name else "",
            ):
                if key and key in process_order:
                    canonical_round = process_order[key]
                    round_source = "process_order"
                    break
        raw_round = interview.get("round")
        numeric_round = None
        if str(raw_round).lstrip("-").isdigit():
            numeric_round = int(raw_round) + (
                1
                if zero_based_by_process.get(process_key(interview), False)
                else 0
            )
        if (
            canonical_round is not None
            and numeric_round is not None
            and canonical_round != numeric_round
        ):
            round_warning = (
                f"轮次名称/流程映射为{canonical_round}，"
                f"数字字段映射为{numeric_round}"
            )
        if canonical_round is None:
            if numeric_round is not None and numeric_round > 0:
                canonical_round = numeric_round
                round_source = "number"
        if canonical_round is None:
            round_source = "unknown"
            round_warning = "缺少轮次证据，未纳入一面/二面指标"
        interview["canonical_round"] = canonical_round
        interview["round_source"] = round_source
        if round_warning:
            interview["round_warning"] = round_warning
    return interviews


def _record_interviewer_id(record: dict[str, Any]) -> str:
    return str(
        record.get("interviewer_id")
        or record.get("evaluator_id")
        or record.get("user_id")
        or record.get("employee_id")
        or ""
    )


def _expected_interviewer_ids(interview: dict[str, Any]) -> set[str]:
    expected: set[str] = set()
    for value in (
        interview.get("interviewer_id_list")
        or interview.get("interviewer_ids")
        or []
    ):
        interviewer_id = str(
            value.get("id") if isinstance(value, dict) else value
        )
        if interviewer_id:
            expected.add(interviewer_id)
    return expected


def _feedback_is_complete(interview: dict[str, Any]) -> bool:
    records = list(interview.get("interview_record_list", []))
    if not records or any(
        int(record.get("commit_status") or 0) != 1
        for record in records
    ):
        return False
    expected_ids = _expected_interviewer_ids(interview)
    recorded_ids = {
        interviewer_id
        for record in records
        if (interviewer_id := _record_interviewer_id(record))
    }
    if expected_ids:
        if recorded_ids and not expected_ids.issubset(recorded_ids):
            return False
        if not recorded_ids and len(records) < len(expected_ids):
            return False
    expected_count = int(interview.get("interviewer_count") or 0)
    return not expected_count or len(records) >= expected_count


def classify_interview_status(
    interview: dict[str, Any],
    as_of: datetime,
) -> str:
    if interview.get("cancelled") is True:
        return "cancelled"
    timezone_name = getattr(as_of.tzinfo, "key", None) or "Asia/Shanghai"
    begin_at = parse_datetime(interview.get("begin_time"), timezone_name)
    end_at = parse_datetime(interview.get("end_time"), timezone_name)
    if begin_at and begin_at > as_of:
        return "future"
    summary = interview.get("interview_round_summary")
    if end_at and end_at > as_of:
        return "in_progress"
    summary_status = (
        SUMMARY_STATUS.get(int(summary))
        if str(summary).isdigit()
        else None
    )
    records = list(interview.get("interview_record_list", []))
    submitted = [
        int(record.get("conclusion") or 0)
        for record in records
        if int(record.get("commit_status") or 0) == 1
    ]
    feedback_expected = bool(
        records
        or _expected_interviewer_ids(interview)
        or int(interview.get("interviewer_count") or 0)
    )
    has_unsubmitted = feedback_expected and not _feedback_is_complete(
        interview
    )
    meaningful = [value for value in submitted if value in {1, 2, 5}]
    if len(set(meaningful)) > 1:
        return "conflict"
    if has_unsubmitted:
        return "partial_feedback"
    if summary_status == "conflict":
        return "conflict"
    if summary_status == "partial_feedback":
        return "partial_feedback"
    if summary_status in {"passed", "failed"}:
        expected = 1 if summary_status == "passed" else 2
        if meaningful and any(value != expected for value in meaningful):
            return "conflict"
        return summary_status
    if summary_status == "no_show":
        return "no_show"
    if summary_status == "scheduled":
        if end_at and end_at <= as_of:
            return "awaiting_feedback"
        return "in_progress"
    if summary_status == "awaiting_feedback":
        return "partial_feedback" if submitted else "awaiting_feedback"
    if not submitted:
        return (
            "awaiting_feedback"
            if not end_at or end_at <= as_of
            else "in_progress"
        )
    if all(value == 1 for value in submitted):
        return "passed"
    if all(value == 2 for value in submitted):
        return "failed"
    if all(value == 5 for value in submitted):
        return "no_show"
    if len(set(submitted)) > 1:
        return "conflict"
    return "partial_feedback"


def _stage_catalog(processes: Iterable[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    catalog: dict[str, dict[str, Any]] = {}
    for process in processes:
        stages = process.get("stages") or process.get("stage_list") or []
        for stage in stages:
            stage_id = str(stage.get("id") or "")
            if not stage_id:
                continue
            catalog[stage_id] = {
                "id": stage_id,
                "name": (
                    stage.get("name")
                    or stage.get("zh_name")
                    or stage.get("en_name")
                    or stage_id
                ),
                "type": int(stage.get("type") or 0),
            }
    return catalog


def _canonical_stage(
    stage_id: str,
    catalog: dict[str, dict[str, Any]],
    fallback_name: str = "",
    stage_type_names: dict[str, str] | None = None,
) -> str:
    stage = catalog.get(stage_id, {})
    stage_type = int(stage.get("type") or 0)
    type_names = stage_type_names or DEFAULT_CONFIG["stage_type_names"]
    return (
        type_names.get(str(stage_type))
        or str(stage.get("name") or fallback_name or "未知")
    )


def _stage_event_time(event: dict[str, Any]) -> Any:
    for field in ("time", "enter_time", "create_time", "stage_time"):
        if event.get(field) not in (None, ""):
            return event[field]
    return None


def _latest_stage_age_hours(
    application: dict[str, Any],
    as_of: datetime,
    timezone_name: str,
) -> float | None:
    times = [
        parse_datetime(_stage_event_time(event), timezone_name)
        for event in application.get("stage_time_list", [])
    ]
    valid = [value for value in times if value and value <= as_of]
    entered_at = max(valid) if valid else None
    if not entered_at:
        return None
    return round(max(0.0, (as_of - entered_at).total_seconds() / 3600), 1)


def _application_stage_as_of(
    application: dict[str, Any],
    catalog: dict[str, dict[str, Any]],
    as_of: datetime,
    timezone_name: str,
    historical_cutoff: bool,
) -> tuple[str, str, int, bool]:
    stage = application.get("stage") or {}
    current_stage_id = str(
        stage.get("id") or application.get("stage_id") or ""
    )
    if not historical_cutoff:
        stage_type = int(catalog.get(current_stage_id, {}).get("type") or 0)
        return (
            current_stage_id,
            str(stage.get("name") or ""),
            stage_type,
            True,
        )
    historical_events: list[tuple[datetime, str]] = []
    for event in application.get("stage_time_list", []):
        event_at = parse_datetime(_stage_event_time(event), timezone_name)
        stage_id = str(event.get("stage_id") or event.get("id") or "")
        if event_at and event_at <= as_of and stage_id:
            historical_events.append((event_at, stage_id))
    if not historical_events:
        return "", "", 0, False
    _, stage_id = max(historical_events, key=lambda item: item[0])
    stage_value = catalog.get(stage_id, {})
    return (
        stage_id,
        str(stage_value.get("name") or ""),
        int(stage_value.get("type") or 0),
        True,
    )


def _application_active_as_of(
    application: dict[str, Any],
    as_of: datetime,
    timezone_name: str,
    historical_cutoff: bool,
) -> bool | None:
    current_status = int(application.get("active_status") or 0)
    if not historical_cutoff:
        if current_status == 1:
            return True
        if current_status == 2:
            return False
        return None
    if current_status == 1:
        return True
    if current_status != 2:
        return None
    termination_at = None
    for field in (
        "termination_time",
        "terminate_time",
        "active_status_time",
    ):
        termination_at = parse_datetime(application.get(field), timezone_name)
        if termination_at:
            break
    if not termination_at:
        return None
    return termination_at > as_of


def _interview_created_at(
    interview: dict[str, Any],
    timezone_name: str,
) -> datetime | None:
    for field in ("biz_create_time", "create_time", "created_at"):
        created_at = parse_datetime(interview.get(field), timezone_name)
        if created_at:
            return created_at
    return None


def _interview_visible_as_of(
    interview: dict[str, Any],
    as_of: datetime,
    timezone_name: str,
    historical_cutoff: bool,
) -> bool:
    if not historical_cutoff:
        return True
    created_at = _interview_created_at(interview, timezone_name)
    if created_at:
        return created_at <= as_of
    for field in ("begin_time", "end_time"):
        event_at = parse_datetime(interview.get(field), timezone_name)
        if event_at and event_at <= as_of:
            return True
    return False


def _business_day_due(start_at: datetime, business_days: int) -> datetime:
    due = start_at
    added = 0
    while added < business_days:
        due += timedelta(days=1)
        if due.weekday() < 5:
            added += 1
    return due


def _creator_name(
    application: dict[str, Any],
    people: dict[str, Any],
) -> str:
    creator_id = str(application.get("creator_id") or "")
    person = people.get(creator_id, {})
    return (
        _localized_name(person)
        or _localized_name(application.get("creator"))
        or creator_id
        or "未知创建人"
    )


def _candidate_name(application: dict[str, Any]) -> str:
    return (
        str(application.get("talent_name") or "").strip()
        or _localized_name(application.get("talent"))
        or str(application.get("talent_id") or application.get("id") or "未知候选人")
    )


def _latest_by_candidate_round(
    interviews: Iterable[dict[str, Any]],
    application_map: dict[str, dict[str, Any]],
    timezone_name: str,
) -> dict[tuple[str, int], dict[str, Any]]:
    def sort_value(interview: dict[str, Any] | None) -> float:
        if not interview:
            return -1.0
        values = [
            parse_datetime(interview.get(field), timezone_name)
            for field in ("end_time", "begin_time", "biz_modify_time")
        ]
        timestamps = [value.timestamp() for value in values if value]
        return max(timestamps, default=-1.0)

    selected: dict[tuple[str, int], dict[str, Any]] = {}
    for interview in interviews:
        application = application_map.get(str(interview.get("application_id") or ""))
        if not application:
            continue
        canonical_round = interview.get("canonical_round")
        if not isinstance(canonical_round, int) or canonical_round < 1:
            continue
        key = (
            str(application.get("talent_id") or application.get("id")),
            canonical_round,
        )
        current = selected.get(key)
        candidate_time = sort_value(interview)
        current_time = sort_value(current)
        if current is None or candidate_time >= current_time:
            selected[key] = interview
    return selected


def _empty_round_metrics() -> dict[str, Any]:
    return {
        "arranged": 0,
        "elapsed": 0,
        "explicit_results": 0,
        "passed": 0,
        "failed": 0,
        "awaiting_feedback": 0,
        "partial_feedback": 0,
        "conflict": 0,
        "future": 0,
        "in_progress": 0,
        "no_show": 0,
        "cancelled": 0,
        "closure_rate": None,
        "pass_rate": None,
        "attendance_rate": None,
        "next_round_applicable": None,
        "next_round_arranged": 0,
        "next_round_visibility_unknown": 0,
        "next_round_arrangement_rate": None,
    }


def _round_metrics(
    selected: dict[tuple[str, int], dict[str, Any]],
    as_of: datetime,
    timezone_name: str,
) -> dict[str, dict[str, Any]]:
    metrics: dict[str, dict[str, Any]] = {}
    for (_, round_number), interview in selected.items():
        key = str(round_number)
        round_metric = metrics.setdefault(key, _empty_round_metrics())
        round_metric["arranged"] += 1
        status = classify_interview_status(interview, as_of)
        round_metric[status] = round_metric.get(status, 0) + 1
        end_at = parse_datetime(interview.get("end_time"), timezone_name)
        if end_at and end_at <= as_of and status not in {"future", "cancelled"}:
            round_metric["elapsed"] += 1
        if status in {"passed", "failed"}:
            round_metric["explicit_results"] += 1
    for round_metric in metrics.values():
        explicit = round_metric["explicit_results"]
        elapsed = round_metric["elapsed"]
        decided = round_metric["passed"] + round_metric["failed"]
        attendance_denominator = elapsed
        round_metric["closure_rate"] = (
            round(explicit / elapsed, 4) if elapsed else None
        )
        round_metric["pass_rate"] = (
            round(round_metric["passed"] / decided, 4) if decided else None
        )
        round_metric["attendance_rate"] = (
            round(
                (attendance_denominator - round_metric["no_show"])
                / attendance_denominator,
                4,
            )
            if attendance_denominator
            else None
        )
    return dict(sorted(metrics.items(), key=lambda pair: int(pair[0])))


def _add_next_round_metrics(
    metrics: dict[str, dict[str, Any]],
    period_selected: dict[tuple[str, int], dict[str, Any]],
    all_selected: dict[tuple[str, int], dict[str, Any]],
    as_of: datetime,
    max_round: int,
    unknown_visibility: set[tuple[str, int]] | None = None,
) -> None:
    period_statuses = {
        key: classify_interview_status(interview, as_of)
        for key, interview in period_selected.items()
    }
    all_statuses = {
        key: classify_interview_status(interview, as_of)
        for key, interview in all_selected.items()
    }
    unknown_visibility = unknown_visibility or set()
    for round_number, round_metric in metrics.items():
        current_round = int(round_number)
        round_metric["next_round_applicable"] = current_round < max_round
        if current_round >= max_round:
            round_metric["next_round_arranged"] = 0
            round_metric["next_round_arrangement_rate"] = None
            continue
        passed_candidates = {
            talent_id
            for (talent_id, candidate_round), status in period_statuses.items()
            if candidate_round == current_round and status == "passed"
        }
        visibility_unknown = {
            talent_id
            for talent_id in passed_candidates
            if (talent_id, current_round + 1) in unknown_visibility
        }
        eligible_candidates = passed_candidates - visibility_unknown
        next_round_arranged = sum(
            (
                talent_id,
                current_round + 1,
            )
            in all_statuses
            and all_statuses[(talent_id, current_round + 1)] != "cancelled"
            for talent_id in eligible_candidates
        )
        round_metric["next_round_arranged"] = next_round_arranged
        round_metric["next_round_visibility_unknown"] = len(
            visibility_unknown
        )
        round_metric["next_round_arrangement_rate"] = (
            round(next_round_arranged / len(eligible_candidates), 4)
            if eligible_candidates
            else None
        )


def _bucket_boundaries(
    start_at: datetime,
    end_at: datetime,
    mode: str,
    days: int,
) -> list[tuple[datetime, datetime, str]]:
    boundaries: list[tuple[datetime, datetime, str]] = []
    if mode == "weekly":
        cursor = start_at
        while cursor.date() <= end_at.date():
            bucket_end = datetime.combine(cursor.date(), time.max, cursor.tzinfo)
            boundaries.append((cursor, min(bucket_end, end_at), cursor.strftime("%m-%d")))
            cursor = datetime.combine(
                cursor.date() + timedelta(days=1),
                time.min,
                cursor.tzinfo,
            )
        return boundaries
    if mode == "biweekly":
        first_days = days // 2
        split_at = start_at + timedelta(days=first_days)
        boundaries.append((start_at, split_at - timedelta(microseconds=1), "前半段"))
        boundaries.append((split_at, end_at, "后半段"))
        return boundaries
    step_days = 30 if mode == "monthly_blocks" else 7
    cursor = start_at
    index = 1
    while cursor <= end_at:
        bucket_end = min(
            end_at,
            cursor + timedelta(days=step_days) - timedelta(microseconds=1),
        )
        label = f"第{index}月块" if mode == "monthly_blocks" else f"第{index}周"
        boundaries.append((cursor, bucket_end, label))
        cursor = bucket_end + timedelta(microseconds=1)
        index += 1
    return boundaries


def _event_count(
    values: Iterable[Any],
    start_at: datetime,
    end_at: datetime,
    timezone_name: str,
) -> int:
    return sum(_in_period(value, start_at, end_at, timezone_name) for value in values)


def _offer_time(application: dict[str, Any]) -> Any:
    offer = application.get("offer")
    if not isinstance(offer, dict):
        return None
    return offer.get("create_time") or offer.get("created_at")


def _build_activity(
    applications: list[dict[str, Any]],
    interviews: list[dict[str, Any]],
    catalog: dict[str, dict[str, Any]],
    start_at: datetime,
    end_at: datetime,
    days: int,
    mode: str,
    as_of: datetime,
    timezone_name: str,
    feedback_sla_hours: float,
) -> dict[str, Any]:
    created_values = [item.get("create_time") for item in applications]
    resume_values: list[Any] = []
    for application in applications:
        for event in application.get("stage_time_list", []):
            stage_id = str(event.get("stage_id") or event.get("id") or "")
            if int(catalog.get(stage_id, {}).get("type") or 0) == 2:
                resume_values.append(_stage_event_time(event))
    completed_by_round: dict[int, list[Any]] = defaultdict(list)
    for interview in interviews:
        status = classify_interview_status(interview, as_of)
        if status in {"future", "in_progress", "cancelled", "no_show"}:
            continue
        canonical_round = interview.get("canonical_round")
        if isinstance(canonical_round, int) and canonical_round > 0:
            completed_by_round[canonical_round].append(
                interview.get("end_time")
            )
    offer_values = [_offer_time(application) for application in applications]
    def make_bucket(
        bucket_start: datetime,
        bucket_end: datetime,
        label: str,
        bucket_mode: str,
    ) -> dict[str, Any]:
        bucket_days = (bucket_end.date() - bucket_start.date()).days + 1
        applications_count = _event_count(
            created_values,
            bucket_start,
            bucket_end,
            timezone_name,
        )
        interviews_count = _event_count(
            [
                interview.get("end_time")
                for interview in interviews
                if classify_interview_status(interview, as_of)
                not in {"future", "in_progress", "cancelled", "no_show"}
            ],
            bucket_start,
            bucket_end,
            timezone_name,
        )
        offers_count = _event_count(
            offer_values,
            bucket_start,
            bucket_end,
            timezone_name,
        )
        bucket_interviews = [
            interview
            for interview in interviews
            if _in_period(
                interview.get("begin_time") or interview.get("end_time"),
                bucket_start,
                bucket_end,
                timezone_name,
            )
        ]
        elapsed_statuses = [
            classify_interview_status(interview, as_of)
            for interview in bucket_interviews
            if (
                (end_time := parse_datetime(
                    interview.get("end_time"),
                    timezone_name,
                ))
                and end_time <= as_of
                and classify_interview_status(interview, as_of)
                not in {"future", "cancelled"}
            )
        ]
        explicit_count = sum(
            status in {"passed", "failed"} for status in elapsed_statuses
        )
        feedback_overdue = 0
        for interview in bucket_interviews:
            status = classify_interview_status(interview, as_of)
            end_time = parse_datetime(
                interview.get("end_time"),
                timezone_name,
            )
            if (
                status in {"awaiting_feedback", "partial_feedback"}
                and end_time
                and (as_of - end_time).total_seconds() / 3600
                > feedback_sla_hours
            ):
                feedback_overdue += 1
        bucket = {
            "label": label,
            "applications": applications_count,
            "interviews": interviews_count,
            "offers": offers_count,
            "days": bucket_days,
            "partial": (
                bucket_mode == "monthly" and bucket_days < 7
            )
            or (
                bucket_mode == "monthly_blocks" and bucket_days < 30
            ),
            "interview_elapsed": len(elapsed_statuses),
            "interview_explicit_results": explicit_count,
            "interview_closure_rate": (
                round(explicit_count / len(elapsed_statuses), 4)
                if elapsed_statuses
                else None
            ),
            "feedback_overdue": feedback_overdue,
        }
        if bucket_mode == "biweekly":
            bucket["per_7_days"] = {
                "applications": round(
                    applications_count / bucket_days * 7,
                    2,
                ),
                "interviews": round(
                    interviews_count / bucket_days * 7,
                    2,
                ),
                "offers": round(offers_count / bucket_days * 7, 2),
            }
        return bucket

    buckets = [
        make_bucket(bucket_start, bucket_end, label, mode)
        for bucket_start, bucket_end, label in _bucket_boundaries(
            start_at,
            end_at,
            mode,
            days,
        )
    ]
    detail_buckets = (
        [
            make_bucket(bucket_start, bucket_end, label, "monthly")
            for bucket_start, bucket_end, label in _bucket_boundaries(
                start_at,
                end_at,
                "monthly",
                days,
            )
        ]
        if mode == "monthly_blocks"
        else []
    )
    return {
        "is_same_cohort": False,
        "applications_created": _event_count(
            created_values,
            start_at,
            end_at,
            timezone_name,
        ),
        "resume_evaluations": _event_count(
            resume_values,
            start_at,
            end_at,
            timezone_name,
        ),
        "first_interviews_completed": _event_count(
            completed_by_round.get(1, []),
            start_at,
            end_at,
            timezone_name,
        ),
        "second_interviews_completed": _event_count(
            completed_by_round.get(2, []),
            start_at,
            end_at,
            timezone_name,
        ),
        "offers_created": _event_count(
            offer_values,
            start_at,
            end_at,
            timezone_name,
        ),
        "buckets": buckets,
        "detail_buckets": detail_buckets,
        "label": "周期动作量；各节点可能不是同一批候选人",
    }


def _candidate_rounds(
    selected: dict[tuple[str, int], dict[str, Any]],
    as_of: datetime,
) -> dict[str, dict[int, str]]:
    result: dict[str, dict[int, str]] = defaultdict(dict)
    for (talent_id, round_number), interview in selected.items():
        result[talent_id][round_number] = classify_interview_status(interview, as_of)
    return result


def _cohort_sets(
    cohort_apps: list[dict[str, Any]],
    catalog: dict[str, dict[str, Any]],
    candidate_rounds: dict[str, dict[int, str]],
    as_of: datetime,
    timezone_name: str,
) -> dict[str, set[str]]:
    cohort_ids = {
        str(item.get("talent_id") or item.get("id"))
        for item in cohort_apps
    }

    def reached_resume(application: dict[str, Any]) -> bool:
        for event in application.get("stage_time_list", []):
            stage_id = str(event.get("stage_id") or event.get("id") or "")
            event_at = parse_datetime(_stage_event_time(event), timezone_name)
            if (
                event_at
                and event_at <= as_of
                and int(catalog.get(stage_id, {}).get("type") or 0) in {
                2,
                3,
                4,
                5,
                6,
                7,
                }
            ):
                return True
        return False

    return {
        "created_candidates": cohort_ids,
        "resume_evaluated": {
            str(item.get("talent_id") or item.get("id"))
            for item in cohort_apps
            if reached_resume(item)
        },
        "first_arranged": {
            talent_id
            for talent_id in cohort_ids
            if 1 in candidate_rounds.get(talent_id, {})
        },
        "first_explicit": {
            talent_id
            for talent_id in cohort_ids
            if candidate_rounds.get(talent_id, {}).get(1)
            in {"passed", "failed"}
        },
        "first_passed": {
            talent_id
            for talent_id in cohort_ids
            if candidate_rounds.get(talent_id, {}).get(1) == "passed"
        },
        "second_arranged": {
            talent_id
            for talent_id in cohort_ids
            if 2 in candidate_rounds.get(talent_id, {})
        },
        "second_explicit": {
            talent_id
            for talent_id in cohort_ids
            if candidate_rounds.get(talent_id, {}).get(2)
            in {"passed", "failed"}
        },
        "second_passed": {
            talent_id
            for talent_id in cohort_ids
            if candidate_rounds.get(talent_id, {}).get(2) == "passed"
        },
        "offers": {
            str(item.get("talent_id") or item.get("id"))
            for item in cohort_apps
            if (
                (offer_at := parse_datetime(_offer_time(item), timezone_name))
                and offer_at <= as_of
            )
        },
    }


def _cohort_metrics(
    cohort_apps: list[dict[str, Any]],
    catalog: dict[str, dict[str, Any]],
    candidate_rounds: dict[str, dict[int, str]],
    as_of: datetime,
    timezone_name: str,
) -> dict[str, Any]:
    sets = _cohort_sets(
        cohort_apps,
        catalog,
        candidate_rounds,
        as_of,
        timezone_name,
    )
    return {
        "is_same_cohort": True,
        **{key: len(value) for key, value in sets.items()},
        "label": "周期新增候选人队列；后端结果可能尚未成熟",
    }


def _validated_candidates(candidate_rounds: dict[str, dict[int, str]]) -> set[str]:
    validated: set[str] = set()
    for talent_id, round_statuses in candidate_rounds.items():
        explicit = [
            (round_number, status)
            for round_number, status in round_statuses.items()
            if status in {"passed", "failed"}
        ]
        if explicit and max(explicit)[1] == "passed":
            validated.add(talent_id)
    return validated


def _duplicate_groups(applications: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for application in applications:
        grouped[_application_key(application)].append(application)
    return [group for group in grouped.values() if len(group) > 1]


def _build_exceptions(
    all_applications: list[dict[str, Any]],
    applications: list[dict[str, Any]],
    selected_interviews: dict[tuple[str, int], dict[str, Any]],
    catalog: dict[str, dict[str, Any]],
    people: dict[str, Any],
    as_of: datetime,
    timezone_name: str,
    config: dict[str, Any],
    max_round: int,
    application_states: dict[str, dict[str, Any]],
    unknown_interview_visibility: set[tuple[str, int]],
) -> list[dict[str, Any]]:
    application_map = {str(item.get("id")): item for item in applications}
    by_talent = {
        str(item.get("talent_id") or item.get("id")): item
        for item in applications
    }
    exceptions: list[dict[str, Any]] = []
    feedback_sla = float(config["sla_hours"]["interview_feedback"])
    decision_sla = float(config["sla_hours"]["decision_after_feedback"])
    screen_sla = float(config["sla_hours"]["resume_screen"])

    for (talent_id, round_number), interview in selected_interviews.items():
        status = classify_interview_status(interview, as_of)
        application = by_talent.get(talent_id)
        if not application:
            application = application_map.get(str(interview.get("application_id") or ""))
        if not application:
            continue
        end_at = parse_datetime(interview.get("end_time"), timezone_name)
        age_hours = (
            max(0.0, (as_of - end_at).total_seconds() / 3600)
            if end_at
            else 0.0
        )
        all_feedback_submitted = _feedback_is_complete(interview)
        if (
            status in {"awaiting_feedback", "partial_feedback", "conflict"}
            and not all_feedback_submitted
            and age_hours > feedback_sla
        ):
            exceptions.append(
                {
                    "type": "interview_feedback_overdue",
                    "severity": "P0" if status != "conflict" else "P1",
                    "candidate_name": _candidate_name(application),
                    "talent_id": talent_id,
                    "application_id": application.get("id"),
                    "creator_id": application.get("creator_id"),
                    "creator_name": _creator_name(application, people),
                    "round": round_number,
                    "age_hours": round(age_hours, 1),
                    "action": f"补齐{round_number}面评价并形成明确结论",
                    "source": "interview",
                }
            )
        if status == "conflict":
            exceptions.append(
                {
                    "type": "interview_feedback_conflict",
                    "severity": "P1",
                    "candidate_name": _candidate_name(application),
                    "talent_id": talent_id,
                    "application_id": application.get("id"),
                    "creator_id": application.get("creator_id"),
                    "creator_name": _creator_name(application, people),
                    "round": round_number,
                    "age_hours": round(age_hours, 1),
                    "action": f"协调{round_number}面评价冲突并形成一致决策",
                    "source": "interview",
                }
            )
        feedback_at = parse_datetime(
            interview.get("feedback_submit_time"),
            timezone_name,
        )
        feedback_age_hours = (
            max(0.0, (as_of - feedback_at).total_seconds() / 3600)
            if feedback_at
            else 0.0
        )
        if (
            all_feedback_submitted
            and status in {"awaiting_feedback", "partial_feedback"}
            and feedback_at
            and feedback_age_hours > decision_sla
        ):
            exceptions.append(
                {
                    "type": "decision_after_feedback_overdue",
                    "severity": "P1",
                    "candidate_name": _candidate_name(application),
                    "talent_id": talent_id,
                    "application_id": application.get("id"),
                    "creator_id": application.get("creator_id"),
                    "creator_name": _creator_name(application, people),
                    "round": round_number,
                    "age_hours": round(feedback_age_hours, 1),
                    "action": f"对{round_number}面完整评价形成推进决策",
                    "source": "cross_object",
                }
            )

    for application in applications:
        state = application_states.get(str(application.get("id") or ""), {})
        stage_type = int(state.get("stage_type") or 0)
        stage_age = _latest_stage_age_hours(application, as_of, timezone_name)
        if (
            state.get("active") is True
            and stage_type in {1, 2}
            and stage_age is not None
            and stage_age > screen_sla
        ):
            exceptions.append(
                {
                    "type": "resume_screen_overdue",
                    "severity": "P0",
                    "candidate_name": _candidate_name(application),
                    "talent_id": str(application.get("talent_id") or application.get("id")),
                    "application_id": application.get("id"),
                    "creator_id": application.get("creator_id"),
                    "creator_name": _creator_name(application, people),
                    "age_hours": stage_age,
                    "action": "完成简历评估并推进或终止投递",
                    "source": "application",
                }
            )

    candidate_statuses = _candidate_rounds(selected_interviews, as_of)
    for talent_id, round_statuses in candidate_statuses.items():
        application = by_talent.get(talent_id)
        if not application:
            continue
        for round_number, status in round_statuses.items():
            next_status = round_statuses.get(round_number + 1)
            if (
                status != "passed"
                or round_number >= max_round
                or (
                    talent_id,
                    round_number + 1,
                )
                in unknown_interview_visibility
                or (
                    next_status is not None
                    and next_status != "cancelled"
                )
            ):
                continue
            interview = selected_interviews[(talent_id, round_number)]
            feedback_at = parse_datetime(
                interview.get("feedback_submit_time") or interview.get("end_time"),
                timezone_name,
            )
            if feedback_at and as_of > _business_day_due(
                feedback_at,
                int(config.get("next_round_business_days", 2)),
            ):
                exceptions.append(
                    {
                        "type": "next_round_overdue",
                        "severity": "P1",
                        "candidate_name": _candidate_name(application),
                        "talent_id": talent_id,
                        "application_id": application.get("id"),
                        "creator_id": application.get("creator_id"),
                        "creator_name": _creator_name(application, people),
                        "round": round_number,
                        "age_hours": round(
                            (as_of - feedback_at).total_seconds() / 3600,
                            1,
                        ),
                        "action": f"安排{round_number + 1}面或记录不推进原因",
                        "source": "cross_object",
                    }
                )
        if 2 in round_statuses and round_statuses.get(1) != "passed":
            exceptions.append(
                {
                    "type": "round_sequence_conflict",
                    "severity": "P1",
                    "candidate_name": _candidate_name(application),
                    "talent_id": talent_id,
                    "application_id": application.get("id"),
                    "creator_id": application.get("creator_id"),
                    "creator_name": _creator_name(application, people),
                    "age_hours": 0.0,
                    "action": "核对一面记录、轮次映射与二面安排",
                    "source": "cross_object",
                }
            )

    for group in _duplicate_groups(all_applications):
        latest = max(group, key=_time_sort_value)
        exceptions.append(
            {
                "type": "duplicate_application",
                "severity": "P2",
                "candidate_name": _candidate_name(latest),
                "talent_id": str(latest.get("talent_id") or latest.get("id")),
                "application_id": latest.get("id"),
                "creator_id": latest.get("creator_id"),
                "creator_name": _creator_name(latest, people),
                "age_hours": 0.0,
                "action": f"核对并合并{len(group)}条同岗位投递链",
                "source": "application",
            }
        )

    severity_order = {"P0": 0, "P1": 1, "P2": 2}
    return sorted(
        exceptions,
        key=lambda item: (
            severity_order.get(item["severity"], 9),
            -float(item.get("age_hours") or 0),
            str(item.get("candidate_name") or ""),
        ),
    )


def _build_attribution(
    applications: list[dict[str, Any]],
    exceptions: list[dict[str, Any]],
    selected_interviews: dict[tuple[str, int], dict[str, Any]],
    people: dict[str, Any],
    as_of: datetime,
    timezone_name: str,
    config: dict[str, Any],
) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for application in applications:
        grouped[str(application.get("creator_id") or "unknown")].append(application)
    overdue_by_creator: dict[str, set[str]] = defaultdict(set)
    for exception in exceptions:
        if exception.get("severity") not in {"P0", "P1"}:
            continue
        overdue_by_creator[str(exception.get("creator_id") or "unknown")].add(
            str(exception.get("talent_id") or exception.get("application_id"))
        )
    rows = []
    for creator_id, creator_apps in grouped.items():
        ages = [
            age
            for item in creator_apps
            if (
                age := _latest_stage_age_hours(
                    item,
                    as_of,
                    timezone_name,
                )
            )
            is not None
        ]
        overdue_count = len(overdue_by_creator.get(creator_id, set()))
        candidate_count = len(creator_apps)
        rows.append(
            {
                "creator_id": creator_id,
                "creator_name": _creator_name(creator_apps[0], people),
                "candidate_count": candidate_count,
                "overdue_count": overdue_count,
                "overdue_rate": (
                    round(overdue_count / candidate_count, 4)
                    if candidate_count
                    else 0.0
                ),
                "median_stage_age_hours": (
                    round(statistics.median(ages), 1) if ages else None
                ),
                "sample_note": (
                    "样本不足，不做人员优劣排名"
                    if candidate_count < 5
                    else "可用于流程负荷比较，不等同个人绩效"
                ),
            }
        )
    rows.sort(
        key=lambda item: (
            -item["overdue_count"],
            -item["overdue_rate"],
            item["median_stage_age_hours"] is None,
            -(item["median_stage_age_hours"] or 0),
            item["creator_name"],
        )
    )
    interviewer_rows: list[dict[str, Any]] = []
    interviewer_stats: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "assigned_interviews": set(),
            "submitted_interviews": set(),
            "overdue_interviews": set(),
            "conflict_interviews": set(),
        }
    )
    feedback_sla = float(config["sla_hours"]["interview_feedback"])
    for interview in selected_interviews.values():
        interview_id = str(interview.get("id") or id(interview))
        status = classify_interview_status(interview, as_of)
        end_at = parse_datetime(interview.get("end_time"), timezone_name)
        age_hours = (
            max(0.0, (as_of - end_at).total_seconds() / 3600)
            if end_at
            else 0.0
        )
        records_by_person: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for record in interview.get("interview_record_list", []):
            interviewer_id = str(
                record.get("interviewer_id")
                or record.get("evaluator_id")
                or record.get("user_id")
                or record.get("employee_id")
                or ""
            )
            if interviewer_id:
                records_by_person[interviewer_id].append(record)
        for value in (
            interview.get("interviewer_id_list")
            or interview.get("interviewer_ids")
            or []
        ):
            interviewer_id = str(
                value.get("id") if isinstance(value, dict) else value
            )
            if interviewer_id:
                records_by_person.setdefault(interviewer_id, [])
        for interviewer_id, records in records_by_person.items():
            stats = interviewer_stats[interviewer_id]
            stats["assigned_interviews"].add(interview_id)
            if any(int(record.get("commit_status") or 0) == 1 for record in records):
                stats["submitted_interviews"].add(interview_id)
            if status == "conflict":
                stats["conflict_interviews"].add(interview_id)
            if (
                age_hours > feedback_sla
                and status in {"awaiting_feedback", "partial_feedback", "conflict"}
                and not any(
                    int(record.get("commit_status") or 0) == 1
                    for record in records
                )
            ):
                stats["overdue_interviews"].add(interview_id)
    for interviewer_id, stats in interviewer_stats.items():
        interviewer_rows.append(
            {
                "interviewer_id": interviewer_id,
                "interviewer_name": (
                    _localized_name(people.get(interviewer_id, {}))
                    or interviewer_id
                ),
                "assigned_count": len(stats["assigned_interviews"]),
                "submitted_count": len(stats["submitted_interviews"]),
                "overdue_feedback_count": len(stats["overdue_interviews"]),
                "conflict_count": len(stats["conflict_interviews"]),
            }
        )
    interviewer_rows.sort(
        key=lambda item: (
            -item["overdue_feedback_count"],
            -item["conflict_count"],
            -item["assigned_count"],
            item["interviewer_name"],
        )
    )

    responsibility_map = {
        "interview_feedback_overdue": ("面试官", "补齐面试评价"),
        "interview_feedback_conflict": (
            "招聘负责人/面试官",
            "协调冲突评价并形成一致决策",
        ),
        "decision_after_feedback_overdue": (
            "招聘负责人/用人经理",
            "基于完整评价形成推进决策",
        ),
        "resume_screen_overdue": ("创建人/招聘负责人", "完成简历筛选"),
        "next_round_overdue": ("招聘负责人", "安排下一轮或记录原因"),
        "round_sequence_conflict": ("招聘运营", "核对轮次与历史记录"),
        "duplicate_application": ("招聘运营", "核对并合并重复投递"),
    }
    responsibility_counts: dict[tuple[str, str], int] = defaultdict(int)
    for exception in exceptions:
        role, action = responsibility_map.get(
            str(exception.get("type") or ""),
            ("待确认", str(exception.get("action") or "核对责任人")),
        )
        responsibility_counts[(role, action)] += 1
    responsible_parties = [
        {
            "role": role,
            "exception_count": count,
            "primary_action": action,
        }
        for (role, action), count in responsibility_counts.items()
    ]
    responsible_parties.sort(
        key=lambda item: (
            -item["exception_count"],
            item["role"],
            item["primary_action"],
        )
    )
    return {
        "creators": rows,
        "interviewers": interviewer_rows,
        "responsible_parties": responsible_parties,
    }


def _confidence(sample_size: int) -> str:
    if sample_size < 5:
        return "exploratory"
    if sample_size < 20:
        return "directional"
    return "comparative"


def _build_insights(
    rounds: dict[str, dict[str, Any]],
    coverage: dict[str, Any],
    attribution: dict[str, Any],
) -> list[dict[str, Any]]:
    insights: list[dict[str, Any]] = []
    first = rounds.get("1")
    if first and first["elapsed"]:
        closure = first["closure_rate"] or 0.0
        if closure < 0.8:
            insights.append(
                {
                    "phenomenon": "一面结果闭环不足",
                    "evidence": (
                        f"一面已结束{first['elapsed']}人，"
                        f"仅{first['explicit_results']}人有明确结论，"
                        f"闭环率{closure:.1%}。"
                    ),
                    "hypothesis": "评价提交或结果操作是当前流程瓶颈。",
                    "verification": "逐条核对超期面试的面试官、结束时间与评价状态。",
                    "action": "优先清零超24小时未评价的一面记录。",
                    "confidence": _confidence(first["elapsed"]),
                    "sample_size": first["elapsed"],
                }
            )
    if (
        coverage.get("hc")
        and coverage.get("validated_candidates") is not None
    ):
        insights.append(
            {
                "phenomenon": "原始面试库存不能替代有效覆盖",
                "evidence": (
                    f"面试阶段库存{coverage['raw_interview_stage_candidates']}人，"
                    f"有明确通过证据的候选人{coverage['validated_candidates']}人；"
                    f"对应HC覆盖分别为{coverage['raw_coverage_per_hc']:.1f}:1和"
                    f"{coverage['validated_coverage_per_hc']:.1f}:1。"
                ),
                "hypothesis": "仅按当前阶段汇报会高估已验证人才供给。",
                "verification": "使用面试评价结论和后续轮次安排逐人复核。",
                "action": "经营看板同时展示原始覆盖与已验证覆盖。",
                "confidence": _confidence(
                    int(coverage.get("raw_interview_stage_candidates") or 0)
                ),
                "sample_size": int(
                    coverage.get("raw_interview_stage_candidates") or 0
                ),
            }
        )
    elif coverage.get("hc"):
        insights.append(
            {
                "phenomenon": "已验证覆盖证据缺失",
                "evidence": (
                    f"面试阶段库存{coverage['raw_interview_stage_candidates']}人，"
                    "但面试评价或面试记录不完整，已验证候选人数与覆盖均为未知。"
                ),
                "hypothesis": "权限或数据覆盖不足会使已验证人才供给被误报为0。",
                "verification": "补齐面试与评价只读数据后，逐人核对最高明确结论。",
                "action": "在补齐证据前只报告原始库存覆盖，不发布已验证覆盖数值。",
                "confidence": "exploratory",
                "sample_size": 0,
            }
        )
    creator_rows = attribution.get("creators", [])
    if creator_rows and creator_rows[0]["overdue_count"]:
        top = creator_rows[0]
        insights.append(
            {
                "phenomenon": "流程卡点集中在特定创建人名下",
                "evidence": (
                    f"{top['creator_name']}名下{top['candidate_count']}人中，"
                    f"{top['overdue_count']}人存在P0/P1待办，"
                    f"超期率{top['overdue_rate']:.1%}。"
                ),
                "hypothesis": "卡点可能来自候选人负荷或下游协同，而非个人能力。",
                "verification": "按责任主体拆分筛选、评价与决策待办。",
                "action": "先分派具体待办，再评估是否需要调整负荷。",
                "confidence": _confidence(top["candidate_count"]),
                "sample_size": top["candidate_count"],
            }
        )
    return insights[:5]


def _build_evidence(
    applications: list[dict[str, Any]],
    all_interviews: list[dict[str, Any]],
    period_selected_interviews: dict[tuple[str, int], dict[str, Any]],
    selected_interviews: dict[tuple[str, int], dict[str, Any]],
    validated: set[str],
    catalog: dict[str, dict[str, Any]],
    candidate_rounds: dict[str, dict[int, str]],
    unknown_interview_visibility: set[tuple[str, int]],
    start_at: datetime,
    end_at: datetime,
    as_of: datetime,
    timezone_name: str,
) -> dict[str, Any]:
    by_talent = {
        str(item.get("talent_id")): item
        for item in applications
        if item.get("talent_id")
    }

    def interview_item(
        talent_id: str,
        round_number: int,
        interview: dict[str, Any],
        status: str,
    ) -> dict[str, Any]:
        application = by_talent.get(talent_id, {})
        return {
            "talent_id": talent_id,
            "application_id": application.get("id"),
            "candidate_name": _candidate_name(application),
            "interview_id": interview.get("id"),
            "round": round_number,
            "status": status,
        }

    status_names = (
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
    round_evidence: dict[str, dict[str, list[dict[str, Any]]]] = {}
    for (talent_id, round_number), interview in period_selected_interviews.items():
        status = classify_interview_status(interview, as_of)
        values = round_evidence.setdefault(
            str(round_number),
            {name: [] for name in status_names},
        )
        values[status].append(
            interview_item(
                talent_id,
                round_number,
                interview,
                status,
            )
        )

    validated_evidence = []
    for talent_id in sorted(validated):
        explicit = [
            (round_number, interview)
            for (candidate_id, round_number), interview in selected_interviews.items()
            if candidate_id == talent_id
            and classify_interview_status(interview, as_of)
            in {"passed", "failed"}
        ]
        if not explicit:
            continue
        round_number, interview = max(explicit, key=lambda item: item[0])
        status = classify_interview_status(interview, as_of)
        if status == "passed":
            validated_evidence.append(
                interview_item(
                    talent_id,
                    round_number,
                    interview,
                    status,
                )
            )

    cohort_apps = [
        item
        for item in applications
        if _in_period(
            item.get("create_time"),
            start_at,
            end_at,
            timezone_name,
        )
    ]
    cohort_applications = [
        {
            "talent_id": item.get("talent_id"),
            "application_id": item.get("id"),
        }
        for item in cohort_apps
    ]
    cohort_sets = _cohort_sets(
        cohort_apps,
        catalog,
        candidate_rounds,
        as_of,
        timezone_name,
    )

    def candidate_items(talent_ids: set[str]) -> list[dict[str, Any]]:
        return [
            {
                "talent_id": talent_id,
                "application_id": by_talent.get(talent_id, {}).get("id"),
            }
            for talent_id in sorted(talent_ids)
        ]

    completed_interviews = [
        {
            "interview_id": interview.get("id"),
            "application_id": interview.get("application_id"),
            "round": interview.get("canonical_round"),
        }
        for interview in all_interviews
        if (
            _in_period(
                interview.get("end_time"),
                start_at,
                end_at,
                timezone_name,
            )
            and classify_interview_status(interview, as_of)
            not in {"future", "in_progress", "cancelled", "no_show"}
        )
    ]
    return {
        "validated_candidates": validated_evidence,
        "unknown_interview_visibility": [
            {
                "talent_id": talent_id,
                "application_id": by_talent.get(talent_id, {}).get("id"),
                "round": round_number,
            }
            for talent_id, round_number in sorted(
                unknown_interview_visibility
            )
        ],
        "rounds": round_evidence,
        "cohort_applications": cohort_applications,
        "cohort": {
            key: candidate_items(talent_ids)
            for key, talent_ids in cohort_sets.items()
        },
        "activity": {
            "applications_created": cohort_applications,
            "resume_evaluations": [
                {
                    "talent_id": item.get("talent_id"),
                    "application_id": item.get("id"),
                    "stage_id": str(
                        event.get("stage_id") or event.get("id") or ""
                    ),
                    "event_time": _stage_event_time(event),
                }
                for item in applications
                for event in item.get("stage_time_list", [])
                if (
                    int(
                        catalog.get(
                            str(
                                event.get("stage_id")
                                or event.get("id")
                                or ""
                            ),
                            {},
                        ).get("type")
                        or 0
                    )
                    == 2
                    and _in_period(
                        _stage_event_time(event),
                        start_at,
                        end_at,
                        timezone_name,
                    )
                )
            ],
            "interviews_completed": completed_interviews,
            "offers_created": [
                {
                    "talent_id": item.get("talent_id"),
                    "application_id": item.get("id"),
                }
                for item in applications
                if _in_period(
                    _offer_time(item),
                    start_at,
                    end_at,
                    timezone_name,
                )
            ],
        },
    }


def build_analysis(
    raw: dict[str, Any],
    start: str,
    end: str,
    config: dict[str, Any] | None = None,
    creator_ids: set[str] | None = None,
) -> dict[str, Any]:
    config = _merge_dict(DEFAULT_CONFIG, config or {})
    job_id = str(raw.get("job", {}).get("id") or "")
    if not job_id:
        raise ValueError("raw.job.id is required for single-job analysis")
    timezone_name = (
        raw.get("snapshot", {}).get("timezone")
        or config.get("timezone")
        or "Asia/Shanghai"
    )
    start_at, end_at, days = _date_bounds(start, end, timezone_name)
    mode = classify_period(days)
    snapshot_at = parse_datetime(
        raw.get("snapshot", {}).get("at"),
        timezone_name,
    ) or end_at
    historical_cutoff = snapshot_at > end_at
    as_of = end_at if historical_cutoff else snapshot_at
    catalog = _stage_catalog(raw.get("processes", []))
    input_applications = list(raw.get("applications", []))
    other_job_count = sum(
        str(item.get("job_id") or "") != job_id
        for item in input_applications
    )
    job_applications = [
        item
        for item in input_applications
        if str(item.get("job_id") or "") == job_id
    ]
    excluded_after_cutoff = 0
    excluded_unknown_creation = 0
    eligible_job_applications: list[dict[str, Any]] = []
    for application in job_applications:
        if not historical_cutoff:
            eligible_job_applications.append(application)
            continue
        created_at = parse_datetime(
            application.get("create_time"),
            timezone_name,
        )
        if not created_at:
            excluded_unknown_creation += 1
        elif created_at > as_of:
            excluded_after_cutoff += 1
        else:
            eligible_job_applications.append(application)
    missing_talent_count = sum(
        not item.get("talent_id") for item in eligible_job_applications
    )
    all_applications = [
        item
        for item in eligible_job_applications
        if item.get("talent_id")
    ]
    deduped, _ = dedupe_applications(all_applications)
    explicit_creator_filter = creator_ids is not None
    requested_creator_ids = creator_ids
    if requested_creator_ids is None:
        requested_creator_ids = set(
            raw.get("request", {}).get("scope", {}).get("creator_ids", [])
        )
    if requested_creator_ids:
        deduped = [
            item
            for item in deduped
            if str(item.get("creator_id") or "") in requested_creator_ids
        ]
        scoped_ids = {str(item.get("id")) for item in deduped}
        all_applications = [
            item
            for item in all_applications
            if str(item.get("id")) in scoped_ids
            or _application_key(item) in {_application_key(app) for app in deduped}
        ]
    _, duplicate_count = dedupe_applications(all_applications)
    application_map = {str(item.get("id")): item for item in deduped}
    raw_interviews = list(raw.get("interviews", []))
    normalized_interviews = normalize_interview_rounds(
        [
            item
            for item in raw_interviews
            if str(item.get("application_id") or "") in application_map
        ],
        config,
        raw.get("processes", []),
    )
    visible_interviews = [
        interview
        for interview in normalized_interviews
        if _interview_visible_as_of(
            interview,
            as_of,
            timezone_name,
            historical_cutoff,
        )
    ]
    unknown_interview_visibility: set[tuple[str, int]] = set()
    if historical_cutoff:
        visible_ids = {id(interview) for interview in visible_interviews}
        for interview in normalized_interviews:
            if (
                id(interview) in visible_ids
                or _interview_created_at(interview, timezone_name)
            ):
                continue
            application = application_map.get(
                str(interview.get("application_id") or "")
            )
            round_number = interview.get("canonical_round")
            if (
                application
                and isinstance(round_number, int)
                and round_number > 0
            ):
                unknown_interview_visibility.add(
                    (
                        str(
                            application.get("talent_id")
                            or application.get("id")
                        ),
                        round_number,
                    )
                )
    selected_interviews = _latest_by_candidate_round(
        visible_interviews,
        application_map,
        timezone_name,
    )
    period_interviews = [
        interview
        for interview in visible_interviews
        if _in_period(
            interview.get("begin_time") or interview.get("end_time"),
            start_at,
            end_at,
            timezone_name,
        )
    ]
    period_selected_interviews = _latest_by_candidate_round(
        period_interviews,
        application_map,
        timezone_name,
    )
    decision_interviews = [
        interview
        for interview in visible_interviews
        if classify_interview_status(interview, as_of)
        in {"passed", "failed"}
    ]
    decision_selected_interviews = _latest_by_candidate_round(
        decision_interviews,
        application_map,
        timezone_name,
    )
    workflow_selected_interviews = dict(selected_interviews)
    workflow_selected_interviews.update(decision_selected_interviews)
    unknown_interview_visibility = {
        key
        for key in unknown_interview_visibility
        if (
            key not in workflow_selected_interviews
            or classify_interview_status(
                workflow_selected_interviews[key],
                as_of,
            )
            == "cancelled"
        )
    }
    rounds = _round_metrics(
        period_selected_interviews,
        as_of,
        timezone_name,
    )
    configured_rounds = set(
        _process_round_order(raw.get("processes", [])).values()
    )
    observed_rounds = {
        round_number for _, round_number in workflow_selected_interviews
    } | {
        round_number
        for _, round_number in unknown_interview_visibility
    }
    max_round = max(configured_rounds | observed_rounds | {1})
    _add_next_round_metrics(
        rounds,
        period_selected_interviews,
        workflow_selected_interviews,
        as_of,
        max_round,
        unknown_interview_visibility,
    )
    candidate_rounds = _candidate_rounds(
        workflow_selected_interviews,
        as_of,
    )
    validated = _validated_candidates(candidate_rounds)
    raw_interview_stage = 0
    inventory: dict[str, int] = defaultdict(int)
    historical_stage_unknown = 0
    historical_active_unknown = 0
    application_states: dict[str, dict[str, Any]] = {}
    for application in deduped:
        stage_id, fallback_name, stage_type, stage_known = (
            _application_stage_as_of(
                application,
                catalog,
                as_of,
                timezone_name,
                historical_cutoff,
            )
        )
        stage_name = _canonical_stage(
            stage_id,
            catalog,
            fallback_name,
            config.get("stage_type_names"),
        )
        if historical_cutoff and not stage_known:
            historical_stage_unknown += 1
        active = _application_active_as_of(
            application,
            as_of,
            timezone_name,
            historical_cutoff,
        )
        if historical_cutoff and active is None:
            historical_active_unknown += 1
        application_states[str(application.get("id") or "")] = {
            "stage_id": stage_id,
            "stage_type": stage_type,
            "stage_known": stage_known,
            "active": active,
        }
        if active is False:
            stage_name = "已终止"
        elif active is None or not stage_known:
            stage_name = "未知"
        inventory[stage_name] += 1
        if active is True and stage_type == 4:
            raw_interview_stage += 1
    interview_source = raw.get("source", {}).get("interviews")
    if isinstance(interview_source, dict):
        interview_source = (
            interview_source.get("status")
            or interview_source.get("coverage")
        )
    interview_source_status = str(interview_source or "").lower()
    interview_evidence_complete = (
        "interviews" in raw
        and interview_source_status not in {"unavailable", "partial"}
        and not (raw_interview_stage > 0 and not visible_interviews)
    )
    validated_count = len(validated) if interview_evidence_complete else None
    hc = int(raw.get("job", {}).get("hc") or 0)
    coverage = {
        "hc": hc,
        "raw_interview_stage_candidates": raw_interview_stage,
        "validated_candidates": validated_count,
        "raw_coverage_per_hc": round(raw_interview_stage / hc, 2) if hc else None,
        "validated_coverage_per_hc": (
            round(validated_count / hc, 2)
            if hc and validated_count is not None
            else None
        ),
        "definition": (
            "raw=分析截点的面试阶段库存；validated=最高明确面试结论为通过。"
            "评价证据不完整时validated=未知；两者不得互相替代。"
        ),
    }
    activity = _build_activity(
        deduped,
        visible_interviews,
        catalog,
        start_at,
        end_at,
        days,
        mode,
        as_of,
        timezone_name,
        float(config["sla_hours"]["interview_feedback"]),
    )
    cohort_apps = [
        item
        for item in deduped
        if _in_period(item.get("create_time"), start_at, end_at, timezone_name)
    ]
    cohort = _cohort_metrics(
        cohort_apps,
        catalog,
        candidate_rounds,
        as_of,
        timezone_name,
    )
    people = raw.get("people", {})
    exceptions = _build_exceptions(
        all_applications,
        deduped,
        selected_interviews,
        catalog,
        people,
        as_of,
        timezone_name,
        config,
        max_round,
        application_states,
        unknown_interview_visibility,
    )
    attribution = _build_attribution(
        deduped,
        exceptions,
        selected_interviews,
        people,
        as_of,
        timezone_name,
        config,
    )
    evidence = _build_evidence(
        deduped,
        visible_interviews,
        period_selected_interviews,
        decision_selected_interviews,
        validated if interview_evidence_complete else set(),
        catalog,
        candidate_rounds,
        unknown_interview_visibility,
        start_at,
        end_at,
        as_of,
        timezone_name,
    )
    missing_fields: list[str] = []
    if any(not item.get("creator_id") for item in deduped):
        missing_fields.append("applications.creator_id")
    if missing_talent_count:
        missing_fields.append("applications.talent_id")
    if any(not item.get("stage_time_list") for item in deduped):
        missing_fields.append("applications.stage_time_list")
    if not interview_evidence_complete:
        missing_fields.append("interviews")
    if any(item.get("canonical_round") is None for item in visible_interviews):
        missing_fields.append("interviews.canonical_round")
    if historical_stage_unknown:
        missing_fields.append("applications.stage_at_cutoff")
    if historical_active_unknown:
        missing_fields.append("applications.active_status_at_cutoff")
    if excluded_unknown_creation:
        missing_fields.append("applications.create_time")
    if unknown_interview_visibility:
        missing_fields.append("interviews.arrangement_create_time")
    if any(not item.get("job_id") for item in input_applications):
        missing_fields.append("applications.job_id")
    warnings = []
    if duplicate_count:
        warnings.append(f"检测到{duplicate_count}条重复投递，主看板已按候选人去重。")
    if other_job_count:
        warnings.append(
            f"已排除{other_job_count}条不属于job_id={job_id}的投递。"
        )
    if excluded_after_cutoff:
        warnings.append(
            f"历史截点前去重：已排除{excluded_after_cutoff}条截点后新增投递。"
        )
    if excluded_unknown_creation:
        warnings.append(
            f"{excluded_unknown_creation}条投递缺少创建时间，"
            "无法确认历史截点可见性，已从严格历史统计排除。"
        )
    if unknown_interview_visibility:
        warnings.append(
            f"{len(unknown_interview_visibility)}个候选人轮次缺少安排创建时间；"
            "已从下一轮安排率分母和SLA归因排除。"
        )
    round_warning_count = sum(
        bool(item.get("round_warning"))
        for item in normalized_interviews
    )
    if round_warning_count:
        warnings.append(
            f"{round_warning_count}条面试存在轮次映射冲突或缺失，"
            "未强制归入一面。"
        )
    if missing_fields:
        warnings.append("存在关键字段缺失；缺失字段不得用当前阶段推断。")
    if explicit_creator_filter:
        scope_label = "指定创建人"
    else:
        scope_label = raw.get("request", {}).get("scope", {}).get("label")
    if not scope_label:
        scope_label = "指定创建人" if requested_creator_ids else "岗位整体"
    meta = {
        "job_id": job_id,
        "job_name": raw.get("job", {}).get("name") or "未命名岗位",
        "period_start": start,
        "period_end": end,
        "period_days": days,
        "period_mode": mode,
        "timezone": timezone_name,
        "snapshot_at": snapshot_at.isoformat(),
        "analysis_as_of": as_of.isoformat(),
        "scope_label": scope_label,
        "counting_unit": "unique_candidate_by_job_and_talent",
    }
    analysis = {
        "meta": meta,
        "coverage": coverage,
        "activity": activity,
        "cohort": cohort,
        "rounds": rounds,
        "inventory": dict(
            sorted(inventory.items(), key=lambda item: (-item[1], item[0]))
        ),
        "exceptions": exceptions,
        "attribution": attribution,
        "evidence": evidence,
        "insights": [],
        "quality": {
            "input_applications": len(input_applications),
            "job_applications": len(job_applications),
            "eligible_at_cutoff_applications": len(
                eligible_job_applications
            ),
            "excluded_after_cutoff_applications": excluded_after_cutoff,
            "excluded_unknown_creation_applications": (
                excluded_unknown_creation
            ),
            "excluded_other_job_applications": other_job_count,
            "excluded_missing_talent_id": missing_talent_count,
            "scoped_unique_candidates": len(deduped),
            "duplicate_applications": duplicate_count,
            "missing_fields": sorted(set(missing_fields)),
            "warnings": warnings,
            "data_sources": raw.get("source", {}),
            "round_mapping_warnings": [
                {
                    "interview_id": item.get("id"),
                    "warning": item.get("round_warning"),
                }
                for item in normalized_interviews
                if item.get("round_warning")
            ],
        },
    }
    analysis["insights"] = _build_insights(rounds, coverage, attribution)
    return analysis


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Analyze a normalized, read-only Lark Hire JSON export."
    )
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--start", required=True)
    parser.add_argument("--end", required=True)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--creator-id", action="append", default=[])
    parser.add_argument("--output-dir", required=True, type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    raw = json.loads(args.input.read_text(encoding="utf-8"))
    config = load_config(args.config)
    creator_ids = set(args.creator_id) if args.creator_id else None
    analysis = build_analysis(
        raw,
        args.start,
        args.end,
        config,
        creator_ids,
    )
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "analysis.json").write_text(
        json.dumps(analysis, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (args.output_dir / "exceptions.json").write_text(
        json.dumps(analysis["exceptions"], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "ok": True,
                "period_mode": analysis["meta"]["period_mode"],
                "candidates": analysis["quality"]["scoped_unique_candidates"],
                "exceptions": len(analysis["exceptions"]),
                "output_dir": str(args.output_dir),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

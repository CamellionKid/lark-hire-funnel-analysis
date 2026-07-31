from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path


SCRIPTS_DIR = Path(__file__).resolve().parents[1]


def load_script(name: str):
    path = SCRIPTS_DIR / f"{name}.py"
    assert path.exists(), f"missing implementation: {path.name}"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ts(value: str) -> int:
    return int(datetime.fromisoformat(value).timestamp() * 1000)


def base_raw() -> dict:
    return {
        "job": {"id": "job-1", "name": "流体仿真工程师", "hc": 1},
        "snapshot": {
            "at": "2026-07-30T10:00:00+08:00",
            "timezone": "Asia/Shanghai",
        },
        "processes": [
            {
                "id": "process-1",
                "stages": [
                    {"id": "screen", "name": "简历评估", "type": 2},
                    {"id": "interview", "name": "面试", "type": 4},
                    {"id": "offer", "name": "Offer", "type": 5},
                ],
            }
        ],
        "people": {
            "creator-a": {"name": "招聘协助人甲"},
            "creator-b": {"name": "招聘协助人乙"},
        },
        "applications": [
            {
                "id": "app-1-old",
                "job_id": "job-1",
                "talent_id": "talent-1",
                "talent_name": "候选人甲",
                "creator_id": "creator-a",
                "active_status": 2,
                "create_time": ts("2026-07-20T09:00:00+08:00"),
                "modify_time": ts("2026-07-24T09:00:00+08:00"),
                "stage": {"id": "screen", "name": "简历评估"},
                "stage_time_list": [
                    {"stage_id": "screen", "time": ts("2026-07-20T09:00:00+08:00")}
                ],
            },
            {
                "id": "app-1",
                "job_id": "job-1",
                "talent_id": "talent-1",
                "talent_name": "候选人甲",
                "creator_id": "creator-a",
                "active_status": 1,
                "create_time": ts("2026-07-23T09:00:00+08:00"),
                "modify_time": ts("2026-07-30T09:00:00+08:00"),
                "stage": {"id": "interview", "name": "面试"},
                "stage_time_list": [
                    {"stage_id": "screen", "time": ts("2026-07-23T09:00:00+08:00")},
                    {"stage_id": "interview", "time": ts("2026-07-25T09:00:00+08:00")},
                ],
            },
            {
                "id": "app-2",
                "job_id": "job-1",
                "talent_id": "talent-2",
                "talent_name": "候选人乙",
                "creator_id": "creator-a",
                "active_status": 1,
                "create_time": ts("2026-07-24T09:00:00+08:00"),
                "modify_time": ts("2026-07-29T09:00:00+08:00"),
                "stage": {"id": "interview", "name": "面试"},
                "stage_time_list": [
                    {"stage_id": "screen", "time": ts("2026-07-24T09:00:00+08:00")},
                    {"stage_id": "interview", "time": ts("2026-07-26T09:00:00+08:00")},
                ],
            },
            {
                "id": "app-3",
                "job_id": "job-1",
                "talent_id": "talent-3",
                "talent_name": "候选人丙",
                "creator_id": "creator-b",
                "active_status": 1,
                "create_time": ts("2026-07-25T09:00:00+08:00"),
                "modify_time": ts("2026-07-30T09:00:00+08:00"),
                "stage": {"id": "interview", "name": "面试"},
                "stage_time_list": [
                    {"stage_id": "screen", "time": ts("2026-07-25T09:00:00+08:00")},
                    {"stage_id": "interview", "time": ts("2026-07-27T09:00:00+08:00")},
                ],
            },
            {
                "id": "app-4",
                "job_id": "job-1",
                "talent_id": "talent-4",
                "talent_name": "候选人丁",
                "creator_id": "creator-b",
                "active_status": 1,
                "create_time": ts("2026-07-26T09:00:00+08:00"),
                "modify_time": ts("2026-07-30T09:00:00+08:00"),
                "stage": {"id": "screen", "name": "简历评估"},
                "stage_time_list": [
                    {"stage_id": "screen", "time": ts("2026-07-26T09:00:00+08:00")}
                ],
            },
        ],
        "interviews": [
            {
                "id": "interview-1",
                "application_id": "app-1",
                "begin_time": ts("2026-07-27T09:00:00+08:00"),
                "end_time": ts("2026-07-27T10:00:00+08:00"),
                "round": 0,
                "interview_round_type": {"name": {"zh_cn": "专业初试"}},
                "interview_round_summary": 4,
                "feedback_submit_time": ts("2026-07-27T12:00:00+08:00"),
                "interview_record_list": [
                    {"commit_status": 1, "conclusion": 1}
                ],
            },
            {
                "id": "interview-2",
                "application_id": "app-2",
                "begin_time": ts("2026-07-28T09:00:00+08:00"),
                "end_time": ts("2026-07-28T10:00:00+08:00"),
                "round": 0,
                "interview_round_type": {"name": {"zh_cn": "技术一面"}},
                "interview_round_summary": 5,
                "feedback_submit_time": ts("2026-07-28T12:00:00+08:00"),
                "interview_record_list": [
                    {"commit_status": 1, "conclusion": 2}
                ],
            },
            {
                "id": "interview-3",
                "application_id": "app-3",
                "begin_time": ts("2026-07-27T09:00:00+08:00"),
                "end_time": ts("2026-07-27T10:00:00+08:00"),
                "round": 1,
                "interview_round_type": {"name": {"zh_cn": "主管复试"}},
                "interview_round_summary": 3,
                "interview_record_list": [
                    {"commit_status": 2, "conclusion": 4}
                ],
            },
            {
                "id": "interview-4",
                "application_id": "app-1",
                "begin_time": ts("2026-07-30T15:00:00+08:00"),
                "end_time": ts("2026-07-30T16:00:00+08:00"),
                "round": 2,
                "interview_round_type": {"name": {"zh_cn": "综合二面"}},
                "interview_round_summary": 2,
                "interview_record_list": [],
            },
        ],
    }


class AnalyzeHireTests(unittest.TestCase):
    def test_period_routing_uses_inclusive_days(self):
        module = load_script("analyze_hire")
        self.assertEqual(module.classify_period(8), "weekly")
        self.assertEqual(module.classify_period(15), "biweekly")
        self.assertEqual(module.classify_period(24), "monthly")
        self.assertEqual(module.classify_period(46), "monthly_blocks")

    def test_period_buckets_expose_normalization_and_partial_lengths(self):
        module = load_script("analyze_hire")
        biweekly = module.build_analysis(
            base_raw(),
            "2026-07-16",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        self.assertEqual(
            [bucket["days"] for bucket in biweekly["activity"]["buckets"]],
            [7, 8],
        )
        self.assertEqual(
            biweekly["activity"]["buckets"][1]["per_7_days"]["applications"],
            3.5,
        )
        monthly = module.build_analysis(
            base_raw(),
            "2026-07-07",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        self.assertEqual(
            [bucket["days"] for bucket in monthly["activity"]["buckets"]],
            [7, 7, 7, 3],
        )
        self.assertIs(monthly["activity"]["buckets"][-1]["partial"], True)
        long_period = module.build_analysis(
            base_raw(),
            "2026-06-15",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        self.assertEqual(
            [bucket["days"] for bucket in long_period["activity"]["buckets"]],
            [30, 16],
        )
        self.assertIs(long_period["activity"]["buckets"][-1]["partial"], True)
        self.assertEqual(
            [
                bucket["days"]
                for bucket in long_period["activity"]["detail_buckets"]
            ],
            [7, 7, 7, 7, 7, 7, 4],
        )

    def test_dedupe_keeps_latest_active_application(self):
        module = load_script("analyze_hire")
        kept, duplicates = module.dedupe_applications(base_raw()["applications"])
        self.assertEqual(len(kept), 4)
        self.assertEqual(duplicates, 1)
        self.assertEqual(
            {item["id"] for item in kept},
            {"app-1", "app-2", "app-3", "app-4"},
        )

    def test_round_aliases_override_mixed_zero_and_one_based_numbers(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        rounds = module.normalize_interview_rounds(
            raw["interviews"],
            module.DEFAULT_CONFIG,
        )
        self.assertEqual(
            [item["canonical_round"] for item in rounds],
            [1, 1, 2, 2],
        )

    def test_process_order_precedes_ambiguous_numeric_round(self):
        module = load_script("analyze_hire")
        processes = [
            {
                "id": "process-1",
                "stages": [
                    {
                        "id": "interview",
                        "type": 4,
                        "interview_round_type_list": [
                            {
                                "id": "round-a",
                                "name": {"zh_cn": "算法交流"},
                                "order": 0,
                            },
                            {
                                "id": "round-b",
                                "name": {"zh_cn": "负责人交流"},
                                "order": 1,
                            },
                        ],
                    }
                ],
            }
        ]
        interviews = [
            {
                "id": "ambiguous",
                "round": 1,
                "interview_round_type": {
                    "id": "round-b",
                    "name": {"zh_cn": "负责人交流"},
                },
            }
        ]
        normalized = module.normalize_interview_rounds(
            interviews,
            module.DEFAULT_CONFIG,
            processes,
        )
        self.assertEqual(normalized[0]["canonical_round"], 2)
        self.assertEqual(normalized[0]["round_source"], "process_order")

    def test_process_order_mapping_is_scoped_when_round_ids_are_reused(self):
        module = load_script("analyze_hire")
        processes = [
            {
                "id": "process-a",
                "round_types": [
                    {"id": "shared", "name": "架构交流", "order": 0}
                ],
            },
            {
                "id": "process-b",
                "round_types": [
                    {"id": "other", "name": "业务交流", "order": 0},
                    {"id": "shared", "name": "架构交流", "order": 1},
                ],
            },
        ]
        normalized = module.normalize_interview_rounds(
            [
                {
                    "id": "a",
                    "process_id": "process-a",
                    "interview_round_type": {"id": "shared"},
                },
                {
                    "id": "b",
                    "process_id": "process-b",
                    "interview_round_type": {"id": "shared"},
                },
            ],
            module.DEFAULT_CONFIG,
            processes,
        )
        self.assertEqual(
            [item["canonical_round"] for item in normalized],
            [1, 2],
        )

    def test_unknown_round_is_not_silently_assigned_to_first_round(self):
        module = load_script("analyze_hire")
        normalized = module.normalize_interview_rounds(
            [{"id": "unknown-round"}],
            module.DEFAULT_CONFIG,
            [],
        )
        self.assertIsNone(normalized[0]["canonical_round"])
        self.assertEqual(normalized[0]["round_source"], "unknown")
        self.assertIn("缺少轮次证据", normalized[0]["round_warning"])

    def test_zero_based_detection_is_scoped_by_interview_process(self):
        module = load_script("analyze_hire")
        interviews = [
            {"id": "a0", "process_id": "process-a", "round": 0},
            {"id": "a1", "process_id": "process-a", "round": 1},
            {"id": "b1", "process_id": "process-b", "round": 1},
        ]
        normalized = module.normalize_interview_rounds(
            interviews,
            module.DEFAULT_CONFIG,
            [],
        )
        self.assertEqual(
            [item["canonical_round"] for item in normalized],
            [1, 2, 1],
        )

    def test_partial_or_conflicting_feedback_is_not_an_explicit_result(self):
        module = load_script("analyze_hire")
        as_of = datetime.fromisoformat("2026-07-30T10:00:00+08:00")
        interview = {
            "end_time": ts("2026-07-29T10:00:00+08:00"),
            "interview_round_summary": 8,
            "interview_record_list": [
                {"commit_status": 1, "conclusion": 1},
                {"commit_status": 1, "conclusion": 2},
            ],
        }
        self.assertEqual(
            module.classify_interview_status(interview, as_of),
            "conflict",
        )

    def test_summary_cannot_override_partial_or_conflicting_interviewers(self):
        module = load_script("analyze_hire")
        as_of = datetime.fromisoformat("2026-07-30T10:00:00+08:00")
        conflict = {
            "end_time": ts("2026-07-29T10:00:00+08:00"),
            "interview_round_summary": 4,
            "interview_record_list": [
                {"commit_status": 1, "conclusion": 1},
                {"commit_status": 1, "conclusion": 2},
            ],
        }
        partial = {
            "end_time": ts("2026-07-29T10:00:00+08:00"),
            "interview_record_list": [
                {"commit_status": 1, "conclusion": 1},
                {"commit_status": 2, "conclusion": 0},
            ],
        }
        self.assertEqual(
            module.classify_interview_status(conflict, as_of),
            "conflict",
        )
        self.assertEqual(
            module.classify_interview_status(partial, as_of),
            "partial_feedback",
        )

    def test_iso_interview_times_are_supported_in_latest_selection(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["interviews"][0].update(
            {
                "begin_time": "2026-07-27T09:00:00+08:00",
                "end_time": "2026-07-27T10:00:00+08:00",
                "biz_modify_time": "2026-07-27T12:00:00+08:00",
            }
        )
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        self.assertEqual(analysis["rounds"]["1"]["arranged"], 2)

    def test_cancelled_interview_has_no_attendance_denominator(self):
        module = load_script("analyze_hire")
        as_of = datetime.fromisoformat("2026-07-30T10:00:00+08:00")
        metrics = module._round_metrics(
            {
                ("talent-1", 1): {
                    "cancelled": True,
                    "end_time": ts("2026-07-29T10:00:00+08:00"),
                }
            },
            as_of,
            "Asia/Shanghai",
        )
        self.assertEqual(metrics["1"]["arranged"], 1)
        self.assertEqual(metrics["1"]["elapsed"], 0)
        self.assertIsNone(metrics["1"]["attendance_rate"])

    def test_missing_interviewer_record_forces_partial_feedback(self):
        module = load_script("analyze_hire")
        as_of = datetime.fromisoformat("2026-07-30T10:00:00+08:00")
        interview = {
            "end_time": ts("2026-07-29T10:00:00+08:00"),
            "interviewer_id_list": ["interviewer-1", "interviewer-2"],
            "interview_record_list": [
                {
                    "interviewer_id": "interviewer-1",
                    "commit_status": 1,
                    "conclusion": 1,
                }
            ],
        }
        self.assertEqual(
            module.classify_interview_status(interview, as_of),
            "partial_feedback",
        )

    def test_missing_interviewer_record_triggers_feedback_sla_not_decision_sla(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["interviews"][2].update(
            {
                "interviewer_id_list": [
                    "interviewer-1",
                    "interviewer-2",
                ],
                "feedback_submit_time": ts(
                    "2026-07-27T11:00:00+08:00"
                ),
                "interview_record_list": [
                    {
                        "interviewer_id": "interviewer-1",
                        "commit_status": 1,
                        "conclusion": 1,
                    }
                ],
            }
        )
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        types = {
            item["type"]
            for item in analysis["exceptions"]
            if item["application_id"] == "app-3"
        }
        self.assertIn("interview_feedback_overdue", types)
        self.assertNotIn("decision_after_feedback_overdue", types)

    def test_period_rounds_exclude_historical_interviews_but_coverage_keeps_evidence(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["applications"].append(
            {
                "id": "app-5",
                "job_id": "job-1",
                "talent_id": "talent-5",
                "talent_name": "候选人戊",
                "creator_id": "creator-a",
                "active_status": 1,
                "create_time": ts("2026-06-01T09:00:00+08:00"),
                "modify_time": ts("2026-07-30T09:00:00+08:00"),
                "stage": {"id": "interview", "name": "面试"},
                "stage_time_list": [
                    {
                        "stage_id": "interview",
                        "time": ts("2026-06-01T09:00:00+08:00"),
                    }
                ],
            }
        )
        raw["interviews"].append(
            {
                "id": "interview-old",
                "application_id": "app-5",
                "begin_time": ts("2026-06-05T09:00:00+08:00"),
                "end_time": ts("2026-06-05T10:00:00+08:00"),
                "round": 0,
                "interview_round_type": {"name": {"zh_cn": "技术一面"}},
                "interview_round_summary": 4,
            }
        )
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        self.assertEqual(analysis["rounds"]["1"]["arranged"], 2)
        self.assertEqual(analysis["coverage"]["validated_candidates"], 2)

    def test_next_round_rate_uses_same_period_candidate_set_as_round_metrics(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["interviews"][0]["begin_time"] = ts(
            "2026-07-20T09:00:00+08:00"
        )
        raw["interviews"][0]["end_time"] = ts(
            "2026-07-20T10:00:00+08:00"
        )
        raw["interviews"][0]["feedback_submit_time"] = ts(
            "2026-07-20T12:00:00+08:00"
        )
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        first = analysis["rounds"]["1"]
        self.assertEqual(first["passed"], 0)
        self.assertEqual(first["next_round_arranged"], 0)
        self.assertIsNone(first["next_round_arrangement_rate"])

    def test_future_same_round_record_does_not_overwrite_historical_result(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["snapshot"]["at"] = "2026-08-10T10:00:00+08:00"
        raw["interviews"].append(
            {
                "id": "interview-future-replan",
                "application_id": "app-1",
                "begin_time": ts("2026-08-05T09:00:00+08:00"),
                "end_time": ts("2026-08-05T10:00:00+08:00"),
                "round": 0,
                "interview_round_type": {"name": {"zh_cn": "技术一面"}},
                "interview_round_summary": 2,
            }
        )
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        self.assertEqual(analysis["rounds"]["1"]["arranged"], 2)
        self.assertEqual(analysis["coverage"]["validated_candidates"], 1)

    def test_historical_cutoff_filters_future_application_before_dedupe(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["snapshot"]["at"] = "2026-08-10T10:00:00+08:00"
        raw["applications"].append(
            {
                "id": "app-1-future",
                "job_id": "job-1",
                "talent_id": "talent-1",
                "talent_name": "候选人甲",
                "creator_id": "creator-a",
                "active_status": 1,
                "create_time": ts("2026-08-05T09:00:00+08:00"),
                "modify_time": ts("2026-08-06T09:00:00+08:00"),
                "stage": {"id": "offer", "name": "Offer"},
                "stage_time_list": [
                    {
                        "stage_id": "offer",
                        "time": ts("2026-08-05T09:00:00+08:00"),
                    }
                ],
            }
        )
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        self.assertEqual(analysis["coverage"]["validated_candidates"], 1)
        self.assertEqual(
            analysis["quality"]["excluded_after_cutoff_applications"],
            1,
        )

    def test_historical_inventory_and_cohort_ignore_later_stage_and_offer(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["snapshot"]["at"] = "2026-08-10T10:00:00+08:00"
        raw["applications"][1]["stage"] = {"id": "offer", "name": "Offer"}
        raw["applications"][1]["stage_time_list"].append(
            {
                "stage_id": "offer",
                "time": ts("2026-08-05T09:00:00+08:00"),
            }
        )
        raw["applications"][1]["offer"] = {
            "create_time": ts("2026-08-05T09:00:00+08:00")
        }
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        self.assertEqual(analysis["inventory"]["面试"], 3)
        self.assertNotIn("Offer", analysis["inventory"])
        self.assertEqual(analysis["cohort"]["offers"], 0)

    def test_historical_screening_sla_uses_stage_at_cutoff(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["snapshot"]["at"] = "2026-08-10T10:00:00+08:00"
        raw["applications"][-1]["stage"] = {"id": "offer", "name": "Offer"}
        raw["applications"][-1]["stage_time_list"].append(
            {
                "stage_id": "offer",
                "time": ts("2026-08-05T09:00:00+08:00"),
            }
        )
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        self.assertTrue(
            any(
                item["type"] == "resume_screen_overdue"
                and item["application_id"] == "app-4"
                for item in analysis["exceptions"]
            )
        )

    def test_unknown_historical_future_arrangement_is_not_overdue_or_denominator(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["snapshot"]["at"] = "2026-08-10T10:00:00+08:00"
        raw["interviews"][-1]["begin_time"] = ts(
            "2026-08-01T15:00:00+08:00"
        )
        raw["interviews"][-1]["end_time"] = ts(
            "2026-08-01T16:00:00+08:00"
        )
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        first = analysis["rounds"]["1"]
        self.assertEqual(first["next_round_visibility_unknown"], 1)
        self.assertEqual(first["next_round_arranged"], 0)
        self.assertIsNone(first["next_round_arrangement_rate"])
        self.assertFalse(
            any(
                item["type"] == "next_round_overdue"
                and item["application_id"] == "app-1"
                for item in analysis["exceptions"]
            )
        )
        self.assertIn(
            "interviews.arrangement_create_time",
            analysis["quality"]["missing_fields"],
        )

    def test_unknown_future_round_still_defines_nonfinal_previous_round(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["snapshot"]["at"] = "2026-08-10T10:00:00+08:00"
        raw["applications"] = [
            item for item in raw["applications"] if item["id"] == "app-1"
        ]
        raw["interviews"] = [
            raw["interviews"][0],
            {
                **raw["interviews"][-1],
                "begin_time": ts("2026-08-01T15:00:00+08:00"),
                "end_time": ts("2026-08-01T16:00:00+08:00"),
            },
        ]
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        first = analysis["rounds"]["1"]
        self.assertIs(first["next_round_applicable"], True)
        self.assertEqual(first["next_round_visibility_unknown"], 1)
        self.assertEqual(
            len(analysis["evidence"]["unknown_interview_visibility"]),
            1,
        )

    def test_known_next_round_arrangement_overrides_later_unknown_record(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["snapshot"]["at"] = "2026-08-10T10:00:00+08:00"
        raw["interviews"].append(
            {
                **raw["interviews"][-1],
                "id": "interview-unknown-later",
                "begin_time": ts("2026-08-01T15:00:00+08:00"),
                "end_time": ts("2026-08-01T16:00:00+08:00"),
            }
        )
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        first = analysis["rounds"]["1"]
        self.assertEqual(first["next_round_arranged"], 1)
        self.assertEqual(first["next_round_visibility_unknown"], 0)
        self.assertEqual(
            analysis["evidence"]["unknown_interview_visibility"],
            [],
        )

    def test_explicit_next_round_overrides_cancelled_replan_and_unknown_record(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["snapshot"]["at"] = "2026-08-10T10:00:00+08:00"
        raw["applications"] = [
            item for item in raw["applications"] if item["id"] == "app-1"
        ]
        completed_second = {
            "id": "interview-second-passed",
            "application_id": "app-1",
            "begin_time": ts("2026-07-28T09:00:00+08:00"),
            "end_time": ts("2026-07-28T10:00:00+08:00"),
            "round": 1,
            "interview_round_type": {"name": {"zh_cn": "综合二面"}},
            "interview_round_summary": 4,
            "interview_record_list": [
                {"commit_status": 1, "conclusion": 1}
            ],
        }
        cancelled_second = {
            **completed_second,
            "id": "interview-second-cancelled",
            "begin_time": ts("2026-07-29T09:00:00+08:00"),
            "end_time": ts("2026-07-29T10:00:00+08:00"),
            "cancelled": True,
            "interview_record_list": [],
        }
        unknown_second = {
            **completed_second,
            "id": "interview-second-unknown",
            "begin_time": ts("2026-08-01T09:00:00+08:00"),
            "end_time": ts("2026-08-01T10:00:00+08:00"),
            "interview_round_summary": 2,
            "interview_record_list": [],
        }
        raw["interviews"] = [
            raw["interviews"][0],
            completed_second,
            cancelled_second,
            unknown_second,
        ]
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        first = analysis["rounds"]["1"]
        self.assertEqual(first["next_round_arranged"], 1)
        self.assertEqual(first["next_round_visibility_unknown"], 0)
        self.assertEqual(
            analysis["evidence"]["unknown_interview_visibility"],
            [],
        )

    def test_missing_interviews_reports_unknown_validated_coverage(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["interviews"] = []
        raw["source"] = {"interviews": "unavailable"}
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        self.assertIsNone(analysis["coverage"]["validated_candidates"])
        self.assertIsNone(analysis["coverage"]["validated_coverage_per_hc"])
        self.assertIn("interviews", analysis["quality"]["missing_fields"])

    def test_missing_stage_history_does_not_create_fake_screening_sla(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["applications"][-1]["stage_time_list"] = []
        raw["applications"][-1]["modify_time"] = ts(
            "2026-07-20T09:00:00+08:00"
        )
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        self.assertFalse(
            any(
                item["type"] == "resume_screen_overdue"
                and item["application_id"] == "app-4"
                for item in analysis["exceptions"]
            )
        )
        self.assertIn(
            "applications.stage_time_list",
            analysis["quality"]["missing_fields"],
        )

    def test_other_job_applications_are_excluded_from_single_job_analysis(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["applications"].append(
            {
                "id": "other-app",
                "job_id": "job-2",
                "talent_id": "other-talent",
                "talent_name": "其他岗位候选人",
                "creator_id": "creator-a",
                "active_status": 1,
                "create_time": ts("2026-07-25T09:00:00+08:00"),
                "stage": {"id": "screen", "name": "简历评估"},
                "stage_time_list": [
                    {
                        "stage_id": "screen",
                        "time": ts("2026-07-25T09:00:00+08:00"),
                    }
                ],
            }
        )
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        self.assertEqual(analysis["quality"]["scoped_unique_candidates"], 4)
        self.assertEqual(
            analysis["quality"]["excluded_other_job_applications"],
            1,
        )

    def test_missing_talent_id_is_excluded_from_strict_candidate_unit(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["applications"].append(
            {
                "id": "missing-talent",
                "job_id": "job-1",
                "active_status": 1,
                "create_time": ts("2026-07-25T09:00:00+08:00"),
                "stage": {"id": "screen"},
                "stage_time_list": [
                    {
                        "stage_id": "screen",
                        "time": ts("2026-07-25T09:00:00+08:00"),
                    }
                ],
            }
        )
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        self.assertEqual(analysis["quality"]["scoped_unique_candidates"], 4)
        self.assertEqual(
            analysis["quality"]["excluded_missing_talent_id"],
            1,
        )
        self.assertIn(
            "applications.talent_id",
            analysis["quality"]["missing_fields"],
        )

    def test_no_show_is_not_counted_as_completed_interview_action(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["interviews"][0]["interview_round_summary"] = 6
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        self.assertEqual(
            analysis["activity"]["first_interviews_completed"],
            1,
        )

    def test_system_stage_does_not_imply_resume_evaluation(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["processes"][0]["stages"].append(
            {"id": "system", "name": "系统阶段", "type": 255}
        )
        raw["applications"][-1]["stage"] = {
            "id": "system",
            "name": "系统阶段",
        }
        raw["applications"][-1]["stage_time_list"] = [
            {
                "stage_id": "system",
                "time": ts("2026-07-26T09:00:00+08:00"),
            }
        ]
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        self.assertEqual(analysis["cohort"]["resume_evaluated"], 3)

    def test_analysis_separates_raw_stage_coverage_from_validated_coverage(self):
        module = load_script("analyze_hire")
        analysis = module.build_analysis(
            base_raw(),
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        self.assertEqual(analysis["coverage"]["raw_interview_stage_candidates"], 3)
        self.assertEqual(analysis["coverage"]["validated_candidates"], 1)
        self.assertEqual(analysis["coverage"]["raw_coverage_per_hc"], 3.0)
        self.assertEqual(analysis["coverage"]["validated_coverage_per_hc"], 1.0)
        self.assertEqual(analysis["rounds"]["1"]["arranged"], 2)
        self.assertEqual(analysis["rounds"]["1"]["explicit_results"], 2)
        self.assertEqual(analysis["rounds"]["1"]["pass_rate"], 0.5)
        self.assertEqual(analysis["rounds"]["1"]["attendance_rate"], 1.0)
        self.assertEqual(analysis["rounds"]["1"]["next_round_arranged"], 1)
        self.assertEqual(
            analysis["rounds"]["1"]["next_round_arrangement_rate"],
            1.0,
        )
        self.assertEqual(analysis["rounds"]["2"]["arranged"], 2)
        self.assertEqual(analysis["rounds"]["2"]["explicit_results"], 0)
        self.assertIs(
            analysis["rounds"]["2"]["next_round_applicable"],
            False,
        )
        self.assertIsNone(
            analysis["rounds"]["2"]["next_round_arrangement_rate"]
        )

    def test_period_activity_is_not_reported_as_cohort_conversion(self):
        module = load_script("analyze_hire")
        analysis = module.build_analysis(
            base_raw(),
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        self.assertIs(analysis["activity"]["is_same_cohort"], False)
        self.assertIs(analysis["cohort"]["is_same_cohort"], True)
        self.assertEqual(analysis["activity"]["applications_created"], 4)
        self.assertEqual(analysis["cohort"]["created_candidates"], 4)

    def test_explicit_creator_filter_overrides_raw_overall_scope_label(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["request"] = {"scope": {"label": "岗位整体"}}
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
            creator_ids={"creator-a"},
        )
        self.assertEqual(analysis["meta"]["scope_label"], "指定创建人")
        self.assertEqual(analysis["quality"]["scoped_unique_candidates"], 2)

    def test_overdue_feedback_and_creator_attribution_are_computed(self):
        module = load_script("analyze_hire")
        analysis = module.build_analysis(
            base_raw(),
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        overdue = [
            item
            for item in analysis["exceptions"]
            if item["type"] == "interview_feedback_overdue"
        ]
        self.assertEqual(
            [item["candidate_name"] for item in overdue],
            ["候选人丙"],
        )
        by_creator = {
            item["creator_id"]: item
            for item in analysis["attribution"]["creators"]
        }
        self.assertGreaterEqual(by_creator["creator-b"]["overdue_count"], 1)
        self.assertEqual(by_creator["creator-b"]["candidate_count"], 2)

    def test_interviewer_and_responsibility_attribution_are_separate(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["people"]["interviewer-1"] = {"name": "面试官甲"}
        raw["interviews"][2]["interview_record_list"] = [
            {
                "interviewer_id": "interviewer-1",
                "commit_status": 2,
                "conclusion": 0,
            }
        ]
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        interviewer = analysis["attribution"]["interviewers"][0]
        self.assertEqual(interviewer["interviewer_name"], "面试官甲")
        self.assertEqual(interviewer["assigned_count"], 1)
        self.assertEqual(interviewer["overdue_feedback_count"], 1)
        self.assertTrue(analysis["attribution"]["responsible_parties"])

    def test_business_day_sla_and_historical_snapshot_are_explicit(self):
        module = load_script("analyze_hire")
        friday = datetime.fromisoformat("2026-07-31T12:00:00+08:00")
        self.assertEqual(
            module._business_day_due(friday, 2).date().isoformat(),
            "2026-08-04",
        )
        analysis = module.build_analysis(
            base_raw(),
            "2026-07-23",
            "2026-07-27",
            module.DEFAULT_CONFIG,
        )
        self.assertTrue(
            analysis["meta"]["analysis_as_of"].startswith(
                "2026-07-27T23:59:59"
            )
        )

    def test_completed_feedback_without_decision_triggers_decision_sla(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["interviews"][2].update(
            {
                "interview_round_summary": 3,
                "feedback_submit_time": ts("2026-07-27T11:00:00+08:00"),
                "interview_record_list": [
                    {"commit_status": 1, "conclusion": 1}
                ],
            }
        )
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        self.assertTrue(
            any(
                item["type"] == "decision_after_feedback_overdue"
                for item in analysis["exceptions"]
            )
        )

    def test_cancelled_next_round_does_not_suppress_rearrangement_sla(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["interviews"][3]["cancelled"] = True
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        self.assertTrue(
            any(
                item["type"] == "next_round_overdue"
                and item["application_id"] == "app-1"
                for item in analysis["exceptions"]
            )
        )

    def test_conflicting_feedback_is_immediate_p1_exception(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["interviews"][0].update(
            {
                "end_time": ts("2026-07-30T09:30:00+08:00"),
                "interview_round_summary": 8,
                "interview_record_list": [
                    {"commit_status": 1, "conclusion": 1},
                    {"commit_status": 1, "conclusion": 2},
                ],
            }
        )
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        conflicts = [
            item
            for item in analysis["exceptions"]
            if item["type"] == "interview_feedback_conflict"
        ]
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0]["severity"], "P1")

    def test_analysis_includes_candidate_level_metric_evidence(self):
        module = load_script("analyze_hire")
        analysis = module.build_analysis(
            base_raw(),
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        self.assertEqual(
            len(analysis["evidence"]["validated_candidates"]),
            analysis["coverage"]["validated_candidates"],
        )
        first_evidence = analysis["evidence"]["rounds"]["1"]
        self.assertEqual(
            len(first_evidence["passed"]),
            analysis["rounds"]["1"]["passed"],
        )
        self.assertTrue(
            all(
                item.get("application_id") and item.get("talent_id")
                for item in first_evidence["passed"]
            )
        )

    def test_activity_evidence_keeps_all_repeated_interview_actions(self):
        module = load_script("analyze_hire")
        raw = base_raw()
        raw["interviews"].append(
            {
                "id": "interview-2-repeat",
                "application_id": "app-2",
                "begin_time": ts("2026-07-29T09:00:00+08:00"),
                "end_time": ts("2026-07-29T10:00:00+08:00"),
                "round": 0,
                "interview_round_type": {"name": {"zh_cn": "技术一面"}},
                "interview_round_summary": 4,
            }
        )
        analysis = module.build_analysis(
            raw,
            "2026-07-23",
            "2026-07-30",
            module.DEFAULT_CONFIG,
        )
        first_action_evidence = [
            item
            for item in analysis["evidence"]["activity"][
                "interviews_completed"
            ]
            if item["round"] == 1
        ]
        self.assertEqual(
            len(first_action_evidence),
            analysis["activity"]["first_interviews_completed"],
        )

    def test_cli_writes_analysis_and_named_exception_files(self):
        module = load_script("analyze_hire")
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            raw_path = temp / "raw.json"
            out_dir = temp / "out"
            raw_path.write_text(
                json.dumps(base_raw(), ensure_ascii=False),
                encoding="utf-8",
            )
            exit_code = module.main(
                [
                    "--input",
                    str(raw_path),
                    "--start",
                    "2026-07-23",
                    "--end",
                    "2026-07-30",
                    "--output-dir",
                    str(out_dir),
                ]
            )
            self.assertEqual(exit_code, 0)
            self.assertTrue((out_dir / "analysis.json").exists())
            self.assertTrue((out_dir / "exceptions.json").exists())


if __name__ == "__main__":
    unittest.main()

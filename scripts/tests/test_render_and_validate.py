from __future__ import annotations

import importlib.util
import hashlib
import json
import tempfile
import unittest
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


def sample_analysis() -> dict:
    return {
        "meta": {
            "job_id": "job-1",
            "job_name": "流体仿真工程师",
            "period_start": "2026-07-23",
            "period_end": "2026-07-30",
            "period_days": 8,
            "period_mode": "weekly",
            "snapshot_at": "2026-07-30T10:00:00+08:00",
            "scope_label": "岗位整体",
        },
        "coverage": {
            "hc": 1,
            "raw_interview_stage_candidates": 3,
            "validated_candidates": 1,
            "raw_coverage_per_hc": 3.0,
            "validated_coverage_per_hc": 1.0,
        },
        "activity": {
            "is_same_cohort": False,
            "applications_created": 4,
            "resume_evaluations": 4,
            "first_interviews_completed": 3,
            "second_interviews_completed": 0,
            "offers_created": 0,
            "buckets": [
                {"label": "07-23", "applications": 2, "interviews": 1, "offers": 0},
                {"label": "07-24", "applications": 2, "interviews": 2, "offers": 0},
            ],
        },
        "cohort": {
            "is_same_cohort": True,
            "created_candidates": 4,
            "resume_evaluated": 4,
            "first_arranged": 3,
            "first_explicit": 2,
            "first_passed": 1,
            "second_arranged": 1,
            "second_explicit": 0,
            "second_passed": 0,
            "offers": 0,
        },
        "rounds": {
            "1": {
                "arranged": 3,
                "elapsed": 3,
                "explicit_results": 2,
                "passed": 1,
                "failed": 1,
                "awaiting_feedback": 1,
                "conflict": 0,
                "future": 0,
                "no_show": 0,
                "cancelled": 0,
                "closure_rate": 2 / 3,
                "pass_rate": 0.5,
                "attendance_rate": 1.0,
                "next_round_arranged": 1,
                "next_round_arrangement_rate": 1.0,
            },
            "2": {
                "arranged": 1,
                "elapsed": 0,
                "explicit_results": 0,
                "passed": 0,
                "failed": 0,
                "awaiting_feedback": 0,
                "conflict": 0,
                "future": 1,
                "no_show": 0,
                "cancelled": 0,
                "closure_rate": None,
                "pass_rate": None,
                "attendance_rate": None,
                "next_round_arranged": 0,
                "next_round_arrangement_rate": None,
            },
        },
        "inventory": {"面试": 3, "简历评估": 1},
        "exceptions": [
            {
                "type": "interview_feedback_overdue",
                "severity": "P0",
                "candidate_name": "候选人丙",
                "application_id": "app-3",
                "creator_name": "招聘协助人乙",
                "age_hours": 72.0,
                "action": "催交一面评价",
            }
        ],
        "attribution": {
            "creators": [
                {
                    "creator_id": "creator-b",
                    "creator_name": "招聘协助人乙",
                    "candidate_count": 2,
                    "overdue_count": 1,
                    "overdue_rate": 0.5,
                    "median_stage_age_hours": 72.0,
                }
            ],
            "interviewers": [
                {
                    "interviewer_id": "interviewer-1",
                    "interviewer_name": "面试官甲",
                    "assigned_count": 2,
                    "submitted_count": 1,
                    "overdue_feedback_count": 1,
                    "conflict_count": 0
                }
            ],
            "responsible_parties": [
                {
                    "role": "面试官",
                    "exception_count": 1,
                    "primary_action": "补齐面试评价"
                }
            ]
        },
        "evidence": {
            "unknown_interview_visibility": [],
            "validated_candidates": [
                {
                    "talent_id": "talent-1",
                    "application_id": "app-1",
                    "candidate_name": "候选人甲",
                    "interview_id": "interview-1",
                    "round": 1,
                    "status": "passed",
                }
            ],
            "rounds": {
                "1": {
                    "passed": [
                        {
                            "talent_id": "talent-1",
                            "application_id": "app-1",
                        }
                    ],
                    "failed": [
                        {
                            "talent_id": "talent-2",
                            "application_id": "app-2",
                        }
                    ],
                    "awaiting_feedback": [
                        {
                            "talent_id": "talent-3",
                            "application_id": "app-3",
                        }
                    ],
                    "partial_feedback": [],
                    "conflict": [],
                    "future": [],
                    "in_progress": [],
                    "no_show": [],
                    "cancelled": [],
                },
                "2": {
                    "passed": [],
                    "failed": [],
                    "awaiting_feedback": [],
                    "partial_feedback": [],
                    "conflict": [],
                    "future": [
                        {
                            "talent_id": "talent-1",
                            "application_id": "app-1",
                        }
                    ],
                    "in_progress": [],
                    "no_show": [],
                    "cancelled": [],
                },
            },
            "cohort_applications": [
                {"talent_id": f"talent-{index}", "application_id": f"app-{index}"}
                for index in range(1, 5)
            ],
            "cohort": {
                "created_candidates": [
                    {"talent_id": f"talent-{index}", "application_id": f"app-{index}"}
                    for index in range(1, 5)
                ],
                "resume_evaluated": [
                    {"talent_id": f"talent-{index}", "application_id": f"app-{index}"}
                    for index in range(1, 5)
                ],
                "first_arranged": [
                    {"talent_id": f"talent-{index}", "application_id": f"app-{index}"}
                    for index in range(1, 4)
                ],
                "first_explicit": [
                    {"talent_id": f"talent-{index}", "application_id": f"app-{index}"}
                    for index in range(1, 3)
                ],
                "first_passed": [
                    {"talent_id": "talent-1", "application_id": "app-1"}
                ],
                "second_arranged": [
                    {"talent_id": "talent-1", "application_id": "app-1"}
                ],
                "second_explicit": [],
                "second_passed": [],
                "offers": [],
            },
            "activity": {
                "applications_created": [
                    {"talent_id": f"talent-{index}", "application_id": f"app-{index}"}
                    for index in range(1, 5)
                ],
                "resume_evaluations": [
                    {
                        "talent_id": f"talent-{index}",
                        "application_id": f"app-{index}",
                    }
                    for index in range(1, 5)
                ],
                "interviews_completed": [
                    {
                        "interview_id": f"interview-{index}",
                        "application_id": f"app-{index}",
                        "round": 1,
                    }
                    for index in range(1, 4)
                ],
                "offers_created": [],
            },
        },
        "insights": [
            {
                "phenomenon": "面试结果闭环不足",
                "evidence": "一面3场已结束，仅2场有明确结论，闭环率66.7%。",
                "hypothesis": "评价提交是当前流程瓶颈。",
                "verification": "核对未评价面试的面试官与结束时间。",
                "action": "24小时内补齐1场评价。",
                "confidence": "directional",
            }
        ],
        "quality": {"missing_fields": [], "warnings": []},
    }


class RenderAndValidateTests(unittest.TestCase):
    def test_render_creates_two_nonempty_svgs_and_filled_report(self):
        render = load_script("render_dashboard")
        template = (
            Path(__file__).resolve().parents[2] / "assets" / "report-template.xml"
        )
        self.assertTrue(template.exists(), "missing report template")
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            analysis_path = temp / "analysis.json"
            analysis_path.write_text(
                json.dumps(sample_analysis(), ensure_ascii=False),
                encoding="utf-8",
            )
            self.assertEqual(
                render.main(
                    [
                        "--analysis",
                        str(analysis_path),
                        "--template",
                        str(template),
                        "--output-dir",
                        str(temp),
                    ]
                ),
                0,
            )
            for name in ("funnel.svg", "period.svg", "report.xml"):
                path = temp / name
                self.assertTrue(path.exists())
                self.assertGreater(path.stat().st_size, 500)
            self.assertNotIn(
                "{{",
                (temp / "report.xml").read_text(encoding="utf-8"),
            )
            report = (temp / "report.xml").read_text(encoding="utf-8")
            self.assertIn("2/3", report)
            self.assertIn("原始覆盖", report)
            self.assertIn("已验证覆盖", report)
            period = (temp / "period.svg").read_text(encoding="utf-8")
            for label in (
                "待评价",
                "部分评价",
                "进行中",
                "爽约",
                "取消",
            ):
                self.assertIn(label, period)

    def test_biweekly_chart_uses_per_seven_day_values_and_health_notes(self):
        render = load_script("render_dashboard")
        analysis = sample_analysis()
        analysis["meta"]["period_mode"] = "biweekly"
        analysis["activity"]["buckets"] = [
            {
                "label": "前半段",
                "days": 7,
                "applications": 7,
                "interviews": 2,
                "offers": 0,
                "per_7_days": {
                    "applications": 7,
                    "interviews": 2,
                    "offers": 0,
                },
                "interview_closure_rate": 0.5,
                "feedback_overdue": 1,
            },
            {
                "label": "后半段",
                "days": 8,
                "applications": 8,
                "interviews": 4,
                "offers": 1,
                "per_7_days": {
                    "applications": 7,
                    "interviews": 3.5,
                    "offers": 0.88,
                },
                "interview_closure_rate": 0.75,
                "feedback_overdue": 0,
            },
        ]
        svg = render.render_period_svg(analysis)
        self.assertIn("双周每7天标准化对比", svg)
        self.assertIn("前半段 7天", svg)
        self.assertIn("评价超期1", svg)

    def test_validator_accepts_consistent_artifacts(self):
        render = load_script("render_dashboard")
        validate = load_script("validate_output")
        template = (
            Path(__file__).resolve().parents[2] / "assets" / "report-template.xml"
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            analysis_path = temp / "analysis.json"
            analysis_path.write_text(
                json.dumps(sample_analysis(), ensure_ascii=False),
                encoding="utf-8",
            )
            render.main(
                [
                    "--analysis",
                    str(analysis_path),
                    "--template",
                    str(template),
                    "--output-dir",
                    str(temp),
                ]
            )
            result = validate.validate_artifacts(
                analysis_path,
                temp / "report.xml",
                [temp / "funnel.svg", temp / "period.svg"],
            )
            self.assertIs(result["ok"], True)
            self.assertEqual(result["errors"], [])

    def test_validator_rejects_activity_and_cohort_evidence_drift(self):
        validate = load_script("validate_output")
        analysis = sample_analysis()
        analysis["evidence"]["activity"]["interviews_completed"].pop()
        analysis["evidence"]["cohort"]["first_arranged"].pop()
        with tempfile.TemporaryDirectory() as temp_dir:
            analysis_path = Path(temp_dir) / "analysis.json"
            analysis_path.write_text(
                json.dumps(analysis, ensure_ascii=False),
                encoding="utf-8",
            )
            result = validate.validate_artifacts(analysis_path)
        self.assertIs(result["ok"], False)
        self.assertTrue(
            any(
                "activity.first_interviews_completed" in error
                for error in result["errors"]
            )
        )
        self.assertTrue(
            any(
                "cohort.first_arranged" in error
                for error in result["errors"]
            )
        )

    def test_validator_rejects_unknown_next_round_marked_as_final(self):
        validate = load_script("validate_output")
        analysis = sample_analysis()
        analysis["rounds"]["1"]["next_round_applicable"] = False
        analysis["rounds"]["1"]["next_round_visibility_unknown"] = 1
        analysis["evidence"]["unknown_interview_visibility"] = [
            {
                "talent_id": "talent-1",
                "application_id": "app-1",
                "round": 2,
            }
        ]
        with tempfile.TemporaryDirectory() as temp_dir:
            analysis_path = Path(temp_dir) / "analysis.json"
            analysis_path.write_text(
                json.dumps(analysis, ensure_ascii=False),
                encoding="utf-8",
            )
            result = validate.validate_artifacts(analysis_path)
        self.assertIs(result["ok"], False)
        self.assertTrue(
            any(
                "unknown next-round visibility cannot be final" in error
                for error in result["errors"]
            )
        )

    def test_validator_rejects_stage_as_validated_coverage(self):
        validate = load_script("validate_output")
        analysis = sample_analysis()
        analysis["coverage"]["validated_candidates"] = 4
        analysis["rounds"]["1"]["passed"] = 1
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            analysis_path = temp / "analysis.json"
            analysis_path.write_text(
                json.dumps(analysis, ensure_ascii=False),
                encoding="utf-8",
            )
            result = validate.validate_artifacts(analysis_path)
            self.assertIs(result["ok"], False)
            self.assertTrue(
                any(
                    "validated_candidates" in error
                    for error in result["errors"]
                )
            )

    def test_validator_cli_requires_delivery_artifacts_unless_explicitly_analysis_only(self):
        validate = load_script("validate_output")
        with tempfile.TemporaryDirectory() as temp_dir:
            analysis_path = Path(temp_dir) / "analysis.json"
            analysis_path.write_text(
                json.dumps(sample_analysis(), ensure_ascii=False),
                encoding="utf-8",
            )
            self.assertEqual(
                validate.main(["--analysis", str(analysis_path)]),
                2,
            )
            self.assertEqual(
                validate.main(
                    [
                        "--analysis",
                        str(analysis_path),
                        "--analysis-only",
                    ]
                ),
                0,
            )

    def test_validator_rejects_unverified_empty_board_delivery(self):
        render = load_script("render_dashboard")
        validate = load_script("validate_output")
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            analysis_path = temp / "analysis.json"
            evidence_path = temp / "publish-evidence.json"
            analysis_path.write_text(
                json.dumps(sample_analysis(), ensure_ascii=False),
                encoding="utf-8",
            )
            template = (
                Path(__file__).resolve().parents[2]
                / "assets"
                / "report-template.xml"
            )
            render.main(
                [
                    "--analysis",
                    str(analysis_path),
                    "--template",
                    str(template),
                    "--output-dir",
                    str(temp),
                ]
            )
            report_path = temp / "report.xml"
            evidence_path.write_text(
                json.dumps(
                    {
                        "document_id": "doc-1",
                        "job_id": "job-1",
                        "period_start": "2026-07-23",
                        "period_end": "2026-07-30",
                        "report_sha256": hashlib.sha256(
                            report_path.read_bytes()
                        ).hexdigest(),
                        "document_fetch_ok": True,
                        "document_opened": True,
                        "document_checks": {
                            "title_ok": True,
                            "scope_ok": True,
                            "tables_non_placeholder": True,
                            "coverage_labels_ok": True,
                            "rounds_ok": True,
                            "exceptions_ok": True,
                            "data_quality_ok": True,
                        },
                        "boards": [
                            {
                                "name": "错误看板",
                                "update_ok": True,
                                "query_ok": False,
                                "image_bytes": 0,
                                "visual_checked": False,
                            },
                            {
                                "name": "面试轮次或周期趋势",
                                "update_ok": True,
                                "query_ok": True,
                                "image_bytes": 100,
                                "visual_checked": True,
                            },
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            result = validate.validate_artifacts(
                analysis_path,
                report_path=report_path,
                publish_evidence_path=evidence_path,
            )
            self.assertIs(result["ok"], False)
            self.assertTrue(
                any("board 1" in error for error in result["errors"])
            )
            self.assertTrue(
                any("name must be 周期动作漏斗" in error for error in result["errors"])
            )

    def test_validator_accepts_verified_image_fallback(self):
        render = load_script("render_dashboard")
        validate = load_script("validate_output")
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            analysis_path = temp / "analysis.json"
            evidence_path = temp / "publish-evidence.json"
            analysis_path.write_text(
                json.dumps(sample_analysis(), ensure_ascii=False),
                encoding="utf-8",
            )
            template = (
                Path(__file__).resolve().parents[2]
                / "assets"
                / "report-template.xml"
            )
            render.main(
                [
                    "--analysis",
                    str(analysis_path),
                    "--template",
                    str(template),
                    "--output-dir",
                    str(temp),
                ]
            )
            report_path = temp / "report.xml"
            evidence_path.write_text(
                json.dumps(
                    {
                        "document_id": "doc-1",
                        "job_id": "job-1",
                        "period_start": "2026-07-23",
                        "period_end": "2026-07-30",
                        "report_sha256": hashlib.sha256(
                            report_path.read_bytes()
                        ).hexdigest(),
                        "document_fetch_ok": True,
                        "document_opened": True,
                        "document_checks": {
                            "title_ok": True,
                            "scope_ok": True,
                            "tables_non_placeholder": True,
                            "coverage_labels_ok": True,
                            "rounds_ok": True,
                            "exceptions_ok": True,
                            "data_quality_ok": True,
                        },
                        "boards": [
                            {
                                "name": "周期动作漏斗",
                                "fallback": "image",
                                "upload_ok": True,
                                "document_fetch_visible": True,
                                "image_bytes": 100,
                                "visual_checked": True,
                            },
                            {
                                "name": "面试轮次或周期趋势",
                                "fallback": "image",
                                "upload_ok": True,
                                "document_fetch_visible": True,
                                "image_bytes": 100,
                                "visual_checked": True,
                            },
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            result = validate.validate_artifacts(
                analysis_path,
                report_path=report_path,
                publish_evidence_path=evidence_path,
            )
            self.assertIs(result["ok"], True)


if __name__ == "__main__":
    unittest.main()

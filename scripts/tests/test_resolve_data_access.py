from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path


SCRIPTS_DIR = Path(__file__).resolve().parents[1]
SKILL_DIR = SCRIPTS_DIR.parent


def load_script(name: str):
    path = SCRIPTS_DIR / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ResolveDataAccessTests(unittest.TestCase):
    def test_granted_scope_does_not_override_failed_bot_probe(self):
        module = load_script("resolve_data_access")
        plan = module.resolve_access_plan(
            {
                "grant_listing": {
                    "identity_distinguishable": False,
                    "scopes": [
                        {
                            "scope": "hire:talent:readonly",
                            "granted": True,
                        }
                    ],
                },
                "resources": {
                    "talents": {
                        "required": True,
                        "requested_fields": ["talent_id", "name"],
                        "api": {
                            "identity": "bot",
                            "ok": False,
                            "error_code": 99991672,
                            "missing_scopes": [
                                "hire:talent:readonly"
                            ],
                        },
                        "browser": {
                            "available": True,
                            "verified_fields": ["talent_id", "name"],
                        },
                    }
                },
            }
        )
        self.assertEqual(
            plan["resources"]["talents"]["status"],
            "browser_readonly",
        )
        self.assertEqual(plan["permission_requests"], {})
        self.assertTrue(plan["ready"])

    def test_api_and_browser_can_cover_different_fields(self):
        module = load_script("resolve_data_access")
        plan = module.resolve_access_plan(
            {
                "resources": {
                    "applications": {
                        "required": True,
                        "requested_fields": [
                            "application_id",
                            "talent_id",
                            "creator_id",
                            "stage_history",
                        ],
                        "api": {
                            "identity": "bot",
                            "ok": True,
                            "verified_fields": [
                                "application_id",
                                "talent_id",
                                "stage_history",
                            ],
                        },
                        "browser": {
                            "available": True,
                            "verified_fields": ["creator_id"],
                        },
                    }
                }
            }
        )
        resource = plan["resources"]["applications"]
        self.assertEqual(resource["status"], "hybrid")
        self.assertEqual(resource["missing_fields"], [])
        self.assertEqual(
            resource["identities"],
            ["bot", "user_session"],
        )

    def test_browser_duplicate_fields_do_not_force_hybrid_status(self):
        module = load_script("resolve_data_access")
        plan = module.resolve_access_plan(
            {
                "resources": {
                    "jobs": {
                        "required": True,
                        "requested_fields": ["job_id", "hc"],
                        "api": {
                            "identity": "bot",
                            "ok": True,
                            "verified_fields": ["job_id", "hc"],
                        },
                        "browser": {
                            "available": True,
                            "verified_fields": ["job_id"],
                        },
                    }
                }
            }
        )
        resource = plan["resources"]["jobs"]
        self.assertEqual(resource["status"], "api")
        self.assertEqual(resource["identities"], ["bot"])

    def test_user_token_not_supported_is_not_reported_as_missing_scope(self):
        module = load_script("resolve_data_access")
        plan = module.resolve_access_plan(
            {
                "resources": {
                    "application_detail": {
                        "required": True,
                        "requested_fields": ["creator_id"],
                        "api": {
                            "identity": "user",
                            "ok": False,
                            "error_code": 1002003,
                        },
                        "browser": {"available": False},
                    }
                }
            }
        )
        self.assertFalse(plan["ready"])
        self.assertEqual(plan["permission_requests"], {})
        self.assertEqual(
            plan["resources"]["application_detail"]["status"],
            "unavailable",
        )

    def test_permission_is_requested_only_when_required_field_has_no_fallback(self):
        module = load_script("resolve_data_access")
        plan = module.resolve_access_plan(
            {
                "resources": {
                    "offers": {
                        "required": True,
                        "requested_fields": ["offer_status"],
                        "api": {
                            "identity": "bot",
                            "endpoint": "/hire/v1/offers",
                            "ok": False,
                            "error_code": "99991672",
                            "missing_scopes": ["hire:offer:readonly"],
                        },
                        "browser": {"available": False},
                    }
                }
            }
        )
        request = plan["permission_requests"]["offers"]
        self.assertEqual(request["identity"], "bot")
        self.assertEqual(
            request["scopes"],
            ["hire:offer:readonly"],
        )
        self.assertEqual(request["missing_fields"], ["offer_status"])

    def test_success_without_verified_fields_is_not_ready(self):
        module = load_script("resolve_data_access")
        plan = module.resolve_access_plan(
            {
                "resources": {
                    "evaluations": {
                        "required": True,
                        "requested_fields": ["result"],
                        "api": {
                            "identity": "bot",
                            "ok": True,
                            "verified_fields": [],
                        },
                        "browser": {"available": False},
                    }
                }
            }
        )
        self.assertFalse(plan["ready"])
        self.assertEqual(
            plan["resources"]["evaluations"]["status"],
            "unavailable",
        )

    def test_skill_contract_mentions_identity_and_field_probes(self):
        skill_text = (SKILL_DIR / "SKILL.md").read_text(
            encoding="utf-8"
        )
        access_text = (
            SKILL_DIR / "references" / "lark-hire-data-access.md"
        ).read_text(encoding="utf-8")
        self.assertIn("授权列表只能证明", skill_text)
        self.assertIn("99991672", skill_text)
        self.assertIn("1002003", skill_text)
        self.assertIn("resolve_data_access.py", skill_text)
        self.assertIn("不要重复发送权限申请清单", skill_text)
        self.assertIn("grant_status=1", access_text)
        self.assertIn("静默省略", access_text)
        self.assertIn("浏览器只读补齐", access_text)


if __name__ == "__main__":
    unittest.main()

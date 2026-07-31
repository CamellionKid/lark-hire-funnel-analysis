#!/usr/bin/env python3
"""Resolve identity-aware API and browser coverage for Lark Hire resources."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


APP_SCOPE_ERRORS = {99991672, "99991672", "app_scope_not_applied"}


def _strings(values: Any) -> set[str]:
    if not isinstance(values, list):
        return set()
    return {str(value) for value in values if str(value)}


def _permission_request(
    resource: dict[str, Any],
    missing_fields: list[str],
) -> dict[str, Any] | None:
    if not resource.get("required") or not missing_fields:
        return None
    api = resource.get("api") or {}
    error_code = api.get("error_code")
    error_name = api.get("error_name")
    missing_scopes = sorted(_strings(api.get("missing_scopes")))
    if (
        error_code not in APP_SCOPE_ERRORS
        and error_name not in APP_SCOPE_ERRORS
    ):
        return None
    if not missing_scopes:
        return None
    return {
        "identity": api.get("identity") or "unknown",
        "scopes": missing_scopes,
        "missing_fields": missing_fields,
        "endpoint": api.get("endpoint"),
    }


def _resolve_resource(resource: dict[str, Any]) -> dict[str, Any]:
    requested = _strings(resource.get("requested_fields"))
    api = resource.get("api") or {}
    browser = resource.get("browser") or {}

    api_ok = api.get("ok") is True
    browser_available = browser.get("available") is True
    api_fields = _strings(api.get("verified_fields")) if api_ok else set()
    browser_fields = (
        _strings(browser.get("verified_fields"))
        if browser_available
        else set()
    )

    if requested:
        api_fields &= requested
        browser_fields &= requested - api_fields
        covered = api_fields | browser_fields
        missing = sorted(requested - covered)
        api_used = bool(api_fields)
        browser_used = bool(browser_fields)
        if not missing and api_used and browser_used:
            status = "hybrid"
        elif not missing and api_used:
            status = "api"
        elif not missing and browser_used:
            status = "browser_readonly"
        elif covered:
            status = "partial"
        else:
            status = "unavailable"
    else:
        api_ready = api_ok and api.get("fields_verified") is True
        browser_ready = (
            browser_available
            and browser.get("fields_verified") is True
        )
        if api_ready:
            status = "api"
            api_used = True
            browser_used = False
        elif browser_ready:
            status = "browser_readonly"
            api_used = False
            browser_used = True
        else:
            status = "unavailable"
            api_used = False
            browser_used = False
        covered = set()
        missing = [] if status != "unavailable" else ["resource"]

    identities: list[str] = []
    if api_used:
        identities.append(str(api.get("identity") or "unknown"))
    if browser_used:
        identities.append("user_session")

    result = {
        "status": status,
        "identities": identities,
        "covered_fields": sorted(covered),
        "missing_fields": missing,
        "verified_by": (
            "field_coverage"
            if requested
            else "endpoint_probe"
        ),
        "permission_request": _permission_request(resource, missing),
    }
    if api.get("error_code") is not None:
        result["api_error_code"] = api.get("error_code")
    if api.get("error_name"):
        result["api_error_name"] = api.get("error_name")
    return result


def resolve_access_plan(probes: dict[str, Any]) -> dict[str, Any]:
    """Return a resource-level access plan without trusting grant listing alone."""
    resources = probes.get("resources") or {}
    resolved = {
        str(name): _resolve_resource(resource or {})
        for name, resource in resources.items()
    }
    permission_requests = {
        name: values["permission_request"]
        for name, values in resolved.items()
        if values.get("permission_request")
    }
    unresolved_required = sorted(
        name
        for name, resource in resources.items()
        if (resource or {}).get("required")
        and resolved[str(name)]["status"] in {"partial", "unavailable"}
    )
    grant_listing = probes.get("grant_listing") or {}
    return {
        "grant_listing": {
            "advisory_only": True,
            "identity_distinguishable": (
                grant_listing.get("identity_distinguishable") is True
            ),
        },
        "resources": resolved,
        "permission_requests": permission_requests,
        "unresolved_required": unresolved_required,
        "ready": not unresolved_required,
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Resolve Lark Hire API/browser field coverage by identity."
    )
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    probes = json.loads(args.input.read_text(encoding="utf-8"))
    plan = resolve_access_plan(probes)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(plan, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(plan, ensure_ascii=False, indent=2))
    return 0 if plan["ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

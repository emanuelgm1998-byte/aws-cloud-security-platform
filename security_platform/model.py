"""Versioned finding adapters and explainable security scoring."""
from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from typing import Any


class ValidationError(ValueError):
    pass


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def timestamp(value: str | int | float) -> str:
    try:
        if isinstance(value, (int, float)):
            parsed = datetime.fromtimestamp(value / 1000 if value > 10**11 else value, timezone.utc)
        else:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            raise ValueError("timezone required")
        return parsed.astimezone(timezone.utc).isoformat(timespec="milliseconds")
    except (ValueError, TypeError, OverflowError, AttributeError) as exc:
        raise ValidationError("Invalid event timestamp") from exc


SEVERITIES = {"INFORMATIONAL": 0, "LOW": 25, "MEDIUM": 50, "HIGH": 75, "CRITICAL": 100}
WEIGHTS = {"severity": 0.40, "exposure": 0.25, "criticality": 0.20, "sensitivity": 0.15}


def risk(finding: dict, context: dict | None = None, weights: dict | None = None) -> dict:
    context, weights = context or {}, weights or WEIGHTS
    if set(weights) != set(WEIGHTS) or any(type(v) not in (int, float) or not math.isfinite(v) or v < 0 for v in weights.values()):
        raise ValidationError("Risk weights must be nonnegative numeric factors")
    if abs(sum(weights.values()) - 1) > 0.000001:
        raise ValidationError("Risk weights must sum to one")
    factors = {"severity": {"value": SEVERITIES[finding["severity"]], "provenance": "verified"}}
    for name in ("exposure", "criticality", "sensitivity"):
        factor = context.get(name, {"value": None, "provenance": "unknown"})
        value = factor.get("value")
        provenance = factor.get("provenance")
        if provenance not in {"verified", "inferred", "unknown"}:
            raise ValidationError("Invalid factor provenance")
        if value is not None and (type(value) not in (int, float) or not 0 <= value <= 100):
            raise ValidationError("Risk factors must be between zero and 100")
        if provenance == "unknown":
            value = None
        if value is None and provenance != "unknown":
            raise ValidationError("Known factors need a value")
        factors[name] = {"value": value, "provenance": provenance}
    lower = round(sum((v["value"] or 0) * weights[k] for k, v in factors.items()), 2)
    upper = round(sum((100 if v["value"] is None else v["value"]) * weights[k] for k, v in factors.items()), 2)
    score = upper  # Explicit conservative priority when context is unknown.
    classification = "CRITICAL" if score >= 80 else "HIGH" if score >= 60 else "MEDIUM" if score >= 35 else "LOW"
    return {"methodology": "weighted-context-v1", "score": score, "minimum": lower, "maximum": upper,
            "classification": classification, "factors": factors, "weights": weights,
            "uncertain": lower != upper, "policy": "upper-bound-for-unknown-context"}


def native_id(source: str, identifier: str) -> str:
    if source == "guardduty":
        return identifier.rsplit("/", 1)[-1]
    return identifier


def normalize(event: dict, dataset: str) -> list[dict]:
    if dataset not in {"synthetic", "real"} or not isinstance(event, dict):
        raise ValidationError("Invalid dataset or event")
    if len(canonical(event).encode()) > 240000:
        raise ValidationError("Finding envelope exceeds the 240 KB processing limit")
    detail = event.get("detail", event)
    if not isinstance(detail, dict):
        raise ValidationError("Expected an object event detail")
    if "findings" in detail:
        source_format = "asff"
        records = detail["findings"]
    elif "ProductArn" in detail:
        source_format, records = "asff", [detail]
    elif "finding_info" in detail:
        source_format, records = "ocsf", [detail]
    elif event.get("source") in {"aws.guardduty", "aws.inspector2"}:
        source_format, records = event["source"], [detail]
    else:
        raise ValidationError("Unsupported finding envelope")
    if not isinstance(records, list) or not records or len(records) > 100:
        raise ValidationError("Finding batch must contain 1–100 records")
    results = []
    for item in records:
        try:
            if source_format == "asff":
                source = item["ProductArn"].rsplit("/", 1)[-1].lower()
                source = {"default": "securityhub", "inspector": "inspector2"}.get(source, source)
                identifier, account = item["Id"], item["AwsAccountId"]
                resources = [{"id": r["Id"], "type": r["Type"]} for r in item["Resources"]]
                region = item.get("Region") or item["Resources"][0].get("Region")
                severity = item["Severity"]["Label"]
                updated, title = item["UpdatedAt"], item["Title"]
                status = item.get("RecordState", "ACTIVE")
                workflow = item.get("Workflow", {}).get("Status", "NEW")
                control = item.get("Compliance", {}).get("SecurityControlId")
                compliance = item.get("Compliance", {}).get("Status")
            elif source_format == "ocsf":
                version = str(item.get("metadata", {}).get("version", ""))
                if version not in {"1.6.0", "1.6"}:
                    raise ValidationError("Only OCSF 1.6 finding adapter is supported")
                source = "securityhub-ocsf"
                identifier = item["finding_info"]["uid"]
                account, region = item["cloud"]["account"]["uid"], item["cloud"]["region"]
                resources = [{"id": r["uid"], "type": r["type"]} for r in item["resources"]]
                severity = {1: "INFORMATIONAL", 2: "LOW", 3: "MEDIUM", 4: "HIGH", 5: "CRITICAL"}[item["severity_id"]]
                updated = item.get("end_time", item["time"])
                title = item["finding_info"]["title"]
                workflow = {1: "NEW", 2: "NOTIFIED", 3: "SUPPRESSED", 4: "RESOLVED"}[item["status_id"]]
                status, control, compliance = "ACTIVE", None, None
            elif source_format == "aws.guardduty":
                source, identifier, account = "guardduty", item["id"], item["accountId"]
                region, updated, title = item["region"], item["updatedAt"], item["title"]
                level = float(item["severity"])
                severity = "CRITICAL" if level >= 9 else "HIGH" if level >= 7 else "MEDIUM" if level >= 4 else "LOW"
                resource = item["resource"]
                resource_id = resource.get("instanceDetails", {}).get("instanceId")
                if not resource_id:
                    buckets = resource.get("s3BucketDetails", [])
                    resource_id = buckets[0]["arn"] if buckets else None
                if not resource_id:
                    raise ValidationError("Unsupported GuardDuty resource shape; use ASFF adapter")
                resources = [{"id": resource_id, "type": resource["resourceType"]}]
                status = "ARCHIVED" if item.get("service", {}).get("archived") else "ACTIVE"
                workflow, control, compliance = "NEW", None, None
            else:
                source, identifier, account = "inspector2", item["findingArn"], item["awsAccountId"]
                resources = [{"id": r["id"], "type": r["type"]} for r in item["resources"]]
                region = event["region"]
                updated, title, severity = item["updatedAt"], item["title"], item["severity"]
                status = "ACTIVE" if item["status"] == "ACTIVE" else "ARCHIVED"
                workflow, control, compliance = "NEW", None, None
            if not isinstance(account, str) or not account.isdigit() or len(account) != 12:
                raise ValidationError("Invalid account identifier")
            if not isinstance(region, str) or not region or severity not in SEVERITIES:
                raise ValidationError("Invalid region or severity")
            if status not in {"ACTIVE", "ARCHIVED"} or workflow not in {"NEW", "NOTIFIED", "RESOLVED", "SUPPRESSED"}:
                raise ValidationError("Invalid lifecycle state")
            if not isinstance(identifier, str) or not identifier or not resources or len(resources) > 32:
                raise ValidationError("Missing identity or resource context")
            for resource in resources:
                if not all(isinstance(v, str) and 0 < len(v) <= 2048 for v in resource.values()):
                    raise ValidationError("Invalid resource context")
            if not isinstance(title, str) or not 0 < len(title) <= 1024:
                raise ValidationError("Invalid title")
            identity = [source, native_id(source, identifier), account, region]
            finding = {"schema_version": "1.0", "finding_id": digest(identity), "native_id": identity[1],
                       "source": source, "source_format": source_format, "account_id": account, "region": region,
                       "resources": resources, "title": title, "severity": severity, "status": status,
                       "workflow_status": workflow, "updated_at": timestamp(updated), "data_source": dataset,
                       "control_id": control, "compliance_status": compliance, "raw": item}
            finding["risk"] = risk(finding)
            results.append(finding)
        except (KeyError, TypeError, IndexError, ValueError) as exc:
            raise ValidationError(f"Invalid {source_format} finding") from exc
    return results


def posture(controls: list[dict], now: str, freshness_hours: int = 24) -> dict:
    """Score an explicit control inventory, retaining suppressed and unknown controls."""
    instant = datetime.fromisoformat(timestamp(now))
    counts = {key: 0 for key in ("passed", "failed", "unknown", "not_applicable", "suppressed", "stale")}
    seen = set()
    for control in controls:
        key = (control["account_id"], control["region"], control["control_id"])
        if key in seen:
            raise ValidationError("Duplicate control inventory entry")
        seen.add(key)
        state = control["status"]
        if state not in {"PASSED", "FAILED", "UNKNOWN", "NOT_APPLICABLE"}:
            raise ValidationError("Unsupported control evaluation status")
        if control.get("suppressed"):
            counts["suppressed"] += 1
        if state == "NOT_APPLICABLE":
            counts["not_applicable"] += 1
            continue
        evaluated = control.get("evaluated_at")
        age = (instant - datetime.fromisoformat(timestamp(evaluated))).total_seconds() if evaluated else None
        if age is None or age < 0 or age > freshness_hours * 3600:
            counts["unknown"] += 1
            counts["stale"] += int(age is not None)
        else:
            counts[state.lower()] += 1
    applicable = len(controls) - counts["not_applicable"]
    evaluated = counts["passed"] + counts["failed"]
    return {**counts, "applicable": applicable, "evaluated": evaluated,
            "score": round(100 * counts["passed"] / evaluated, 2) if evaluated else None,
            "coverage": round(100 * evaluated / applicable, 2) if applicable else None,
            "methodology": "evaluated-controls-v1", "freshness_hours": freshness_hours}

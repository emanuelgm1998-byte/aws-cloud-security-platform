import copy
from datetime import datetime, timedelta, timezone
import json
import subprocess
import sys

import pytest

from security_platform.configuration import ROOT, generate, load
from security_platform.engine import FindingEngine
from security_platform.model import ValidationError, normalize, posture, risk
from security_platform.remediation import RemediationSimulator, approve_exception, create_exception, exception_status
from security_platform.repository import Conflict, SQLiteRepository


@pytest.fixture
def repo(tmp_path):
    repository = SQLiteRepository(tmp_path / "test.db")
    yield repository
    repository.close()


@pytest.fixture
def event():
    return json.loads((ROOT / "examples/synthetic-findings.json").read_text(encoding="utf-8"))


@pytest.fixture
def engine(repo):
    return FindingEngine(repo, ["000000000000"], ["us-east-1"])


def test_ingest_deduplicates_retries(engine, event):
    assert engine.ingest(event) == ["created"] * 9
    assert engine.ingest(event) == ["duplicate"] * 9
    assert len(engine.list("000000000000", "us-east-1")["items"]) == 9


def test_older_update_cannot_reopen_resolved_finding(engine, event):
    engine.ingest(event)
    updated = copy.deepcopy(event)
    updated["detail"]["findings"] = updated["detail"]["findings"][:1]
    updated["detail"]["findings"][0].update(UpdatedAt="2026-12-08T13:00:00Z", RecordState="ARCHIVED")
    assert engine.ingest(updated) == ["updated"]
    assert engine.ingest(event).count("stale") == 1
    assert len(engine.list("000000000000", "us-east-1", status="ARCHIVED")["items"]) == 1


def test_equal_timestamp_conflict_rejected(engine, event):
    engine.ingest(event)
    event["detail"]["findings"][0]["RecordState"] = "ARCHIVED"
    with pytest.raises(ValidationError):
        engine.ingest(event)


@pytest.mark.parametrize("account,region", [("111111111111", "us-east-1"), ("000000000000", "us-west-2")])
def test_account_region_boundaries(engine, event, account, region):
    with pytest.raises(PermissionError):
        engine.list(account, region)
    event["detail"]["findings"][0]["AwsAccountId"] = account
    event["detail"]["findings"][0]["Region"] = region
    with pytest.raises(PermissionError):
        engine.ingest(event)
    assert engine.list("000000000000", "us-east-1")["items"] == []


def test_pagination_is_scoped_and_complete(engine, event, repo):
    engine.ingest(event)
    ids, cursor = [], None
    while True:
        page = engine.list("000000000000", "us-east-1", 2, cursor)
        ids.extend(item["finding_id"] for item in page["items"])
        cursor = page["next_cursor"]
        if cursor is None:
            break
    assert len(ids) == len(set(ids)) == 9
    page = engine.list("000000000000", "us-east-1", 2)
    other = FindingEngine(repo, ["111111111111"], ["us-east-1"])
    with pytest.raises(ValidationError):
        other.list("111111111111", "us-east-1", 2, page["next_cursor"])
    with pytest.raises(ValidationError):
        engine.list("000000000000", "us-east-1", 2, page["next_cursor"], severity="HIGH")


def test_dataset_cannot_be_spoofed(engine, event, repo):
    event["data_source"] = "real"
    engine.ingest(event)
    real = FindingEngine(repo, ["000000000000"], ["us-east-1"], dataset="real")
    assert real.list("000000000000", "us-east-1")["items"] == []
    assert engine.list("000000000000", "us-east-1")["items"][0]["data_source"] == "synthetic"


@pytest.mark.parametrize("field,value", [("Severity", {"Label": "UNDEFINED"}), ("UpdatedAt", "yesterday"), ("AwsAccountId", "invalid"), ("Resources", [])])
def test_invalid_findings_rejected(event, field, value):
    event["detail"]["findings"][0][field] = value
    with pytest.raises(ValidationError):
        normalize(event, "synthetic")


@pytest.mark.parametrize("value,expected", [(0, "LOW"), (34, "LOW"), (35, "MEDIUM"), (59, "MEDIUM"), (60, "HIGH"), (79, "HIGH"), (80, "CRITICAL"), (100, "CRITICAL")])
def test_risk_thresholds(value, expected):
    result = risk({"severity": "LOW"}, {"exposure": {"value": value, "provenance": "verified"}},
                  {"severity": 0, "exposure": 1, "criticality": 0, "sensitivity": 0})
    assert result["score"] == value
    assert result["classification"] == expected


def test_unknown_risk_is_explicit():
    result = risk({"severity": "HIGH"})
    assert result["minimum"] == 30
    assert result["maximum"] == 90
    assert result["uncertain"] is True
    assert result["factors"]["exposure"]["provenance"] == "unknown"


def test_posture_retains_failed_suppressed_and_unknown():
    now = "2026-12-08T12:00:00Z"
    controls = [{"account_id": "0", "region": "x", "control_id": str(i), "status": state,
                 "evaluated_at": now, "suppressed": state == "FAILED"} for i, state in enumerate(["PASSED", "FAILED", "UNKNOWN", "NOT_APPLICABLE"])]
    score = posture(controls, now)
    assert score["score"] == 50
    assert score["coverage"] == 66.67
    assert score["suppressed"] == 1
    assert posture([], now)["score"] is None
    assert posture(controls, "2026-12-10T12:00:00Z")["score"] is None


def test_posture_duplicate_inventory_rejected():
    control = {"account_id": "0", "region": "x", "control_id": "S3.1", "status": "UNKNOWN"}
    with pytest.raises(ValidationError):
        posture([control, control], "2026-12-08T12:00:00Z")


def simulator(repo, ownership="managed", iac=False):
    engine = RemediationSimulator(repo)
    engine.resource("bucket", {"public_access_blocked": False}, "000000000000", "us-east-1", ownership, iac)
    return engine


def test_approval_scope_expiry_and_single_execution(repo):
    service = simulator(repo)
    proposal = service.propose("bucket", "s3.block_public_access", "analyst")
    with pytest.raises(PermissionError):
        service.approve(proposal["id"], "analyst", proposal["proposal_hash"])
    with pytest.raises(ValidationError):
        service.approve(proposal["id"], "reviewer", "tampered")
    service.approve(proposal["id"], "reviewer", proposal["proposal_hash"])
    with pytest.raises(PermissionError):
        service.execute(proposal["id"], "other-reviewer")
    result = service.execute(proposal["id"], "reviewer")
    assert result["status"] == "SIMULATED"
    with pytest.raises(PermissionError):
        service.execute(proposal["id"], "reviewer")
    assert repo.get(service.pk, "RESOURCE#bucket")[0]["configuration"]["public_access_blocked"] is True


def test_stale_resource_invalidates_approval(repo):
    service = simulator(repo)
    proposal = service.propose("bucket", "s3.block_public_access", "analyst")
    service.approve(proposal["id"], "reviewer", proposal["proposal_hash"])
    resource, rev = repo.get(service.pk, "RESOURCE#bucket")
    resource["configuration"]["dependent_clients"] = 10
    repo.put(service.pk, "RESOURCE#bucket", resource, rev)
    with pytest.raises(PermissionError):
        service.execute(proposal["id"], "reviewer")


def test_expired_approval_rejected(repo):
    service = simulator(repo)
    now = datetime(2026, 12, 8, tzinfo=timezone.utc)
    proposal = service.propose("bucket", "s3.block_public_access", "analyst")
    service.approve(proposal["id"], "reviewer", proposal["proposal_hash"], 1, now)
    with pytest.raises(PermissionError):
        service.execute(proposal["id"], "reviewer", now + timedelta(minutes=2))


@pytest.mark.parametrize("ownership,iac", [("external", False), ("existing", False), ("managed", True)])
def test_external_and_iac_resources_cannot_execute(repo, ownership, iac):
    service = simulator(repo, ownership, iac)
    proposal = service.propose("bucket", "s3.block_public_access", "analyst")
    with pytest.raises(PermissionError):
        service.approve(proposal["id"], "reviewer", proposal["proposal_hash"])


def test_command_execution_and_real_dataset_blocked(repo):
    service = simulator(repo)
    with pytest.raises(ValidationError):
        service.propose("bucket", "shell.execute", "analyst")
    with pytest.raises(PermissionError):
        RemediationSimulator(repo, dataset="real")


def test_exception_requires_review_and_expires(repo):
    now = datetime(2026, 12, 8, tzinfo=timezone.utc)
    record = create_exception(repo, "finding", "000000000000", "us-east-1", "owner", "Business dependency under migration",
                              ["Restricted network"], (now + timedelta(days=1)).isoformat(), now)
    with pytest.raises(PermissionError):
        approve_exception(repo, record["id"], "owner", now)
    assert approve_exception(repo, record["id"], "reviewer", now)["status"] == "APPROVED"
    assert exception_status(record, now + timedelta(days=2)) == "REVIEW_REQUIRED"


def test_repository_compare_and_swap_and_rollback(repo):
    repo.put("p", "s", {"value": 1})
    with pytest.raises(Conflict):
        repo.put("p", "s", {"value": 2}, 99)
    with pytest.raises(RuntimeError):
        with repo.transaction():
            repo.put("p", "s", {"value": 3}, 1)
            raise RuntimeError("simulated crash")
    assert repo.get("p", "s")[0]["value"] == 1


def test_reports_escape_spreadsheet_formulas_and_html(engine, event):
    event["detail"]["findings"][0]["Title"] = "=HYPERLINK(\"https://invalid.example\")<script>"
    engine.ingest(event)
    assert "'=HYPERLINK" in engine.export("000000000000", "us-east-1", "csv")
    assert "<script>" not in engine.export("000000000000", "us-east-1", "html")


def test_configuration_profiles_and_deterministic_generation(tmp_path):
    for name in ["starter", "professional", "enterprise"]:
        config = load(ROOT / f"profiles/{name}.yaml")
        destination = tmp_path / name
        generate(config, destination)
        first = {str(p.relative_to(destination)): p.read_bytes() for p in destination.rglob("*.json")}
        generate(config, destination)
        assert first == {str(p.relative_to(destination)): p.read_bytes() for p in destination.rglob("*.json")}


@pytest.mark.parametrize("command", ["plan", "deploy", "assess"])
def test_cloud_cli_is_blocked_before_credentials(command):
    result = subprocess.run([sys.executable, "-m", "security_platform", command], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 2
    assert "Cloud operations are disabled" in result.stderr


def test_lambda_cloud_api_rejects_missing_identity(monkeypatch):
    from security_platform import lambda_handlers
    monkeypatch.setenv("EXPECTED_ISSUER", "https://identity.example")
    monkeypatch.setenv("CLIENT_ID", "client")
    monkeypatch.setattr(lambda_handlers, "engine", lambda: pytest.fail("AWS adapter must not be initialized"))
    assert lambda_handlers.api({}, None)["statusCode"] == 401


def test_sqs_partial_batch_failures(monkeypatch, engine, event):
    from security_platform import lambda_handlers
    monkeypatch.setattr(lambda_handlers, "engine", lambda: engine)
    result = lambda_handlers.processor({"Records": [{"messageId": "good", "body": json.dumps(event)}, {"messageId": "bad", "body": "invalid"}]}, None)
    assert result == {"batchItemFailures": [{"itemIdentifier": "bad"}]}

"""Approval-bound remediation simulator. No AWS executor is implemented here."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from .model import ValidationError, digest, timestamp


ACTIONS = {
    "s3.block_public_access": {"public_access_blocked": True},
    "security_group.restrict_ingress": {"public_ingress": False},
    "iam.review_least_privilege": {"policy_review_required": True},
    "cloudtrail.enable_validation": {"log_file_validation": True},
    "storage.enable_encryption": {"encryption_enabled": True},
    "resource.tag_owner": {},
    "security.enable_service": {"enabled": True},
}


def utcnow():
    return datetime.now(timezone.utc)


class RemediationSimulator:
    def __init__(self, repository, dataset="synthetic"):
        if dataset != "synthetic" or not hasattr(repository, "transaction"):
            raise PermissionError("Remediation execution is available only in the local synthetic simulator")
        self.repo = repository
        self.pk = "DATASET#synthetic#REMEDIATION"

    def resource(self, resource_id, configuration, account, region, ownership="managed", iac=False):
        if ownership not in {"managed", "existing", "external", "optional"}:
            raise ValidationError("Unsupported ownership")
        body = {"resource_id": resource_id, "configuration": configuration, "account_id": account,
                "region": region, "ownership": ownership, "iac_managed": iac}
        self.repo.put(self.pk, "RESOURCE#" + resource_id, body)

    def propose(self, resource_id, action, requester, parameters=None):
        if action not in ACTIONS or not requester:
            raise ValidationError("Unsupported action or requester")
        parameters = parameters or {}
        allowed = {"owner"} if action == "resource.tag_owner" else set()
        if set(parameters) != allowed:
            raise ValidationError("Action parameters do not match the allowlist")
        if allowed and (not isinstance(parameters["owner"], str) or not 1 <= len(parameters["owner"]) <= 128):
            raise ValidationError("Owner must contain 1–128 characters")
        resource, _ = self.repo.get(self.pk, "RESOURCE#" + resource_id)
        if not resource:
            raise ValidationError("Unknown synthetic resource")
        proposed = resource["configuration"] | ACTIONS[action] | parameters
        proposal = {"id": str(uuid4()), "resource_id": resource_id, "account_id": resource["account_id"],
                    "region": resource["region"], "action": action, "before": resource["configuration"],
                    "after": proposed, "resource_hash": digest(resource), "requester": requester,
                    "ownership": resource["ownership"], "iac_managed": resource["iac_managed"],
                    "route": "iac-review" if resource["iac_managed"] else "owner-review" if resource["ownership"] != "managed" else "simulation",
                    "impact": "Review dependent clients and policies before any real-world change.",
                    "status": "PROPOSED", "data_source": "synthetic"}
        proposal["proposal_hash"] = digest(proposal)
        self.repo.put(self.pk, "PROPOSAL#" + proposal["id"], proposal)
        return proposal

    def approve(self, proposal_id, reviewer, proposal_hash, expires_minutes=15, now=None):
        now = now or utcnow()
        if not 1 <= expires_minutes <= 60:
            raise ValidationError("Approval duration must be 1–60 minutes")
        with self.repo.transaction():
            proposal, rev = self.repo.get(self.pk, "PROPOSAL#" + proposal_id)
            if not proposal or proposal["status"] != "PROPOSED" or proposal["proposal_hash"] != proposal_hash:
                raise ValidationError("Proposal is unavailable or has changed")
            if not reviewer or reviewer == proposal["requester"]:
                raise PermissionError("Independent reviewer required")
            if proposal["route"] != "simulation":
                raise PermissionError("Resource requires its owner or IaC review; direct execution blocked")
            proposal.update(status="APPROVED", reviewer=reviewer, expires_at=timestamp((now + timedelta(minutes=expires_minutes)).isoformat()))
            self.repo.put(self.pk, "PROPOSAL#" + proposal_id, proposal, rev)
        return proposal

    def execute(self, proposal_id, executor, now=None):
        now = now or utcnow()
        with self.repo.transaction():
            proposal, rev = self.repo.get(self.pk, "PROPOSAL#" + proposal_id)
            if not proposal or proposal["status"] != "APPROVED":
                raise PermissionError("An unused approval is required")
            if executor != proposal["reviewer"] or now >= datetime.fromisoformat(proposal["expires_at"]):
                raise PermissionError("Approval identity or expiry mismatch")
            resource, resource_rev = self.repo.get(self.pk, "RESOURCE#" + proposal["resource_id"])
            if digest(resource) != proposal["resource_hash"]:
                raise PermissionError("Resource changed after review; approval invalid")
            resource["configuration"] = proposal["after"]
            self.repo.put(self.pk, "RESOURCE#" + proposal["resource_id"], resource, resource_rev)
            proposal.update(status="SIMULATED", executed_at=timestamp(now.isoformat()), executor=executor,
                            verification_hash=digest(resource))
            self.repo.put(self.pk, "PROPOSAL#" + proposal_id, proposal, rev)
            self.repo.put(self.pk, "AUDIT#" + proposal_id, {"proposal_id": proposal_id, "action": proposal["action"],
                          "actor": executor, "at": proposal["executed_at"], "result": "SIMULATED", "resource_hash": digest(resource)})
        return proposal


def create_exception(repository, finding_id, account, region, owner, justification, compensating_controls, expires_at, now=None):
    now = now or utcnow()
    expiry = datetime.fromisoformat(timestamp(expires_at))
    if not owner or len(justification.strip()) < 12 or not compensating_controls or not now < expiry <= now + timedelta(days=90):
        raise ValidationError("Exception needs owner, justification, compensating controls and expiry within 90 days")
    record = {"id": str(uuid4()), "finding_id": finding_id, "account_id": account, "region": region,
              "owner": owner, "justification": justification, "compensating_controls": compensating_controls,
              "created_at": timestamp(now.isoformat()), "expires_at": timestamp(expires_at),
              "status": "PENDING", "history": [{"action": "REQUESTED", "actor": owner, "at": timestamp(now.isoformat())}]}
    repository.put("DATASET#synthetic#EXCEPTIONS", record["id"], record)
    return record


def approve_exception(repository, exception_id, reviewer, now=None):
    now = now or utcnow()
    record, revision = repository.get("DATASET#synthetic#EXCEPTIONS", exception_id)
    if not record or record["status"] != "PENDING" or not reviewer or reviewer == record["owner"]:
        raise PermissionError("An independent reviewer and pending exception are required")
    if now >= datetime.fromisoformat(record["expires_at"]):
        raise PermissionError("Exception expired")
    record["status"] = "APPROVED"
    record["history"].append({"action": "APPROVED", "actor": reviewer, "at": timestamp(now.isoformat())})
    repository.put("DATASET#synthetic#EXCEPTIONS", exception_id, record, revision)
    return record


def exception_status(record, now=None):
    return "REVIEW_REQUIRED" if (now or utcnow()) >= datetime.fromisoformat(record["expires_at"]) else record["status"]

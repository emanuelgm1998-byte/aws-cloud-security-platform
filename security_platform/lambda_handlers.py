"""Cloud entry points. Local identities and synthetic fixtures are excluded from artifacts."""
import json
import logging
import os
import time

from .engine import FindingEngine
from .model import ValidationError
from .repository import DynamoRepository

LOG = logging.getLogger(__name__)
LOG.setLevel(logging.INFO)


def engine():
    import boto3
    table = boto3.resource("dynamodb").Table(os.environ["FINDINGS_TABLE"])
    return FindingEngine(DynamoRepository(table), os.environ["ALLOWED_ACCOUNTS"].split(","),
                         os.environ["ALLOWED_REGIONS"].split(","), dataset="real")


def processor(event, context):
    service = engine()
    failures = []
    for record in event.get("Records", []):
        try:
            if len(record["body"].encode()) > 240000:
                raise ValidationError("Event exceeds platform size limit")
            service.ingest(json.loads(record["body"]))
        except Exception:
            failures.append({"itemIdentifier": record["messageId"]})
            LOG.warning(json.dumps({"event": "finding_processing_failed", "message_id": record["messageId"]}))
    return {"batchItemFailures": failures}


def response(status, body):
    return {"statusCode": status, "headers": {"Content-Type": "application/json", "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff"}, "body": json.dumps(body)}


def api(event, context):
    try:
        claims = event.get("requestContext", {}).get("authorizer", {}).get("jwt", {}).get("claims", {})
        if (claims.get("token_use") != "access" or claims.get("iss") != os.environ["EXPECTED_ISSUER"]
                or claims.get("client_id") != os.environ["CLIENT_ID"] or float(claims.get("exp", 0)) <= time.time()):
            return response(401, {"error": "authentication_required"})
        groups = claims.get("cognito:groups", "")
        if isinstance(groups, str):
            groups = groups.strip("[]").replace('"', "").split(",")
        if not set(groups) & {"security-readers", "security-reviewers", "security-admins"}:
            return response(403, {"error": "access_denied"})
        if event.get("requestContext", {}).get("http", {}).get("method") != "GET":
            return response(405, {"error": "method_not_allowed"})
        query = event.get("queryStringParameters") or {}
        path = event.get("rawPath", "")
        service = engine()
        if path == "/api/config":
            return response(200, {"accounts": sorted(service.accounts), "regions": sorted(service.regions), "data_source": "real"})
        if path != "/api/findings":
            return response(404, {"error": "not_found"})
        result = service.list(query.get("account"), query.get("region"), int(query.get("limit", "25")),
                              query.get("cursor"), query.get("severity"), query.get("status"), query.get("resource"), query.get("control"))
        return response(200, result)
    except PermissionError:
        return response(403, {"error": "scope_denied"})
    except (ValueError, ValidationError):
        return response(400, {"error": "invalid_request"})
    except Exception:
        LOG.error(json.dumps({"event": "api_error", "request_id": getattr(context, "aws_request_id", "unknown")}))
        return response(500, {"error": "internal_error"})

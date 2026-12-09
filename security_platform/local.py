"""Loopback-only synthetic dashboard. This module is excluded from Lambda ZIPs."""
import json
import mimetypes
import secrets
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, unquote, urlparse

from .configuration import ROOT, load
from .engine import FindingEngine
from .model import ValidationError, posture
from .remediation import RemediationSimulator
from .repository import SQLiteRepository


def seed(repo, engine):
    event = json.loads((ROOT / "examples/synthetic-findings.json").read_text(encoding="utf-8"))
    engine.ingest(event)
    simulator = RemediationSimulator(repo)
    for finding in event["detail"]["findings"]:
        resource = finding["Resources"][0]
        if not repo.get(simulator.pk, "RESOURCE#" + resource["Id"])[0]:
            simulator.resource(resource["Id"], {"public_access_blocked": False, "encryption_enabled": False},
                               finding["AwsAccountId"], finding["Region"], iac=resource["Type"] == "AwsIamPolicy")


def handler_factory(repository, engine, token, port):
    dist = ROOT / "application/frontend/dist"
    allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def send(self, status, body, content_type="application/json"):
            payload = json.dumps(body).encode() if content_type == "application/json" else body.encode() if isinstance(body, str) else body
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(payload)

        def trusted(self):
            if self.headers.get("Host") not in allowed_hosts:
                return False
            origin = self.headers.get("Origin")
            return not origin or origin in {f"http://{host}" for host in allowed_hosts}

        def do_GET(self):
            if not self.trusted():
                return self.send(403, {"error": "origin_denied"})
            parsed = urlparse(self.path)
            query = {k: v[0] for k, v in parse_qs(parsed.query).items()}
            try:
                if parsed.path == "/runtime.json":
                    return self.send(200, {"mode": "local", "apiBase": "", "localToken": token})
                if parsed.path == "/api/config":
                    return self.send(200, {"accounts": sorted(engine.accounts), "regions": sorted(engine.regions), "data_source": "synthetic"})
                if parsed.path == "/api/findings":
                    return self.send(200, engine.list(query.get("account"), query.get("region"), int(query.get("limit", "25")),
                                                      query.get("cursor"), query.get("severity"), query.get("status"), query.get("resource"), query.get("control")))
                if parsed.path == "/api/posture":
                    controls = json.loads((ROOT / "examples/control-inventory.json").read_text(encoding="utf-8"))
                    return self.send(200, posture(controls, datetime.now(timezone.utc).isoformat()))
                if parsed.path == "/api/proposals":
                    return self.send(200, {"items": repository.query("DATASET#synthetic#REMEDIATION", "PROPOSAL#")[0]})
                if parsed.path == "/api/report":
                    format = query.get("format", "json")
                    content_type = {"json": "application/json", "csv": "text/csv; charset=utf-8", "html": "text/html; charset=utf-8"}.get(format)
                    if not content_type:
                        raise ValidationError("Invalid report format")
                    exported = engine.export(query.get("account"), query.get("region"), format)
                    return self.send(200, json.loads(exported) if format == "json" else exported, content_type)
                if parsed.path.startswith("/api/"):
                    return self.send(404, {"error": "not_found"})
                path = (dist / unquote(parsed.path).lstrip("/")).resolve()
                if not path.is_relative_to(dist.resolve()):
                    return self.send(403, {"error": "path_denied"})
                if parsed.path == "/":
                    path = dist / "index.html"
                if not path.is_file():
                    return self.send(404, {"error": "not_found"})
                return self.send(200, path.read_bytes(), mimetypes.guess_type(str(path))[0] or "application/octet-stream")
            except PermissionError:
                return self.send(403, {"error": "scope_denied"})
            except (ValueError, ValidationError):
                return self.send(400, {"error": "invalid_request"})

        def do_POST(self):
            if not self.trusted() or not secrets.compare_digest(self.headers.get("X-Local-Token", ""), token):
                return self.send(403, {"error": "local_session_required"})
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 16000 or self.headers.get("Content-Type") != "application/json":
                    raise ValidationError("Invalid body")
                body = json.loads(self.rfile.read(size))
                if self.path == "/api/proposals":
                    proposal = RemediationSimulator(repository).propose(body["resource_id"], body["action"], "local-analyst", body.get("parameters"))
                    return self.send(201, proposal)
                return self.send(404, {"error": "not_found"})
            except PermissionError:
                return self.send(403, {"error": "permission_denied"})
            except (ValueError, KeyError, TypeError):
                return self.send(400, {"error": "invalid_request"})

    return Handler


def serve(config_path, port=8787):
    config = load(config_path)
    if config["mode"] != "development":
        raise PermissionError("Local sandbox requires Development Mode")
    if not (ROOT / "application/frontend/dist/index.html").is_file():
        raise ValidationError("Build the frontend before starting the local sandbox")
    directory = ROOT / ".local"
    directory.mkdir(exist_ok=True)
    repo = SQLiteRepository(directory / "security.db")
    service = FindingEngine(repo, config["accounts"], config["regions"])
    seed(repo, service)
    http = HTTPServer(("127.0.0.1", port), handler_factory(repo, service, secrets.token_urlsafe(32), port))
    print(json.dumps({"url": f"http://127.0.0.1:{port}", "data_source": "synthetic"}), flush=True)
    try:
        http.serve_forever()
    finally:
        http.server_close()
        repo.close()

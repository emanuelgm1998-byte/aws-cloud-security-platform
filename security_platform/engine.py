"""Finding lifecycle, account boundaries, query cursors and reports."""
import base64
import csv
import html
import io
import json

from .model import ValidationError, canonical, digest, normalize, risk
from .repository import Conflict


class FindingEngine:
    def __init__(self, repository, accounts, regions, dataset="synthetic", context=None):
        self.repository, self.accounts, self.regions = repository, set(accounts), set(regions)
        self.dataset, self.context = dataset, context or {}

    def partition(self, account, region):
        if account not in self.accounts or region not in self.regions:
            raise PermissionError("Account or region is outside the authorized scope")
        return f"DATASET#{self.dataset}#ACCOUNT#{account}#REGION#{region}"

    def ingest(self, event):
        findings = normalize(event, self.dataset)
        for finding in findings:
            self.partition(finding["account_id"], finding["region"])
        results = []
        for finding in findings:
            pk = self.partition(finding["account_id"], finding["region"])
            sk = "FINDING#" + finding["finding_id"]
            finding["risk"] = risk(finding, self.context.get(finding["resources"][0]["id"]))
            for attempt in range(4):
                previous, revision = self.repository.get(pk, sk)
                if previous:
                    if previous["updated_at"] > finding["updated_at"]:
                        results.append("stale")
                        break
                    if previous["updated_at"] == finding["updated_at"]:
                        if previous == finding:
                            results.append("duplicate")
                            break
                        # Equal timestamps with conflicting state require a source reconciliation.
                        raise ValidationError("Conflicting finding revision at identical timestamp")
                try:
                    self.repository.put(pk, sk, finding, revision)
                    results.append("updated" if previous else "created")
                    break
                except Conflict:
                    if attempt == 3:
                        raise
        return results

    def list(self, account, region, limit=25, cursor=None, severity=None, status=None, resource=None, control=None):
        pk = self.partition(account, region)
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValidationError("Page size must be between 1 and 100")
        filters = {"severity": severity, "status": status, "resource": resource, "control": control}
        scope = digest([pk, filters])
        after = None
        if cursor:
            try:
                if len(cursor) > 4096:
                    raise ValueError()
                decoded = json.loads(base64.urlsafe_b64decode(cursor.encode()))
                if decoded["scope"] != scope or not decoded["after"].startswith("FINDING#"):
                    raise ValueError()
                after = decoded["after"]
            except (ValueError, KeyError, TypeError) as exc:
                raise ValidationError("Cursor does not match authorized query") from exc
        rows, continuation = self.repository.query(pk, "FINDING#", limit, after)
        rows = [row for row in rows if (not severity or row["severity"] == severity)
                and (not status or row["status"] == status)
                and (not resource or any(r["id"] == resource for r in row["resources"]))
                and (not control or row.get("control_id") == control)]
        next_cursor = base64.urlsafe_b64encode(canonical({"scope": scope, "after": continuation}).encode()).decode() if continuation else None
        return {"items": [{k: v for k, v in row.items() if k != "raw"} for row in rows], "next_cursor": next_cursor,
                "data_source": self.dataset, "account_id": account, "region": region}

    def export(self, account, region, format="json"):
        rows, cursor = [], None
        while True:
            page = self.list(account, region, 100, cursor)
            rows.extend(page["items"])
            cursor = page["next_cursor"]
            if not cursor:
                break
            if len(rows) >= 10000:
                raise ValidationError("Export exceeds synchronous limit of 10000 findings")
        if format == "json":
            return json.dumps({"data_source": self.dataset, "findings": rows}, indent=2)
        if format == "csv":
            out = io.StringIO(newline="")
            writer = csv.writer(out)
            writer.writerow(["finding_id", "account_id", "region", "severity", "title", "risk", "data_source"])
            for row in rows:
                values = [row["finding_id"], account, region, row["severity"], row["title"], row["risk"]["score"], self.dataset]
                writer.writerow(["'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@", "\t", "\r")) else v for v in values])
            return out.getvalue()
        if format != "html":
            raise ValidationError("Supported exports are json, csv and html")
        body = "".join(f"<tr><td>{html.escape(row['severity'])}</td><td>{html.escape(row['title'])}</td><td>{row['risk']['score']}</td></tr>" for row in rows)
        return f"<!doctype html><html lang='en'><meta charset='utf-8'><title>Security report</title><h1>Security findings</h1><p>Data source — {html.escape(self.dataset)}</p><table><tr><th>Severity</th><th>Finding</th><th>Risk</th></tr>{body}</table></html>"

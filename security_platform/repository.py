"""SQLite and DynamoDB document repositories with optimistic concurrency."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from decimal import Decimal

from .model import canonical


class Conflict(RuntimeError):
    pass


class SQLiteRepository:
    def __init__(self, path):
        self.db = sqlite3.connect(str(path), isolation_level=None, check_same_thread=False)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA busy_timeout=5000")
        self.db.execute("CREATE TABLE IF NOT EXISTS documents (pk TEXT, sk TEXT, revision INTEGER, body TEXT, PRIMARY KEY(pk,sk))")

    def close(self):
        self.db.close()

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def get(self, pk, sk):
        row = self.db.execute("SELECT revision,body FROM documents WHERE pk=? AND sk=?", (pk, sk)).fetchone()
        return (json.loads(row[1]), row[0]) if row else (None, 0)

    def put(self, pk, sk, body, expected=0):
        if expected == 0:
            try:
                self.db.execute("INSERT INTO documents VALUES (?,?,1,?)", (pk, sk, canonical(body)))
            except sqlite3.IntegrityError as exc:
                raise Conflict("Record already exists") from exc
        else:
            result = self.db.execute("UPDATE documents SET revision=revision+1,body=? WHERE pk=? AND sk=? AND revision=?",
                                     (canonical(body), pk, sk, expected))
            if result.rowcount != 1:
                raise Conflict("Concurrent record change")

    def query(self, pk, prefix, limit=100, cursor=None):
        rows = self.db.execute("SELECT sk,body FROM documents WHERE pk=? AND sk>=? AND sk<? AND sk>? ORDER BY sk LIMIT ?",
                               (pk, prefix, prefix + chr(0x10FFFF), cursor or "", limit + 1)).fetchall()
        return [json.loads(row[1]) for row in rows[:limit]], rows[limit - 1][0] if len(rows) > limit else None


class DynamoRepository:
    def __init__(self, table):
        self.table = table

    def get(self, pk, sk):
        item = self.table.get_item(Key={"pk": pk, "sk": sk}, ConsistentRead=True).get("Item")
        return (json.loads(item["body"]), int(item["revision"])) if item else (None, 0)

    def put(self, pk, sk, body, expected=0):
        kwargs = {"Item": {"pk": pk, "sk": sk, "revision": Decimal(expected + 1), "body": canonical(body)},
                  "ConditionExpression": "attribute_not_exists(pk)"}
        if expected:
            kwargs.update(ConditionExpression="revision = :expected", ExpressionAttributeValues={":expected": Decimal(expected)})
        try:
            self.table.put_item(**kwargs)
        except self.table.meta.client.exceptions.ConditionalCheckFailedException as exc:
            raise Conflict("Concurrent record change") from exc

    def query(self, pk, prefix, limit=100, cursor=None):
        from boto3.dynamodb.conditions import Key
        options = {"KeyConditionExpression": Key("pk").eq(pk) & Key("sk").begins_with(prefix),
                   "Limit": limit, "ConsistentRead": True}
        if cursor:
            options["ExclusiveStartKey"] = {"pk": pk, "sk": cursor}
        result = self.table.query(**options)
        return [json.loads(item["body"]) for item in result["Items"]], result.get("LastEvaluatedKey", {}).get("sk")

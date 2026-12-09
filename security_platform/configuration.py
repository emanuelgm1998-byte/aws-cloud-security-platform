"""Strict configuration and deterministic account/region/stack generation."""
import json
from pathlib import Path

import jsonschema
import yaml

from .model import ValidationError

ROOT = Path(__file__).resolve().parents[1]
STACK_ORDER = ["00-bootstrap", "01-foundation", "02-governance", "03-detection", "05-reporting", "04-automation"]


def load(path):
    with Path(path).open(encoding="utf-8") as stream:
        config = yaml.safe_load(stream)
    schema = json.loads((ROOT / "config/schema.json").read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator(schema).validate(config)
    for name, resource in config["services"].items():
        if resource["ownership"] in {"existing", "external"} and resource["enabled"] and not resource.get("reference"):
            raise ValidationError(f"{name} requires an existing resource reference")
    hub = config["services"]["securityhub"]
    recorder = config["services"]["config"]
    if hub["enabled"] and not recorder["enabled"] and config["config_recorder_mode"] != "service-linked-existing":
        raise ValidationError("CSPM requires selected Config coverage or an existing service-linked recorder")
    if config["organization_mode"] and not config.get("delegated_administrator_account"):
        raise ValidationError("Organization mode requires a buyer-designated administrator account")
    if "LAMBDA_CODE" in config["inspector_types"] and "LAMBDA" not in config["inspector_types"]:
        raise ValidationError("Lambda code scanning requires standard Lambda scanning")
    if config["config_recorder_mode"] == "service-linked-existing" and managed(config, "config"):
        raise ValidationError("An existing service-linked recorder must not be duplicated")
    return config


def managed(config, service):
    value = config["services"][service]
    return value["enabled"] and value["ownership"] in {"managed", "optional"}


def generate(config, destination):
    destination = Path(destination)
    contracts = []
    for account in config["accounts"]:
        for region in config["regions"]:
            for stack in STACK_ORDER:
                values = {"name": config["name"], "account_id": account, "region": region,
                          "environment": config["environment"]}
                if stack == "02-governance":
                    values.update(manage_config=managed(config, "config"), manage_cloudtrail=managed(config, "cloudtrail") and region == config["regions"][0])
                if stack == "03-detection":
                    values.update({f"manage_{name}": managed(config, name) for name in ("securityhub", "guardduty", "inspector", "access_analyzer", "macie")})
                    values["standards_arns"] = config["standards_arns"].get(region, [])
                    values["inspector_types"] = config["inspector_types"]
                    values["guardduty_features"] = config["guardduty_features"]
                if stack in {"04-automation", "05-reporting"}:
                    values["allowed_accounts"] = config["accounts"]
                path = destination / account / region / stack
                path.mkdir(parents=True, exist_ok=True)
                (path / "generated.tfvars.json").write_text(json.dumps(values, sort_keys=True, indent=2) + "\n", encoding="utf-8")
                contracts.append({"account": account, "region": region, "stack": stack, "inputs": str(path.relative_to(destination))})
    (destination / "execution-order.json").write_text(json.dumps(contracts, indent=2) + "\n", encoding="utf-8")
    return contracts

import argparse
import json
from pathlib import Path
import shutil
import sys
import subprocess
from jsonschema.exceptions import ValidationError as SchemaError

from . import __version__
from .configuration import ROOT, generate, load
from .engine import FindingEngine
from .model import posture
from .remediation import RemediationSimulator
from .repository import SQLiteRepository


def main():
    parser = argparse.ArgumentParser(description="AWS Cloud Security & CSPM Platform — local-first security engineering")
    parser.add_argument("--config", default=str(ROOT / "config/platform.example.yaml"))
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("version")
    configure = commands.add_parser("configure")
    configure.add_argument("--profile", choices=["starter", "professional", "enterprise"])
    configure.add_argument("--output", default="platform.local.yaml")
    configure.add_argument("--force", action="store_true")
    commands.add_parser("preflight")
    commands.add_parser("validate")
    generator = commands.add_parser("generate")
    generator.add_argument("--output", default=".local/generated")
    ingest = commands.add_parser("ingest")
    ingest.add_argument("file", nargs="?", default=str(ROOT / "examples/synthetic-findings.json"))
    for name in ["findings", "report"]:
        sub = commands.add_parser(name)
        sub.add_argument("--account", default="000000000000")
        sub.add_argument("--region", default="us-east-1")
        if name == "report":
            sub.add_argument("--format", choices=["json", "csv", "html"], default="json")
            sub.add_argument("--output", required=True)
    controls = commands.add_parser("posture")
    controls.add_argument("file")
    controls.add_argument("--as-of", required=True)
    local = commands.add_parser("local")
    local.add_argument("--port", type=int, default=8787)
    for name in ["build", "test", "terraform-check", "scan", "package", "status", "plan", "deploy", "assess"]:
        commands.add_parser(name)
    propose = commands.add_parser("propose")
    propose.add_argument("resource")
    propose.add_argument("action")
    propose.add_argument("--actor", required=True)
    approve = commands.add_parser("approve")
    approve.add_argument("id")
    approve.add_argument("--actor", required=True)
    approve.add_argument("--hash", required=True)
    simulate = commands.add_parser("simulate")
    simulate.add_argument("id")
    simulate.add_argument("--actor", required=True)
    args = parser.parse_args()
    try:
        if args.command == "version":
            print(__version__)
            return 0
        if args.command == "configure":
            profile = args.profile or input("Profile [starter/professional/enterprise]: ").strip()
            if profile not in {"starter", "professional", "enterprise"}:
                raise ValueError("Invalid profile")
            destination = Path(args.output)
            if destination.exists() and not args.force:
                raise ValueError("Configuration exists; use --force to replace it")
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / "profiles" / f"{profile}.yaml", destination)
            print(json.dumps({"configuration": str(destination)}))
            return 0
        config = load(args.config)
        if args.command in {"plan", "deploy", "assess"}:
            raise PermissionError("Cloud operations are disabled in this development distribution. Use the documented future buyer procedure after independent authorization.")
        if config["mode"] != "development":
            raise PermissionError("This distribution executes only Development Mode")
        if args.command == "validate":
            print(json.dumps({"configuration": "valid", "automatic_remediation": False}))
        elif args.command == "preflight":
            print(json.dumps({"python": sys.version.split()[0], "terraform": bool(shutil.which("terraform")),
                              "node": bool(shutil.which("node")), "mode": "development", "aws_identity": "not_accessed"}))
        elif args.command == "generate":
            print(json.dumps(generate(config, args.output), indent=2))
        elif args.command == "posture":
            print(json.dumps(posture(json.loads(Path(args.file).read_text(encoding="utf-8")), args.as_of), indent=2))
        elif args.command == "local":
            from .local import serve
            serve(args.config, args.port)
        elif args.command in {"build", "test", "terraform-check", "scan", "package"}:
            from . import tooling
            if args.command == "build":
                print(tooling.build())
            elif args.command == "test":
                tooling.run([sys.executable, "-m", "pytest", "-q"])
            elif args.command == "terraform-check":
                tooling.terraform_checks()
            elif args.command == "scan":
                result = tooling.scan()
                print(json.dumps(result, indent=2))
                return 0 if all(check["status"] == "passed" for check in result.values()) else 1
            else:
                print(json.dumps(tooling.package()))
        elif args.command == "status":
            print((ROOT / "IMPLEMENTATION-STATUS.md").read_text(encoding="utf-8"))
        else:
            (ROOT / ".local").mkdir(exist_ok=True)
            repo = SQLiteRepository(ROOT / ".local/security.db")
            try:
                engine = FindingEngine(repo, config["accounts"], config["regions"])
                if args.command == "ingest":
                    print(json.dumps(engine.ingest(json.loads(Path(args.file).read_text(encoding="utf-8")))))
                elif args.command == "findings":
                    print(json.dumps(engine.list(args.account, args.region), indent=2))
                elif args.command == "report":
                    output = Path(args.output)
                    output.parent.mkdir(parents=True, exist_ok=True)
                    output.write_text(engine.export(args.account, args.region, args.format), encoding="utf-8")
                    print(json.dumps({"report": str(output), "data_source": "synthetic"}))
                else:
                    simulator = RemediationSimulator(repo)
                    if args.command == "propose":
                        from .local import seed
                        seed(repo, engine)
                        result = simulator.propose(args.resource, args.action, args.actor)
                    elif args.command == "approve":
                        result = simulator.approve(args.id, args.actor, args.hash)
                    else:
                        result = simulator.execute(args.id, args.actor)
                    print(json.dumps(result, indent=2))
            finally:
                repo.close()
        return 0
    except (ValueError, PermissionError, RuntimeError, OSError, SchemaError, subprocess.SubprocessError) as exc:
        print(json.dumps({"error": type(exc).__name__, "message": str(exc)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

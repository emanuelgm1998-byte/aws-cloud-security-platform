"""Local build, credential-isolated validation and deterministic distribution."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import zipfile

from .configuration import ROOT, STACK_ORDER


def local_environment():
    env = {key: value for key, value in os.environ.items() if not key.startswith(("AWS_", "TF_VAR_", "TF_CLI_ARGS"))}
    env.update(AWS_EC2_METADATA_DISABLED="true", AWS_CONFIG_FILE=str(ROOT / ".local/absent-config"),
               AWS_SHARED_CREDENTIALS_FILE=str(ROOT / ".local/absent-credentials"), TF_IN_AUTOMATION="1")
    return env


def run(command, cwd=ROOT, timeout=600):
    return subprocess.run(command, cwd=cwd, env=local_environment(), check=True, timeout=timeout)


def terraform_checks():
    executable = shutil.which("terraform")
    if not executable:
        raise RuntimeError("Terraform is required")
    run([executable, "fmt", "-check", "-recursive", "terraform"])
    for stack in STACK_ORDER:
        directory = ROOT / "terraform/stacks" / stack
        run([executable, "init", "-backend=false", "-input=false"], directory)
        run([executable, "validate", "-no-color"], directory)
        run([executable, "test", "-no-color"], directory)


def archive_files(path, files):
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(files):
            entry = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, data)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build():
    npm = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm:
        raise RuntimeError("Node.js and npm are required")
    run([npm, "ci", "--ignore-scripts"], ROOT / "application/frontend")
    run([npm, "run", "build"], ROOT / "application/frontend")
    dependencies = ROOT / ".local/lambda-dependencies"
    dependencies.mkdir(parents=True, exist_ok=True)
    run([sys.executable, "-m", "pip", "install", "--no-compile", "--upgrade", "--target", str(dependencies),
         "-r", str(ROOT / "requirements-lambda.txt")])
    modules = ["__init__.py", "model.py", "repository.py", "engine.py", "lambda_handlers.py"]
    files = [("security_platform/" + name, (ROOT / "security_platform" / name).read_bytes()) for name in modules]
    files.extend((path.relative_to(dependencies).as_posix(), path.read_bytes()) for path in dependencies.rglob("*")
                 if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc")
    checksum = archive_files(ROOT / "build/lambda.zip", files)
    (ROOT / "build/artifacts.json").write_text(json.dumps({"lambda_sha256": checksum}, indent=2) + "\n", encoding="utf-8")
    return checksum


def package():
    excluded = {".git", ".venv", ".local", "build", "dist", "node_modules", ".terraform", "__pycache__", ".pytest_cache", ".ruff_cache"}
    files = []
    for path in sorted(ROOT.rglob("*")):
        relative = path.relative_to(ROOT)
        if not path.is_file() or any(part in excluded or part.endswith(".egg-info") for part in relative.parts):
            continue
        if path.name in {"manifest.json", "platform.local.yaml"} or path.name.startswith(".env") or path.suffix in {".db", ".pyc", ".tfstate", ".tfplan"}:
            continue
        files.append((relative.as_posix(), path.read_bytes()))
    manifest = {"product": "aws-cloud-security-platform", "version": "1.0.0", "architecture": "V3",
                "files": {name: hashlib.sha256(data).hexdigest() for name, data in files}}
    manifest_data = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    (ROOT / "manifest.json").write_bytes(manifest_data)
    files.append(("manifest.json", manifest_data))
    name = "aws-cloud-security-platform-v1.0.0.zip"
    checksum = archive_files(ROOT / "dist" / name, [("aws-cloud-security-platform/" + name, data) for name, data in files])
    (ROOT / "dist/checksums.sha256").write_text(f"{checksum}  {name}\n", encoding="ascii")
    return {"archive": str(ROOT / "dist" / name), "sha256": checksum, "files": len(files)}


def scan():
    commands = {"ruff": [sys.executable, "-m", "ruff", "check", "security_platform", "tests"],
                "checkov": ["checkov", "-d", "terraform", "--framework", "terraform", "--output", "json"],
                "trivy": ["trivy", "fs", "--scanners", "vuln,secret,misconfig", "--severity", "HIGH,CRITICAL", "--exit-code", "1", "."],
                "gitleaks": ["gitleaks", "dir", ".", "--redact"],
                "tflint": ["tflint", "--recursive"], "opa": ["opa", "test", "policies", "-v"]}
    results = {}
    for name, command in commands.items():
        executable = shutil.which(command[0])
        if not executable:
            results[name] = {"status": "not_run", "reason": "tool unavailable"}
            continue
        completed = subprocess.run([executable, *command[1:]], cwd=ROOT, env=local_environment(), capture_output=True, text=True, timeout=600)
        output = ROOT / ".local/scans" / f"{name}.txt"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(completed.stdout + completed.stderr, encoding="utf-8")
        results[name] = {"status": "passed" if completed.returncode == 0 else "failed", "exit_code": completed.returncode}
    return results

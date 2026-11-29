import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
JUSTFILE = ROOT / "Justfile"
CHECKS_DOC = ROOT / "docs/repository-checks.md"
DEPLOYMENT_DOC = ROOT / "docs/deployment-baseline.md"
CANONICAL_DOCS = [
    ROOT / "README.md",
    ROOT / "AGENTS.md",
    ROOT / "CONTRIBUTING.md",
    CHECKS_DOC,
    DEPLOYMENT_DOC,
]


def test_node_22_is_declared_across_toolchain_surfaces():
    package = (ROOT / "package.json").read_text()
    package_lock = (ROOT / "package-lock.json").read_text()
    compose = (ROOT / "compose.yaml").read_text()
    dockerfile = (ROOT / "docker/app/Dockerfile").read_text()
    workflow = (ROOT / ".github/workflows/ci.yml").read_text()

    assert '"node": ">=22 <23"' in package
    assert '"node": ">=22 <23"' in package_lock
    assert "target: node-dependencies" in compose
    assert "FROM node:22-alpine AS node-dependencies" in dockerfile
    assert 'node-version: "22"' in workflow
    assert "Node.js | 22" in CHECKS_DOC.read_text()
    assert "node:20" not in compose + dockerfile + workflow
    for path in CANONICAL_DOCS:
        docs = path.read_text()
        assert "22 or newer" not in docs, path
        if "Node" in docs or "node" in docs:
            assert "Node 22" in docs or "Node.js 22" in docs or "Node.js | 22" in docs, path
        assert "node:20" not in docs, path


def test_python_and_database_versions_are_consistent():
    python_version = (ROOT / ".python-version").read_text().strip()
    pyproject = (ROOT / "pyproject.toml").read_text()
    dockerfile = (ROOT / "docker/app/Dockerfile").read_text()
    workflow = (ROOT / ".github/workflows/ci.yml").read_text()
    compose = (ROOT / "compose.yaml").read_text()

    assert python_version == "3.14"
    assert 'requires-python = ">=3.14"' in pyproject
    assert "FROM python:3.14-slim" in dockerfile
    assert 'python-version: "3.14"' in workflow
    assert "PostgreSQL | 16" in CHECKS_DOC.read_text()
    assert "postgres:16-alpine" in compose


def test_ci_caches_uv_dependencies_only_with_setup_uv():
    workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text())
    steps = {step["name"]: step for step in workflow["jobs"]["test"]["steps"]}

    assert steps["Install uv"]["with"]["enable-cache"] is True
    assert steps["Set up Python"]["with"].get("cache") != "uv"


def test_documented_commands_exist_as_just_recipes():
    justfile = JUSTFILE.read_text()
    recipes = set(re.findall(r"^([a-z][a-z0-9-]*)(?:\s+.*)?\s*:$", justfile, re.MULTILINE))
    documented = set()
    for path in CANONICAL_DOCS:
        documented.update(re.findall(r"\bjust ([a-z][a-z0-9-]*)\b", path.read_text()))

    assert documented <= recipes


def test_deployment_order_keeps_backup_and_migrations_before_web():
    deployment = DEPLOYMENT_DOC.read_text().split("## Release order", 1)[1]
    order = [
        "`just check-deploy`",
        "backup checkpoint",
        "`just prod-build`",
        "`just deploy-migrate`",
        "`just deploy`",
        "GET /dashboard/login/",
        "Monitor logs and error rates",
    ]
    positions = [deployment.index(item) for item in order]
    assert positions == sorted(positions)


def test_canonical_markdown_links_resolve_locally():
    markdown_files = [
        *CANONICAL_DOCS,
        ROOT / "docs/code-conventions.md",
        ROOT / "docs/frontend-components.md",
        *ROOT.glob("docs/adr/*.md"),
        *ROOT.glob("docs/agents/*.md"),
        *ROOT.glob("docs/architecture/*.md"),
    ]
    link_pattern = re.compile(r"\[[^\]]+\]\(([^)]+)\)")

    missing = []
    for path in markdown_files:
        for match in link_pattern.finditer(path.read_text()):
            target = match.group(1).split("#", 1)[0].strip("<>")
            if not target or "://" in target or target.startswith("mailto:"):
                continue
            if not (path.parent / target).resolve().exists():
                missing.append(f"{path}: {target}")

    assert not missing, "Broken local Markdown links:\n" + "\n".join(missing)


def test_deployment_baseline_covers_operational_handoff_and_recovery():
    deployment = " ".join(DEPLOYMENT_DOC.read_text().split())
    for phrase in [
        "backup checkpoint",
        "restore-drill result",
        "rollback compatibility decision",
        "monitoring owner",
        "does not prove database write readiness",
        "isolated target",
        "forward fix",
        "recovery verification record",
        "database connectivity, migration consistency, application boot",
        "health probe, authorization",
        "stabilization window",
    ]:
        assert phrase in deployment
    assert "do not prove external worker liveness" in CHECKS_DOC.read_text()


def test_release_verification_contract_matches_runtime_surfaces():
    justfile = JUSTFILE.read_text()
    smoke = (ROOT / "docker/app/release-smoke.sh").read_text()
    dockerfile = (ROOT / "docker/app/Dockerfile").read_text()
    contract = CHECKS_DOC.read_text()
    workflow = (ROOT / ".github/workflows/ci.yml").read_text()
    startup = (ROOT / "docker/app/start-prod.sh").read_text()

    for recipe in ["release-container-smoke", "release-migration-readiness"]:
        assert recipe in justfile
    assert "docker/app/release-smoke.sh" in justfile
    assert "migrate --plan" in justfile
    assert "makemigrations --check --dry-run" in justfile
    assert "DATABASE_URL=sqlite:////tmp/djaapp-release-verification.sqlite3" in justfile
    assert "DEBUG=False" in smoke
    assert "postgres:16-alpine" in smoke
    assert "DummyBackend" in smoke
    assert "--connect-timeout 1 --max-time 2" in smoke
    assert "docker logs --tail 100" in smoke
    assert "disposable PostgreSQL did not become ready" in smoke
    assert "database_diagnostics" in smoke
    assert "web_diagnostics" in smoke
    assert "/dashboard/login/" in smoke
    assert "/dashboard/login/" in dockerfile
    assert "exec gunicorn" in startup
    assert "release-container-smoke" in contract
    assert "release-migration-readiness" in contract
    assert "Smoke test production runtime image" in workflow
    assert "DATABASE_URL=sqlite:////tmp/djaapp-release-verification.sqlite3" in workflow
    verify = justfile[justfile.index("verify:") : justfile.index("# Run tests quickly")]
    release_order = [
        "just release-migration-readiness",
        "just parity-check",
        "just test-ci",
    ]
    positions = [verify.index(item) for item in release_order]
    assert positions == sorted(positions)

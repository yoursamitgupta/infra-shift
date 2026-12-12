"""CLI entrypoint for infra-shift."""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path
from typing import List

from .engine import migrate_repo, scan_repo, verify_repo
from .models import Finding

RED = "\033[31m"
YELLOW = "\033[33m"
CYAN = "\033[36m"
GREEN = "\033[32m"
RESET = "\033[0m"


def _print_findings_table(findings: List[Finding]) -> None:
    if not findings:
        print(f"{GREEN}No migration blockers detected.{RESET}")
        return
    print("Severity | Track     | File:Line                      | Rule                    | Message")
    print("---------|-----------|--------------------------------|-------------------------|----------------------------------------")
    for f in findings:
        color = RED if f.severity == "HIGH" else (YELLOW if f.severity == "MEDIUM" else CYAN)
        sev = f"{color}{f.severity:<8}{RESET}"
        loc = f"{f.file_path}:{f.line}"[:30].ljust(30)
        print(f"{sev} | {f.track:<9} | {loc} | {f.rule_id:<23} | {f.message}")


def _run_demo() -> int:
    print("\n=== infra-shift 60-Second Demo ===\n")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / ".github" / "workflows").mkdir(parents=True)
        (root / "docker-compose.yml").write_text(
            "services:\n  web:\n    image: nginx:alpine\n    ports:\n      - \"80:80\"\n    volumes:\n      - ./app:/app\n      - /var/run/docker.sock:/var/run/docker.sock\n  cache:\n    image: redis:7.2\n",
            encoding="utf-8",
        )
        (root / ".github" / "workflows" / "ci.yml").write_text(
            "steps:\n  - uses: hashicorp/setup-terraform@v3\n  - run: terraform plan\n  - run: docker build -t app .\n",
            encoding="utf-8",
        )
        (root / "prometheus-alerts.yml").write_text(
            "expr: redis_connected_clients > 500\n",
            encoding="utf-8",
        )

        print("1. Scanning sample multi-service repository...")
        findings = scan_repo(root, track="all")
        _print_findings_table(findings)

        print("\n2. Migrating all tracks into .infrashift-out/...")
        mig = migrate_repo(root, track="all")
        print(f"   Translated files : {mig.files_translated}")
        print(f"   Migration report : {mig.report_path}")

        print("\n3. Verifying migrated output parity...")
        ver = verify_repo(Path(mig.output_dir), track="all")
        status = f"{GREEN}PASS{RESET}" if ver.passed else f"{RED}FAIL{RESET}"
        print(f"   Parity Gate      : {status} (checked={ver.checked_files}, errors={len(ver.errors)})\n")
        return 0 if ver.passed else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="infra-shift", description="Audit, translate, and verify open-source infra migrations")
    sub = parser.add_subparsers(dest="command")

    scan_p = sub.add_parser("scan", help="Scan a repository for migration blockers")
    scan_p.add_argument("path")
    scan_p.add_argument("--track", default="all", choices=["all", "docker", "terraform", "redis"])

    mig_p = sub.add_parser("migrate", help="Translate configs to open-source targets")
    mig_p.add_argument("path")
    mig_p.add_argument("--track", required=True, choices=["all", "docker", "terraform", "redis"])
    mig_p.add_argument("--dry-run", action="store_true")
    mig_p.add_argument("--in-place", action="store_true")

    ver_p = sub.add_parser("verify", help="Run post-migration parity verification gate")
    ver_p.add_argument("path")
    ver_p.add_argument("--track", required=True, choices=["all", "docker", "terraform", "redis"])

    sub.add_parser("demo", help="Run 60-second multi-service migration demo")

    args = parser.parse_args(argv)
    if args.command == "demo":
        return _run_demo()
    if args.command == "scan":
        findings = scan_repo(args.path, args.track)
        _print_findings_table(findings)
        return 0
    if args.command == "migrate":
        res = migrate_repo(args.path, args.track, dry_run=args.dry_run, in_place=args.in_place)
        print(f"Translated {len(res.files_translated)} file(s). Report: {res.report_path or 'dry-run'}")
        return 0
    if args.command == "verify":
        res = verify_repo(args.path, args.track)
        if not res.passed:
            for err in res.errors:
                print(f"{RED}ERROR:{RESET} {err}")
            return 1
        print(f"{GREEN}PASS:{RESET} Verified {res.checked_files} file(s) for track={args.track}.")
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())

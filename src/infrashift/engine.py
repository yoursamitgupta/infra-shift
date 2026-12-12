"""Core scan, migrate, and verify engine for infra-shift."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Dict, List

from .models import Finding, MigrationResult, TrackPlugin, VerificationResult
from .tracks import PLUGINS

IGNORED_DIRS = {".git", ".infrashift-out", "node_modules", ".venv", "__pycache__"}


def _iter_repo_files(root: Path) -> List[Path]:
    files: List[Path] = []
    for p in root.rglob("*"):
        if any(part in IGNORED_DIRS for part in p.relative_to(root).parts):
            continue
        if p.is_file():
            files.append(p)
    return sorted(files)


def _select_plugins(track: str) -> List[TrackPlugin]:
    if track == "all":
        return list(PLUGINS.values())
    if track not in PLUGINS:
        raise ValueError(f"Unknown track '{track}'. Choose from: all, {', '.join(PLUGINS.keys())}")
    return [PLUGINS[track]]


def scan_repo(repo_path: str | Path, track: str = "all") -> List[Finding]:
    root = Path(repo_path).resolve()
    plugins = _select_plugins(track)
    findings: List[Finding] = []
    for file_path in _iter_repo_files(root):
        rel = str(file_path.relative_to(root))
        try:
            content = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for plugin in plugins:
            if plugin.matches_file(file_path):
                findings.extend(plugin.scan_file(file_path, content, rel))
    return findings


def migrate_repo(
    repo_path: str | Path,
    track: str = "docker",
    dry_run: bool = False,
    in_place: bool = False,
) -> MigrationResult:
    root = Path(repo_path).resolve()
    plugins = _select_plugins(track)
    out_dir = root if in_place else root / ".infrashift-out"
    findings = scan_repo(root, track)
    result = MigrationResult(track=track, output_dir=str(out_dir), findings=findings)

    if dry_run:
        return result

    out_dir.mkdir(parents=True, exist_ok=True)
    for file_path in _iter_repo_files(root):
        rel = file_path.relative_to(root)
        try:
            content = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        translated = content
        file_changed = False
        for plugin in plugins:
            if plugin.matches_file(file_path):
                translated, changed = plugin.translate_file(file_path, translated)
                file_changed = file_changed or changed

        if file_changed:
            target = file_path if in_place else out_dir / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            if in_place:
                shutil.copy2(file_path, file_path.with_suffix(file_path.suffix + ".bak"))
            target.write_text(translated, encoding="utf-8")
            result.files_translated.append(str(rel))

    report_path = out_dir / "MIGRATION_REPORT.md"
    report_lines = [
        f"# infra-shift Migration Report (`track={track}`)",
        "",
        f"- **Source Repository:** `{root}`",
        f"- **Translated Files ({len(result.files_translated)}):** {', '.join(f'`{f}`' for f in result.files_translated) or 'None'}",
        f"- **Findings Audited:** {len(findings)}",
        "",
        "| Severity | Track | File:Line | Rule | Suggestion |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for f in findings:
        report_lines.append(f"| {f.severity} | {f.track} | `{f.file_path}:{f.line}` | `{f.rule_id}` | {f.suggestion} |")
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    result.report_path = str(report_path)
    return result


def verify_repo(repo_path: str | Path, track: str = "docker") -> VerificationResult:
    root = Path(repo_path).resolve()
    plugins = _select_plugins(track)
    errors: List[str] = []
    checked = 0

    for file_path in _iter_repo_files(root):
        rel = str(file_path.relative_to(root))
        try:
            content = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for plugin in plugins:
            if plugin.matches_file(file_path):
                checked += 1
                errors.extend(plugin.verify_file(file_path, content, rel))

    return VerificationResult(track=track, passed=len(errors) == 0, errors=errors, checked_files=checked)

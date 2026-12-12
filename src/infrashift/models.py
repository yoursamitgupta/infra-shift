"""Data models and plugin protocol for infra-shift."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Protocol


@dataclass
class Finding:
    track: str
    severity: str  # HIGH | MEDIUM | INFO
    file_path: str
    line: int
    rule_id: str
    message: str
    suggestion: str


@dataclass
class MigrationResult:
    track: str
    output_dir: str
    files_translated: List[str] = field(default_factory=list)
    findings: List[Finding] = field(default_factory=list)
    report_path: str = ""


@dataclass
class VerificationResult:
    track: str
    passed: bool
    errors: List[str] = field(default_factory=list)
    checked_files: int = 0


class TrackPlugin(Protocol):
    name: str
    source_name: str
    target_name: str

    def matches_file(self, path: Path) -> bool: ...
    def scan_file(self, path: Path, content: str, rel_path: str) -> List[Finding]: ...
    def translate_file(self, path: Path, content: str) -> tuple[str, bool]: ...
    def verify_file(self, path: Path, content: str, rel_path: str) -> List[str]: ...

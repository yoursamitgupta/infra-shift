"""Track 3 Plugin: Redis -> Linux Foundation Valkey."""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Tuple

from ..models import Finding


class RedisToValkeyPlugin:
    name = "redis"
    source_name = "Redis"
    target_name = "Valkey"

    _IMAGE_RE = re.compile(r"\b(?:docker\.io/)?(?:bitnami/)?redis(?::[A-Za-z0-9._-]+)?\b")
    _METRIC_RE = re.compile(r"\bredis_([a-z0-9_]+)\b")
    _CONF_RE = re.compile(r"/etc/redis/redis\.conf|/var/lib/redis")

    def matches_file(self, path: Path) -> bool:
        name = path.name.lower()
        return (
            name == "redis.conf"
            or (name.startswith("docker-compose") and name.endswith((".yml", ".yaml")))
            or name == "values.yaml"
            or ("alert" in name or "prom" in name) and name.endswith((".yml", ".yaml"))
        )

    def scan_file(self, path: Path, content: str, rel_path: str) -> List[Finding]:
        findings: List[Finding] = []
        for idx, line in enumerate(content.splitlines(), start=1):
            if self._IMAGE_RE.search(line) and "image:" in line:
                findings.append(
                    Finding(
                        track=self.name,
                        severity="HIGH",
                        file_path=rel_path,
                        line=idx,
                        rule_id="REDIS_CONTAINER_IMAGE",
                        message="Proprietary/SSPL Redis container image detected.",
                        suggestion="Migrate to valkey/valkey:8-alpine",
                    )
                )
            if self._METRIC_RE.search(line):
                findings.append(
                    Finding(
                        track=self.name,
                        severity="MEDIUM",
                        file_path=rel_path,
                        line=idx,
                        rule_id="REDIS_PROM_METRIC",
                        message="Prometheus alert/query references `redis_*` metric.",
                        suggestion="Verify/map exporter metric prefix to `valkey_*`",
                    )
                )
            if self._CONF_RE.search(line):
                findings.append(
                    Finding(
                        track=self.name,
                        severity="INFO",
                        file_path=rel_path,
                        line=idx,
                        rule_id="REDIS_CONF_PATH",
                        message="Redis filesystem path detected.",
                        suggestion="Map to /etc/valkey/valkey.conf or /var/lib/valkey",
                    )
                )
        return findings

    def translate_file(self, path: Path, content: str) -> Tuple[str, bool]:
        updated_lines: List[str] = []
        changed = False
        for line in content.splitlines():
            new_line = line
            if "image:" in new_line or "repository:" in new_line:
                new_line = self._IMAGE_RE.sub("valkey/valkey:8-alpine", new_line)
            new_line = self._METRIC_RE.sub(r"valkey_\1", new_line)
            new_line = new_line.replace("/etc/redis/redis.conf", "/etc/valkey/valkey.conf")
            new_line = new_line.replace("/var/lib/redis", "/var/lib/valkey")
            if new_line != line:
                changed = True
            updated_lines.append(new_line)
        result = "\n".join(updated_lines) + ("\n" if content.endswith("\n") else "")
        return result, changed

    def verify_file(self, path: Path, content: str, rel_path: str) -> List[str]:
        errors: List[str] = []
        for idx, line in enumerate(content.splitlines(), start=1):
            if "image:" in line and self._IMAGE_RE.search(line):
                errors.append(f"{rel_path}:{idx}: Redis container image still present")
            if self._METRIC_RE.search(line):
                errors.append(f"{rel_path}:{idx}: unmigrated redis_* metric query remains")
        return errors

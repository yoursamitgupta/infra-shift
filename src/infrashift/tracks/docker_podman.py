"""Track 1 Plugin: Docker -> Rootless Podman / Buildah."""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Tuple

from ..models import Finding


class DockerToPodmanPlugin:
    name = "docker"
    source_name = "Docker"
    target_name = "Podman / Buildah"

    _SOCK_RE = re.compile(r"/var/run/docker\.sock")
    _PRIV_PORT_RE = re.compile(r'(["\']?)(\d{1,3}):(\d{1,5})(["\']?)')
    _DOCKER_CMD_RE = re.compile(r"\bdocker\s+(build|compose|run|push|pull)\b")
    _BIND_MOUNT_RE = re.compile(r"(\s-\s*)(\.?/[^:\s]+:[^:\s\"']+)(?!:[Zzro]+)(\s|$)")

    def matches_file(self, path: Path) -> bool:
        name = path.name.lower()
        return (
            name == "dockerfile"
            or name.startswith("dockerfile.")
            or (name.startswith("docker-compose") and name.endswith((".yml", ".yaml")))
            or ("workflows" in path.parts and name.endswith((".yml", ".yaml")))
        )

    def scan_file(self, path: Path, content: str, rel_path: str) -> List[Finding]:
        findings: List[Finding] = []
        for idx, line in enumerate(content.splitlines(), start=1):
            if self._SOCK_RE.search(line):
                findings.append(
                    Finding(
                        track=self.name,
                        severity="HIGH",
                        file_path=rel_path,
                        line=idx,
                        rule_id="DOCKER_SOCK_MOUNT",
                        message="Hardcoded /var/run/docker.sock mount blocks rootless Podman.",
                        suggestion="Replace with /run/user/1000/podman/podman.sock",
                    )
                )
            if "ports:" in content and re.search(r"^\s*-\s*['\"]?(\d{1,3}):\d+", line):
                m = re.search(r"^\s*-\s*['\"]?(\d{1,3}):(\d+)", line)
                if m and int(m.group(1)) < 1024:
                    findings.append(
                        Finding(
                            track=self.name,
                            severity="MEDIUM",
                            file_path=rel_path,
                            line=idx,
                            rule_id="PRIVILEGED_PORT",
                            message=f"Privileged host port {m.group(1)} (<1024) fails in rootless Podman.",
                            suggestion=f"Remap host port to {int(m.group(1)) + 8000}:{m.group(2)}",
                        )
                    )
            if self._BIND_MOUNT_RE.search(line) and (":/" in line or "./" in line):
                findings.append(
                    Finding(
                        track=self.name,
                        severity="MEDIUM",
                        file_path=rel_path,
                        line=idx,
                        rule_id="MISSING_SELINUX_Z",
                        message="Bind mount missing SELinux :Z relabel flag for Podman.",
                        suggestion="Append :Z to volume mount",
                    )
                )
            if self._DOCKER_CMD_RE.search(line):
                findings.append(
                    Finding(
                        track=self.name,
                        severity="INFO",
                        file_path=rel_path,
                        line=idx,
                        rule_id="DOCKER_CLI_CMD",
                        message="Docker CLI command can be migrated to Podman/Buildah.",
                        suggestion="Use podman / buildah bud",
                    )
                )
        return findings

    def translate_file(self, path: Path, content: str) -> Tuple[str, bool]:
        updated_lines: List[str] = []
        changed = False
        for line in content.splitlines():
            new_line = self._SOCK_RE.sub("/run/user/1000/podman/podman.sock", line)

            port_m = re.match(r"^(\s*-\s*['\"]?)(\d{1,3}):(\d+)(['\"]?.*)$", new_line)
            if port_m and int(port_m.group(2)) < 1024:
                remapped = int(port_m.group(2)) + 8000
                new_line = f"{port_m.group(1)}{remapped}:{port_m.group(3)}{port_m.group(4)}"

            if (":/" in new_line or "./" in new_line) and self._BIND_MOUNT_RE.search(new_line):
                new_line = self._BIND_MOUNT_RE.sub(r"\1\2:Z\3", new_line)

            new_line = re.sub(r"\bdocker\s+build\b", "podman build", new_line)
            new_line = re.sub(r"\bdocker\s+compose\b", "podman compose", new_line)
            new_line = re.sub(r"\bdocker\s+run\b", "podman run", new_line)

            if new_line != line:
                changed = True
            updated_lines.append(new_line)

        result = "\n".join(updated_lines) + ("\n" if content.endswith("\n") else "")
        return result, changed

    def verify_file(self, path: Path, content: str, rel_path: str) -> List[str]:
        errors: List[str] = []
        for idx, line in enumerate(content.splitlines(), start=1):
            if self._SOCK_RE.search(line):
                errors.append(f"{rel_path}:{idx}: residual /var/run/docker.sock mount")
            port_m = re.match(r"^\s*-\s*['\"]?(\d{1,3}):(\d+)", line)
            if port_m and int(port_m.group(1)) < 1024:
                errors.append(f"{rel_path}:{idx}: privileged host port {port_m.group(1)} (<1024) remains")
        return errors

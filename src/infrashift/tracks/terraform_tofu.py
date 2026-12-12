"""Track 2 Plugin: HashiCorp Terraform -> OpenTofu."""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Tuple

from ..models import Finding


class TerraformToOpenTofuPlugin:
    name = "terraform"
    source_name = "Terraform"
    target_name = "OpenTofu"

    _CLOUD_BLOCK_RE = re.compile(r"^\s*cloud\s*\{")
    _BSL_VER_RE = re.compile(r'required_version\s*=\s*"[^"]*1\.(?:[6-9]|\d{2,})[^"]*"')
    _SETUP_ACTION_RE = re.compile(r"hashicorp/setup-terraform(@v\d+)?")
    _TF_CMD_RE = re.compile(r"\bterraform\s+(init|plan|apply|validate|fmt)\b")

    def matches_file(self, path: Path) -> bool:
        name = path.name.lower()
        return (
            name.endswith(".tf")
            or name == ".terraform.lock.hcl"
            or ("workflows" in path.parts and name.endswith((".yml", ".yaml")))
        )

    def scan_file(self, path: Path, content: str, rel_path: str) -> List[Finding]:
        findings: List[Finding] = []
        for idx, line in enumerate(content.splitlines(), start=1):
            if self._CLOUD_BLOCK_RE.search(line):
                findings.append(
                    Finding(
                        track=self.name,
                        severity="HIGH",
                        file_path=rel_path,
                        line=idx,
                        rule_id="TF_CLOUD_BLOCK",
                        message="Terraform Cloud `cloud {}` block requires state backend migration for OpenTofu.",
                        suggestion="Migrate to S3/GCS/local backend block",
                    )
                )
            if self._BSL_VER_RE.search(line):
                findings.append(
                    Finding(
                        track=self.name,
                        severity="MEDIUM",
                        file_path=rel_path,
                        line=idx,
                        rule_id="BSL_VERSION_CONSTRAINT",
                        message="Terraform >=1.6 BSL version constraint may conflict with OpenTofu 1.x.",
                        suggestion='Set required_version = ">= 1.6.0"',
                    )
                )
            if self._SETUP_ACTION_RE.search(line):
                findings.append(
                    Finding(
                        track=self.name,
                        severity="MEDIUM",
                        file_path=rel_path,
                        line=idx,
                        rule_id="HASHICORP_SETUP_ACTION",
                        message="CI workflow uses hashicorp/setup-terraform.",
                        suggestion="Replace with opentofu/setup-opentofu@v1",
                    )
                )
            if self._TF_CMD_RE.search(line):
                findings.append(
                    Finding(
                        track=self.name,
                        severity="INFO",
                        file_path=rel_path,
                        line=idx,
                        rule_id="TERRAFORM_CLI_CMD",
                        message="CI step invokes `terraform` CLI.",
                        suggestion="Replace with `tofu`",
                    )
                )
        return findings

    def translate_file(self, path: Path, content: str) -> Tuple[str, bool]:
        updated = self._SETUP_ACTION_RE.sub("opentofu/setup-opentofu@v1", content)
        updated = self._TF_CMD_RE.sub(r"tofu \1", updated)
        updated = self._CLOUD_BLOCK_RE.sub("# TODO(infra-shift): replace cloud {} with open backend\n  cloud {", updated)
        return updated, updated != content

    def verify_file(self, path: Path, content: str, rel_path: str) -> List[str]:
        errors: List[str] = []
        for idx, line in enumerate(content.splitlines(), start=1):
            if self._SETUP_ACTION_RE.search(line):
                errors.append(f"{rel_path}:{idx}: hashicorp/setup-terraform still present")
            if self._TF_CMD_RE.search(line):
                errors.append(f"{rel_path}:{idx}: raw `terraform` CLI command remains")
        return errors

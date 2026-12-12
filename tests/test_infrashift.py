import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from infrashift import migrate_repo, scan_repo, verify_repo  # noqa: E402
from infrashift.cli import main as cli_main  # noqa: E402


class TestInfraShift(unittest.TestCase):
    def test_docker_to_podman_scan_migrate_verify(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            compose = root / "docker-compose.yml"
            compose.write_text(
                "services:\n  api:\n    ports:\n      - \"80:8080\"\n    volumes:\n      - ./src:/app\n      - /var/run/docker.sock:/var/run/docker.sock\n",
                encoding="utf-8",
            )
            findings = scan_repo(root, track="docker")
            rule_ids = {f.rule_id for f in findings}
            self.assertIn("DOCKER_SOCK_MOUNT", rule_ids)
            self.assertIn("PRIVILEGED_PORT", rule_ids)
            self.assertIn("MISSING_SELINUX_Z", rule_ids)

            res = migrate_repo(root, track="docker")
            self.assertIn("docker-compose.yml", res.files_translated)
            ver = verify_repo(Path(res.output_dir), track="docker")
            self.assertGreater(ver.checked_files, 0)
            self.assertTrue(ver.passed, ver.errors)

    def test_terraform_to_opentofu_scan_migrate_verify(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wf_dir = root / ".github" / "workflows"
            wf_dir.mkdir(parents=True)
            (wf_dir / "tf.yml").write_text(
                "steps:\n  - uses: hashicorp/setup-terraform@v3\n  - run: terraform plan\n",
                encoding="utf-8",
            )
            (root / "main.tf").write_text('terraform {\n  required_version = ">= 1.6.0"\n}\n', encoding="utf-8")

            findings = scan_repo(root, track="terraform")
            self.assertTrue(any(f.rule_id == "HASHICORP_SETUP_ACTION" for f in findings))
            res = migrate_repo(root, track="terraform")
            ver = verify_repo(Path(res.output_dir), track="terraform")
            self.assertTrue(ver.passed, ver.errors)

    def test_redis_to_valkey_scan_migrate_verify(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docker-compose.yml").write_text("services:\n  cache:\n    image: redis:7.2-alpine\n", encoding="utf-8")
            (root / "alerts.yml").write_text("expr: redis_connected_clients > 100\n", encoding="utf-8")

            findings = scan_repo(root, track="redis")
            rule_ids = {f.rule_id for f in findings}
            self.assertIn("REDIS_CONTAINER_IMAGE", rule_ids)
            self.assertIn("REDIS_PROM_METRIC", rule_ids)

            res = migrate_repo(root, track="redis")
            ver = verify_repo(Path(res.output_dir), track="redis")
            self.assertTrue(ver.passed, ver.errors)

    def test_dry_run_and_demo_exit_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docker-compose.yml").write_text("services:\n  cache:\n    image: redis:7.2\n", encoding="utf-8")
            dry = migrate_repo(root, track="redis", dry_run=True)
            self.assertEqual(dry.files_translated, [])
            self.assertFalse((root / ".infrashift-out").exists())

        self.assertEqual(cli_main(["demo"]), 0)


if __name__ == "__main__":
    unittest.main()

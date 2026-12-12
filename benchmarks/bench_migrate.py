import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from infrashift import migrate_repo, scan_repo, verify_repo  # noqa: E402


def main() -> None:
    latencies_ms = []
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(100):
            repo = Path(tmp) / f"repo-{i}"
            (repo / ".github" / "workflows").mkdir(parents=True)
            (repo / "docker-compose.yml").write_text(
                'services:\n  web:\n    ports:\n      - "80:80"\n    volumes:\n      - ./app:/app\n      - /var/run/docker.sock:/var/run/docker.sock\n  cache:\n    image: redis:7.2\n',
                encoding="utf-8",
            )
            (repo / ".github" / "workflows" / "ci.yml").write_text(
                "steps:\n  - uses: hashicorp/setup-terraform@v3\n  - run: terraform plan\n  - run: docker build -t app .\n",
                encoding="utf-8",
            )

            t0 = time.perf_counter()
            scan_repo(repo, track="all")
            mig = migrate_repo(repo, track="all")
            verify_repo(Path(mig.output_dir), track="all")
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)

    latencies_ms.sort()
    p50 = latencies_ms[int(len(latencies_ms) * 0.50)]
    p95 = latencies_ms[int(len(latencies_ms) * 0.95)]
    avg = sum(latencies_ms) / len(latencies_ms)

    print("| Metric | Measured Value (100 Repositories) |")
    print("| :--- | :--- |")
    print(f"| Repositories Processed | {len(latencies_ms)} |")
    print(f"| Average Scan+Migrate+Verify | {avg:.2f} ms / repo |")
    print(f"| p50 Latency | {p50:.2f} ms / repo |")
    print(f"| p95 Latency | {p95:.2f} ms / repo |")


if __name__ == "__main__":
    main()

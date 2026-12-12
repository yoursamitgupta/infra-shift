# infra-shift

**Audit, Translate & Verify Open-Source Infrastructure Migrations** · **Apache-2.0** · **Zero-Egress**

`infra-shift` is a zero-dependency CLI that audits, translates, and verifies migrations from commercially restricted software to open-source alternatives:
- **Track 1 (`docker`):** Docker → Rootless Podman / Buildah
- **Track 2 (`terraform`):** HashiCorp Terraform → OpenTofu
- **Track 3 (`redis`):** Redis → Linux Foundation Valkey

## 60-Second Quickstart

```bash
PYTHONPATH=src python3 -m infrashift.cli demo
```

### CLI Usage
```bash
infra-shift scan ./my-repo --track all
infra-shift migrate ./my-repo --track docker
infra-shift verify ./my-repo/.infrashift-out --track docker
```

## Reproducible Benchmarks (`python3 benchmarks/bench_migrate.py`)

| Metric | Measured Value (100 Repositories) |
| :--- | :--- |
| Repositories Processed | 100 |
| Average Scan+Migrate+Verify | 1.07 ms / repo |
| p50 Latency | 1.03 ms / repo |
| p95 Latency | 1.41 ms / repo |

## Documentation & Trust
- [ARCHITECTURE.md](./ARCHITECTURE.md) — Mermaid data flow & plugin model
- [SECURITY.md](./SECURITY.md) — Zero-Egress Guarantee
- [LICENSE](./LICENSE) — Apache License 2.0

# infra-shift

**Audit, translate, and verify open-source infrastructure migrations (Docker → Podman, Terraform → OpenTofu, Redis → Valkey) — deterministically, offline, and in ~1 ms per repo.**

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](./LICENSE)
[![Python >= 3.10](https://img.shields.io/badge/python-%3E%3D3.10-blue.svg)](./pyproject.toml)
[![Zero Runtime Deps](https://img.shields.io/badge/runtime%20deps-0-success.svg)](./pyproject.toml)
[![Zero-Egress](https://img.shields.io/badge/egress-zero-informational.svg)](./SECURITY.md)

---

## The Problem

License changes turn "boring infrastructure" into a quarterly migration fire drill. Across a few dozen repositories, Docker socket mounts, `hashicorp/setup-terraform` workflows, and `redis:7.2` image tags are scattered across Compose files, CI pipelines, and Prometheus alerts.

Doing it by hand with `grep` and `sed` misses edge cases; handing your infra configs to a hosted migration tool sends internal topologies outside your network.

`infra-shift` is a zero-dependency Python CLI that scans repositories for commercial lock-in blockers, translates them deterministically into open-source equivalents, and runs a post-migration parity verification gate (`Exit 0` pass / `Exit 1` fail) you can wire straight into CI.

### Supported Migration Tracks

| Track | Source | Open-Source Target |
| :--- | :--- | :--- |
| `docker` | Docker | Rootless Podman / Buildah |
| `terraform` | HashiCorp Terraform | OpenTofu |
| `redis` | Redis | Linux Foundation Valkey |

---

## Measured Benchmarks (`python3 benchmarks/bench_migrate.py`)

| Metric | Measured Value (100 Repositories) |
| :--- | :--- |
| Repositories Processed | 100 |
| Average Scan + Migrate + Verify | **1.07 ms / repo** |
| p50 Latency | **1.03 ms / repo** |
| p95 Latency | **1.41 ms / repo** |

---

## 60-Second Quickstart

### Run the Built-In Multi-Service Demo

Creates a temporary sample repository with `docker-compose.yml`, GitHub Actions CI, and Prometheus alerts, then runs `scan` → `migrate` → `verify` end to end:

```bash
PYTHONPATH=src python3 -m infrashift.cli demo
```

### Install & Run on Your Own Repositories

```bash
pip install -e .

# 1. Audit a repository for migration blockers across all tracks
infra-shift scan ./my-repo --track all

# 2. Preview or generate translated configs into .infrashift-out/ + MIGRATION_REPORT.md
infra-shift migrate ./my-repo --track docker --dry-run
infra-shift migrate ./my-repo --track docker

# 3. Run the post-migration parity gate (Exit 0 pass / Exit 1 fail)
infra-shift verify ./my-repo/.infrashift-out --track docker
```

Pass `--in-place` to `migrate` when you are ready to apply translations directly to your working tree.

### Run Tests & Benchmarks

```bash
python3 -m unittest discover -s tests -v
python3 benchmarks/bench_migrate.py
```

---

## How It Works

```mermaid
flowchart LR
    A[Repository Path] --> B["Scanner<br/>File & Line Discovery"]
    B --> C["Rule & AST Translator<br/>docker · terraform · redis Plugins"]
    C --> D["Target Generator<br/>.infrashift-out/ + MIGRATION_REPORT.md"]
    D --> E["Parity Verification Gate<br/>Exit 0 Pass / Exit 1 Fail"]
```

- **Uniform `TrackPlugin` Architecture:** Each track (`docker`, `terraform`, `redis`) implements `scan_file`, `translate_file`, and `verify_file`.
- **Safe by Default:** `migrate` writes translated artifacts and a `MIGRATION_REPORT.md` to `.infrashift-out/` unless you explicitly pass `--in-place` (or inspect first with `--dry-run`).
- **Deterministic & Idempotent:** Zero runtime dependencies, zero network egress, and repeatable CI gating via `infra-shift verify`.

---

## Documentation & Governance

- [ARCHITECTURE.md](./ARCHITECTURE.md) — System data flow and plugin model
- [SECURITY.md](./SECURITY.md) — Zero-Egress guarantee and security policy
- [CONTRIBUTING.md](./CONTRIBUTING.md) — Contributing guidelines
- [CODE_OF_CONDUCT.md](./CODE_OF_CONDUCT.md) — Community standards
- [LICENSE](./LICENSE) — Apache License 2.0

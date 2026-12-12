# Architecture — `infra-shift`

## System Flow

```mermaid
flowchart LR
    A[Repository Path] --> B[Scanner<br/>File & Line Discovery]
    B --> C[Rule & AST Translator<br/>docker · terraform · redis Plugins]
    C --> D[Target Generator<br/>.infrashift-out/ + MIGRATION_REPORT.md]
    D --> E[Parity Verification Gate<br/>Exit 0 Pass / Exit 1 Fail]
```

## Plugin Architecture
- Each migration track (`docker`, `terraform`, `redis`) implements a uniform `TrackPlugin` interface (`scan_file`, `translate_file`, `verify_file`).
- All translations are deterministic and idempotent, enabling CI/CD gating via `infra-shift verify`.

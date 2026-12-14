# Security Policy & Zero-Egress Guarantee

## Zero-Egress Guarantee
`infra-shift` executes **100% locally** on your filesystem:
- **Zero outbound telemetry:** No source files, Terraform configurations, Dockerfiles, Redis configs, or metrics ever leave your machine.
- **Read-only scanning:** `infra-shift scan` and `infra-shift verify` never mutate repository files.
- **Safe migration output:** `infra-shift migrate` writes translated artifacts to `.infrashift-out/` by default (or creates `.bak` backups if `--in-place` is explicitly requested).

## Supported Versions & Vulnerability Disclosure
| Version | Supported |
| :--- | :--- |
| `0.1.x` | Yes |

Report security issues privately to **32707843+yoursamitgupta@users.noreply.github.com** (48-hour acknowledgment SLA).

# Compliance Agent

> Automated Regulatory Compliance Tracker & Updater — Project 008

An agent network that scans global regulatory feeds, detects regulatory changes, updates policy documents, and adjusts workflow logic — safely.

## Quick Start

```bash
make bootstrap
make dev
make test
```

## Architecture

```
Regulatory Source Registry → Feed Scanner → Change Detector → Policy Update Manager
                                        ↓
                          Compliance Finding Reporter
                                        ↓
                           Audit Trail (immutable, hash-chained)
```

## Three System Invariants

1. **Regulatory accuracy** — every policy update traceable to a verifiable regulatory source; no fabricated regulations
2. **Audit integrity** — every scan, detection, and update logged immutably; evidence chain tamper-evident
3. **Safe rollout** — policy and workflow changes are staged, canaried, and rollback-capable; never silently applied

## Repository Layout

```
compliance-agent/
├── domain/          # Domain entities, enums, exceptions
├── scanner/         # Regulatory feed scanning
├── regulations/     # Regulation store + change detection
├── policies/        # Policy documents + update management
├── workflows/       # Workflow rules + staged changes
├── findings/        # Compliance finding reporting
├── audit/           # Immutable audit trail
├── api/             # API gateway
├── tests/           # Test layers
├── docs/            # Category briefs
├── pyproject.toml
├── Makefile
└── README.md
```

## Test Layers

| Layer | Command | Blocks Merge |
| :--- | :--- | :--- |
| Regulatory accuracy | `make test-regulatory-accuracy` | Yes |
| Audit integrity | `make test-audit-integrity` | Yes |
| Safe rollout | `make test-safe-rollout` | Yes |
| Unit | `make test-unit` | No |
| Integration | `make test-integration` | No |
| Adversarial | `make test-adversarial` | No |

## API Endpoints

```
GET    /v1/health                    # health check
GET    /v1/sources                   # list regulatory sources
POST   /v1/sources                   # register regulatory source
POST   /v1/sources/{id}/scan         # trigger a scan
GET    /v1/regulations               # list regulations
GET    /v1/regulations/{id}/changes  # list regulation changes
GET    /v1/policies                  # list policy documents
POST   /v1/policies                  # create policy document
GET    /v1/policies/{id}/updates     # list pending policy updates
POST   /v1/updates/{id}/approve      # approve a policy update
POST   /v1/updates/{id}/rollback     # rollback a policy update
GET    /v1/findings                  # list compliance findings
GET    /v1/audit                     # audit trail
```

## License

Proprietary — internal use only.

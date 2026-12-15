# Memory

## Decisions
- 2026-12-15 — Retain the existing private repository and use the authorized GitHub connection. The owner chose private distribution.
- 2026-12-15 — Numbered profiles compare verified emails before activation. Codex local remains a reference to the existing CLI profile.

## Stack
Python and Tk keep the installer small. SQLite provides local search without a server. Git prepares a single shallow checkout.

- Keep the existing Python CLI adapters and Tk to avoid a second runtime. Node is optional for developer scripts.
## Paid later
No paid service provisioned. Signing certificates and extra provider usage require a separate owner decision.

## Release
- 2026-12-15 — v0.1.0 published privately after a Windows startup test. Share the release ZIP and SHA256SUMS.txt, never local profiles or history. Keep #4 open until live checks pass.

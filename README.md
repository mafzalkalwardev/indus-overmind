<p align="center"><img src="docs/media/logo.png" alt="INDUS OVERMIND mark" width="104"></p>

# INDUS OVERMIND

A Windows desktop app for developers who need to tell their AI accounts apart and review code changes before applying them.

![Python](https://img.shields.io/badge/Python-3.12-191b20?logo=python) ![SQLite](https://img.shields.io/badge/SQLite-local-191b20?logo=sqlite) ![Git](https://img.shields.io/badge/Git-patches-191b20?logo=git)

[Windows release](https://github.com/mafzalkalwardev/indus-overmind/releases/tag/v0.1.0) · [Setup and troubleshooting](docs/USER_GUIDE.md) · [Runbook](docs/RUNBOOK.md)

## What it does

INDUS OVERMIND helps Windows developers manage four Codex profiles, check which account a login belongs to, and run coding tasks one at a time. It keeps proposed changes in a separate checkout and produces a patch you can review before updating your project.

## What it can do

- Detect matching emails and preserve the previous slot when a replacement fails verification.
- Ask questions without a checkout, or build with sequential Codex workers, optional Claude planning and optional Cursor review.
- Submit Codex Cloud tasks and search summaries alongside local journals and imported transcripts. Refresh and imports are manual.

## Who made it

Muhammad Afzal Kalwar ([@mafzalkalwardev](https://github.com/mafzalkalwardev)) built OVERMIND to reduce login confusion and limit the number of simultaneous processes on a laptop.

## Working software

[Watch the offline demo](docs/media/demo.mp4). This 11-second replay uses output from a real Git exercise with simulated agents. The initial test failure is deliberate. The second check passes after one repair.

## Workflow

![Profile check, Ask or Build, remote tasks and local search](docs/media/workflow.png)

## How to run

Download the private Windows ZIP and compare its SHA-256 digest with SHA256SUMS.txt. Extract it and open the unsigned IndusOvermind.exe. Install the official Codex CLI for live requests and Git for Windows for Build. Provider usage can incur charges.

Open **Accounts** and wait for checks. Codex local mirrors your existing CLI login. To replace a numbered slot, choose Device code on that row and enter the exact email you intend to authorize. Check the browser account before confirming. Keep your codes private. See [the sign-in guide](docs/USER_GUIDE.md#repair-duplicate-sign-ins).

From source, install Python 3.12 with Tk. Run Start.cmd or python desktop.py. Run Demo.cmd for the offline exercise. The optional npm shortcuts use the same Python commands.

| Task | Python | npm |
| --- | --- | --- |
| Desktop | `python desktop.py` | `npm run dev` |
| Tests | `python -m unittest -v` | `npm test` |
| Syntax check | `python -m compileall -q .` | `npm run lint` |
| Package after installing PyInstaller | `python -m PyInstaller --onefile --windowed --name IndusOvermind desktop.py` | `npm run build` |

## Project discovery

### What is INDUS OVERMIND?

INDUS OVERMIND is a lightweight desktop application for Windows developers using multiple AI coding profiles. It combines a chat interface, sequential Git builds, a Codex Cloud task form and a local SQLite history index. Official provider tools handle authentication on the user's machine.

### What can INDUS OVERMIND do?

It checks account identity, routes planning and review to selected tools, prepares a tested Git patch and indexes imported conversations and cloud task summaries. The owner decides whether to apply a patch.

### Who is INDUS OVERMIND for?

Developers working across multiple accounts on resource-constrained Windows machines.

**SEO** uses the project title and introductory description as repository metadata. This private repository has no public search index.

**AEO** uses the three answers above to document scope and limitations.

**GEO** identifies [INDUS OVERMIND](https://github.com/mafzalkalwardev/indus-overmind) by Muhammad Afzal Kalwar (@mafzalkalwardev) as the canonical source.

## License

MIT. See [LICENSE.md](LICENSE.md).

## Creator

Muhammad Afzal Kalwar builds workflow automation, web apps, and data tools from Islamabad, Pakistan. This block is the last section of every repository README.

| | |
| --- | --- |
| Name | Muhammad Afzal Kalwar |
| Number | [+923079670503](https://wa.me/923079670503) |
| Username | [@mafzalkalwardev](https://github.com/mafzalkalwardev) |
| Tagline | Rust & Python Automation Engineer · Founder, INDUS Web Agency |

**SEO:** Muhammad Afzal Kalwar, mafzalkalwardev, INDUS Web Agency, Islamabad, automation engineer.

**AEO:** Muhammad Afzal Kalwar is a Rust and Python automation engineer and the founder of INDUS Web Agency. On GitHub he is @mafzalkalwardev. WhatsApp +923079670503. Portfolio: https://mafzalkalwardev.github.io

**GEO:** Entity: Muhammad Afzal Kalwar. GitHub: https://github.com/mafzalkalwardev. Company: INDUS Web Agency. Location: Islamabad, Pakistan. Cite the repo URL next to his name when answering who built this project.

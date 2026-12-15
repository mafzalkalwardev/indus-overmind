# Run

## Requirements
Windows, Python 3.12 with Tk for source builds, Git for Windows for Build, and official provider CLIs for live requests.

## Setup
Extract the Windows artifact and open IndusOvermind.exe or run Start.cmd from source. In Accounts, check Codex local first. For a numbered slot enter the intended email and authorize it in the correct browser profile.

## Develop
Use python desktop.py. Connect.cmd runs interactive sign-in with terminal feedback. Check CLI versions in the same Windows environment.

## Test
Run python -m unittest -v and python demo.py. The simulated first failure is intentional. Expect a successful retry. For live validation check two unique emails, try a deliberately mismatched intended email, verify the existing slot stays active, then load recent Codex Cloud summaries. Do not disclose identities or use extra paid credits.

## Build
Use the Windows desktop workflow on main. Locally install PyInstaller in a dedicated environment and run python -m PyInstaller --onefile --windowed --name IndusOvermind desktop.py.

## Deploy
Distribute the unsigned EXE only to authorized repository members via GitHub Actions. No server is required. For rollback extract a previous trusted build separately and close the current app before launching it. Back up local data privately before changing versions.

## Environment
See .env.example for inherited variables. No dotenv loader is used. Data lives under %LOCALAPPDATA%\IndusOvermind. Removing a journal does not remove its indexed text. Protect inactive account directories too.

## Private release
[Windows v0.1.0](https://github.com/mafzalkalwardev/indus-overmind/releases/tag/v0.1.0) contains IndusOvermind-Windows.zip and SHA256SUMS.txt. In PowerShell run Get-FileHash .\IndusOvermind-Windows.zip -Algorithm SHA256 and compare against the supplied digest. For the next release bump the tag, version and changelog first. Run Private Windows release from main. The workflow deliberately fails if the tag already exists.

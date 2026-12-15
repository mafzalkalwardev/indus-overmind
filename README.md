# INDUS OVERMIND
Lightweight desktop alpha for Windows. Python 3.12 with Tk, Git for Windows, and at least one working Codex CLI are needed. No extra GUI packages, background server or local model.

## Start
Close any old instance. Run git pull --ff-only in your clone, then double-click Start.cmd. Demo.cmd exercises Git and a simulated test repair without using an AI provider.

## Connect
Open Accounts. For Codex 1 click Sign in, choose ChatGPT, verify the intended browser account and finish. Click Check. Repeat separately for Codex 2 through 4. If the browser keeps selecting the same session, use the sign-in link from the CLI in the intended browser profile. Check may report only authentication state, not email or plan. Verify the identity in the provider login screen. For Claude Pro and Ultra use the two separate Sign in buttons with Claude subscription login. Cursor uses the default cursor-agent or agent CLI login. Verify agent on PATH actually belongs to Cursor. A desktop app alone is insufficient. Install missing official CLI tools and restart Overmind. CLI versions, OS credential stores and provider rules can affect profile separation. If accounts overlap, use only one until resolved.

Profiles use %LOCALAPPDATA%\IndusOvermind\profiles with CODEX_HOME or CLAUDE_CONFIG_DIR. Never upload this folder. Codex credentials are stored as files. Cursor uses its own credential store. The app does not combine quotas or automatically rotate accounts. Disable paid overages in each provider before use. Check the terms for noninteractive CLI use on your plan. No billing guarantees.

## Use
Choose Open project and select the root of a trusted local Git repository. Enter sends and Shift+Enter adds a line. New chat clears recent context. The last three successful turns contribute up to 3500 characters, including cross-provider context. Open history shows local run records.

* Ask sends a read-only question to the first checked Codex only. No checkout is created.
* Build requires a clean committed repository. Use one Codex for minimum usage. Check additional profiles for sequential contributions. With multiple workers, the first Codex plans and reviews unless you explicitly select alternatives. One optional Claude plans only. Cursor is off unless requested for a single review. Cursor requires support for -p --mode ask. No automatic fallback on provider errors.
* Choose a real test command in Build. Use simple space-separated arguments or a JSON list for paths containing spaces. For example ["python","-m","unittest","discover","-v"]. Shell syntax is unsupported. Dependencies must be available outside the shallow checkout. One test repair is allowed. Review test coverage yourself.
* Open run after a successful build. Inspect review.patch, then use git apply --check "C:\path\to\review.patch" and git apply "C:\path\to\review.patch" from the original repository if approved. Apply before starting another build that relies on previous edits. No automatic push or deployment.

## Resource use and trust
Only one inference call runs at a time. Build uses one shallow clone without full history. A successful run removes its scratch checkout after patch validation, including ignored build products. Failed builds keep their candidate for recovery. Review old run folders under %LOCALAPPDATA%\IndusOvermind\runs and remove only those no longer needed. The previous alpha can leave several full copies per run. Logs, patches and CLI caches still use disk. The last 64 KiB per output stream is captured. Stop requests cancellation of active CLI/test processes. Git operations may finish first.

Only run trusted projects in an isolated environment. Git clones are not an OS sandbox. CLIs and tests can run code under your Windows account and send project data to providers. Keep secrets out of prompts and projects. History and code are stored locally in plaintext.

## Tests
python -m unittest -v runs Git and simulated routing tests. The manual Windows desktop workflow builds an unsigned EXE. Real provider accounts and Windows behavior require separate validation.

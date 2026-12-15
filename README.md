# INDUS OVERMIND
Lightweight desktop alpha for Windows. Python 3.12 with Tk, Git for Windows, and at least one working Codex CLI are needed. No extra GUI packages, background server or local model.

## Start
Close any old instance. Run git pull --ff-only in your clone, then double-click Start.cmd. Demo.cmd exercises Git and a simulated test repair without using an AI provider.

## Connect
1. Open Accounts. If you have already signed in using the Codex CLI on this PC, click Check next to Codex local. If signed in, click Use. This uses your existing Codex profile directly. It does not import browser cookies. A ChatGPT browser session by itself is insufficient.
2. Otherwise choose Codex 1 and click Sign in. Finish the official provider login in the browser. Keep the terminal open until it finishes. If browser callback fails, close that login window, select Device code and use the link and code displayed in the new Codex window. Do not send codes, links, credentials or screenshots of them to anyone. Some accounts do not allow device sign-in.
3. Wait for Signed in and click Use. Ask a short question without a project. If launching a new terminal fails, run Connect.cmd in the project directory. Choose 2 for Codex 1, then B or D. The console remains open to show provider errors. Return to Accounts and click Check.
4. Repeat separately for Codex 2–4. Verify which email you are authorizing in the browser. Use a separate browser profile if necessary. Check confirms CLI sign-in, not identity, quota, plan, or whether a paid request will work. Local is a shortcut to your existing CLI profile, not an extra subscription.
5. Claude Pro and Ultra are optional planning profiles. Sign in with the respective subscription via Claude Code. Cursor needs a compatible cursor-agent or agent executable. Confirm the displayed path belongs to Cursor. Cursor is only used for an explicitly requested review. If sign-in overlaps across profiles, use just one until resolved.

Setup help appears for missing tools. Install the official provider CLI in Windows, not only inside WSL. For npm Codex use npm install -g @openai/codex with Node.js installed, then restart OVERMIND. Do not install packages named agent. Numbered Codex and Claude directories are under %LOCALAPPDATA%\IndusOvermind\profiles. Do not upload them. Codex local respects the existing CODEX_HOME. Cursor uses its default credential storage. Disable paid overages in provider settings before use. No automatic account rotation or billing guarantees.

## Use
Ask works without a project. For Build, choose Open project and select the root of a trusted local Git repository. Enter sends and Shift+Enter adds a line. New chat clears recent context. The last three successful turns contribute up to 3500 characters, including cross-provider context. Open history shows local run records.

* Ask sends a read-only question to the first checked Codex only. No checkout is created.
* Build requires a clean committed repository. Use one Codex for minimum usage. Check additional profiles for sequential contributions. With multiple workers, the first Codex plans and reviews unless you explicitly select alternatives. One optional Claude plans only. Cursor is off unless requested for a single review. Cursor requires support for -p --mode ask. No automatic fallback on provider errors.
* Choose a real test command in Build. Use simple space-separated arguments or a JSON list for paths containing spaces. For example ["python","-m","unittest","discover","-v"]. Shell syntax is unsupported. Dependencies must be available outside the shallow checkout. One test repair is allowed. Review test coverage yourself.
* Open run after a successful build. Inspect review.patch, then use git apply --check "C:\path\to\review.patch" and git apply "C:\path\to\review.patch" from the original repository if approved. Apply before starting another build that relies on previous edits. No automatic push or deployment.

## Resource use and trust
Only one inference call runs at a time. Build uses one shallow clone without full history. A successful run removes its scratch checkout after patch validation, including ignored build products. Failed builds keep their candidate for recovery. Review old run folders under %LOCALAPPDATA%\IndusOvermind\runs and remove only those no longer needed. The previous alpha can leave several full copies per run. Logs, patches and CLI caches still use disk. The last 64 KiB per output stream is captured. Stop requests cancellation of active CLI/test processes. Git operations may finish first.

Only run trusted projects in an isolated environment. Git clones are not an OS sandbox. CLIs and tests can run code under your Windows account and send project data to providers. Keep secrets out of prompts and projects. History and code are stored locally in plaintext.

## Tests
python -m unittest -v runs Git and simulated routing tests. The manual Windows desktop workflow builds an unsigned EXE. Real provider accounts and Windows behavior require separate validation.

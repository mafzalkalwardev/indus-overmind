# INDUS OVERMIND
Lightweight desktop alpha for Windows. Python 3.12 with Tk, Git for Windows, and at least one working Codex CLI are needed. No extra GUI packages, background server or local model.

## Start
Close any old instance. Run git pull --ff-only in your clone, then double-click Start.cmd. Demo.cmd exercises Git and a simulated test repair without using an AI provider.

## Connect
1. Open Accounts. If you have already signed in using the Codex CLI on this PC, click Check next to Codex local. If signed in, click Use. This uses your existing Codex profile directly. It does not import browser cookies. A ChatGPT browser session by itself is insufficient.
2. Otherwise choose Codex 1 and click Sign in. Finish the official provider login in the browser. Keep the terminal open until it finishes. If browser callback fails, close that login window, select Device code and use the link and code displayed in the new Codex window. Do not send codes, links, credentials or screenshots of them to anyone. Some accounts do not allow device sign-in.
3. Wait for Signed in and click Use. Ask a short question without a project. If launching a new terminal fails, run Connect.cmd in the project directory. Choose 2 for Codex 1, then B or D. The console remains open to show provider errors. Return to Accounts and click Check.
4. Repeat separately for Codex 2–4. Verify which email you are authorizing in the browser. Use a separate browser profile if necessary. Check shows the email when available. It does not verify quota, billing or plan. Local is a shortcut to your existing CLI profile, not an extra subscription.
5. Claude Pro and Ultra are optional planning profiles. Sign in with the respective subscription via Claude Code. Cursor needs a compatible cursor-agent or agent executable. Confirm the displayed path belongs to Cursor. Cursor is only used for an explicitly requested review. If sign-in overlaps across profiles, use just one until resolved.

Setup help appears for missing tools. Install the official provider CLI in Windows, not only inside WSL. For npm Codex use npm install -g @openai/codex with Node.js installed, then restart OVERMIND. Do not install packages named agent. Numbered Codex and Claude directories are under %LOCALAPPDATA%\IndusOvermind\profiles. Do not upload them. Codex local respects the existing CODEX_HOME. Cursor uses its default credential storage. Disable paid overages in provider settings before use. No automatic account rotation or billing guarantees.

## Use
Ask works without a project. For Build, choose Open project and select the root of a trusted local Git repository. Enter sends and Shift+Enter adds a line. New thread (Ctrl+N) clears recent context. Ctrl+O opens a project. Ctrl+K focuses the thread filter. Click a thread title at the top to rename it. The sidebar searches recent thread titles, paths and profiles. Reopening loads up to 40 entries. Threads are stored in plaintext at %LOCALAPPDATA%\IndusOvermind\threads.db. Cloud & history separately shows local run records and imports.

Choose Codex 1–4 beside the composer. Changing the primary clears additional Codex workers. Up to 3500 characters of recent context can go to the selected providers, including after a profile change. Use New thread to keep conversations separate. On a usage limit the request stops and the draft is retained. Check the allowance before retrying. OVERMIND never rotates accounts automatically.

Under Model & routing choose an optional model ID and reasoning effort supported by your CLI. Open Codex CLI starts the native terminal for the selected profile and project. Resume Codex CLI uses that profile's native session picker. Terminal sessions have separate history and permissions and can run independently of OVERMIND.

* Ask sends a read-only question to the first checked Codex only. No checkout is created.
* Plan asks the selected Codex for a read-only implementation plan.
* Build requires a clean committed repository. Use one Codex for minimum usage. Check additional profiles for sequential contributions. With multiple workers, the first Codex plans and reviews unless you explicitly select alternatives. One optional Claude plans only. Cursor is off unless requested for a single review. Cursor requires support for -p --mode ask. No automatic fallback on provider errors.
* Choose a real test command in Build. Use simple space-separated arguments or a JSON list for paths containing spaces. For example ["python","-m","unittest","discover","-v"]. Shell syntax is unsupported. Dependencies must be available outside the shallow checkout. One test repair is allowed. Review test coverage yourself.
* After a successful build choose Review, inspect the diff, and select Apply locally if approved. The project must still be clean at the original commit. For large or binary patches use Run folder. Inspect review.patch, then use git apply --check "C:\path\to\review.patch" and git apply "C:\path\to\review.patch" from the original repository if approved. Apply before starting another build that relies on previous edits. No automatic push or deployment.

## Resource use and trust
Only one inference call runs at a time. Build uses one shallow clone without full history. A successful run removes its scratch checkout after patch validation, including ignored build products. Failed builds keep their candidate for recovery. Review old run folders under %LOCALAPPDATA%\IndusOvermind\runs and remove only those no longer needed. The previous alpha can leave several full copies per run. Logs, patches and CLI caches still use disk. The last 64 KiB per output stream is captured. Stop requests cancellation of active CLI/test processes. Git operations may finish first.

Only run trusted projects in an isolated environment. Git clones are not an OS sandbox. CLIs and tests can run code under your Windows account and send project data to providers. Keep secrets out of prompts and projects. History and code are stored locally in plaintext.

## Tests
python -m unittest -v runs Git and simulated routing tests. The manual Windows desktop workflow builds an unsigned EXE. Real provider accounts and Windows behavior require separate validation.

## Cloud & history
The Windows application remains local. Browser shortcuts use your default browser's current session, independent of CLI profiles. Click Cloud & history → Codex Cloud. Select a connected Codex CLI profile, click Load recent for task summaries and Load older for another page. Repeat per profile. To submit one remote task, enter a configured Codex Cloud environment ID, branch and task. Check the destination before confirming. The environment must already have the repository and permissions. Remote tasks use provider allowances and may continue after closing the app. Task history is refreshed manually, with no automatic merging, external account switching, or Claude/Cursor calls. This requires a compatible experimental codex cloud CLI. If unavailable, use the browser shortcuts.

All history indexes previous OVERMIND journals each time you open it. Legacy prompts or full replies missing from those journals cannot be reconstructed. New runs include the current prompt and logged agent output, which can be truncated for long replies. Search by profile, title or text. Load recent imports task metadata, not complete cloud conversations.

Use Import for ChatGPT or Claude ZIP exports containing conversations.json or numbered conversation files, or select a conversations JSON array. Only visible text on the active ChatGPT branch and supported Claude text are imported. Use UTF-8 Markdown or text for saved Cursor transcripts. Use a distinct label per account and reuse it for updates. Imported history is read-only and is never sent automatically to the providers. No background sync. Reimport for changes. Files stay on this PC in %LOCALAPPDATA%\IndusOvermind\history.db (plaintext). Closing the app and removing that database clears the local index and imports. Original run journals are separate and will be indexed again. Never share the database or account profiles.

### Repair duplicate sign-ins
Open Accounts and wait for profile checks. Codex local is the existing CLI account and can match a numbered slot. For four accounts, use only Codex 1–4. Keep one correct row for each email. On an incorrect row, click Device code, enter the email you intend to use in that slot, then authorize that account in its own browser profile. Confirm the email in the browser before approval. Never share a code.

Numbered sign-ins use a fresh directory and only switch the slot after the Codex app-server reports the intended email and checks the other numbered profiles. Old profile folders remain on this PC and can still contain credentials. Neither overwriting nor signing out of the existing session is required. The app compares emails case-insensitively, not aliases or billing identities. If the CLI cannot report an email, update the official Codex CLI. A multi-Codex build stops when selected identities match or cannot be verified. Single-account use of an existing login is still available.

### Recover after "Provider returned no email"

Close the earlier warning. On the affected numbered row, wait for checks to finish and click **Recover**. Enter the exact email intended for that row. This rechecks the most recent eligible inactive attempt in that slot, without a new browser login. If the attempt was partially removed by an older build, signed out, or has the wrong email, choose **Device code** on that row and authorize the intended account. Connect.cmd also offers R for recovery.

A login can be signed in without an available email. OVERMIND retries verification and leaves the active slot unchanged on failure. Inactive profiles remain private on disk, including failed attempts which may contain credentials. Never share the profiles directory or device codes.

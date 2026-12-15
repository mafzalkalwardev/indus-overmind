# INDUS OVERMIND
Many Minds. One Mission. | Windows desktop alpha

## First launch
Extract to a new directory. Install Python 3.12 with Tk and the Python launcher, plus Git for Windows. Double-click Demo.cmd for a simulation using two scripted workers. The first verification deliberately fails. Repair should succeed and produce review.patch. Start.cmd opens the desktop app. No Python packages are required to run from source.

To publish from a fresh extraction if the remote has not been created, install GitHub CLI and run Publish.cmd as the intended account. This creates a private mafzalkalwardev/indus-overmind repository. For an unsigned EXE, manually run Windows desktop from GitHub Actions and download the build artifact. Check your Actions allowance first.

## Connecting
Install the official Codex, Claude Code and/or Cursor agent CLI on PATH. Restart the app. Sign in separately via each Sign in button, completing the provider's own login window. Confirm identities with each CLI before using multiple profiles. Codex uses distinct CODEX_HOME directories with file credential storage, Claude uses CLAUDE_CONFIG_DIR, Cursor uses the default cursor-agent or agent executable. Verify that executable is the intended provider. Windows shims, OS credential stores and CLI versions may affect profile isolation. A checkbox means executable found, not authenticated. If two profiles share a login, use one only.

Start with a disposable clean committed project, one agent and a narrow goal such as “Add a test for the empty input case and document it.” Choose a real test command for that project as a JSON argument array. Example ["python","-m","unittest","discover","-v"]. Use an absolute interpreter path if needed. No shell expansion. Clones do not copy ignored dependencies or local settings. Prepare dependencies outside the repo. Inspect test output and coverage yourself.

Select available agents. The first plans a JSON task per worker. Workers see the same plan and work concurrently in independent clones. The last agent reviews integrated changes and worker summaries. The lead can address review findings and gets one test repair attempt. Nonzero exits, bad plans and conflicts stop automation. Stop requests cancellation of running CLI/test trees. Git operations may finish before cancellation. Load brief reloads an old goal and command for a new run. Select accounts again. It does not resume processes.

## Review
Open run shows the original mission, log, workers, candidate and on success a patch. Read the diff and review tests. From the original repository, use git apply --check "C:\path\to\review.patch" and only after review git apply "C:\path\to\review.patch". Recheck the base revision before applying. Nothing is automatically deployed.

## Trust and cost
Only run in an isolated Windows user or VM with trusted repositories and a backup. Clones separate edits but provide no OS sandbox. CLI permissions, project settings, tools and tests may execute code with your privileges. Do not expose production credentials. Providers receive prompts, project content and peer findings. Agent instructions are not security controls. Disable extra usage, paid fallback and billing at each provider before launch. No direct API client or automatic account rotation is included. Provider settings can still incur charges.

%LOCALAPPDATA%\IndusOvermind contains sensitive local profiles, plaintext history, command output and full project clones. Protect this directory, never publish it and remove old runs manually. Logs may include sensitive output. Use provider logout before retiring a profile.

## Validation scope
python -m unittest -v runs local Git integration tests with simulated AI responses. Live accounts, Windows UI, EXE packaging, subscription limits and Cursor write permissions require separate verification. No quota dashboard, chat history import, continuous agent chat, automatic crash resume, encrypted shared memory, OS sandbox, voice or VPS deployment is included.

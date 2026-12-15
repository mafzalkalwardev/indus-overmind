# Architecture

desktop.py runs the Tk event loop. Background threads put status events on a queue. accounts.py starts official CLI processes with per-profile environment settings. A candidate profile becomes active only after identity checks. The local profile uses the existing CLI configuration.

engine.py sends Ask requests read-only. Build uses a clean Git source, one shallow clone, sequential edits, optional review, a test command and at most one repair. A successful patch is checked against the source before cleanup. The owner applies it separately.

cloud_ui.py calls archive_store.py for remote Codex CLI requests and SQLite indexing. Only explicitly entered cloud task text is submitted by this interface. Imported transcripts stay local. The history database is a separate copy of journal text and imports.

test_accounts.py covers login and the UI. test_engine.py exercises Git with scripted workers. test_history.py covers cloud command construction, imports and search. No provider interaction is required for tests.

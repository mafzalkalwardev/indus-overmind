# PRD — INDUS OVERMIND

## Problem
A developer with multiple subscriptions can accidentally authorize the same identity twice. Multiple checkouts and concurrent workers also exhaust laptop resources.

## Users
Windows developers managing distinct coding profiles and remote tasks.

## Stories
- As a developer, I want a replacement login checked against the intended email so I can recover from a wrong browser session.
- As a project owner, I want one reviewed patch so I control what reaches my repository.
- As a cloud user, I want to search task summaries alongside exported conversations without resending them.

## Non-goals
Pooling subscriptions, automatic quota rotation, full browser session replication, and automatic deployment.

## Success
A user can identify the selected profile, run a task with one active worker, inspect output and find the record later.

## Constraints
Free development tools. Provider usage remains subject to account billing. Keep the repository private and never commit personal transcripts.

## Acceptance criteria
- [x] Wrong or duplicate email leaves the previous numbered slot active.
- [x] A simulated build verifies a patch and leaves the original checkout unchanged.
- [x] History separates account labels, updates repeated imports and displays cloud summaries.
- [ ] [Issue #4](https://github.com/mafzalkalwardev/indus-overmind/issues/4) — A Windows owner verifies real account isolation and cloud access with their own subscriptions.

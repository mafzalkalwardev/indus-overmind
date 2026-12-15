# Runtime workflow

```mermaid
flowchart TD
    User[Choose profile and task] --> Check[CLI sign-in check]
    Check --> Ask[Read-only Ask]
    Check --> Build[Sequential Build]
    Check --> Cloud[Codex Cloud CLI]
    Build --> Test[Test and one repair]
    Test --> Patch[Review local patch or failure log]
    Ask --> Log[Local journals]
    Patch --> Log
    Cloud --> Index[SQLite history]
    Log --> Index
    Index --> Search[Search in OVERMIND]
```

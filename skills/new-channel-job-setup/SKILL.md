---
name: new-channel-job-setup
description: Use when starting a highlight job for a new channel or new footage folder, before running any pipeline stage.
---

# New channel / job setup

1. Read the user's brief and `docs/highlight/prompt-template.md`. List every variable still unanswered; ask them ONCE (aspect, clips per video, approval pause, Resolve project and folder, clip min/max seconds, categories). Skip anything already stated, and mark unconfirmed repo defaults as proposals.
2. Read `skills/resolve-project-media-storage/SKILL.md`, then create `<footage folder>/_work/<job>/job.json` (never hardcode channel, folder or file list in code). Export `HIGHLIGHT_JOB` as the absolute path before every stage.
3. Run `python inventory.py` from `scripts/highlight/`. Reconcile `inventory.json` with the live folder: count only video files (ignore `desktop.ini` and other non-footage); do not reuse counts from an old job or plan.
4. Read per-file fps/size from `inventory.json`. If fps or aspect differ across files, stop and ask for a timeline policy before creating a Resolve project.
5. Nothing from the job is written into this repository, so no job-local `.gitignore` is needed.
6. Never edit or delete source footage; all artifacts go in `<footage folder>/_work/<job>/`.

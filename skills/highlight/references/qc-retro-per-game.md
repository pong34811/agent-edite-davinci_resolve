# Post-QC retro: learn which picks work, per game

Run this after the user has QC'd the highlight timelines in Resolve (deleted, renamed, re-trimmed). Goal: turn the user's edits into evidence about what the pipeline gets wrong, split by game, and into input for the next job. Read-only on Resolve. Output is a Thai `SUMMARY.md` in the job folder.

## Inputs (all in `WORK_DIR`)
- `timeline_plan.json`: list of planned timelines; each row has `name`, `candidate` (e.g. `v01-01`), `game`, `clip_infos[{clip_id, start_frame, end_frame, record_frame}]`.
- `timeline_verification.json`: `project`, `timeline_count`, `planned`, `ok`, `rows[{name, candidate, ok, video_duration, expected_duration}]` as built (before user QC).
- `inventory.json` / `inventory.md`: file, game (`GAME_OVERRIDES`), duration, fps.
- `low_confidence.md`: reviewers' flags per candidate.
- `review/<id>.json`, `review/<id>.proposals.md`: why each clip was picked.
- Live Resolve project after QC, read through the `davinci-resolve` MCP (read-only).

## Procedure
1. Read the live project read-only: every timeline's name, duration and V1 item source in/out. Do not activate every timeline in the UI when there are many.
2. Match each live timeline to a plan row by source clip + start frame (names change on rename, so never match on name alone). Classify each plan row: kept as-is / kept + renamed / kept + re-trimmed (start or length changed; note internal cuts, e.g. one middle segment removed) / deleted.
3. Build the per-game table: game, source lives, total length, proposed, kept. Compute the pass rate per game.
4. For each game, name the failure mode with evidence from the user's edits, not guesses:
   - deleted clips -> what the proposal claimed vs. what `low_confidence.md` flagged;
   - renamed clips -> old AI title vs. user title (shows which names/terms ASR missed);
   - re-trimmed clips -> whether the setup or reaction edge was wrong.
5. State what knowledge the project lacks per game (glossary, character/champion/skill names, friends/pets on the server, what a payoff looks like on screen) and propose a per-game knowledge file. Mark interpretations of user titles you cannot confirm with `?`.
6. Write `SUMMARY.md` in Thai, three sections: (1) games and pass rates + kept-clip table (live, start, length, title after QC, AI title) + deleted list; (2) games lacking data: game / severity / QC evidence / data to add; (3) who did what (user and each agent). End with "not done yet" (render, subs, zoom, SFX, BGM, 9:16) and suspected typos in user titles, left unfixed.
7. Record the user's decisions with `user-feedback-capture` (no inferred reasons). Promote only stated preferences to `house-style`.

## Findings from KT404 2026-11-2 (6 lives, 11:43 h, 24 proposed -> 12 kept, 9 renamed, 8 re-trimmed)

| Game | Proposed | Kept | Main failure |
|---|---|---|---|
| League of Legends | 8 | 7 | Right moments, wrong titles: 6 renamed because ASR/AI missed champion and skill names (Shen, Zed, Teemo, R). |
| Minecraft | 8 | 3 | Rejected: told as a story while the screen shows nothing; clips opening on chat reading or a Discord line. |
| Arpiel Online | 4 | 1 | Picks guessed from garbled ASR; the one kept clip was off-game talk (inviting a friend to Minecraft). |
| Ever Planet Thailand | 4 | 1 | Mostly guessed from garbled transcript. |

Lessons:
- Pipeline signals are loudness + transcript only; it cannot see in-game events (kill feed, death screen, Baron banner). Games the team has no knowledge of fail hardest.
- A game with a known vocabulary (LoL) keeps its moments but loses titles; an unfamiliar MMO loses both.
- `low_confidence.md` flags did not predict rejection well (several flagged clips were kept). Treat a flag as "title/edges need checking", not "drop".
- Clips flagged "opens on unrelated chat/Discord" or "story, not on screen" were the reliable rejects.
- Do not fix typos in titles the user set; list them and ask.

## Feeding the next job
- Append each retro to the per-game file `docs/channels/<channel>-games.md` (Katy404: `docs/channels/katy404-games.md` already exists): terms, names as the streamer says them in Thai, kept/rejected examples. Mark unconfirmed interpretations with `?`.
- Pass its terms to readers/reviewers via `pipeline.py briefs "<hint>"` (see `long-video-highlight-clipping`), and use it when correcting titles after ASR.
- Do not paste the glossary into faster-whisper `initial_prompt` on short Thai chunks: `docs/OPERATING-NOTES.md` records that unclear speech then returns the prompt text itself.

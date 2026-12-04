# Day-N pending list: ear-checks, team proposals, and render gates

How a Day-N clip job ends. Every job in this series closes with an explicit "ยังค้าง" (outstanding) section, not an implied "all done". Distilled from Day 44 (`work/day44/WORKLOG.md` §8, `work/day44/QC_REPORT.md` "Not done", `work/day44/qc_opencode/RENDER_QC.md`) with the same pattern already on Day 41 (`docs/channels/katy404.md`, Day 41 v2 pending list). The lead writes the pending list in the per-member summary (`references/day42-team-retro.md` template) and copies it into the channel profile.

## The three item types

| Type | Rule | Evidence format |
|---|---|---|
| 1. Ear-check (ASR numbers/words) | Queue, never confirm | `"วันที่ 44" (6.4 วิ)`, `"10,000 ซับ" (12.3 วิ)` |
| 2. Team proposal awaiting user decision | Record with owner + measured evidence, do not execute | `Hermes: ... (lint เกิน 21 จาก 47 บรรทัด)` |
| 3. Render/upload gate | Wait for the explicit command | `รอคำสั่ง "เรนเดอร์ FINAL"` |

### Type 1 — ear-check items

- **Rule:** every spoken numeral and every word whose spelling is uncertain gets a pending ear-check entry with its timestamp in seconds, addressed to the user. Never promote it to a caption, a claim, or a "confirmed" status on machine evidence alone.
- **Why:** 3 ASR models agreeing is agreement, not listening. Whisper already dropped a digit once (Day 41: "10,000" emitted as "1,000"). Day 44's opencode QC marked the whole numbers list `UNVERIFIED` for exactly this reason, even though all three models returned identical digits.
- **Trap:** counting cross-model agreement as verification, or closing the item because the user watched the render — watching is not listening. Day 41's items (`2,407 คน`, `+7 คน`, `เคที่` vs `ซึ่งเคย`, the 37.4–38.6 s unclear audio left blank for later) were still open days later until the user answered them one by one.
- The Day 44 list, verbatim from `WORKLOG.md` §8.1: `"วันที่ 44" (6.4 วิ)`, `"10,000 ซับ" (12.3 วิ)`, `"2,430 คน" (16.5 วิ)`, `"เทค 2" (56.0 วินาที)`. Note `เทค 2` is also a house-style retake card (`เทค N` gag stays visible), so an ear-check flag and an editorial rule can sit on the same timestamp.

### Type 2 — team proposals awaiting user decision

- **Rule:** a teammate's improvement idea that changes editing taste is recorded in the pending list — owner, exact change, measured evidence — labelled `รอผู้ใช้ตัดสิน`, and NOT executed. The user decides; only then does it become work.
- **Why:** these proposals change editorial taste (hook order, CTA length, subtitle splitting), which belongs to the user and to `house-style`. Acting on them silently converts a suggestion into an unrequested edit of the user's cut.
- **Trap:** executing a proposal because it looks obviously right. Also trap: losing it — a proposal not written into the pending list and the channel profile disappears at handoff, and the next day's job re-proposes it from scratch.
- **Evidence bar:** each entry carries its own measurement, so the user can judge without re-doing the analysis. Day 44 examples:
  - Hermes: open with `"ผมรู้นะว่าทุกคนสงสัยอะไรอยู่"` before the greeting + shorten subtitles (`caption_lint` over-limit 21 of 47 lines).
  - opencode: follow/CTA/promo block totals ~18.1 s (31.4% of the 57.8 s timeline) — consider compressing to a single CTA near the end (from `RENDER_QC.md` FIX rows, with timecodes `00:00:27:42–00:00:36:26` and `00:00:41:15–00:00:50:39`).
- When the user answers, convert the decision the `project-learning` way: `confirmed` entry in the channel profile with date/finding, and a `house-style` Rule/Why/Trap if it generalizes. Never leave a decided item sitting only in chat.

### Type 3 — render/upload gates

- **Rule:** no FINAL render and no upload without the user's explicit command ("เรนเดอร์ FINAL"). Test renders keep `_test` in the filename and are a legitimate deliverable until the user says otherwise.
- **Why:** AGENTS.md forbids rendering by default (edit-only completion). On Day 44 the user accepted the two QC-passed `_test` files (`วันที่ 44_EDIT_test_2026-12-03.mp4`, `วันที่ 44_9x16_test_2026-12-03.mp4`) as the handoff set — no separate FINAL render was ever made, and the team correctly did not fabricate one.
- **Trap:** rendering FINAL proactively because QC passed ("it's ready anyway"), or uploading to YouTube as a courtesy. Both are standing prohibitions; QC passing is not a render order.

## Carry-forward protocol

1. At job end, the pending list appears in three places, in this order: the job's `WORKLOG.md` §ยังค้าง, the `QC_REPORT.md` "Not done" section, and the channel profile (`docs/channels/<channel>.md`) with status `pending` and a date. A list that lives in only one file gets lost.
2. The next job's brief opens by re-reading the channel profile's pending entries; unresolved ear-checks and proposals from earlier days are restated to the user once, not silently dropped and not re-litigated.
3. When the user decides, flip the channel-profile entry to `confirmed` (or rejected) with the date, and only then act on it — subtitles change, a render happens, or the proposal dies.
4. A pending item the user never answers survives into the next job's list unchanged. Silence is not a decision.

## Verification

At job end, read back the pending list from all three files and check: every ASR numeral in the captions has a matching ear-check entry (or a user confirmation), every team proposal carries an owner and evidence, and no FINAL render/upload happened without a recorded user command. If any is missing, the job is not finished — fix the list, not the claim.
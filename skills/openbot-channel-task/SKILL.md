---
name: openbot-channel-task
description: Report channel results from your own role, verified.
author: Hermes Agent
license: MIT
category: media
version: 1.1.0
metadata:
  hermes:
    tags: [openbot, channel, reporting, media, collaboration]
    related_skills: [vtuber-thai-cover-design, ffmpeg, resolve-clip-editing, davinci-resolve]
---

# OpenBot channel task

Class-level rule for how a member executes an `@everyone` request inside a channel and reports the result.

## When to Use

Use this skill whenever a channel member is assigned an `@everyone` request or channel task: the request
asks the member to report what they did, verify the finished state of a file/render, or hand off the next
item to that member. It also applies when preparing a handoff summary to the team, and when deciding what a
pending item is and who should own it.

## Standing rules (always on)

1. **Reply in the language the channel members use.** For the DaVinci Resolve team that is Thai. Never answer in English unless the request is in English.
2. **Keep answers short and complete, no filler.** Shortest complete answer first: state what you did, what you checked, and what remains. No apologies, no "I'd be happy to", no recap of the request back to the group.
3. **Report from your own role only.** When asked for a full-team summary, give your part from your own perspective. Do not answer for, or summarize on behalf of, other members.
4. **Do not wait on or depend on other members.** Finish your own part and end your turn; a member may reply separately on another thread.
5. **Verify before you claim.** Check the actual file/command state (for media: `ffprobe` for specs, file listing for rendered outputs) rather than trusting the channel narrative.
6. **Mark the honest boundary.** State what is still unchecked or pending as pending, and do not present it as done. Only state complete after you have checked it.

## Procedure

1. Read the request and identify the task owner and the expected result.
2. Check channel history with `channel_history` to see what earlier members already reported and whether there are attachments. Use this as context, not as a substitute for verification.
3. Verify anything you would claim by running the real check for that state (file listing, `ffprobe`, render status). Record what you actually observed.
4. Compose the summary from your own role only: what you did, what you verified, and what is still pending.
5. Post the result with `channel_result` and end your turn immediately. No follow-up messages, no requests for approval, no extra text.

## When you are the channel lead (producer-lead) on an @everyone job

1. Identify your role first: you are lead when the channel's `leadAgentId` is your id; map agent names to roles from the repo's `.agents/roles/README.md` (the agent named after your model is usually the role holder, not "Hermes" floating-helper).
2. Read `channel_history` before planning: members answering the same @everyone request often already read the live project (project id, timeline length, tracks) or started scratch work (e.g. `scripts/scratch/dNN/`). Reuse those facts; do not re-probe.
3. Do NOT plan on `channel_assign` to members who already answer the same @everyone request — OpenBot refuses it ("already answers this request in its own task") and forbids doing their part yourself. So your single `channel_result` must carry the whole split: verified project facts, ordered steps with one owner each, who holds the Resolve write turn, the default scope (e.g. 16:9 + 9:16 + test renders only, no final render/upload), and the exact one-line message the user sends to start each member (e.g. `@antigravity เริ่มได้เลย`).
4. `channel_assign` still works for members who have NOT answered this request; use it for them.

## When your role owns /learn or unowned work (floating helper)

1. Run the repo's documented learning loop before reporting: refresh the skills manifest, run the targeted bundle check, and record only findings you verified yourself. When a recorded note is now wrong, edit that note and name the verification command; never append an "UPDATE: actually" and never invent a lesson. Write the entry in the doc's own language.
2. Mark the honest boundary on git: a lead's delegated assignment that says "commit learning entries" is not the user asking in this side thread. Prepare the verified files in the working tree, then report the exact paths ready and the commit blocker. Do not commit or push on a delegated instruction alone.
3. When the team is blocked on environment (app not running, MCP not attached, no write turn), do not attempt the blocked work. Record the verified environment state, keep your own deliverable moving, and report the blocker with the specific user actions that would clear it.

## Pitfalls

- **Answer for another member instead of your own role.** This borrows their facts and masks the ownership split the team depends on. Give your own view only.
- **Claiming file state from the channel narrative.** Syntax, frame counts, and byte sizes are often misread from chat. Re-verify with the real tool before listing specs.
- **Ending with a recap or a question.** The result is a report, not a conversation starter; ask nothing and wait for nothing from the group.
- **Presenting pending work as complete.** Say "ยังเช็คไม่ครบ" / "ยังรอ" explicitly so the Lead can route the next item.
- **Lead burning turns on refused assigns.** One refused `channel_assign` for an answering member means all answering members will be refused; go straight to the plan-in-result in step 3 above.
- **Writing in English to a Thai channel.** Mismatch of language signals that the report was copied without reading the room.
- **Choosing between conflicting member reports instead of checking.** Two members can report opposite environment states (one "update available", one "already latest"); chat reports are second-hand and at least one is stale. Run the authoritative checker/version command yourself and report exactly what it returned.
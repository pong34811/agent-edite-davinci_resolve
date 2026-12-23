# Day 42 team retro (Katy404 "ปลูกข้าว" Day 42, 89 s source)

Source: the lead's per-member summary `scripts/scratch/Day42_สรุปงานทีม.txt`. Six agents got the same `@everyone` job and nobody split it. Use this file as a list of failure patterns and as the template for the end-of-job summary.

## What each member delivered

| Member | Role in practice | Output | Verified state |
|---|---|---|---|
| Antigavity | Editor, set A | 89→80 s, 16:9 + 9:16, 6 zooms, 8 SFX, BGM, dialogue leveling, 71 Thai cues, 15-frame black-edge check | Timeline exists; 7 unclear words/numbers left blank for the user |
| claude | Editor, set B + lead | 89→74 s, opens on "สวัสดี", 10 mid-sentence silences cut, ends on "บ๊ายบาย", 6 zooms, 7 SFX, BGM, 83 word-timed cues, 20-frame check, head re-ASR proves no "สาม" | Timeline exists; 4 unclear items such as "2,420" left blank |
| opencode | Fast cut outside Resolve | ffmpeg removed 16 silences → 75 s MP4 plus a cut table with reasons | Not deliverable: no subs, zoom, BGM or SFX; ASR timed out at ~49 s; slightly under loudness target |
| chatgpt | Reviewer, read-only | Checked opencode's MP4 and that set A's timeline exists; 3 evidence images | FAIL: no subtitles, no follow CTA at the end, size/length off-plan |
| hermes | First timeline setup | Probed source, measured loudness, created `Day42_16x9` with empty sub/zoom/audio tracks | Stalled. Reported "cut done", but the timeline was still the full 89 s with empty tracks |
| Hermes-2 | Project recon | Confirmed Resolve connection, read opencode's cut table, began a cut script | Crashed mid-script. Reported "done", but no such timeline exists, and it mixed up member names |

## Lessons (each one is now a rule in SKILL.md)

1. **Unsplit broadcast → duplicate versions.** The team produced two Resolve sets plus an ffmpeg cut of the same clip instead of dividing roles. The lead splits the job (editor / backups-render-QC / Thai content / reviewer) before anyone edits.
2. **Self-reports lied twice.** Two agents claimed a finished cut that did not exist. "Done" means the lead read back the timeline name, item list, duration and track contents in Resolve. A summary is not evidence.
3. **ffmpeg-only cuts are reference, not deliverables.** They break the Resolve-only edit rule and lack subtitles, zoom, BGM and SFX. Reuse the cut table as input for the Resolve editor.
4. **Unclear speech and numbers stay blank.** Both editors left uncertain words and digits uncaptioned and listed them for the user's ear-check (A: 7, B: 4). Never guess a numeral.
5. **Distinct timeline names per editor** stop concurrent writers overwriting each other in one project.
6. **Remote Audio modal** blocked save and backup until it was dismissed.
7. **CPU ASR stalls** (claude about 20 min, opencode timed out at half the clip). GPU ASR in chunks finished 89 s in under a minute.
8. **The first 9:16 build was 1 frame off** and failed its range check. Rebuild from `GetLeftOffset()` in-points.
9. **Some MCP actions were unusable.** Print an `MCP-GAP:` line and fall back to `scripts/resolve_common.py`.
10. **Dialogue-leveler values were lost after switching timelines.** Re-read the audio settings on every timeline after switching away and back, before calling the mix done.
11. **Over-long cue lines** were split before QC (caption_lint).
12. **No local fine-grained Thai word aligner** was available. Cue timing comes from faster-whisper word times snapped to RMS onsets.
13. **Nobody rendered**, which is correct under the no-render default. The job ends with the user choosing a set (A or B) and then ordering the render.

## End-of-job summary template (plain Thai, user-facing)

Write it to `<footage folder>/_work/dayNN/DayNN_สรุปงานทีม.txt` as plain text: no `**`, no backticks.

```
สรุปงานตัดต่อคลิป "<ชื่อคลิป>" แยกทีละคน

<N>. <ชื่อ>: <บทบาทจริง>
ทำอะไร
- <ผลงานที่ตรวจแล้ว พร้อมตัวเลข: ความยาว, จำนวนซูม/SFX/ซับ, เฟรมที่ตรวจ>
ปัญหาที่เจอ
- <ปัญหา + วิธีแก้ หรือสิ่งที่รอผู้ใช้ยืนยัน>

ปัญหารวมของทีม
- <ปัญหาเชิงระบบ>
- <สิ่งที่รอผู้ใช้: เลือกชุด / ฟังคำไม่ชัด / สั่งเรนเดอร์>
```

Rules for the summary: describe each member's real role, not the assigned one. Put the read-back state next to any claim that differs from it. Write in plain language for a non-technical reader, for example "การ์ดจอ" instead of GPU jargon where possible.

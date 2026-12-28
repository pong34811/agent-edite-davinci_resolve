# scripts/INDEX.md — งาน → script (ค้นที่นี่ก่อนเขียนเครื่องมือใหม่)

ลำดับ: MCP ก่อน → `uv run scripts/resolve_preflight.py --need <tool.action>` → หา script ในตารางนี้ → ถ้าไม่มีจริงๆ ค่อยเขียนใหม่ใน `scripts/scratch/` (ดู `AGENTS.md`) แล้วโปรโมตเข้า `scripts/` พร้อมเพิ่มแถวที่นี่ (tests/test_agent_entrypoints.py ตรวจว่าทุกไฟล์ใน `scripts/*.py` มีแถวในไฟล์นี้)

คอลัมน์ **ขอบเขต**: `ใช้ซ้ำ` = ใช้กับโปรเจคใดก็ได้ · `p2` / `armigon` / `sakuyako` = เขียนสำหรับโปรเจคนั้น อ่านโค้ดและแก้ค่าคงที่ก่อนใช้กับโปรเจคอื่น · `ครั้งเดียว` = pilot หรือแก้เฉพาะกิจ ใช้เป็นตัวอย่างเท่านั้น

ทุก script ที่เขียนค่า: เชื่อมผ่าน `resolve_common.connect_resolve`, ครอบด้วย `preserved_state(resolve)`, อ่านกลับทุกการเขียน, ทำบนสำเนา/variant

ไฟล์ผลลัพธ์และไฟล์สำรองของงานอยู่ใน `<footage folder>\_work\` ไม่ใช่ใน repo (ดู `AGENTS.md` หัวข้อ "Where job files go")

## 1. พื้นฐานและการตรวจก่อนเริ่ม

| Script | ทำอะไร | ขอบเขต |
|---|---|---|
| `katy404_clip_covers.py` | render ปกคลิป KATY404 template V3 ทั้ง 16:9 และ 9:16 จาก job JSON (`--only`, `--out`); ไม่เขียนทับไฟล์เดิม — skill `katy404-clip-cover-template` | ใช้ซ้ำ |
| `work_refs.py` | บอกว่าไฟล์ใน `_work` ตัวไหนที่ Project.db / `.drp` / `.drt` ยังอ้างถึง (อ่านอย่างเดียว, `--scan`, `--json`, `--jobs`; รับหลาย `_work` พร้อมกัน, แยก referenced / maybe) — รันก่อนลบไฟล์ใน `_work` | ใช้ซ้ำ |
| `cover_pairs.py` | ประกอบปกคู่ JPG จากแผน JSON และ PNG โปร่งใส (`--font`, `--out`) | ใช้ซ้ำ |
| `resolve_common.py` | `connect_resolve`, `require_resolve`, `preserved_state`, `api_has_method` — import เท่านั้น | ใช้ซ้ำ |
| `resolve_preflight.py` | ตัดสิน `USE_MCP` / `FALLBACK_SCRIPT` / `BLOCKED` (`--need`, `--list-tools`, `--probe-api`) | ใช้ซ้ำ |
| `check_mcp_update.py` | เทียบเวอร์ชัน MCP ชุมชนที่ติดตั้งกับ tag ล่าสุดของ samuelgursky/davinci-resolve-mcp (`--apply` อัปเดตให้) — รันก่อนเริ่มทุกงาน | ใช้ซ้ำ |
| `backup_drp.py` | export + verify `.drp` ก่อนแก้เป็นชุด | ใช้ซ้ำ |
| `timeline_verify.py` | ตัวช่วยกลางสำรอง timeline ก่อนแก้, รอ Resolve พร้อม (>=120s), กัน `'Untitled Project'`, และอ่านค่ากลับมาเทียบหลังแก้ | ใช้ซ้ำ |
| `consolidate_project_media.py` | คัดลอกไฟล์ทุกตัวที่โปรเจกต์ใช้ไปไว้โฟลเดอร์เดียว (แยก gif/sfx/bgm/subtitles/illustrations) แล้ว relink + อ่านกลับ; ไม่ลบต้นฉบับ (`--dest`, `--apply`) | ใช้ซ้ำ |
| `resolve_recover.py` | Resolve ปิดเอง/ค้าง: เปิด Google Drive ถ้า library หาย → kill ถ้าค้าง → เปิดผ่าน explorer → เปิดโปรเจกต์เดิม (`--project`, `--dry-run`) | ใช้ซ้ำ |
| `delete_archived_timelines.py` | ลบ timeline `<ชื่อ>_archived_vNN` ที่ MCP สร้าง (dry-run ก่อน, เทียบ V/A กับ timeline หลัก, สำรอง `.drp` แล้วลบด้วย `--confirm`) | ใช้ซ้ำ |
| `cleanup_backups.py` | export `.drp` ใหม่ที่ตรวจแล้ว แล้วลบ archive ที่ระบุ (ต้องได้รับอนุญาต) | ใช้ซ้ำ |
| `review_enrichment_readonly.py` | inventory read-only ของทุก timeline/track/item | ใช้ซ้ำ |
| `anomaly_sweep.py` | ตรวจโครงสร้างผิดปกติทุก timeline (รายงานอย่างเดียว) | ใช้ซ้ำ |
| `prepare_edit.py` | เตรียม intake offline พร้อม probe cache, แบบร่าง edit decisions, lint ซับ/contact sheet เดิม; ไม่ต่อ Resolve | ใช้ซ้ำ |
| `edit_workflow.py` | ตรวจแผนเฟรม/เหตุผลการตัด และ reconcile เกณฑ์ตรวจรับกับ evidence hash (`validate`, `accept`, `hash`) | ใช้ซ้ำ |
| `channel_intelligence.py` | ตรวจรายงานหลักฐานเกม/ช่องและ research แบบ offline (`validate REPORT.json`); ไม่ตรวจจับเกมหรือยืนยันความจริง | ใช้ซ้ำ |
| `verify_skill_bundle.py` | ตรวจชุด skills ไม่ต้องต่อ Resolve | ใช้ซ้ำ |
| `refresh_skill_manifest.py` | อัปเดต `docs/skills-manifest.json` และตรวจซ้ำหลังแก้ repo | ใช้ซ้ำ |
| `sync_readme_skills.py` | อัปเดตคอลัมน์เวอร์ชันสกิลใน `README.md` จาก SKILL.md และเตือนสกิลที่ขาด/เกิน (`--check` ตรวจอย่างเดียว) | ใช้ซ้ำ |
| `release.py` | สร้าง patch release ค่าเริ่มต้น พร้อม changelog ภาษาไทยแบบ bullet และสร้างหัวข้อ `Skill ที่อัปเดต` / `ไฟล์ที่เปลี่ยน` จาก git diff ตั้งแต่ tag ก่อนหน้าให้อัตโนมัติ; `--publish` อัปเดต VERSION/RELEASE-NOTES.md, commit, tag, push และสร้าง GitHub Release | ใช้ซ้ำ |
| `build_wiki_graph.py` | สร้างหน้า Map of Content ใน `wiki/maps/` เชื่อม `.md` ที่ track ทั้งหมดสำหรับ Obsidian Graph View (`--check` ตรวจไฟล์ลอยและ component) | ใช้ซ้ำ |

## 2. ซับไตเติลภาษาไทย

| Script | ทำอะไร | ขอบเขต |
|---|---|---|
| `asr_words_th.py` | ASR ไทยระดับตัวอักษร (faster-whisper) offline; ทำซับให้ใส่ `--model large-v3`, การ์ดจอเหลือน้อยใส่ `--compute-type int8_float16` หรือ `--device cpu`, ถอดซ้ำเฉพาะช่วงด้วย `--window START END` (ใส่ซ้ำได้); ท่อนที่น่าสงสัยถอดซ้ำเองและลงช่อง `retries`; `--fast` = turbo + int8_float16 เร็วกว่าแต่เคยมีคำหายมากกว่า (วัดโหมดละ 1 รอบ) | ใช้ซ้ำ |
| `ctc_align_srt.py` | ตรวจ SRT กับเสียงจริงด้วย CTC ไทย + RMS 10 ms: ข้อความที่ไม่ตรงเสียง, คำที่ตกหล่น, เวลาเลื่อน; `--out` เขียน SRT ที่จัดเวลาใหม่ (ด่านบังคับก่อนใส่ซับจาก Whisper หรือ Descript) | ใช้ซ้ำ |
| `build_dynamic_srt.py` | สร้าง SRT สั้นจากจุดเริ่ม cue ที่คัดแล้ว | ใช้ซ้ำ |
| `words_to_short_srt.py` | แบ่งคำจาก `asr_words_th.py` เป็น SRT สั้นอัตโนมัติ (≤14 ตัว ≤1.5 วิ, ตัดเมื่อหยุด ≥0.7 วิ) สำหรับ ASR ที่มีเวลาระดับคำ (ผลเป็นร่างเท่านั้น: ผู้ใช้เคยปฏิเสธซับ Whisper ที่ไม่ได้ตรวจว่าไม่ตรงเสียง 2026-11-07 จึงต้องผ่าน `ctc_align_srt.py` ก่อนใส่ซับ; คำสั่ง 2026-12-24 ให้ใช้ Whisper + FFmpeg แทน Descript); ข้าม segment hallucination, `--drop-latin --keep-latin VTuber` ตัดคำแปลอังกฤษที่ Whisper แทรก (ห้ามใช้กับคลิปเกม) | ใช้ซ้ำ |
| `thai_srt_pipeline.py` | คำสั่งเดียว: JSON คำพูดพร้อมเวลา → SRT ไทย + รายการตรวจ; รับ `--keep-ranges` (หรือไฟล์แผนของ `tighten_silence.py`) และ `--clips` แผนคลิปแนวตั้ง (SRT ต่อคลิป); ไม่แก้ถ้อยคำ; **ผลเป็นฉบับร่างต้องมีคนตรวจ** (`.draft.srt` + รายการฟังซ้ำ `.draft.review.txt`); คำอังกฤษขึ้นรายการเสมอ ตัดออกด้วย `--drop-latin`; ลองกับเสียงจริง 2 คลิปแล้ว; การนำ SRT เข้า Resolve ทดสอบกับ Resolve Studio 21.2.0.6 ด้วยคลิปที่สร้างขึ้น 2026-12-27 | ใช้ซ้ำ |
| `caption_lint.py` | ตรวจ SRT ตามกฎ house style (≤14 ตัวอักษร ≤1.5 วิ) | ใช้ซ้ำ |
| `verify_srt_on_timeline.py` | เทียบ cue บน Subtitle track กับ SRT (ข้อความ + เฟรม) | ใช้ซ้ำ |
| `load_subtitle_preset.py` | อ่าน/โหลด Subtitle preset (dry-run เท่านั้น ห้ามข้ามบล็อก `--apply`) | ใช้ซ้ำ |
| `drt_add_native_subtitle.py` | เติม native subtitle 1 cue ลง DRT | ใช้ซ้ำ |
| `drt_shift_subtitles.py` | แก้ offset ท้าย timeline ของซับที่สร้างจาก SRT ใน DRT | ใช้ซ้ำ |
| `drt_clone_subtitle_style.py` | ใส่สไตล์ซับแบบ track (เช่น `Mitr Font`) โดย clone track จาก DRT อ้างอิง แล้ว import เป็น timeline ใหม่ (Resolve เปิดค้าง ไม่เขียน Project.db); timeline ที่ยังไม่มี Subtitle track (`<SubtitleTrackVec/>`) ได้ track ใหม่เป็น Subtitle 1 ไม่ต้อง AddTrack ชั่วคราว | ใช้ซ้ำ |
| `p2_fix_captions.py` | สร้างซับแนวตั้ง p2 ใหม่ตามกฎสั้น | p2 |
| `p2_apply_fixed_captions.py` | ใส่ SRT ที่แก้แล้วลง Subtitle track (`--horizontal` ได้) | p2 |
| `p2_verify_captions_after.py` | ตรวจหลังแก้ซับ read-only | p2 |
| `armigon_fix_captions.py` | แผน offline สร้างซับ armigon-2026-09 | armigon |
| `load_subtitle_preset_auto.py` | คำสั่งเดียวโหลด Subtitle preset ลง timeline ตามชื่อ (Resolve 21.1 ไม่มี API); ใส่ `--timeline` ซ้ำได้หลายอัน ปิดเปิด Resolve รอบเดียว | ใช้ซ้ำ |
| `drt_set_subtitle_preset.py` | ใส่ Subtitle preset ที่บันทึกไว้ลง DRT (แก้ `EffectFiltersBA` ของ subtitle track) แล้ว import กลับ: ไม่ต้องมี DRT อ้างอิงแบบ `drt_clone_subtitle_style`, ไม่เขียน DB ไม่ต้องปิด Resolve | ใช้ซ้ำ |
| `patch_subtitle_preset_offline.py` | แพตช์ Project.db ตอน Resolve ปิด เพื่อโหลด preset 1 timeline (ต้องมี `.drp` สำรอง + ได้รับอนุญาต) | ใช้ซ้ำ |

## 3. VTuber Zoom / Adjustment Clip / Focus

| Script | ทำอะไร | ขอบเขต |
|---|---|---|
| `drt_focus_track.py` | ฉีด Adjustment Clip track ลง DRT (วิธีที่ปลอดภัยกว่า InsertGenerator) | ใช้ซ้ำ |
| `wipe_gap_plan.py` | คำนวณเฟรมสำหรับช่วงเงียบหลังการ์ด CHAPTER: จุดตัดใน pause, การเลื่อน item/ซับ/whoosh, ช่วงของ overlay ที่ re-render, ตัวเติมภาพใต้การ์ด (pure logic, ไม่ต่อ Resolve) — ดู skill `pop-kinetic-chapter-gap` | ใช้ซ้ำ |
| `drt_focus_multi.py` | DRT offline: track ใหม่ 1 track ที่มี Adjustment Clip หลายช่วง (`--ranges`) ต่อยอด `drt_focus_track` | ใช้ซ้ำ |
| `import_focus_drt.py` | import DRT ที่ patch แล้วเป็น `_focus_variant` + ใส่ Fusion Transform ให้ทุก Adjustment Clip (dry run เป็นค่าเริ่ม, `--apply`) | ใช้ซ้ำ |
| `render_subtitle_stills.py` | render เฟรมเดี่ยวเป็น PNG พร้อม burn-in ซับ (แทน still export ที่ไม่ติดซับ) | ใช้ซ้ำ |
| `drt_rebuild_focus_track.py` | แทนที่ทุก clip บน Adjustment Clip track ที่ระบุชื่อใน DRT ด้วย clip ใหม่ตามช่วงที่กำหนด (`--create` สร้าง track ก่อน); ใช้ใส่หลายช่วงในครั้งเดียว หรือซ่อม clip ที่ถูกยืดหัวแล้ว render ไม่ได้ | ใช้ซ้ำ |
| `rebuild_trimmed_zoom_clip.py` | สร้าง Adjustment Clip track ใหม่บน timeline ที่เปิดอยู่ด้วย InsertGenerator (ลบทั้ง track แล้วใส่ตามลำดับเวลา, คง Transform) หลังตัดหัว timeline; บน 21.1.0.17 ให้ใช้ `drt_rebuild_focus_track.py` แทน (ดู OPERATING-NOTES) | ใช้ซ้ำ |
| `apply_vtuber_zoom.py` | เพิ่ม Zoom-Focus track บนสำเนา timeline (`--in-place` เมื่อผู้ใช้สั่งเท่านั้น) | ใช้ซ้ำ |
| `retune_vtuber_zoom.py` | ปรับ Fusion Transform ของ Adjustment Clip ทุกตัวบน focus track | ใช้ซ้ำ |
| `zoom_variant_stills.py` | export still จริงต้น/กลาง/ท้ายช่วงซูมสำหรับ QC | ใช้ซ้ำ |
| `focus_frame_qc.py` | contact sheet + รายงาน framing (headroom, ตัดหัว/มือ) | ใช้ซ้ำ |
| `focus_tune.py` | ตั้ง Transform ของ focus clip 1 ตัว + render 1 เฟรม | ใช้ซ้ำ |
| `focus_qc_frames.py` | render ช่วงสั้นของ timeline ที่เปิดอยู่ (burn-in ซับ) แล้วดึงเฟรม QC (`--width/--height` สำหรับ 9:16) | ใช้ซ้ำ |
| `focus_apply_batch.py` | apply/verify focus บน aomimama-2026-09-p1 | p2 |
| `focus_apply_p2.py` | apply focus บน aomimama-2026-09-p2 | p2 |
| `plan_p2_focus.py` | วางแผน beat ที่เห็น VTuber + ค่า Transform (read-only) | p2 |
| `deploy_climbing_focus.py` | ย้าย focus timeline เข้าโปรเจคหลักผ่าน DRT | ครั้งเดียว |
| `armigon_focus_pilot.py` | pilot Adjustment Clip บนสำเนาชั่วคราว | armigon |
| `fix_focus_black_band.py` | แก้แถบดำใต้เฟรม focus ใน `_9x16` Mobile-Legends | ครั้งเดียว |

## 4. แปลง 16:9 → 9:16

| Script | ทำอะไร | ขอบเขต |
|---|---|---|
| `p2_9x16_common.py` | helper ร่วม (import เท่านั้น) | p2 |
| `p2_9x16_inventory.py` | inventory timeline p2 ก่อนแปลง (read-only) | p2 |
| `p2_9x16_build.py` | สร้างโครง `<name>_9x16` (pilot) | p2 |
| `p2_9x16_layout.py` | ใส่ transform/layout ของ 9:16 | p2 |
| `p2_9x16_convert.py` | ตัวแปลงหลัก 1 original → `<name>_9x16` (`--slow-raster`) | p2 |
| `p2_9x16_charscene.py` | 9:16 เต็มจอสำหรับฉากตัวละคร (ไม่มี game panel) | p2 |
| `p2_9x16_gif_relayout.py` | จัด GIF V2 ให้อยู่ใน game panel เหนือรอยต่ออวาตาร์ | p2 |
| `p2_9x16_verify.py` | ตรวจ 9:16 เทียบ original + baseline (read-only) | p2 |
| `build_9x16_batch.py` | สร้าง `<name>_9x16` จาก 16:9 (Mobile-Legends/Roblox) | sakuyako |
| `run_batch_9x16.py` | รัน build ทีละ timeline + verify still | sakuyako |
| `create_and_fix.py` | สร้าง 9:16 แล้ว apply crop fix | sakuyako |
| `apply_group_fix.py` | แก้ crop ขวาของ track ตามชื่อ | sakuyako |
| `inventory_remaining_9x16.py` | หา original ที่ยังไม่มี `_9x16` | sakuyako |
| `inventory_sources_9x16.py` | source/ความละเอียดของ original ที่ยังไม่มี `_9x16` | sakuyako |
| `qc_vertical_all.py` | QC `_9x16` ทุกตัวเทียบ original | sakuyako |
| `qc_vertical_stills.py` | สุ่ม still `_9x16` สำหรับ QC | sakuyako |
| `vertical_layout_repair_pilot.py` | geometry ซ่อม vertical (pilot) | ครั้งเดียว |
| `fix_vtuber2d_9x16.py` | แก้ 9:16 VTuber 2D | ครั้งเดียว |
| `armigon_9x16_pilot.py` | pilot 9:16 Armigon บน duplicate | armigon |
| `armigon_9x16_batch_one.py` | สร้างและตรวจ Armigon 9:16 ทีละ 1 | armigon |
| `armigon_9x16_focus_retarget.py` | ย้ายเป้า Adjustment Clip ของ pilot ไปที่ chibi | armigon |
| `armigon_9x16_reframe_target.py` | reframe 9:16 ตัวแรกโดยไม่แตะ protected tracks | armigon |
| `build_9x16_day22.py` | สร้าง `<name>_9x16` โปรเจค Katy404 Minecraft day 22 (60 fps, อวาตาร์ขวาล่าง) | ครั้งเดียว |
| `build_9x16_day24.py` | เหมือนกันสำหรับ day 24 | ครั้งเดียว |
| `build_9x16_day29.py` | เหมือนกันสำหรับ day 29 | ครั้งเดียว |
| `build_9x16_day30.py` | เหมือนกันสำหรับ day 30 (V1/V3/V4; ตัวสคริปต์ยังใช้ Subtitle `Mitr-short-001` แบบเก่า — one-off ของ Day 30 ห้ามใช้เป็นต้นแบบ preset ปัจจุบัน ซึ่งคือ `mitr-short`) | ครั้งเดียว |
| `sakuyako_update_vertical_masters.py` | โปรโมตตัวแปรแนวตั้งที่ใส่ cover แล้วเป็น master | sakuyako |

## 5. Enrichment: BGM / SFX / GIF

| Script | ทำอะไร | ขอบเขต |
|---|---|---|
| `enrichment_engine.py` | วิเคราะห์ cue ซับและกฎวางตำแหน่ง (import) | ใช้ซ้ำ |
| `enrichment_assets.py` | ingest asset + สำรองความปลอดภัย (import) | ใช้ซ้ำ |
| `enrich_timelines_python.py` | enrich เป็นชุดบนสำเนา (dry-run เป็นค่าเริ่มต้น) | ใช้ซ้ำ |
| `apply_enrichment_d22.py` | ใส่ BGM+SFX+GIF ที่อนุมัติลงสำเนา `[ENHANCED]` | ใช้ซ้ำ |
| `apply_vdo_preset.py` | ใช้ Video preset (`vdo`) กับ GIF บน REACTIONS | ใช้ซ้ำ |
| `set_dialogue_leveler.py` | เปิด/ปิด Dialogue Leveler (ลดเสียงดัง + ยกเสียงเบา, ปิด BackgroundReduction, OutputGain 0) ทุก clip บน audio track ที่ระบุ + อ่านกลับ (dry-run เป็นค่าเริ่ม, `--apply`); ใช้กับไมค์เบามาก (day 28: -29 → -14 LUFS) | ใช้ซ้ำ |
| `apply_vdo_python.py` | จับค่า vdo จาก clip ที่โหลดด้วย GUI แล้ว apply ตาม ID | ใช้ซ้ำ |
| `apply_video_style.py` | จับ/apply คุณสมบัติวิดีโอ native | ใช้ซ้ำ |
| `promote_drafts_to_originals.py` | ยก draft ที่ตรวจแล้วเข้า original (idempotent) | ใช้ซ้ำ |
| `build_offline_asset_draft.py` | shortlist asset + หน้า review | ใช้ซ้ำ |
| `build_offline_review.py` | packet review offline ต่อ timeline | ใช้ซ้ำ |
| `apply_offline_enrichment_pilot.py` | pilot บนสำเนาที่กู้คืนได้ | ครั้งเดียว |
| `render_enrichment_pilot.py` | render pilot สำหรับ QC | ครั้งเดียว |
| `run_pilot.py` | pilot บน Timeline 1 | ครั้งเดียว |
| `p2_build_sample_cues.py` | cue sheet ตัวอย่าง 3 ชุด | p2 |
| `p2_apply_cues.py` | apply cue sheet ที่อนุมัติลง original | p2 |
| `p2_verify_all.py` | ตรวจ enrichment เทียบ baseline + cue sheet | p2 |
| `p2_trim_bad_gif_tail.py` | ตัดเฟรมท้าย GIF ที่ render ไม่ได้ | p2 |
| `illustration_reel.py` | วาง reel ภาพประกอบ HyperFrames (placements.json) บนสำเนา timeline + V2 `REACTIONS`; baseline/pilot/apply/verify, backup `.drp`, เทียบ track ต้นฉบับกับ baseline | ใช้ซ้ำ |
| `card_pop_overlay.py` | ทำ MOV ProRes 4444 alpha เต็ม raster จากรูปของผู้ใช้เอง (การ์ด/โปสเตอร์) เด้งเข้า 115%/ค้าง/จางออก + เงา; หลายใบต่อ overlay เด้งไล่กัน (`stagger`) วางทับกันแบบพัด, คงสัดส่วนภาพ (`cx`/`cy`/`h` เป็น px); วางที่ Zoom 1 Pan 0 Tilt 0 | ใช้ซ้ำ |
| `emoji_pop_overlay.py` | ดาวน์โหลด Noto Emoji 3D (Apache-2.0) แล้วทำ MOV ProRes 4444 alpha เต็ม raster แบบเด้งเข้า/ค้าง/จางออก จาก plan.json (`hex`, ตำแหน่ง x/y/size); วางที่ Zoom 1 Pan 0 ได้เลยไม่ต้องเดาหน่วย transform + `manifest.json` ที่มาและสัญญาอนุญาต | ใช้ซ้ำ |

## 6. QC / Review / Contact sheet

| Script | ทำอะไร | ขอบเขต |
|---|---|---|
| `contact_sheet.py` | contact sheet จากโฟลเดอร์เฟรม media_analysis | ใช้ซ้ำ |
| `render_review_previews.py` | preview เพื่อ review (ไม่แก้ timeline) | ใช้ซ้ำ |
| `qc_cut_joins.py` | QC ไฟล์ render ของงานตัดช่วงเงียบเทียบต้นฉบับ+`plan.json` ทุกรอยต่อ: เฟรมภาพ, lag เสียง, ระดับเสียงที่ถูกตัดออก, ความดังตรงรอยต่อ, contact sheet (read-only) | ใช้ซ้ำ |
| `analyze_review_previews.py` | วิเคราะห์ preview ที่ได้รับอนุญาต | ใช้ซ้ำ |
| `verify_review_resume.py` | ตรวจ preview ที่บันทึกกับ Resolve สด | ใช้ซ้ำ |
| `p2_publish_qc.py` | QC ก่อนเผยแพร่ ทั้งแนวนอน/แนวตั้ง (read-only) | p2 |
| `armigon_publish_qc.py` | QC ข้อมูลทุก timeline ของ armigon-2026-09 | armigon |
| `armigon_audio_qc.py` | loudness + hook-frame ของ V1 | armigon |
| `armigon_source_ranges.py` | dump source/range ของ V1 | armigon |

## 7. Render / Export

| Script | ทำอะไร | ขอบเขต |
|---|---|---|
| `p2_render_vertical.py` | render `_9x16` ทุกตัว (burn-in ซับ) | p2 |
| `p2_render_horizontal.py` | render แนวนอนทุกตัว (burn-in ซับ) | p2 |
| `p2_loudnorm_worker.py` | loudnorm 2 pass I=-14 สำหรับไฟล์แนวตั้ง | p2 |
| `p2_loudnorm_worker_h.py` | loudnorm 2 pass I=-14 สำหรับไฟล์แนวนอน | p2 |
| `p2_trim_tail_150s.py` | สร้าง variant `<name>_150s` | p2 |
| `p2_export_final.py` | export สุดท้ายด้วย `H.264 Master` (dry-run ถ้าไม่ใส่ `--apply`); ชื่อแนวตั้ง/ปกปรับได้ด้วย `--vertical-suffix`, `--cover-pattern` (`{name}`/`{stem}`), `--cover-bin` | p2 |
| `drt_prepend_cover.py` | เลื่อนเนื้อหาใน DRT ชั่วคราว N เฟรมเพื่อเติม cover (ใช้กับ `p2_export_final.py --prepend-cover-frames`) | ใช้ซ้ำ |
| `sakuyako_export_preflight.py` | จับ baseline ก่อน export (Resolve Python + JSON) | sakuyako |
| `sakuyako_export_final_audit.py` | เทียบไฟล์ที่ export กับ baseline | sakuyako |
| `sakuyako_export_qc.py` | QC ไฟล์ export ด้วย ffmpeg/ffprobe + contact sheet (read-only) | sakuyako |
| `sakuyako_export_resume.py` | ทำต่อเฉพาะ job ที่ manifest เป็นเจ้าของและสถานะ Ready หลังถูกขัดจังหวะ | sakuyako |

## 8. จัดการโปรเจค / timeline

| Script | ทำอะไร | ขอบเขต |
|---|---|---|
| `tighten_silence.py` | วางแผนตัดช่วงเงียบ (ใช้ตัวตรวจความเงียบของ ffmpeg-skill; มี transcript จะไม่ตัดกลางประโยค; ช่วงยาวแยกให้คนตรวจ; ข้ามจุดตัดที่ตัดออกจริงสั้นกว่า 0.3 วินาที ปรับด้วย `--min-cut`, `0` = ตัดทุกจุด); ค่าเริ่มต้น dry-run; `--apply --project` สร้างสำเนา `_tightened` จาก timeline คลิปเดียว ไม่แก้ต้นฉบับ; ทดสอบกับ Resolve Studio 21.2.0.6 ด้วยคลิปที่สร้างขึ้น 2026-12-27 | ใช้ซ้ำ |
| `cleanup_and_rename_timelines.py` | ลบ timeline สำรอง + ตั้งชื่อไทยของงาน Tygarina Climbing (dry-run เป็นค่าเริ่มต้น) | ครั้งเดียว |

---

## 9. คัดไฮไลต์ไลฟ์สตรีม (mp4 เสียงไทย) — `scripts/highlight/`

ย้ายมาจาก repo `agent-seacrh-virus-cut` (2026-11-02). รันจาก `scripts/highlight/` และตั้ง `HIGHLIGHT_JOB` เป็น path ของ `<footage folder>/_work/<job>/job.json` ก่อนทุกคำสั่ง (ไม่มีค่าเริ่มต้น); เทสอยู่ใน `tests/highlight/`. skill: `highlight` (ทางเข้า) → `long-video-highlight-clipping`

| Script | ทำอะไร | ขอบเขต |
|---|---|---|
| `highlight/pipeline.py` | ตัวรันขั้นตอน `status\|inventory\|features\|shortlist\|transcribe\|fulltext\|readpacks\|readbriefs\|proposals\|sheets\|packets\|briefs` (มี cache; ขั้นยาวรันเบื้องหลัง) | ใช้ซ้ำ |
| `highlight/status.py` | `pipeline.py status`: ตารางขั้นที่เสร็จต่อวิดีโอ (อ่านไฟล์อย่างเดียว) + คำสั่งถัดไปคำสั่งเดียว รวมรายชื่อแพ็กที่ reader ยังไม่ส่ง; `READ_WHOLE_STREAM: false` ข้ามขั้นอ่านทั้งไลฟ์ — ทางเข้าคือสกิล `highlight` | ใช้ซ้ำ |
| `highlight/config.py` | อ่าน `job.json` จาก `HIGHLIGHT_JOB`; ffmpeg/ffprobe จาก `HIGHLIGHT_FFMPEG`/`HIGHLIGHT_FFPROBE` → Hermes bundled → PATH | ใช้ซ้ำ |
| `highlight/inventory.py`, `highlight/features.py`, `highlight/shortlist.py`, `highlight/windows.py` | ffprobe inventory → wav 16 kHz ครั้งเดียว → คะแนนเสียงต่อหน้าต่าง → shortlist ที่ไม่ทับกัน | ใช้ซ้ำ |
| `highlight/fulltext.py` | ถอดเสียงทั้งวิดีโอพร้อมเวลาระดับคำ (faster-whisper `large-v3-turbo`, ก้อนละ 10 นาที, ทำต่อจากจุดค้างได้) → `transcripts/<id>.words.json`, `.sentences.json` (ตัดประโยคที่ช่วงหยุด ≥0.6 วิ), `.fulltext.txt` (`[H:MM:SS] ข้อความ [ends วินาที]`) ให้ agent อ่านทั้งไลฟ์ | ใช้ซ้ำ |
| `highlight/readpack.py`, `highlight/proposals.py`, `highlight/templates/reader_brief.md` | อ่านทั้งไลฟ์: แบ่ง fulltext เป็นแพ็กละ 30 นาที (ซ้อน 2 นาที) พร้อมบรรทัดสัญญาณเสียงรายนาที (`loud`/`jump`/`talk`/`!!`/`shortlist`) → `review/<id>-read-NN.md`; brief ต่อแพ็กให้ subagent reader เสนอช่วง setup→payoff→reaction; `proposals` ตรวจ schema + quote ต้องอยู่ในแพ็กจริง รวมตัวซ้ำ ติดป้าย `quiet` → `review/<id>.proposals.md` ให้ reviewer | ใช้ซ้ำ |
| `highlight/transcribe.py`, `highlight/gpu_env.py` | faster-whisper (`th`) เฉพาะช่วง shortlist บน GPU; เปิด CUDA DLL บน Windows | ใช้ซ้ำ |
| `highlight/contact_sheet.py`, `highlight/packets.py`, `highlight/briefs.py`, `highlight/snap.py` | ภาพตัวอย่างต่อช่วง, packet ให้ reviewer, brief ต่อวิดีโอจาก `templates/reviewer_brief.md`, snap ขอบคลิป: `in:`/`out:` เลื่อนไปต้น/ท้ายประโยคเมื่อมี `fulltext`, ไม่งั้นช่วงเงียบ | ใช้ซ้ำ |
| `highlight/resolve_clips.py` | แมป `source_id` → Resolve clip id จาก JSON ของ `media_pool probe_media_pool` (ล้มเมื่อวิดีโอหาย) | ใช้ซ้ำ |
| `highlight/build_timelines.py` | รวม `review/vNN.json` → `candidates.json`, `timeline_plan.json`; `calls <start> <end>` พิมพ์ payload MCP `create_timeline_from_clips` | ใช้ซ้ำ |
| `highlight/verify_timelines.py` | อ่านกลับทุก timeline ใน `timeline_plan.json` จากโปรเจกต์ปัจจุบัน (read-only, ไม่สลับ timeline) เทียบ clip/source_start/ความยาว/เสียง → `timeline_verification.json` | ใช้ซ้ำ |
| `highlight/vertical_batch.py` | รับ `candidates.json` แล้วสร้างแผน batch แนวตั้ง 9:16 (`ชื่อคลิป_ลำดับ_9x16`) พร้อม `--dry-run` เป็นค่าเริ่มต้น ตรวจยาว 15–60 วิ / ไม่ตัดกลางประโยค / ไม่ยืดภาพ / ข้ามตัวที่ซ้ำหรือไม่ผ่าน (`--apply` ทดสอบกับ Resolve Studio 21.2.0.6 ด้วยคลิปที่สร้างขึ้น 2026-12-27) | ใช้ซ้ำ |
| `resolve_smoke_all.py` | คำสั่งเดียวทดสอบจริง 4 เรื่อง (คลิปแนวตั้ง, สำรอง/ตรวจผล, ตัดช่วงเงียบ, ซับไทย) ใน `MCP_SMOKE_TEST`: `uv run --extra asr scripts/resolve_smoke_all.py --run --work <โฟลเดอร์นอก repo>`; ค่าเริ่มต้นเป็น dry-run; ไม่เรนเดอร์ ไม่ลบ | ใช้ซ้ำ |
| `vertical_batch_smoke.py` | ชุดทดสอบจริงของ `highlight/vertical_batch.py` + `timeline_verify.py`: `--run --work <โฟลเดอร์นอก repo>` สร้างคลิปด้วย ffmpeg, เช็กค่าที่คาด/ได้ และภาพจาก still (ไม่เรนเดอร์); หยุดถ้าโปรเจกต์ไม่ใช่ `MCP_SMOKE_TEST`; ค่าเริ่มต้นเป็น dry-run; ไม่ลบอะไร | ใช้ซ้ำ |
| `highlight/tools/gpu_smoke.py` | ทดสอบ GPU/whisper กับวิดีโอแรกใน inventory ก่อน `transcribe` | ใช้ซ้ำ |
| `highlight/tools/lint_vault.py` | wrapper ที่เรียก `skills/llm-wiki/scripts/lint_vault.py` เพื่อตรวจลิงก์/สารบัญ/frontmatter/drift ทั้ง `wiki/` และ `docs/highlight/wiki/` | ใช้ซ้ำ |

## เมื่อต้องเพิ่ม script ใหม่

1. ค้นตารางนี้และ `grep -r "<คำสำคัญ>" scripts/` ก่อน
2. เขียนใน `scripts/scratch/<ชื่อ>.py` (gitignored, ไม่ต้องขออนุญาต, เก็บได้เฉพาะโค้ด; ผลลัพธ์ไปที่ `_work`)
3. ถ้าจะใช้ซ้ำ ย้ายเข้า `scripts/`, ใช้ `resolve_common`, เพิ่ม test ถ้าแก้ state, เพิ่มแถวในตารางนี้
4. รายงาน `MCP-GAP:` line ในคำตอบทุกครั้งที่เขียน script

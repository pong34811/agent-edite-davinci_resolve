# KT404 Highlights 2026-11 — สรุปงานและขั้นตอนที่เหลือ (2026-11-24)

โปรเจกต์ Resolve: `KT404 Highlights 2026-11` (DB Google drive, โฟลเดอร์ `Katy404/2026-11`,
media location `G:/My Drive/Projects/Katy404/2026-11`, 1920x1080@60)
ฟุตเทจ: 14 ไลฟ์ (29 ชม. 33 นาที) ใน `G:\My Drive\Projects\Katy404\2026-11`

## เสร็จแล้ว (ตรวจแล้ว)
1. โหลดเพลย์ลิสต์ 14 คลิป ครบ ความยาวตรง YouTube (ลบไฟล์ซ้ำแล้ว)
2. ถอดเสียงไทยทั้ง 14 ไลฟ์ คัดไฮไลต์ 56 คลิป (30–180 วิ, gameplay/fun/meme) → `review/v01..v14.json`, `selected_clips.md`
3. สร้างโปรเจกต์ถูกวิธี (`CreateProject(name, media location)`) + timeline ดิบ 56 อัน `{ชื่อคลิป}-{เกม}-vdo` ตรวจ 56/56
4. เสียง: เปิด Dialogue Leveler + ตั้ง volume รายคลิป 56/56; วัดรอบยืนยัน −25.8..−15.5 LUFS, พีค 35 คลิป ≤ −1 dBTP / 21 คลิปเกิน (สูงสุด +0.4); ถึง −14 LUFS 0 คลิป (API ไม่มี limiter)
5. ตรวจชื่อคลิปไทย → `title_review.md` (เสนอแก้ 14, ต้องฟัง 8) — รออนุมัติ ยังไม่เปลี่ยนชื่อ
6. ตัดต่อ: สร้างสำเนา `<ชื่อ>_edit` ครบ 56 (ต้นฉบับไม่แตะ) แต่ละอันมี V2 ซูมหน้า Katy, V3 GIF, Subtitle 1 ฟอนต์ Mitr, A2 SFX −10 dB, A3 BGM −21 dB (แผน `edit/enrich_plan.json`: 202 ซูม, 314 SFX, 92 GIF เลือกอัตโนมัติ)
7. ซับไทยทำใหม่: 44 คลิปใช้ซับจากเสียงของคลิปเอง (large-v3), 12 คลิปใช้ซับเดิม → `edit/subs_final/` (lint ผ่าน 56/56) และเปลี่ยนแทร็กซับใน Resolve แล้ว ตรวจจำนวน cue ตรงทุก timeline
8. Role ทีม + บทเรียนลงสกิล, commit/push, release v0.17.122 และ v0.17.123

## รอบ 2026-11-24 (ทำเพิ่ม)
9. promote แล้ว (11:06): ลบ timeline ดิบ 56 อัน เปลี่ยนชื่อ `_edit` เป็นชื่อหลัก เหลือ 56 timeline
   backup `backups/kt404_hl_2026-11_pre_promote_110650.drp`, ผล `promote_result.json`
10. QC ภาพนิ่งแทน QC render: 168/168 still ที่ `edit/stills/`, รายงาน `edit/stills_qc.md`
    ผ่าน 51/56, ต้องให้คนดูภาพ 5 คลิป (v07-02, v08-03, v09-04, v13-01, v14-01), ไม่พบกรอบซูมหลุด
11. พีคเสียง: แผน `edit/peak_fix.json`/`.md` (ลด A1+SFX+BGM เท่ากันต่อคลิป) ใส่ใน Resolve ครบ 56 แล้ว
    (`edit/peak_fix_applied.json`, backup `backups/kt404_hl_2026-11_pre_peakfix_113018.drp`)
    pilot v08-02 render จริง: −21.0 LUFS / −1.4 dBTP (ผ่าน ≤ −1); คลิปอื่นเป็นค่าประมาณจาก mix ffmpeg
    ผลข้างเคียง: เสียงเบาลง ค่ากลางราว −21 LUFS (ต่ำกว่าเป้า YouTube −14)
12. ซับ 12 คลิป: ตรวจด้วย ASR สองโมเดล แก้ 21 cue ใน 7 ไฟล์ และ swap เข้า Resolve แล้ว (cue ตรงทุกคลิป)
    `edit/subs_review_12.md`, หลักฐาน `edit/subs_review_evidence/`
13. ลิขสิทธิ์: `edit/licence/licence_check.md` — BGM ใช้ได้ถ้าใส่เครดิต (pepper mind(n.)),
    SFX/GIF ไม่มีหลักฐาน, `bonk doge.mp3` เสี่ยง Content ID; ร่างเครดิต `edit/licence/bgm_credits.md`
14. ตำแหน่ง GIF: ย้ายทั้ง 92 ชิ้นใน 43 timeline มาใช้ preset `vdo` ของผู้ใช้ (Zoom 0.42, Pan 0, Tilt 32.284)
    จากเดิมที่ build วางมุมบนซ้าย; backup `backups/kt404_hl_2026-11_pre_gifcenter_135632.drp`
    ผล `edit/gif_center_applied.json`, พิสูจน์ด้วยพิกเซล 4 คลิป `edit/gif_center_pixelcheck.json`
    แก้ `build_all.py` ให้อ่าน preset แล้ว และบันทึกบทเรียนใน `docs/OPERATING-NOTES.md`
15. Playback frame rate อ่านได้ 60 แล้ว (API ตั้งไม่ได้ แต่ค่าปัจจุบันถูกต้อง)
16. ซับไม่ตรงเสียง (รอบ 18:xx): วัดทั้ง 56 คลิปเทียบ ASR ของเสียงคลิปเอง พบ 12 คลิปข้อความผิด
    แก้ด้วยชุด v4 (11 คลิป) และ v3 (v01-01) ใส่ Resolve แล้ว ตรวจข้อความ/จำนวนบรรทัดตรงทุก timeline
    backup `backups/kt404_hl_2026-11_pre_subs_v4_184141.drp`, รายงาน `edit/subs_fix_2026-11-24.md`,
    ตาราง `edit/sub_align_audit.md`; แก้บั๊กลำดับ `timeline_ids.json` และตัวอ่าน DRT ด้วย

17. ซับไทยทำใหม่ทั้งหมดจาก Descript (เครื่องถอดที่สอง) 3,294 บรรทัด ใส่ครบ 56 timeline
    เหลือ 20 บรรทัดที่ Descript ไม่ยืนยัน รายงาน `edit/subs_descript_2026-11-24.md`
    backup `backups/kt404_hl_2026-11_pre_subs_v5_194853.drp`

## ยังไม่เสร็จ (ต้องให้คนตัดสิน)
- ซับ: 20 บรรทัดที่ Descript ไม่ยืนยัน ต้องมีคนฟัง (รายการในรายงาน); ที่เหลือยืนยันด้วยเครื่องถอดสองตัวตรงกัน
- คำหยาบในซับ: ยังคงไว้ตามที่พูด ต้องตัดสินก่อนอัปโหลด
- ภาพ 5 คลิปต้องดูด้วยตา; ฟอนต์ Mitr และความสวยงามยังไม่มีคนดู
- เสียง: ระดับรวมเบา (−21 LUFS) จะยกขึ้นต้องใส่ limiter ในหน้า Fairlight เอง
- ลิขสิทธิ์: อนุมัติใส่เครดิต BGM หรือเปลี่ยนเพลง; ตัดสินใจเรื่อง SFX/GIF ที่เสี่ยง
- อนุมัติชื่อใหม่ 14 ชื่อใน `title_review.md`
- ยังไม่ render ตัวจริง, ยังไม่อัปโหลด, ยังไม่ commit ไฟล์งานล่าสุด

Backups: `backups/kt404_hl_2026-11_pre_audio_172215.drp`, `pre_edit.drp`, `pre_subswap.drp`
สคริปต์: `scripts/scratch/hl2611/` (enrich_plan, build_pilot, swap_subs, sub_audio_qc, resub_all, render_qc_batch, youtube_loudness)

## 2026-11-25 — ตรวจด้วยตาจริงครั้งแรก
18. ลบซับที่ยืนยันไม่ได้ 12 บรรทัดใน 8 คลิป (คำสั่งผู้ใช้) เหลือ 3,286 บรรทัด
    `edit/dropped_cues_2026-11-25.json`, backup `backups/kt404_hl_2026-11_pre_dropcues_*.drp`
19. ถ่ายภาพนิ่งใหม่ทั้ง 168 ภาพจากสถานะล่าสุด (`edit/stills/`, ของเก่าเก็บที่ `edit/stills_v1/`)
    **ข้อค้นพบ**: `ExportCurrentFrameAsStill` ไม่รวมแทร็กซับ ภาพนิ่งจึงใช้ตรวจซับไม่ได้ ต้องดูจากไฟล์ render
20. render คลิปเดียว (v08-02) พร้อมซับฝัง `edit/render_check/v08-02.mov` แล้วดึงเฟรมมาดูด้วยตา
    - ซับไทยฟอนต์ Mitr อ่านง่าย ตำแหน่งล่างกลาง ไม่ทับ HUD — ผ่าน
    - GIF กลางจอ ขนาดพอดี ยังเห็นเกมรอบข้าง — ผ่าน
    - **ช่วงซูม VTuber: หน้าอวตารเต็มจอ มองไม่เห็นเกมเลย** — เป็นผลจากตัวเลือก A ที่ครอบแคบลง
      ต้องให้ผู้ใช้ตัดสินว่าจะลดระดับซูมหรือคงไว้
21. แนวตั้ง 9:16 ครบ 56 timeline `<ชื่อ>_9x16` (รวมโปรเจกต์เป็น 112 timeline)
    โครง: V1 Game Top (เกมเต็มกรอบบน ตัดอวตารออก) / V2 VTuber Bottom (อวตารขยายเต็มกรอบล่าง)
    / V3 VTuber Zoom ปิดไว้ / V4 REACTIONS ใช้ preset `short` · ซับและเสียงยกมาครบไม่แตะ
    สคริปต์ `scripts/scratch/hl2611/build_9x16.py` · backup `backups/kt404_hl_2026-11_pre_9x16_*.drp`
    เรขาคณิตมาจาก `edit/windows.json` รายสตรีม; อวตารยึดขอบล่างของเฟรมจริง ไม่ใช่ขอบ letterbox ของเกม

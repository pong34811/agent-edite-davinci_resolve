# Day 40 — บรีฟตัดต่อ (lead: claude, 2026-11-29)

## งาน
- คลิป: `วันที่ 40ปลูกข้าวจนกว่าจะ 10K ผู้ติดตาม - Katy404` ช่อง Katy404
- ต้นทาง: `G:\My Drive\Projects\Katy404\Mincecraft_100_day\วันที่ 40ปลูกข้าวจนกว่าจะ 10K ผู้ติดตาม - Katy404\2026-11-29 11-28-51.mp4`
- เป้าหมายผู้ใช้: คนดูดูจนจบบน YouTube (retention สูง)
- skill หลัก: `skills/katy404-minecraft-editing/SKILL.md` (ทำตามสไตล์ day 29/30/35: ไม่มี title card, ไม่มีสติกเกอร์ chibi)
- โปรเจกต์ Resolve ชื่อเดียวกันเปิดอยู่แล้ว (Resolve 21.1.1) ยังไม่มี timeline

## ข้อมูลต้นทาง (ตรวจแล้ว ffprobe/ffmpeg)
- 2560x1440@60 h264 + AAC stereo, 73.35 วิ, 332 MB
- loudness: -31.2 LUFS, TP -10.5 dBTP, LRA 8.0 → ต้องยกเสียงราว 17–18 dB (สูตร day 31/35: Dialogue Leveler + AudioVolume)
- จุดเงียบ (-35 dB, ≥0.35 วิ): 0–1.27 | 2.20–2.84 | 3.59–4.44 | 4.81–5.45 | 7.36–8.00 | 11.56–12.21 | 13.04–13.47 | 18.02–18.44 | 20.03–20.87 | 21.48–22.57 | 23.89–24.36 | 27.96–28.42 | **36.79–38.35** | 40.57–41.40 | **42.08–44.50** | 45.64–46.04 | 48.63–49.00 | 57.72–58.35 | 60.24–60.61 | 65.83–66.20 | 68.77–69.30 | **71.06–73.32 (หาง)**
- ยังไม่ได้ดูภาพ/ฟังเสียง: จุดเงียบเป็นแค่ตัวเลือกจุดตัด

## ส่งมอบ
1. `Day40_16x9` 1920x1080@60 — clean master, เป้า ~55–62 วิ
2. `Day40_9x16` 1080x1920@60 — layout เกมบน/อวาตาร์ล่าง ตาม skill §3
3. ซับไทย Mitr (16:9 preset Mitr, 9:16 `Mitr-short-001`) ≤14 ตัวอักษร/คิว
4. เสียง: -13 ถึง -14 LUFS, true peak ≤ -1 dBTP (บทเรียน day 35 ที่ TP +0.3)

## กติกา retention
- cold open: ตัดหัวเงียบ/เมนูทิ้ง เปิดด้วยประโยคหรือแอ็กชันแรกภายใน 1 วิ
- ตัดช่องเงียบ >0.4 วิ ที่ไม่มีแอ็กชัน, ช่องยาว 36.8–38.4 / 42.1–44.5 ต้องดูภาพก่อนตัด
- zoom อวาตาร์ตามจังหวะ reaction (ตัวเลข/ยอดซับ, ตกใจ, CTA ท้าย)
- ท้ายคลิปจบที่ประโยค/CTA สุดท้าย ไม่ค้างจอเงียบ (หาง 71.1–73.3 ตัดได้)

## คิว Resolve (ใช้ทีละคน)
| ลำดับ | ใคร | งาน | ส่งต่อเมื่อ |
|---|---|---|---|
| 0 | chatgpt | ถอดเสียง + hook + ซับไทย draft + จุด zoom + title/description/thumbnail text (ไม่แตะ Resolve) → `work/day40/thai-content.md` | ไฟล์พร้อม |
| 1 | opencode | สำรอง `.drp` → `backups/day40_pre_edit_20261129.drp` | backup ผ่าน zip test |
| 2 | Antigavity (write turn) | สร้าง `Day40_16x9` → ซับ/zoom/เสียง → `Day40_9x16` | รายงาน timeline, จำนวนเฟรม, cues |
| 3 | opencode | render test + QC (ffprobe, loudness, TP, black frame, ตำแหน่ง 9:16) | QC report |
| 4 | chatgpt | ตรวจซับด้วยหูกับ render | แก้ไขส่งกลับ Antigavity |
| 5 | hermes | /learn + บันทึก OPERATING-NOTES | — |
| — | Hermes-claude | ติดตามสถานะ/งานค้าง | — |

ห้าม: เขียน Resolve ก่อน backup, สองคนเขียน Resolve พร้อมกัน, upload YouTube (ผู้ใช้ทำเอง)

## อัปเดต 2026-11-29 13:58 (lead) — ผู้ใช้สั่ง "ทำต่อ"
- ตัดสินแทนผู้ใช้ (ตามแนว skill ระบบ 2 ขา): ทำทั้ง **16:9 และ 9:16**
- transcript: ถอดเสียงในเครื่อง (faster-whisper ผ่าน `scripts/asr_words_th.py`) ไม่อัปโหลดออกนอกเครื่อง
  - `work/day40/asr_words.json` (ทั้งคลิป) + `work/day40/asr_mid.json` (รันซ้ำช่วง 30–64 วิ, เวลา +30 วิ)
  - ⚠️ ช่วง ~36–57 วิ ASR เพี้ยนหนัก (lp -1.37) ต้องฟังด้วยหูก่อนขึ้นซับ
  - ตัวเลขที่พูด: วันที่ 40, ยอดผู้ติดตาม **2,400**, เป้า 10,000 (ฟังยืนยันอีกครั้ง)
- backup เสร็จ: `backups/day40_pre_edit_20261129.drp` 35,103 ไบต์, zip test ผ่าน (4 members) — ก่อนแก้ มีแค่ `Timeline 1`
- **write turn: Antigavity** (ตั้งแต่ตอนนี้จนส่งมอบ) — ห้ามคนอื่นเขียน Resolve
- เสียง: ห้าม gain ตรง +17 dB (peak จะเกิน 0) ใช้ Dialogue Leveler/compressor + limiter แล้ววัดไฟล์ปลายทาง

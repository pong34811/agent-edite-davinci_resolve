# ตรวจ SRT vs เสียงไทย — สรุปของ hermes (2026-11-24)

## 1. ความตรงกับไฟล์อ้างอิง (เช็กครบ 56 คลิป)
ตรวจโดย export แต่ละ timeline เป็น .drt แล้วอ่าน cue ใน SubtitleTrackVec เทียบกับ `edit/subs_final/*.srt`

- **จำนวน cue ตรงกันทุกคลิป 56/56**
- **ข้อความตรงกัน 55/56** — เคสเดียว `v09-03` cue ที่ 34 เขียน `keybord` ที่ไทม์ไลน์ ต่างจากไฟล์ `keyboard` → **แก้แล้ว** (swap ซับจาก subs_final เข้าไทม์ไลน์ 45 cue เหมือนเดิม ตรวจกลับพบตรงทุก cue)
- **ดริฟต์เวลา = 0.0 วินาทีทุก cue ทุกคลิป** — cue ในไทม์ไลน์เริ่มต้นตรงกับไฟล์เป๊ะ ไม่มีการเลื่อน
- ไฟล์: [subtitle_audit.json](D:/agent-edite-davinci_resolve/work/highlight/Katy404/2026-11/edit/subtitle_audit.json) · [subtitle_audit.md](D:/agent-edite-davinci_resolve/work/highlight/Katy404/2026-11/edit/subtitle_audit.md)
- backup ก่อนแก้: `backups/kt404_hl_2026-11_pre_subsfix_v0903_<เวลา>.drp`

## 2. ตรวจเวลาซับกับเสียง (ครบ 56 คลิป, 2,275 cue)
เทียบเวลาเริ่ม cue กับ character tokens ของ ASR ต้นฉบับ (`transcripts/v*.words.json`) ที่เวลา stream

| ช่วงหน้าต่าง | shift ที่ดีที่สุดที่บ่อยที่สุด | ความหมาย |
|---|---|---|
| ±0.35 วิ | +0.3 วิ (34 คลิป), +0.4 วิ (18 คลิป) | cue น่าจะเร็วกว่าเสียง |
| ±0.15 วิ | +0.2 วิ (16), +0.25 วิ (15), +0.15 วิ (10) | สมเติม |

- **สงสัยว่าซับ "นำเสียง" (lead) ประมาณ 0.2–0.4 วินาที** ใน 52/56 คลิป
- ค่าความคล้ายกับเสียยังต่ำ (mean 0.31, 54.7% ของ cue ต่ำกว่า 0.35) เพราะ ASR ไม่แม่น + มีเสียงเกมแทรก
- **ยังไม่แก้เวลา** เพราะสองมุมมองขัดกัน:
  - ถ้า cue เริ่มก่อนเสียงจริง → ต้องเลื่อนช้าลง ~+0.25 วิ
  - ถ้า ASR word timestamps มีลักษณะมาช้าเอง (Whisper มี bias เล็กน้อย) → เลื่อนไปจะทำให้สายเกิน
- ไฟล์: [subtitle_timing_audit.json](D:/agent-edite-davinci_resolve/work/highlight/Katy404/2026-11/edit/subtitle_timing_audit.json) · [.md](D:/agent-edite-davinci_resolve/work/highlight/Katy404/2026-11/edit/subtitle_timing_audit.md)

## 3. ข้อเสนอ
- **Pilot**: เลื่อนซับช้า +0.25 วิ เฉพาะ 2–3 คลิป (เช่น v13-04, v12-04, v11-01 ที่คะแนนปรับได้มากสุด) ให้คนดู/ฟังยืนยันก่อน แล้วค่อยทำทั้ง 56 คลิป
- ความผิดของ "ตัวอักษร" (เช่น keybord) ต้องให้คน/โมเดลอื่นฟังยืนยัน เราไม่เดาคำแทน

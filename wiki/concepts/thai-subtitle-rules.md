---
title: Thai Subtitle Rules
created: 2026-12-20
updated: 2026-12-20
type: concept
tags: [subtitles, thai, house-style, resolve, qc]
sources: [../AGENTS.md, ../skills/house-style/SKILL.md]
confidence: high
---

# Thai Subtitle Rules

สรุปกฎซับไตเติลภาษาไทยที่ใช้ร่วมกันทุกช่องใน repo (อ้างอิง `../AGENTS.md` และ `../skills/house-style/SKILL.md` ณ 2026-12-20)

## ข้อกำหนดหลัก

- **Native Subtitle track เท่านั้น:** สร้างและต่อซับบน Resolve `Subtitle` track เท่านั้น ห้ามใช้ `Text+` / `TextPlus`, Fusion title หรือข้อความบน video track แทน ^[../skills/house-style/SKILL.md]
- **ความยาวและจังหวะ:** แต่ละ cue ไม่เกิน ~3 คำสั้น (~14 ตัวอักษรไทย) และแสดงไม่เกิน `1.5` วินาที ไม่เว้นวรรคระหว่างคำไทย (เว้นเฉพาะรอบคำภาษาอังกฤษ/ชื่อเฉพาะ) ^[../skills/house-style/SKILL.md]
- **ที่มาของข้อความซับ:** ใช้ transcript จาก **Descript** เท่านั้นสำหรับข้อความซับไทย (ทุกความยาวคลิป) ห้ามใช้ local Whisper เป็นข้อความซับ; local Whisper ใช้ได้เฉพาะอ้างอิง word-timing เพื่อ sync ข้อความ Descript ^[../skills/house-style/SKILL.md]
- **Preset สำหรับ 9:16:** บน timeline แนวตั้ง 9:16 ให้ใช้ exact preset ชื่อ `mitr-short` เท่านั้น (ไม่ใช้ `Mitr-short-001`) ^[../AGENTS.md]

## ข้อควรระวังในการ QC

- ภาพนิ่งจาก `ExportCurrentFrameAsStill` **ไม่รวมแทร็กซับ** จึงใช้ตรวจตำแหน่งซับไม่ได้ ต้องตรวจผ่านเฟรมที่ render burn-in (เมื่อได้รับอนุญาตให้ render) หรือ readback SRT เทียบข้อความ/เฟรม
- เมื่อซับเปลี่ยนหลังทำเสร็จ ต้อง lint (`scripts/caption_lint.py`) และตรวจเทียบเสียงของคลิปตัวเองเสมอ
- อ้างอิงหลัก: [AGENTS.md](../../AGENTS.md), [house-style/SKILL.md](../../skills/house-style/SKILL.md), [thai-subtitles-resolve/SKILL.md](../../skills/thai-subtitles-resolve/SKILL.md), [thai-proofread/SKILL.md](../../skills/thai-proofread/SKILL.md), [resolve-mitr-subtitle-presets/SKILL.md](../../skills/resolve-mitr-subtitle-presets/SKILL.md)

## หน้าที่เกี่ยวข้อง

- [[track-architecture]]
- [[edit-only-safety]]
- [[channels-directory]]
- [[davinci-resolve-mcp]]

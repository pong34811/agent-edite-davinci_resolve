---
title: VTuber Zoom Focus
created: 2026-12-20
updated: 2026-12-20
type: concept
tags: [vtuber, zoom-focus, resolve, qc, house-style]
sources: [../AGENTS.md]
confidence: high
---

# VTuber Zoom Focus

แนวทางการซูมโฟกัสตัวละคร VTuber ด้วย **Adjustment Clip** บนแทร็ก `VTuber Zoom` โดยไม่กระทบคลิปพื้นหลัง เสียง หรือซับไตเติล (อ้างอิง `../AGENTS.md` หัวข้อ "VTuber Zoom Focus Guidelines")

## กฎการจัดเฟรม

- **แตะเฉพาะ Adjustment Clip:** ห้ามแก้ Transform ของคลิปต้นทางบน `Video 1`/`Video 3` แทร็กเสียง หรือซับไตเติล
- **จุดโฟกัส:** จัดอวตาร์ไว้กลาง (`Center X / Y`) ให้เป็นจุดเด่นหลักของภาพ
- **ขอบเขต:** เฟรมตั้งแต่ศีรษะถึงอก/มือ พร้อม **headroom ~5–8%** เหนือศีรษะ
- **ห้ามตัดส่วนสำคัญ:** ห้ามตัดหัว ใบหน้า หู/เครื่องประดับผม หรือมือ ถ้าเสี่ยงตัดให้ลดระดับ zoom ลง
- **หลบ HUD และซับ:** ต้องไม่ทับ HUD สำคัญหรือตำแหน่งซับไตเติล ดู [[track-architecture]] และ [[thai-subtitle-rules]]

## QC Gate

- ยืนยันตัวละครในทุกช่วงก่อนซูม
- ตรวจภาพเต็มเฟรมว่าไม่มีขอบดำหรืออาการเบลอที่เกิดจาก Adjustment Clip
- อ่านค่า `Center`/`Size`, keyframe ของ transform และ `MotionBlur` เพื่อประเมินความเสี่ยงภาพสั่น แล้วเทียบเฟรมเดียวกันแบบเปิด/ปิด Adjustment Clip เพื่อแยกปัญหาจาก source
- หมายเหตุ: ภาพนิ่งและการไม่พบ keyframe ใน input ที่ตรวจ ไม่ได้พิสูจน์ว่า motion ทุกเฟรมจะไม่สั่น

## เครื่องมือใน repo

- ใช้ DRT transfer pattern (`scripts/drt_focus_track.py` / `scripts/drt_rebuild_focus_track.py`) เมื่อต้องสร้างหรือแทนที่แทร็ก Adjustment Clip บน timeline ซับซ้อน ดู [[edit-only-safety]]
- อ้างอิงหลัก: [AGENTS.md](../../AGENTS.md), [resolve-video-enrichment/SKILL.md](../../skills/resolve-video-enrichment/SKILL.md)

## หน้าที่เกี่ยวข้อง

- [[track-architecture]]
- [[thai-subtitle-rules]]
- [[edit-only-safety]]
- [[davinci-resolve-mcp]]

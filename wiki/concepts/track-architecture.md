---
title: Track Architecture (16:9 & 9:16)
created: 2026-12-20
updated: 2026-12-20
type: concept
tags: [resolve, layout, vtuber, house-style]
sources: [../AGENTS.md]
confidence: high
---

# Track Architecture (16:9 & 9:16)

โครงสร้างแทร็กมาตรฐานของ DaVinci Resolve ใน repo นี้ เพื่อไม่ให้เอเจนต์วางคลิป ซับ หรือ Adjustment Clip ผิดชั้น (อ้างอิง `../AGENTS.md` หัวข้อ "Track Architecture Standards")

## 16:9 Landscape

| แทร็ก | ชื่อ / หน้าที่ | หมายเหตุ |
|---|---|---|
| `Video 1` | Base Footage | Gameplay + VTuber webcam |
| `Video 2` | `VTuber Zoom` | Adjustment Clip ที่มี Fusion Transform (ดู [[vtuber-zoom-focus]]) |
| `Video 3` | `REACTIONS` | Overlay, GIF, pop-up และภาพประกอบ |
| `Subtitle 1` | Native Thai Subtitles | อยู่บนสุดเสมอ ไม่ได้รับผลจาก Adjustment Clip (ดู [[thai-subtitle-rules]]) |

## 9:16 Vertical Shorts / TikTok

| แทร็ก | ชื่อ / หน้าที่ | หมายเหตุ |
|---|---|---|
| `Video 1` | `Game Top` | Gameplay ที่ crop และ pan ไว้เฟรมบน |
| `Video 2` | `REACTIONS` | GIF / pop-up |
| `Video 3` | `VTuber Bottom` | อวตาร์จัดเฟรมไว้ครึ่งล่าง |
| `Video 4` | `VTuber Zoom` | Adjustment Clip ซูมอวตาร์ |
| `Subtitle 1` | Native Thai Subtitles | ใช้ exact preset `mitr-short` เท่านั้น (ห้ามใช้ `Mitr-short-001`) |

## ข้อบังคับสำคัญ

- คงสัดส่วนภาพ (aspect ratio) ที่โปรเจกต์อนุมัติไว้ ห้ามแปลง 16:9 เป็น 9:16 เองโดยไม่ได้รับคำสั่ง
- ค่าจัดเฟรมรายวัน (center, zoom, crop) ต้องวัดจากฟุตเทจวันนั้นใหม่ทุกครั้ง ไม่คัดลอกจากวันก่อน ดู [[channels-directory]]
- อ้างอิงหลัก: [AGENTS.md](../../AGENTS.md), [vertical-video-reframing/SKILL.md](../../skills/vertical-video-reframing/SKILL.md), [talking-avatar-vertical-copy/SKILL.md](../../skills/talking-avatar-vertical-copy/SKILL.md)

## หน้าที่เกี่ยวข้อง

- [[thai-subtitle-rules]]
- [[vtuber-zoom-focus]]
- [[edit-only-safety]]
- [[channels-directory]]

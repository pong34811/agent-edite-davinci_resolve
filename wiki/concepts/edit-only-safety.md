---
title: Edit-Only Safety & Recovery
created: 2026-12-20
updated: 2026-12-20
type: concept
tags: [safety, backup, drt, team, workflow]
sources: [../AGENTS.md, ../.agents/roles/README.md]
confidence: high
---

# Edit-Only Safety & Recovery

มาตรฐานความปลอดภัยหลักของ repo นี้ เพื่อป้องกันงานเสีย ไฟล์ทับกัน หรือการ render โดยไม่ได้สั่ง (อ้างอิง `../AGENTS.md` และ `../.agents/roles/README.md`)

## กฎหลัก

- **Edit-only by default:** ห้าม queue หรือรัน render/Deliver export เว้นแต่ผู้ใช้สั่งชัดเจน ปิดงานที่ timeline ที่บันทึก (`SaveProject()`) และตรวจ readback แล้ว ^[../AGENTS.md]
- **ห้ามเขียนทับ source footage:** ไฟล์ต้นฉบับเป็น read-only เสมอ ^[../AGENTS.md]
- **Backup ก่อนแก้เป็นชุด:** export และ verify `.drp` backup ด้วย `scripts/backup_drp.py` ก่อนทำ batch operation ^[../AGENTS.md]
- **ทำงานบนสำเนา/variant:** เช่น `_focus_variant`, `_bak` และแก้ master เฉพาะเมื่อผู้ใช้สั่ง ^[../AGENTS.md]
- **DRT Transfer Pattern:** เมื่อแทรก Adjustment Clip บน timeline ซับซ้อน ใช้ export DRT → `scripts/drt_focus_track.py` → import กลับ → readback เทียบ baseline แทน `InsertGeneratorIntoTimeline` โดยตรง ^[../AGENTS.md]

## กฎทีมหลายเอเจนต์

- **One Resolve writer at a time:** มีเอเจนต์ถือสิทธิ์เขียน Resolve ได้ทีละคนเท่านั้น (Producer/Lead เป็นผู้มอบสิทธิ์) เอเจนต์อื่นอ่านอย่างเดียว ^[../.agents/roles/README.md]
- **One owner per `@everyone` job:** ต้องแบ่งเจ้าของงานและ output path ให้ชัดในรอบแรกเพื่อกันงานซ้ำ ^[../.agents/roles/README.md]
- **"Done" = path + count + check:** งานตัดต่อต้องยืนยันหลัง `SaveProject()` ด้วยชื่อ timeline, ความยาวจริง และจำนวน item ต่อ track ^[../.agents/roles/README.md]

## ห้ามเด็ดขาด

- ห้ามใช้ GUI automation (`pyautogui`, `pynput`, `win32gui`, keystroke macros) หรือ browser automation ควบคุม Resolve ใช้เฉพาะ [[davinci-resolve-mcp]] และ Python scripting API ที่ผ่าน `scripts/resolve_common.py`
- อ้างอิงหลัก: [AGENTS.md](../../AGENTS.md), [.agents/roles/README.md](../../.agents/roles/README.md), [docs/OPERATING-NOTES.md](../../docs/OPERATING-NOTES.md)

## หน้าที่เกี่ยวข้อง

- [[davinci-resolve-mcp]]
- [[resolve-mcp-vs-python-api]]
- [[track-architecture]]
- [[vtuber-zoom-focus]]

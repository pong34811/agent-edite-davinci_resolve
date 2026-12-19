---
title: Resolve MCP vs Python Scripting API
created: 2026-12-20
updated: 2026-12-20
type: comparison
tags: [resolve, mcp, python-api, comparison, safety]
sources: [../AGENTS.md, ../scripts/INDEX.md]
confidence: high
---

# Resolve MCP vs Python Scripting API

เปรียบเทียบลำดับและเงื่อนไขการเลือกใช้ช่องทางควบคุม DaVinci Resolve ตามกฎบังคับของ repo ([AGENTS.md](../../AGENTS.md), [scripts/INDEX.md](../../scripts/INDEX.md))

| มิติ | DaVinci Resolve MCP (อันดับ 1) | Resolve Python Scripting API (อันดับ 2) |
|---|---|---|
| ลำดับความสำคัญ | **ต้องตรวจและใช้ก่อนเสมอ** | ใช้เป็น fallback เท่านั้น |
| เงื่อนไขการใช้งาน | มี tool/action ครอบคลุม และผ่าน read-only probe | ไม่มี action ใน MCP หรือ MCP ล้มจากข้อจำกัด build/bug |
| เอกสารก่อนลงมือ | อ่าน schema + `resolve_control get_version` | ต้องระบุบรรทัด `MCP-GAP: <tool> -> <reason>` |
| โครงสร้างที่บังคับ | เรียกผ่าน MCP tools โดยตรง | เชื่อมผ่าน `scripts/resolve_common.py` และครอบด้วย `preserved_state(resolve)` |
| ที่เก็บสคริปต์ | ไม่ต้องสร้างไฟล์ใหม่ | ชั่วคราวใน `scripts/scratch/` (gitignored), ใช้ซ้ำโปรโมตเข้า `scripts/` + test + `scripts/INDEX.md` |
| การใช้ร่วมกับ DRT | เรียก import/export timeline ได้ | เหมาะกับ patch DRT offline เช่น `scripts/drt_focus_track.py` |

## กติกาเพิ่มเติม

- หากทั้ง MCP และ Python API ไม่รองรับฟีเจอร์นั้น ให้ระบุสถานะ `BLOCKED` พร้อมหลักฐาน ห้ามเดาชื่อ method
- ห้ามใช้ GUI automation หรือ keystroke macro แทนเด็ดขาด ดู [[edit-only-safety]]

## หน้าที่เกี่ยวข้อง

- [[davinci-resolve-mcp]]
- [[edit-only-safety]]
- [[llm-wiki-vs-rag]]

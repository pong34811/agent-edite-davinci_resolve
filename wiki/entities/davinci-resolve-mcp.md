---
title: DaVinci Resolve MCP & Tooling
created: 2026-12-20
updated: 2026-12-20
type: entity
tags: [resolve, mcp, python-api, workflow]
sources: [../AGENTS.md, ../scripts/INDEX.md]
confidence: high
---

# DaVinci Resolve MCP & Tooling

repo นี้ไม่ได้เก็บตัว MCP server เอง แต่เก็บ skills, กฎ และสคริปต์เสริมสำหรับสั่งงาน DaVinci Resolve ผ่าน 2 ช่องทางที่อนุญาตเท่านั้น (อ้างอิง `../AGENTS.md` และ `../scripts/INDEX.md`)

## ช่องทางที่อนุญาต

1. **Community `davinci-resolve` MCP** (`samuelgursky/davinci-resolve-mcp`): ครอบคลุม session, project, media pool, timeline/edit, timeline item, color, Fusion และ render (เช็กอัปเดตก่อนเริ่มงานด้วย `python scripts/check_mcp_update.py`)
2. **Built-in `DaVinci Resolve Studio` MCP** (Resolve 21.1+): `get_resolve_status`, `search_scripting_api`, `get_scripting_api`, `get_scripting_docs`, `run_script`, LUT/DCTL tools
3. **Python Scripting API fallback (`scripts/`):** ใช้เมื่อ MCP ไม่มี action หรือพบข้อจำกัด build ต้องเขียนบรรทัด `MCP-GAP:` ก่อนสร้างสคริปต์ใหม่ และเชื่อมผ่าน `scripts/resolve_common.py` เสมอ

## สคริปต์สำคัญ

- `scripts/resolve_preflight.py`: ช่วยตัดสินว่าควรใช้ MCP หรือ fallback script
- `scripts/backup_drp.py`: สร้างและ verify `.drp` backup
- `scripts/resolve_recover.py`: กู้เมื่อ Resolve ปิดเองหรือค้าง
- `scripts/verify_skill_bundle.py` / `scripts/refresh_skill_manifest.py`: ตรวจโครงสร้างและ checksum ของชุดสกิลและเอกสาร
- รายการครบทั้งหมดอยู่ที่ [scripts/INDEX.md](../../scripts/INDEX.md) และ [AGENTS.md](../../AGENTS.md)
- แผนที่สกิลที่เกี่ยวข้อง: [[skills-editing-moc]], [[skills-resolve-moc]]

## ข้อจำกัด

- รายละเอียด API ของ Resolve ต้องตรวจกับ build ที่รันอยู่จริงเสมอ หน้าวิกินี้ไม่ใช่หลักฐานยืนยันสถานะ runtime
- เทียบเกณฑ์เลือกใช้ MCP vs Python script ได้ที่ [[resolve-mcp-vs-python-api]]

## หน้าที่เกี่ยวข้อง

- [[resolve-mcp-vs-python-api]]
- [[edit-only-safety]]
- [[highlight-pipeline]]

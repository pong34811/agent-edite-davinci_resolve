---
title: Highlight Pipeline
created: 2026-12-20
updated: 2026-12-20
type: entity
tags: [highlight, pipeline, vtuber, resolve, workflow, wiki]
sources: [../skills/highlight/SKILL.md, ../scripts/INDEX.md, ../docs/highlight/wiki/wiki/overview.md]
confidence: high
---

# Highlight Pipeline

ระบบคัดช่วงไฮไลต์จากไลฟ์/VOD ยาว (2–3 ชม., เสียงไทย) เพื่อสร้างหนึ่ง Resolve timeline ต่อคลิป ย้ายมาจาก repo `agent-seacrh-virus-cut` เมื่อ 2026-11-02 (อ้างอิง `../skills/highlight/SKILL.md` และ `../scripts/INDEX.md` หมวด 9)

## ลำดับขั้นตอน (`scripts/highlight/pipeline.py`)

```text
inventory -> features -> shortlist -> fulltext -> readpacks -> READERS -> proposals
                                                                             |
timeline_verification <- Resolve MCP <- APPROVAL <- build_timelines <- sheets/packets/REVIEWERS
```

- ทุกขั้นตอนมี cache ใน `work/highlight/<channel>/<job>/` และสั่งต่อได้ด้วย `python pipeline.py status`
- ต้องตั้ง `HIGHLIGHT_JOB` ชี้ไฟล์ `job.json` แบบ absolute path ทุกครั้ง
- **ไม่จำกัดแค่ช่วงเสียงดัง:** อ่าน transcript ทั้งไลฟ์ (`fulltext` + `readpacks`) เพื่อเก็บมุกเสียงเรียบ (`quiet`) ด้วย ^[../skills/highlight/SKILL.md]
- **ข้อจำกัดสำคัญ:** ข้อความ Whisper ไทยยังไม่ถือว่ายืนยันแล้ว ต้องติดธง low-confidence และห้ามเดาชื่อเกมหรือชื่อตัวละคร ^[../skills/highlight/SKILL.md]

## วิกิย่อยเฉพาะงานไฮไลต์

- ข้อมูล feedback และบันทึกรอบงานคัดไฮไลต์อยู่ที่ [Highlight Wiki](../../docs/highlight/wiki/wiki/index.md) (มี [AGENTS.md](../../docs/highlight/wiki/AGENTS.md), `raw/`, `wiki/index.md`, `wiki/log.md` ของตัวเอง)
- คู่มือขั้นตอนหลัก: [skills/highlight/SKILL.md](../../skills/highlight/SKILL.md), [pipeline-plan.md](../../docs/highlight/pipeline-plan.md), [prompt-template.md](../../docs/highlight/prompt-template.md)
- รายงานและบันทึกงานจริงทั้งหมดดูที่ [[work-index-moc]]
- เป็นวิกิย่อยที่แยกจาก `wiki/` กลางของ repo เพื่อรักษาประวัติ `raw/` และ `log.md` เดิมแบบ append-only

## หน้าที่เกี่ยวข้อง

- [[davinci-resolve-mcp]]
- [[channels-directory]]
- [[edit-only-safety]]
- [[llm-wiki-pattern]]

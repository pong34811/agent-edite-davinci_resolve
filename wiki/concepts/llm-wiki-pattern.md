---
title: LLM Wiki Pattern
created: 2026-12-20
updated: 2026-12-20
type: concept
tags: [wiki, pkm, architecture, workflow]
sources: [raw/articles/karpathy-llm-wiki-pattern.md]
confidence: high
---

# LLM Wiki Pattern

แนวคิด **LLM Wiki** คือการให้ LLM สร้างและดูแลคลังไฟล์ Markdown ที่เชื่อมโยงกันอย่างถาวร แทนที่จะค้นเอกสารดิบใหม่ทุกครั้งที่มีคำถาม ทำให้ความรู้สะสมและเข้มข้นขึ้นเรื่อย ๆ ตามจำนวนแหล่งข้อมูลและคำถามที่ถาม

## สถาปัตยกรรม 3 ชั้น

1. **Raw sources (`raw/`):** เอกสารต้นฉบับที่คัดสรรไว้ เช่น บทความ เปเปอร์ transcript และภาพประกอบ ชั้นนี้ **immutable** (อ่านได้อย่างเดียว LLM ห้ามแก้)
2. **The wiki (`entities/`, `concepts/`, `comparisons/`, `queries/`):** หน้า Markdown ที่ LLM เป็นเจ้าของและดูแล ทั้งสรุป หน้าเอนทิตี หน้าแนวคิด ตารางเปรียบเทียบ และ cross-references
3. **The schema (`SCHEMA.md` หรือ `AGENTS.md`):** กติกา โครงสร้าง frontmatter, tag taxonomy และขั้นตอนทำงานที่ทำให้ LLM ดูแลวิกิอย่างมีวินัย

## ปฏิบัติการหลัก 3 อย่าง

- **Ingest:** อ่านต้นฉบับใน `raw/` สร้าง/อัปเดตหน้าสรุปและหน้าที่เกี่ยวข้อง บันทึกข้อขัดแย้ง อัปเดต `index.md` และต่อท้าย `log.md`
- **Query:** อ่าน `index.md` ก่อนเพื่อเลือกหน้า แล้วสังเคราะห์คำตอบพร้อมอ้างอิง หากคำตอบมีมูลค่าใช้ซ้ำให้บันทึกกลับลง `queries/` หรือ `comparisons/`
- **Lint:** ตรวจสุขภาพวิกิเป็นระยะ เช่น ลิงก์เสีย หน้า orphan, ข้อมูลล้าสมัย, ข้อขัดแย้ง, frontmatter/tag และ `sha256` drift ของ `raw/`

## ไฟล์นำทาง 2 ตัว

- **`index.md`** (content-oriented): สารบัญทุกหน้าแยกตามหมวดพร้อมสรุป 1 บรรทัด
- **`log.md`** (chronological, append-only): บันทึกตามเวลาใช้หัวข้อรูปแบบ `## [YYYY-MM-DD] action | subject` เพื่อให้ค้นและตรวจได้ง่าย

## การนำมาใช้ใน repo นี้

- วิกิกลางระดับ repo อยู่ที่ [index.md](../index.md) (ดู [SCHEMA.md](../SCHEMA.md), [log.md](../log.md), [raw source](../raw/articles/karpathy-llm-wiki-pattern.md))
- แผนที่รวมทุกไฟล์ `.md` ใน repo อยู่ที่ [[repo-overview-moc]]
- วิกิเฉพาะงานคัดไฮไลต์เดิมยังอยู่ที่ [docs/highlight/wiki/](../../docs/highlight/wiki/wiki/index.md) และรักษา `raw/` กับ `log.md` เดิมไว้ครบ
- เทียบแนวคิดกับ RAG แบบเดิมได้ที่ [[llm-wiki-vs-rag]]

## หน้าที่เกี่ยวข้อง

- [[llm-wiki-vs-rag]]
- [[highlight-pipeline]]
- [[edit-only-safety]]

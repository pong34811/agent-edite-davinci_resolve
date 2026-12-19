---
title: LLM Wiki vs RAG
created: 2026-12-20
updated: 2026-12-20
type: comparison
tags: [wiki, rag, comparison, architecture]
sources: [raw/articles/karpathy-llm-wiki-pattern.md]
confidence: high
---

# LLM Wiki vs RAG

ตารางเปรียบเทียบความแตกต่างระหว่างรูปแบบ **LLM Wiki** กับระบบ **RAG** แบบทั่วไป (เช่น NotebookLM หรือการอัปโหลดไฟล์แล้วค้นชิ้นส่วนตอนถาม) จากไฟล์แนวคิด [karpathy-llm-wiki-pattern.md](../raw/articles/karpathy-llm-wiki-pattern.md)

| มิติ | RAG แบบเดิม | LLM Wiki |
|---|---|---|
| เวลาที่สังเคราะห์ความรู้ | ค้นและประกอบใหม่ทุกครั้งที่มีคำถาม | สังเคราะห์ครั้งเดียวตอน ingest แล้วปรับให้ทันสมัยตลอด |
| ความสะสมของความรู้ | ไม่มี การเชื่อมโยงหายไปหลังจบแชท | **Compounding artifact** คำตอบที่ดีและการเชื่อมโยงถูกบันทึกกลับวิกิ |
| การจัดการข้อขัดแย้ง | ต้องเทียบเองทุกครั้งที่ถาม | ถูกบันทึกและติดป้าย `contested` / `contradictions` ตั้งแต่ตอน ingest หรือ lint |
| โครงสร้างพื้นฐาน | ต้องมี chunking, embeddings, vector index | ใช้ไฟล์ Markdown + `index.md` + `log.md` (ขนาดกลาง ~100 แหล่งใช้ได้โดยไม่ต้องมี vector DB) |
| เมื่อขนาดใหญ่มาก | vector search ขยายตัวได้ดี | เสริมเครื่องมือค้นหาเฉพาะที่อย่าง `qmd` (hybrid BM25/vector) หรือสคริปต์ค้นหาได้ |
| การดูแลรักษา | ต้นทุนดูแลต่ำ แต่อาจได้คำตอบไม่คงเส้นคงวา | LLM รับภาระ bookkeeping (แก้ลิงก์, อัปเดตสรุป, lint) แทนคน |

## ข้อสรุปสำหรับ repo นี้

repo นี้มีขนาดความรู้ระดับกลาง (คู่มือ, โปรไฟล์ 8 ช่อง, กฎตัดต่อ, สกิลและผลลัพธ์งาน) จึงเหมาะกับ **LLM Wiki** มาก เพราะกติกาและข้อขัดแย้งถูกเขียนไว้ชัด อ่านย้อนตรวจผ่าน Git และ Obsidian ได้โดยไม่ต้องตั้ง vector database

## หน้าที่เกี่ยวข้อง

- [[llm-wiki-pattern]]
- [[highlight-pipeline]]
- [[resolve-mcp-vs-python-api]]

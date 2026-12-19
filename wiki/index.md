# Wiki Index

> สารบัญคลังความรู้ LLM Wiki ระดับ repo ของ `agent-edite-davinci_resolve`
> อ่านหน้านี้ก่อนตอบคำถามหรือเพิ่มหน้าใหม่ | รายละเอียดกติกาอยู่ที่ [SCHEMA.md](SCHEMA.md)
> Last updated: 2026-12-20 | Total pages: 29

## Entities

- [[channels-directory]] — แผนที่ช่อง VTuber ทั้ง 8 ช่อง สถานะงาน และลิงก์ไปโปรไฟล์ต้นฉบับใน `docs/channels/`
- [[davinci-resolve-mcp]] — สถาปัตยกรรมเครื่องมือ Resolve MCP ชุมชน, Studio MCP และ Python fallback ใน repo
- [[highlight-pipeline]] — Pipeline คัดไฮไลต์ไลฟ์ยาว (`scripts/highlight/`) และคลังวิกิย่อย `docs/highlight/wiki/`

## Concepts

- [[edit-only-safety]] — มาตรฐานความปลอดภัย: edit-only ไม่ render โดยค่าเริ่มต้น, `.drp` backup, DRT transfer และสิทธิ์เขียนทีละคน
- [[llm-wiki-pattern]] — แนวคิด LLM Wiki สามชั้น (raw / wiki / schema) และการดูแลแบบ compounding artifact
- [[thai-subtitle-rules]] — กฎซับภาษาไทย: Subtitle track แท้, Descript transcript, ≤14 ตัวอักษร ≤1.5 วิ และ preset ตามสัดส่วน
- [[track-architecture]] — โครงสร้าง track มาตรฐานสำหรับ 16:9 แนวนอน และ 9:16 แนวตั้งใน DaVinci Resolve
- [[vtuber-zoom-focus]] — กฎการซูมโฟกัส VTuber ด้วย Adjustment Clip และเกณฑ์ QC กันตัดหัว/มือ/ขอบดำ

## Comparisons

- [[llm-wiki-vs-rag]] — เปรียบเทียบ LLM Wiki กับ RAG แบบเดิม (ความสะสมความรู้, โครงสร้าง, ข้อดีข้อจำกัด)
- [[resolve-mcp-vs-python-api]] — เปรียบเทียบลำดับการใช้ DaVinci Resolve MCP กับ Resolve Python Scripting API

## Maps of Content (MOC)

หน้าสารบัญอัตโนมัติที่สร้างจาก `scripts/build_wiki_graph.py` เพื่อให้ Obsidian Graph View เชื่อมโยง `.md` ที่ track ทั้งหมดใน repo:

- [[repo-overview-moc]] — ศูนย์กลางเชื่อมโยงไฟล์ Markdown ทั้งหมดใน repo
- [[docs-moc]] — เอกสารใน `docs/` (ช่อง, คู่มือ, kernels, reference, highlight wiki, plans)
- [[docs-archive-moc]] — เอกสารอ้างอิงที่เก็บถาวร (`docs/related-skills/`, `docs/skill-variants/`)
- [[skills-editing-moc]] — สกิลหลักงานตัดต่อ DaVinci Resolve ทั้ง 17 ชุด
- [[skills-resolve-moc]] — สกิลเสริม Resolve, ไฮไลต์, ซับไทย, ช่อง, ปก และ YouTube
- [[skills-hf-core-moc]] ([[skills-hf-core-moc-1]], [[skills-hf-core-moc-2]]) — สกิล HyperFrames core & media-use
- [[skills-hf-animation-moc]] — ไฟล์อ้างอิง `hyperframes-animation`
- [[skills-motion-video-moc]] ([[skills-motion-video-moc-1]], [[skills-motion-video-moc-2]]) — สกิล motion, animation, video, FFmpeg, Shorts และ Three.js
- [[skills-workflow-moc]] — สกิล workflow, LLM Wiki, Ponytail และ Superpowers
- [[work-index-moc]] — สารบัญงานและรายงานไฮไลต์ที่ track ใน `work/`: [[work-root-moc]], [[work-aomimama-moc]], [[work-katy404-moc]], [[work-sakuyako-moc]], [[work-hoshi-moc]]

## Queries

<!-- เก็บคำตอบจากการถามที่มีคุณค่าใช้ซ้ำในโฟลเดอร์ queries/ -->

## Sub-vaults & References

- [Highlight Wiki (`docs/highlight/wiki/`)](../docs/highlight/wiki/wiki/index.md) — วิกิเฉพาะงานคัดไฮไลต์ VTuber ไทย (ใช้ `AGENTS.md` และ relative links ของตัวเอง)
- [README.md](../README.md) · [AGENTS.md](../AGENTS.md) · [docs/OPERATING-NOTES.md](../docs/OPERATING-NOTES.md) · [scripts/INDEX.md](../scripts/INDEX.md)
- [Schema](SCHEMA.md) — กติกา frontmatter, tag taxonomy และขั้นตอน ingest / query / lint
- [Log](log.md) — บันทึกการทำงานตามลำดับเวลาแบบ append-only

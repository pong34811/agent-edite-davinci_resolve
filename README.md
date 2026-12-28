# Skills และคู่มือสำหรับทีม Agent ตัดต่อ DaVinci Resolve

ชุด skills, roles, สคริปต์ และบทเรียนจากงานจริงของทีมตัดต่อคลิป VTuber ไทยใน DaVinci Resolve
ไม่ใช่ MCP server ตัวใหม่ และไม่เก็บ source footage, SRT ของคลิป, render หรือ Project.db

รุ่นของชุด: ดูไฟล์ `VERSION` และ [RELEASE-NOTES.md](RELEASE-NOTES.md) /
[GitHub Releases](https://github.com/pong34811/agent-edite-davinci_resolve/releases)
เลขรุ่นนี้ไม่ใช่เวอร์ชัน Resolve หรือ MCP server

## โครงสร้าง repo (แบบเดียวกับ obra/superpowers)

```
skills/                 skill ทั้งหมด (<ชื่อ>/SKILL.md + references/ scripts/)
.claude-plugin/         plugin.json + marketplace.json สำหรับ Claude Code และ Codex
.codex-plugin/          plugin.json สำหรับ Codex (ชี้ ./skills/)
roles/                  role ของทีม
hooks/                  SessionStart hook ส่ง skills catalog ให้ agent
docs/                   คู่มือ, ช่อง, kernels, plans (docs/superpowers/), highlight wiki (docs/highlight/wiki/)
wiki/                   คลังความรู้ LLM Wiki ระดับ repo (SCHEMA.md, index.md, log.md, raw/, entities/, concepts/, comparisons/, queries/)
scripts/                เครื่องมือ Resolve/ffmpeg (ดู scripts/INDEX.md)
tests/                  pytest ของ scripts และกฎใน skills
AGENTS.md  CLAUDE.md    กฎทำงาน (CLAUDE.md ชี้ไป AGENTS.md)
RELEASE-NOTES.md VERSION ประวัติรุ่น
work/ backups/ exports/ ข้อมูลงานเก่า; งานใหม่เก็บข้างฟุตเทจใน <footage>\_work
```

ใช้ `skills/` ที่เดียว OpenCode อ่านจาก `opencode.json` ส่วน Codex และ Antigravity ให้เปิด `skills/<ชื่อ>/SKILL.md` ตาม `AGENTS.md` โดยตรง

## เริ่มต้นตรงไหน

| ต้องการ | อ่าน |
|---|---|
| กฎทำงานทุกงาน (MCP ก่อน, backup ก่อนแก้, ไม่ render ถ้าไม่สั่ง) | [AGENTS.md](AGENTS.md) |
| คลังความรู้ LLM Wiki กลางของ repo (เปิดใน Obsidian ได้) | [wiki/index.md](wiki/index.md) · [wiki/SCHEMA.md](wiki/SCHEMA.md) · [แผนที่รวม .md](wiki/maps/repo-overview-moc.md) |
| คลังความรู้เฉพาะงานคัดไฮไลต์ VTuber ไทย | [docs/highlight/wiki/wiki/index.md](docs/highlight/wiki/wiki/index.md) |
| ข้อผิดพลาดที่เคยเจอและกฎกันซ้ำ | [docs/OPERATING-NOTES.md](docs/OPERATING-NOTES.md) |
| ค่าเฉพาะของแต่ละช่อง (ฟอนต์ซับ, เรขาคณิตอวตาร์, ชื่อ timeline) | [docs/channels/README.md](docs/channels/README.md) |
| แบ่งงานในทีมหลาย agent | [roles/README.md](roles/README.md) |
| หาว่า skill ไหนรับงานไหน | `skills/agent-edite-skills-catalog/SKILL.md` |
| งานไฮไลต์หลายคลิปจากไลฟ์ยาว (16:9 + 9:16) | `skills/resolve-highlight-batch-production/SKILL.md` |
| เปิดงาน/ช่องใหม่ | `skills/new-channel-job-setup/SKILL.md` |
| บันทึกบทเรียนหลังจบงาน (/learn) | `skills/project-learning/SKILL.md` |

## MCP servers ที่ใช้ใน repo นี้

ตรวจล่าสุด 2026-12-20 กฎการเลือกใช้อยู่ใน [AGENTS.md](AGENTS.md) หัวข้อ "Tool Inventory & Capabilities"

| MCP server | ใช้ทำอะไร | แก้ Resolve ได้ | รุ่น | ที่อยู่ / การเชื่อมต่อ |
|---|---|---|---|---|
| `davinci-resolve` ([samuelgursky/davinci-resolve-mcp](https://github.com/samuelgursky/davinci-resolve-mcp)) | ตัวหลัก: โปรเจกต์ ไทม์ไลน์ สี เสียง Fusion และ render (37 เครื่องมือ) | ✓ | 11.6.0 | `D:\mcp-servers\davinci-resolve-mcp` (Python, stdio; ตรวจ path ของ OpenBot แยกจาก repo) |
| `DaVinci Resolve` (Studio MCP ของ Blackmagic) | ค้น Scripting API และรันสคริปต์ในตัวโปรแกรม | ✓ | มากับ Resolve Studio 21.1 ขึ้นไป | `C:\Program Files\Blackmagic Design\DaVinci Resolve\ResolveMCP.exe` |
| `hyperframes` | กราฟิกและเอฟเฟกต์จาก HTML เป็นวิดีโอ | — | บริการออนไลน์ | `https://mcp.heygen.com/mcp/hyperframes/` (ต้องลงชื่อเข้าใช้) |
| `filmcraft` | ตัด แปลง และใส่เอฟเฟกต์ไฟล์วิดีโอด้วย FilmCraft ในเครื่อง (11 เครื่องมือ) | — | 1.1.6 | OpenBot ใช้ `D:\mcp-servers\filmcraft-mcp-server` |
| `descript` | ถอดเสียงและตัดต่อผ่านข้อความใน Descript | — | บริการออนไลน์ | `https://api.descript.com/v2/mcp` (ต้องลงชื่อเข้าใช้) |
| `computer_use` | ควบคุมแอปในเครื่องผ่าน OpenBot | — | มาพร้อม OpenBot | built-in; ไม่มีโฟลเดอร์ติดตั้ง MCP แยก |
| `rea` ([morluto/rea](https://github.com/morluto/rea)) | reverse engineering แอป เกม เว็บ และไฟล์ binary (285 เครื่องมือ) | — | 7.1.0 | `npx -y rea-agents@7.1.0 mcp` (ต้องมี Node.js; ไม่มีโฟลเดอร์ติดตั้ง) |

- **งานใน Resolve** ใช้ได้เฉพาะสองตัวแรก หรือ Python API ใน `scripts/` เท่านั้น ส่วน `hyperframes`, `filmcraft` และ `descript` ใช้เมื่อผู้ใช้สั่ง
- **config ใน repo** (`.mcp.json` และ `.codex/config.toml`) มี `davinci-resolve` และ `rea`; OpenBot, Hermes และโปรแกรม agent อื่นอาจมี config แยกซึ่งต้องตรวจหลังติดตั้ง
- **ตำแหน่งแนะนำสำหรับ MCP ในเครื่อง** คือ `D:\mcp-servers\<ชื่อ-server>`. Resolve 11.6.0 และ FilmCraft อยู่ใต้รากนี้แล้ว; พบ FilmCraft สำเนาอีกชุดใน `C:\Users\warit\Tools\`. ตรวจ working tree และสำรองก่อนลบสำเนาใด
- `davinci-resolve-advanced` ถูกถอดออกจาก repo และไม่ควรลงทะเบียนเป็น MCP แยกอีกต่อไป; โฟลเดอร์ชื่อ `resolve-advanced` ภายใน checkout ของ upstream Resolve MCP เป็นไฟล์ประกอบที่ server หลักต้องใช้ จึงต้องเก็บไว้

### จัดการ `davinci-resolve`

- ติดตั้งเครื่องใหม่: อ่าน [`davinci-mcp-install`](skills/davinci-mcp-install/SKILL.md) ก่อน เพื่อค้นหาตัวติดตั้งเดิมและตั้งค่า path โดยไม่เขียนทับงาน
- ตรวจและอัปเดต: อ่าน [`davinci-mcp-update`](skills/davinci-mcp-update/SKILL.md); `uv run scripts/check_mcp_update.py` ตรวจได้อย่างเดียว และเพิ่ม `--apply` เพื่ออัปเดต checkout ที่สะอาด
- เปิด session agent ใหม่หลังติดตั้งหรืออัปเดต แล้วตรวจ `resolve_control get_version`
- ถ้าเปลี่ยนค่าผ่าน `openbot.save_mcp_server` ไม่ได้เพราะรายการมี keys ที่ป้องกันไว้ ให้แก้เฉพาะรายการ `Marketplace > Apps > davinci-resolve` ด้วยค่าในสกิลติดตั้ง; อย่าลบ checkout เก่าก่อน OpenBot ชี้ไปตัวใหม่

## ทีมและหน้าที่ (Davinci Team, 2026-11-28)

| หน้าที่ | Agent | ไฟล์ role |
|---|---|---|
| Producer / Lead + /learn (แบ่งงาน, ให้สิทธิ์เขียน Resolve, ตรวจรอบสุดท้าย, commit/push) | Hermes-claude | `producer-lead.md` |
| Resolve editor (16:9 + 9:16) | antigravity | `resolve-editor.md` |
| Render & QC + editor สำรอง | opencode | `render-qc.md` |
| Thai content + floating helper | Hermes chatgpt | `thai-content.md`, `floating-helper.md` |
| Cut reviewer (read-only) | Learning Coach | `cut-reviewer.md` |

กฎหลัก: แก้ Resolve ได้ทีละคน (lead ให้สิทธิ์ตามชื่อ), "เสร็จ" ต้องมี path + จำนวน + ผลตรวจ 1 อย่าง,
ไม่ upload / render / ลบ timeline ถ้าผู้ใช้ไม่ได้สั่ง รายละเอียดอยู่ใน `roles/`

## ชุด Skills — 174 ชุดที่เปิดใช้ + 6 ชุดอ้างอิง

อยู่ที่ `skills/` แหล่งที่มาและ SHA-256 ทุกไฟล์อยู่ใน `docs/skills-manifest.json` (ดูจำนวนจริงล่าสุดใน `docs/validation-report.json`)

คอลัมน์เวอร์ชันเป็นรุ่นของสกิลแต่ละตัว ไม่ใช่รุ่นของ repo อ่านจาก `version` ใน SKILL.md ถ้าไม่มีใช้ `package.json` ของสกิล
หรือรุ่นของชุด Superpowers ที่นำเข้า ส่วน `—` คือสกิลไม่ได้ระบุเวอร์ชันไว้
หลังเพิ่มสกิลหรือเปลี่ยนเวอร์ชัน ให้รัน `uv run scripts/sync_readme_skills.py`

### ชุดหลักงานตัดต่อ — 17 ชุด

| Skill | เวอร์ชัน | หน้าที่ |
|---|---|---|
| [`house-style`](skills/house-style/SKILL.md) | 0.3.18 | กฎการตัดต่อและสไตล์ซับไทย |
| [`resolve-session`](skills/resolve-session/SKILL.md) | 0.3.2 | ตรวจการเชื่อมต่อ เวอร์ชัน โปรเจกต์ และไทม์ไลน์ก่อนเริ่มงาน |
| [`resolve-mcp`](skills/resolve-mcp/SKILL.md) | 0.5.4 | แผนที่เครื่องมือ Resolve และการตรวจ capability |
| [`resolve-media-pool`](skills/resolve-media-pool/SKILL.md) | 0.3.1 | นำเข้าและจัดระเบียบสื่อ ตรวจและวางแผน relink |
| [`resolve-media-analysis`](skills/resolve-media-analysis/SKILL.md) | 0.3.1 | วิเคราะห์ภาพ เสียง และเนื้อหาฟุตเทจก่อนตัด |
| [`video-footage-review`](skills/video-footage-review/SKILL.md) | 0.3.2 | ตรวจฟุตเทจ ทำ cutlist และเลือกไฮไลต์ |
| [`resolve-rough-cut`](skills/resolve-rough-cut/SKILL.md) | 0.3.1 | ประกอบ first pass / rough cut |
| [`resolve-tighten-recording`](skills/resolve-tighten-recording/SKILL.md) | 0.5.0 | ตัด dead air จากคลิปยาว และสร้าง variant |
| [`resolve-edit`](skills/resolve-edit/SKILL.md) | 0.3.3 | ตัด ย้าย คัดลอกช่วง ปรับ pacing และโครงสร้างไทม์ไลน์ |
| [`resolve-audio`](skills/resolve-audio/SKILL.md) | 0.3.4 | Fairlight การมิกซ์ การถอดเสียง และขอบเขต API |
| [`thai-subtitles-resolve`](skills/thai-subtitles-resolve/SKILL.md) | 0.6.3 | ถอดเสียงไทย ใส่ SRT ลง Subtitle track จัดฟอนต์ด้วย preset และตรวจ readback |
| [`thai-proofread`](skills/thai-proofread/SKILL.md) | 0.3.0 | ตรวจคำผิดและการสะกดภาษาไทยก่อนนำเข้าซับ |
| [`resolve-video-enrichment`](skills/resolve-video-enrichment/SKILL.md) | 0.2.7 | จังหวะมุก/ซับ/เสียง เติม SFX/BGM/GIF จัดเฟรม และวัดผล YouTube |
| [`resolve-fusion`](skills/resolve-fusion/SKILL.md) | 0.3.2 | Fusion composition / Transform / title / VFX |
| [`resolve-color`](skills/resolve-color/SKILL.md) | 0.3.1 | ปรับสีและ matching แบบ frame-first |
| [`resolve-conform`](skills/resolve-conform/SKILL.md) | 0.3.1 | Conform/interchange ตรวจ source range และ relink |
| [`resolve-delivery`](skills/resolve-delivery/SKILL.md) | 0.3.5 | Render และตรวจไฟล์ส่งมอบตามสเปก |

### ชุดเสริม — 157 ชุด

#### ไฮไลต์และคลิปแนวตั้ง — 8 ชุด

| Skill | เวอร์ชัน | หน้าที่ |
|---|---|---|
| [`highlight`](skills/highlight/SKILL.md) | 0.4.1 | จุดเริ่มงานหาช่วงเด่นจากไลฟ์/VOD ยาว 2–3 ชม. (เสียงไทย) แล้วทำเป็นไทม์ไลน์ Resolve |
| [`long-video-highlight-clipping`](skills/long-video-highlight-clipping/SKILL.md) | 0.2.5 | ตัดไฮไลต์จาก VOD ยาวเข้า Resolve |
| [`livestream-highlight-clipping`](skills/livestream-highlight-clipping/SKILL.md) | 0.1.1 | ตัดไฮไลต์จากไลฟ์สตรีมเป็นไทม์ไลน์ |
| [`resolve-highlight-batch-production`](skills/resolve-highlight-batch-production/SKILL.md) | 0.1.4 | ทำไฮไลต์หลายคลิปเป็นชุด 16:9 → 9:16 |
| [`thai-vtuber-clip-team-pipeline`](skills/thai-vtuber-clip-team-pipeline/SKILL.md) | 0.1.12 | ขั้นตอนงานคลิป VTuber ไทยทั้งทีม ตั้งแต่บรีฟถึงไฟล์ที่ตรวจแล้ว |
| [`vertical-video-reframing`](skills/vertical-video-reframing/SKILL.md) | 0.3.3 | จัดเฟรมวิดีโอแนวนอนที่ตัดแล้วเป็นแนวตั้ง |
| [`talking-avatar-vertical-copy`](skills/talking-avatar-vertical-copy/SKILL.md) | 0.1.10 | ทำสำเนา 9:16 ของคลิป VTuber เดี่ยว |
| [`shorts`](skills/shorts/SKILL.md) | 0.1.1 | แปลงวิดีโอยาวเป็นคลิปสั้นแบบโต้ตอบ ถอดเสียง เลือกช่วง ใส่แคปชัน |

#### Resolve workflow — 18 ชุด

| Skill | เวอร์ชัน | หน้าที่ |
|---|---|---|
| [`davinci-mcp-install`](skills/davinci-mcp-install/SKILL.md) | 0.1.0 | ติดตั้งและเชื่อมต่อ DaVinci Resolve MCP บน Windows |
| [`davinci-mcp-update`](skills/davinci-mcp-update/SKILL.md) | 0.1.0 | ตรวจและอัปเดต DaVinci Resolve MCP จาก upstream |
| [`davinci-resolve-api`](skills/davinci-resolve-api/SKILL.md) | — | คู่มือเขียนสคริปต์ Resolve Studio ผ่าน Python API |
| [`resolve-recon-readback`](skills/resolve-recon-readback/SKILL.md) | 0.1.6 | อ่านสถานะโปรเจกต์ผ่าน scripting API อย่างปลอดภัย |
| [`resolve-clip-editing`](skills/resolve-clip-editing/SKILL.md) | 0.1.4 | ตัด trim และประกอบคลิปใน Resolve |
| [`resolve-smart-edit`](skills/resolve-smart-edit/SKILL.md) | 0.1.1 | ประกอบและตรวจรอยตัดใน Resolve Studio |
| [`resolve-trim-to-length`](skills/resolve-trim-to-length/SKILL.md) | 0.1.1 | ย่อไทม์ไลน์ให้ได้ความยาวที่กำหนด |
| [`resolve-batch-export`](skills/resolve-batch-export/SKILL.md) | 0.1.2 | export หลายไทม์ไลน์ด้วย preset เดียว |
| [`resolve-mitr-subtitle-presets`](skills/resolve-mitr-subtitle-presets/SKILL.md) | 0.2.6 | ใส่ preset ซับ Mitr ให้แทร็ก 16:9 และ 9:16 |
| [`resolve-offline-media-repair`](skills/resolve-offline-media-repair/SKILL.md) | 0.1.0 | แก้ Media Offline ทั้งที่ไฟล์ยังอยู่ |
| [`resolve-project-folder-targeting`](skills/resolve-project-folder-targeting/SKILL.md) | 0.2.1 | เลือก/สร้างโปรเจกต์และโฟลเดอร์ library ให้ถูกที่ |
| [`resolve-project-media-storage`](skills/resolve-project-media-storage/SKILL.md) | 0.2.0 | เก็บไฟล์ประกอบไว้ข้างฟุตเทจ กัน Media Offline |
| [`resolve-still-qc-capture`](skills/resolve-still-qc-capture/SKILL.md) | — | จับภาพนิ่งจากไทม์ไลน์เพื่อตรวจจุดเข้า/ออกคลิป |
| [`timeline-naming-convention`](skills/timeline-naming-convention/SKILL.md) | 0.2.0 | กฎตั้งชื่อไทม์ไลน์ไฮไลต์ |
| [`video-cut-review`](skills/video-cut-review/SKILL.md) | 0.1.0 | ตรวจไฟล์ render แล้วจดผ่าน/แก้พร้อม timecode |
| [`video-provider-smoke-qc`](skills/video-provider-smoke-qc/SKILL.md) | — | ทดสอบผู้ให้บริการวิเคราะห์วิดีโอก่อนใช้ทำ QC |
| [`ffmpeg-skill`](skills/ffmpeg-skill/SKILL.md) | 4.40.5 | ตัดต่อวิดีโอ/เสียงในเครื่องด้วย FFmpeg |
| [`video-delivery-specs`](skills/video-delivery-specs/SKILL.md) | 0.1.0 | สเปกไฟล์ส่งมอบของ Reels, TikTok, YouTube, broadcast |

#### ช่อง ปก และ YouTube — 15 ชุด

| Skill | เวอร์ชัน | หน้าที่ |
|---|---|---|
| [`katy404-minecraft-editing`](skills/katy404-minecraft-editing/SKILL.md) | 0.5.6 | ตัดต่อคลิป Minecraft ช่อง KATY404 |
| [`katy404-series-workflow`](skills/katy404-series-workflow/SKILL.md) | 0.1.2 | ขั้นตอนตัด ตรวจ ส่งงานซีรีส์ปลูกข้าวรายวัน |
| [`katy404-day41-workflow`](skills/katy404-day41-workflow/SKILL.md) | 0.1.2 | ขั้นตอนตัด ตรวจ ส่งงานเฉพาะ Day 41 |
| [`katy404-bunny-girl-vertical`](skills/katy404-bunny-girl-vertical/SKILL.md) | 0.1.3 | ตัด Bunny Girl แนวตั้ง 9:16 |
| [`katy404-clip-cover-template`](skills/katy404-clip-cover-template/SKILL.md) | 0.1.0 | ปกคลิป KATY404 template V3 (16:9 + 9:16) จากคลิปที่ export แล้ว |
| [`katy404-canva-thumbnails`](skills/katy404-canva-thumbnails/SKILL.md) | — | ทำปกคลิปเกม Shorts และ LIVE สไตล์ KATY404 |
| [`kt404-youtube-upload`](skills/kt404-youtube-upload/SKILL.md) | — | อัปโหลด/ตั้งเวลาวิดีโอขึ้น YouTube ด้วย uploader ในเครื่อง |
| [`vtuber-cover-pairs`](skills/vtuber-cover-pairs/SKILL.md) | 1.0.0 | ประกอบปกคู่ 16:9 และ 9:16 เป็นชุดจากภาพนิ่ง |
| [`vtuber-cover-source-video`](skills/vtuber-cover-source-video/SKILL.md) | 0.1.2 | สร้างปกจากวิดีโอ โดยใช้พื้นหลังที่ไม่มีตัวละคร |
| [`vtuber-thai-cover-design`](skills/vtuber-thai-cover-design/SKILL.md) | 0.1.1 | กฎออกแบบปก VTuber ไทย |
| [`vtuber-thumbnail-layout`](skills/vtuber-thumbnail-layout/SKILL.md) | 0.1.2 | กฎจัดวางปกแนวนอนและ Shorts |
| [`vtuber-thumbnail-qc`](skills/vtuber-thumbnail-qc/SKILL.md) | 0.1.3 | ตรวจปก ให้คะแนน และลิสต์จุดแก้ |
| [`vtuber-content-curriculum`](skills/vtuber-content-curriculum/SKILL.md) | 0.1.1 | หลักสูตรทำคอนเทนต์ VTuber ไทย |
| [`youtube-content`](skills/youtube-content/SKILL.md) | 1.0.2 | แปลง transcript YouTube เป็นสรุป เธรด หรือบล็อก |
| [`youtube-downloader`](skills/youtube-downloader/SKILL.md) | 1.2.1 | ดาวน์โหลดวิดีโอ/เพลย์ลิสต์ด้วย yt-dlp |
| [`youtube-intro-outro`](skills/youtube-intro-outro/SKILL.md) | 0.1.0 | ทำ intro/outro และ bumper ของช่อง |

#### ซับ SFX GIF และเสียงประกอบ — 4 ชุด

| Skill | เวอร์ชัน | หน้าที่ |
|---|---|---|
| [`subtitle-analyzer`](skills/subtitle-analyzer/SKILL.md) | — | วิเคราะห์ซับเพื่อหาจังหวะ แบ่งช่วง และแนะนำจุดตัด |
| [`sfx-library-manager`](skills/sfx-library-manager/SKILL.md) | 0.1.2 | ค้น จัดหมวด และเทียบเสียงใน SFX library |
| [`sfx-story-analyzer`](skills/sfx-story-analyzer/SKILL.md) | 0.1.1 | วาง SFX ตามจังหวะเรื่องจากแทร็กซับ |
| [`soundtrack`](skills/soundtrack/SKILL.md) | 0.4.1 | สร้างเพลง/เสียงประกอบแอนิเมชันด้วยโค้ด |

#### HyperFrames (วิดีโอจาก HTML) — 15 ชุด

| Skill | เวอร์ชัน | หน้าที่ |
|---|---|---|
| [`hyperframes`](skills/hyperframes/SKILL.md) | 0.10.55 | อ่านก่อนเสมอเมื่อทำวิดีโอด้วย HyperFrames |
| [`hyperframes-core`](skills/hyperframes-core/SKILL.md) | — | สัญญาโครงสร้าง composition และกฎ render |
| [`hyperframes-cli`](skills/hyperframes-cli/SKILL.md) | — | คำสั่ง CLI: สร้าง ตรวจ preview render |
| [`hyperframes-animation`](skills/hyperframes-animation/SKILL.md) | — | กฎแอนิเมชัน ฉาก transition และ runtime adapter |
| [`hyperframes-creative`](skills/hyperframes-creative/SKILL.md) | — | ทิศทางงานภาพ: สี ฟอนต์ บทพูด จังหวะ |
| [`hyperframes-keyframes`](skills/hyperframes-keyframes/SKILL.md) | — | ซูม กล้อง reframe และ keyframe 2D/3D |
| [`hyperframes-registry`](skills/hyperframes-registry/SKILL.md) | — | บล็อกและคอมโพเนนต์สำเร็จรูปราว 450 ชิ้น |
| [`general-video`](skills/general-video/SKILL.md) | — | งาน HyperFrames ทั่วไปที่ไม่มี workflow เฉพาะ |
| [`media-use`](skills/media-use/SKILL.md) | — | หา/สร้างเพลง เสียง ภาพ ไอคอน เสียงพากย์ |
| [`figma`](skills/figma/SKILL.md) | — | นำงานจาก Figma เข้าวิดีโอ HyperFrames |
| [`remotion-to-hyperframes`](skills/remotion-to-hyperframes/SKILL.md) | — | ย้ายโค้ดวิดีโอจาก Remotion และเครื่องมืออื่นมา HyperFrames |
| [`reverse-any-video`](skills/reverse-any-video/SKILL.md) | — | สร้างวิดีโอเดิมใหม่เป็นโปรเจกต์ที่แก้ไขได้ |
| [`slideshow`](skills/slideshow/SKILL.md) | — | สไลด์นำเสนอสดพร้อม presenter mode |
| [`style-sampling`](skills/style-sampling/SKILL.md) | — | ทำตอนใหม่ตามสไตล์วิดีโอที่พิสูจน์แล้ว |
| [`pop-kinetic-chapter-gap`](skills/pop-kinetic-chapter-gap/SKILL.md) | 0.3.1 | เว้นช่วงเงียบให้การ์ดคั่นบท แล้วสร้างฉบับแนวตั้งใหม่ |

#### Motion: หลักการและงานลูกค้า — 9 ชุด

| Skill | เวอร์ชัน | หน้าที่ |
|---|---|---|
| [`animation-principles`](skills/animation-principles/SKILL.md) | 0.1.0 | หลักการเคลื่อนไหว easing และ timing |
| [`motion-art-direction`](skills/motion-art-direction/SKILL.md) | 0.1.0 | กำหนดทิศทางศิลป์งานโมชัน |
| [`shot-composition`](skills/shot-composition/SKILL.md) | 0.1.0 | จัดองค์ประกอบภาพและ grid |
| [`color-motion`](skills/color-motion/SKILL.md) | 0.1.0 | ชุดสีและ gradient สำหรับงานเคลื่อนไหว |
| [`beat-sync-editing`](skills/beat-sync-editing/SKILL.md) | 0.1.0 | ตัดตามจังหวะเพลง speed ramp และ J/L cut |
| [`brand-motion-guidelines`](skills/brand-motion-guidelines/SKILL.md) | 0.1.0 | เขียนคู่มือโมชันของแบรนด์ |
| [`creative-brief`](skills/creative-brief/SKILL.md) | 0.1.0 | เขียนบรีฟงานครีเอทีฟ |
| [`client-revisions`](skills/client-revisions/SKILL.md) | 0.1.0 | กำหนดรอบแก้และคุมขอบเขตงานลูกค้า |
| [`motion-pricing`](skills/motion-pricing/SKILL.md) | 0.1.0 | ประเมินราคางานโมชัน |

#### Motion: รูปแบบวิดีโอ — 14 ชุด

| Skill | เวอร์ชัน | หน้าที่ |
|---|---|---|
| [`explainer-video`](skills/explainer-video/SKILL.md) | 0.1.0 | วิดีโออธิบาย |
| [`launch-video`](skills/launch-video/SKILL.md) | 0.1.0 | วิดีโอเปิดตัวสินค้า/teaser |
| [`promo-video`](skills/promo-video/SKILL.md) | 0.1.0 | วิดีโอโปรโมชัน/ลดราคา |
| [`product-demo-video`](skills/product-demo-video/SKILL.md) | 0.1.0 | วิดีโอสาธิตสินค้า |
| [`ad-creative-video`](skills/ad-creative-video/SKILL.md) | 0.1.0 | วิดีโอโฆษณาและทำหลายเวอร์ชันเป็นชุด |
| [`short-form-video`](skills/short-form-video/SKILL.md) | 0.1.0 | เทมเพลต Reels, TikTok, Shorts |
| [`presentation-video`](skills/presentation-video/SKILL.md) | 0.1.0 | แปลงสไลด์/pitch deck เป็นวิดีโอ |
| [`testimonial-video`](skills/testimonial-video/SKILL.md) | 0.1.0 | วิดีโอรีวิวและคำชมลูกค้า |
| [`wrapped-video`](skills/wrapped-video/SKILL.md) | 0.1.0 | วิดีโอสรุปปีแบบ Spotify Wrapped |
| [`countdown-video`](skills/countdown-video/SKILL.md) | 0.1.0 | วิดีโอนับถอยหลัง |
| [`photo-slideshow`](skills/photo-slideshow/SKILL.md) | 0.1.0 | สไลด์โชว์จากภาพถ่าย |
| [`audiogram`](skills/audiogram/SKILL.md) | 0.1.0 | แปลงเสียง/พอดแคสต์เป็นวิดีโอ waveform |
| [`talking-head`](skills/talking-head/SKILL.md) | 0.1.1 | สร้างวิดีโอคนพูดด้วย AI จากภาพและเสียงที่ได้รับอนุญาต |
| [`talking-head-b-roll`](skills/talking-head-b-roll/SKILL.md) | — | เพิ่มกราฟิก b-roll ให้วิดีโอคนพูด |

#### Motion: กราฟิกและเอฟเฟกต์ — 17 ชุด

| Skill | เวอร์ชัน | หน้าที่ |
|---|---|---|
| [`caption-animation`](skills/caption-animation/SKILL.md) | 0.1.0 | แคปชันเคลื่อนไหว/คาราโอเกะรายคำ |
| [`kinetic-typography`](skills/kinetic-typography/SKILL.md) | 0.1.0 | ตัวหนังสือเคลื่อนไหว |
| [`lower-thirds`](skills/lower-thirds/SKILL.md) | — | แถบชื่อและ overlay พื้นหลังโปร่งใส |
| [`logo-animation`](skills/logo-animation/SKILL.md) | 0.1.0 | แอนิเมชันโลโก้ |
| [`text-message-animation`](skills/text-message-animation/SKILL.md) | 0.1.0 | จำลองบทสนทนาแชต |
| [`chart-animation`](skills/chart-animation/SKILL.md) | 0.1.0 | กราฟเคลื่อนไหวและ bar chart race |
| [`diagram-animation`](skills/diagram-animation/SKILL.md) | 0.1.0 | แผนภาพ/flowchart เคลื่อนไหว |
| [`animated-infographic`](skills/animated-infographic/SKILL.md) | 0.1.0 | อินโฟกราฟิกเคลื่อนไหว |
| [`map-animation`](skills/map-animation/SKILL.md) | 0.1.0 | แผนที่และเส้นทางเคลื่อนไหว |
| [`whiteboard-animation`](skills/whiteboard-animation/SKILL.md) | 0.1.0 | วาดกระดานไวท์บอร์ด |
| [`isometric-animation`](skills/isometric-animation/SKILL.md) | 0.1.0 | ฉาก isometric 2.5D |
| [`ascii-animation`](skills/ascii-animation/SKILL.md) | 0.1.0 | แอนิเมชัน ASCII |
| [`generative-illustration`](skills/generative-illustration/SKILL.md) | 0.1.0 | ภาพประกอบเคลื่อนไหวจากโค้ด |
| [`motion-background`](skills/motion-background/SKILL.md) | 0.1.0 | พื้นหลังเคลื่อนไหว |
| [`particle-system`](skills/particle-system/SKILL.md) | 0.1.0 | อนุภาค เช่น หิมะ ควัน confetti |
| [`glassmorphism`](skills/glassmorphism/SKILL.md) | 0.1.0 | เอฟเฟกต์กระจกฝ้า |
| [`shader-glsl`](skills/shader-glsl/SKILL.md) | 0.1.0 | เขียน GLSL shader |

#### Motion: เครื่องมือและเว็บ — 11 ชุด

| Skill | เวอร์ชัน | หน้าที่ |
|---|---|---|
| [`after-effects`](skills/after-effects/SKILL.md) | 0.1.0 | Adobe After Effects และ expression |
| [`remotion-video`](skills/remotion-video/SKILL.md) | 0.1.0 | สร้างวิดีโอด้วย Remotion (React) |
| [`manim`](skills/manim/SKILL.md) | 0.1.0 | แอนิเมชันคณิตศาสตร์ด้วย Manim |
| [`javascript-animation`](skills/javascript-animation/SKILL.md) | 0.4.1 | วาดทุกเฟรมด้วย JavaScript |
| [`lottie-animation`](skills/lottie-animation/SKILL.md) | 0.1.0 | ใช้งานไฟล์ Lottie |
| [`svg-animation`](skills/svg-animation/SKILL.md) | 0.1.0 | แอนิเมชัน SVG และลากเส้น |
| [`gsap-web`](skills/gsap-web/SKILL.md) | 0.1.0 | GSAP และ ScrollTrigger บนเว็บ |
| [`micro-interaction`](skills/micro-interaction/SKILL.md) | 0.1.0 | hover, ปุ่ม, toggle และ UI เล็ก ๆ |
| [`page-transition-animation`](skills/page-transition-animation/SKILL.md) | 0.1.0 | transition ระหว่างหน้าเว็บ |
| [`60fps-animation`](skills/60fps-animation/SKILL.md) | 0.1.0 | แก้แอนิเมชันเว็บกระตุกให้ลื่น |
| [`accessible-animation`](skills/accessible-animation/SKILL.md) | 0.1.0 | รองรับ prefers-reduced-motion |

#### Three.js — 13 ชุด

| Skill | เวอร์ชัน | หน้าที่ |
|---|---|---|
| [`threejs-animation`](skills/threejs-animation/SKILL.md) | 0.1.0 | ฉาก 3D/WebGL เคลื่อนไหวบนเว็บ |
| [`threejs-fundamentals`](skills/threejs-fundamentals/SKILL.md) | — | ตั้งฉาก กล้อง renderer และ loop |
| [`threejs-geometry`](skills/threejs-geometry/SKILL.md) | — | สร้างรูปทรงและ instancing |
| [`threejs-materials`](skills/threejs-materials/SKILL.md) | — | เลือกและตั้งค่าวัสดุ |
| [`threejs-textures`](skills/threejs-textures/SKILL.md) | — | texture, UV และ render target |
| [`threejs-lighting`](skills/threejs-lighting/SKILL.md) | — | แสง เงา และ environment |
| [`threejs-loaders`](skills/threejs-loaders/SKILL.md) | — | โหลดโมเดล texture และ HDR |
| [`threejs-asset-pipeline`](skills/threejs-asset-pipeline/SKILL.md) | — | ย่อและตรวจไฟล์ glTF |
| [`threejs-interaction`](skills/threejs-interaction/SKILL.md) | — | คลิก ลาก และควบคุมกล้อง |
| [`threejs-shaders`](skills/threejs-shaders/SKILL.md) | — | shader GLSL และ TSL |
| [`threejs-postprocessing`](skills/threejs-postprocessing/SKILL.md) | — | bloom, DOF และเอฟเฟกต์จอ |
| [`threejs-performance`](skills/threejs-performance/SKILL.md) | — | วัดและเร่งความเร็วฉาก |
| [`threejs-react-three-fiber`](skills/threejs-react-three-fiber/SKILL.md) | — | Three.js ใน React |

#### ทีม ความรู้ และรีลีส — 12 ชุด

| Skill | เวอร์ชัน | หน้าที่ |
|---|---|---|
| [`agent-edite-skills-catalog`](skills/agent-edite-skills-catalog/SKILL.md) | 0.1.6 | สารบัญสกิลและทางเลือกว่างานไหนใช้ตัวไหน |
| [`project-learning`](skills/project-learning/SKILL.md) | 0.3.3 | ค้นบทเรียนก่อนเริ่มและบันทึกหลังจบงาน (/learn) |
| [`new-channel-job-setup`](skills/new-channel-job-setup/SKILL.md) | — | เตรียมงานช่องใหม่/โฟลเดอร์ฟุตเทจใหม่ |
| [`user-feedback-capture`](skills/user-feedback-capture/SKILL.md) | — | บันทึกผลอนุมัติ/แก้ไขของผู้ใช้ลง wiki |
| [`openbot-channel-task`](skills/openbot-channel-task/SKILL.md) | 1.1.2 | รายงานผลงานในห้องทีมตาม role |
| [`agent-skill-repo-release`](skills/agent-skill-repo-release/SKILL.md) | 0.1.1 | ออกเวอร์ชัน tag และ release ของ repo สกิล |
| [`hermes-mcp-setup`](skills/hermes-mcp-setup/SKILL.md) | 0.1.2 | เชื่อม MCP server กับ Hermes |
| [`llm-wiki`](skills/llm-wiki/SKILL.md) | 2.2.2 | สร้างและค้นคลังความรู้ Markdown ที่เชื่อมกัน |
| [`last30days`](skills/last30days/SKILL.md) | 5.1.0 | ค้นว่าคนพูดถึงหัวข้อหนึ่งอย่างไรใน 30 วันล่าสุด |
| [`grill-me`](skills/grill-me/SKILL.md) | — | สัมภาษณ์เจาะลึกเพื่อลับแผนให้คม |
| [`grilling`](skills/grilling/SKILL.md) | — | ซักถามแผน/ไอเดียอย่างหนัก |
| [`reverse-engineer-anything`](skills/reverse-engineer-anything/SKILL.md) | 64 | ส่องการทำงานของแอป เกม หรือเว็บด้วย REA (ใช้คู่กับ MCP `rea`) |

#### Ponytail (ทำน้อยที่สุดที่ใช้ได้จริง) — 6 ชุด

| Skill | เวอร์ชัน | หน้าที่ |
|---|---|---|
| [`ponytail`](skills/ponytail/SKILL.md) | 5.4.0 | โหมดแก้ให้น้อยที่สุดแต่จบงาน |
| [`ponytail-review`](skills/ponytail-review/SKILL.md) | — | รีวิวการแก้ไขโค้ด |
| [`ponytail-audit`](skills/ponytail-audit/SKILL.md) | — | ตรวจคุณภาพทั้ง repo |
| [`ponytail-debt`](skills/ponytail-debt/SKILL.md) | — | รวมรายการทางลัดที่ค้างในโค้ด |
| [`ponytail-gain`](skills/ponytail-gain/SKILL.md) | — | แสดงผลประหยัดที่วัดจาก benchmark |
| [`ponytail-help`](skills/ponytail-help/SKILL.md) | — | คู่มือย่อของ ponytail |

#### Superpowers — 15 ชุด

ชื่อที่ใช้เรียกใน frontmatter ไม่มี prefix `superpowers-`

| Skill | เวอร์ชัน | หน้าที่ |
|---|---|---|
| [`superpowers-using-superpowers`](skills/superpowers-using-superpowers/SKILL.md) | 7.0.0 | วิธีหาและเรียกใช้สกิล |
| [`superpowers-brainstorming`](skills/superpowers-brainstorming/SKILL.md) | 7.0.0 | คุยความต้องการและออกแบบก่อนสร้าง |
| [`superpowers-writing-plans`](skills/superpowers-writing-plans/SKILL.md) | 7.0.0 | เขียนแผนงานหลายขั้น |
| [`superpowers-executing-plans`](skills/superpowers-executing-plans/SKILL.md) | 7.0.0 | ทำตามแผนใน session เดียว |
| [`superpowers-subagent-driven-development`](skills/superpowers-subagent-driven-development/SKILL.md) | 7.0.0 | ทำตามแผนด้วย subagent |
| [`superpowers-dispatching-parallel-agents`](skills/superpowers-dispatching-parallel-agents/SKILL.md) | 7.0.0 | แบ่งงานอิสระให้หลาย agent ทำพร้อมกัน |
| [`superpowers-test-driven-development`](skills/superpowers-test-driven-development/SKILL.md) | 7.0.0 | เขียน test ก่อนโค้ด |
| [`superpowers-systematic-debugging`](skills/superpowers-systematic-debugging/SKILL.md) | 7.0.0 | หาสาเหตุบั๊กเป็นขั้นก่อนแก้ |
| [`superpowers-verification-before-completion`](skills/superpowers-verification-before-completion/SKILL.md) | 7.0.0 | ตรวจหลักฐานก่อนบอกว่าเสร็จ |
| [`superpowers-requesting-code-review`](skills/superpowers-requesting-code-review/SKILL.md) | 7.0.0 | ขอรีวิวโค้ด |
| [`superpowers-receiving-code-review`](skills/superpowers-receiving-code-review/SKILL.md) | 7.0.0 | รับและตรวจสอบข้อเสนอจากรีวิว |
| [`superpowers-using-git-worktrees`](skills/superpowers-using-git-worktrees/SKILL.md) | 7.0.0 | แยกพื้นที่ทำงานด้วย git worktree |
| [`superpowers-finishing-a-development-branch`](skills/superpowers-finishing-a-development-branch/SKILL.md) | 7.0.0 | ปิดงานและรวม branch |
| [`superpowers-writing-skills`](skills/superpowers-writing-skills/SKILL.md) | 7.0.0 | เขียนและทดสอบสกิล |
| [`superpowers-diagnosing-superpowers`](skills/superpowers-diagnosing-superpowers/SKILL.md) | 7.0.0 | หาสาเหตุเมื่อ session superpowers ผิดพลาด |

### ชุดอ้างอิง — 6 ชุด

อยู่ที่ `docs/related-skills/` เป็นเอกสารอ้างอิง ไม่เปิดเป็น skill อัตโนมัติ
สำเนา Superpowers รุ่นเก่า (6.4.2) 7 ชุดถูกลบแล้ว เพราะซ้ำกับชุดที่เปิดใช้ `superpowers-*` รุ่น 7.0.0

| Skill | เวอร์ชัน | หน้าที่ |
|---|---|---|
| [`computer-use`](docs/related-skills/computer-use/SKILL.md) | 2.1.0 | ควบคุมโปรแกรมบนเดสก์ท็อป |
| [`codex`](docs/related-skills/codex/SKILL.md) | 1.0.1 | มอบงานโค้ดให้ OpenAI Codex CLI |
| [`songsee`](docs/related-skills/songsee/SKILL.md) | 1.0.0 | สร้าง spectrogram และวิเคราะห์ลักษณะเสียง |
| [`grounded-citations`](docs/related-skills/grounded-citations/SKILL.md) | 1.2.0 | ตอบโดยอ้างอิงแหล่งที่ตรวจได้ |
| [`blocked-page-recovery`](docs/related-skills/blocked-page-recovery/SKILL.md) | 1.0.0 | จัดการหน้าเว็บที่ดึงไม่ได้ (403/429, paywall) |
| [`systematic-debugging`](docs/related-skills/systematic-debugging/SKILL.md) | 1.1.0 | หาสาเหตุบั๊ก 4 ขั้น |

## โปรไฟล์ช่อง

`docs/channels/` เก็บค่าที่ยืนยันแล้วของแต่ละช่อง: `katy404`, `aomimama`, `armigon`, `hoshi-1489`,
`kael`, `laffy`, `sakuyako-cheris`, `tygarina` — ค่าที่เปลี่ยนรายวัน (ศูนย์กลางอวตาร์, ซูม, crop)
ต้องวัดจากฟุตเทจของวันนั้นใหม่ทุกครั้ง ไม่คัดลอกจากวันก่อน

## เตรียมงานและเกณฑ์ตรวจรับกลาง

ดู [docs/EDIT-WORKFLOW.md](docs/EDIT-WORKFLOW.md): ใช้ `uv run scripts/prepare_edit.py <source-folder> --out-dir scratch/edit-review`
เพื่อสร้าง intake พร้อม probe cache และแบบร่างแผนตัดต่อ จากนั้นใช้ `scripts/edit_workflow.py`
ตรวจ source/record frames และหลักฐานส่งงานตาม house style ทั้งหมดทำงาน offline โดยไม่แก้ Resolve

## Python script สำหรับ Video/GIF style

`scripts/apply_video_style.py` จับค่าคลิปต้นแบบเป็น JSON แล้วใช้กับ video items ที่ระบุ ID
เริ่มจาก dry-run และต้องตรวจ DRP backup ก่อน `--apply` สคริปต์ตรวจ property readback,
เปรียบเทียบ timeline ส่วนที่ต้องคงเดิม, rollback เมื่อผิดพลาด และคืน UI state
คู่มือ: [video-style-script.md](docs/guides/video-style-script.md)

นี่เป็น reference-style fallback **ไม่ใช่การโหลด native Video Preset `vdo`** และไม่เขียน SQL
ตัวอย่างใน `presets/video/approved-gif-style.json` เก็บเฉพาะ property values

## เพิ่ม SFX / BGM / GIF ให้ทุก Timeline (offline + Resolve Python)

**ทำสำเนาก่อน แล้วค่อยย้ายเข้าต้นฉบับ**:

| ขั้น | คำสั่ง |
|---|---|
| ตรวจว่าควรใช้ MCP หรือ script | `python -m scripts.resolve_preflight --need <tool>` |
| สำรวจ timeline/asset แบบอ่านเท่านั้น | `python -m scripts.review_enrichment_readonly` |
| สร้างหลักฐานต่อ timeline (ซับ/เสียง/ภาพตัวอย่าง) | `python -m scripts.build_offline_review --first 1 --last 49` |
| ร่างจุด SFX/GIF + หน้าให้คนตรวจ | `python -m scripts.build_offline_asset_draft` |
| จับค่า preset `vdo` แล้วใช้กับ GIF | `python -m scripts.apply_vdo_python --capture-from-clip-id ...` |
| เพิ่มเอฟเฟกต์บนสำเนา (dry-run ก่อน) | `python -m scripts.enrich_timelines_python --all --project-id ...` |
| ย้ายเข้าต้นฉบับแบบทำซ้ำได้ | `python -m scripts.promote_drafts_to_originals --all --project-id ... --apply` |
| ตรวจความผิดปกติทั้งโปรเจกต์ | `python -m scripts.anomaly_sweep` |
| สำรองใหม่แล้วลบ archive เก่า | `python -m scripts.cleanup_backups --confirm` |

ข้อจำกัดที่ต้องรายงานเสมอ: จุดจากซับไม่ใช่จังหวะมุกที่ตรวจรับแล้ว, ระดับเสียงต้องวัดจากไฟล์จริง
(`ffmpeg -af ebur128=peak=true`), และ `vdo` คือการคัดลอกค่าที่จับได้ ไม่ใช่ native named-preset loader

## ใส่ Subtitle และโหลด font preset

อ่าน workflow ที่ `skills/thai-subtitles-resolve/references/srt-insertion-and-presets.md`:
ใช้ SRT item ที่มีอยู่ใน Media Pool, empty Subtitle track และ bare append payload
ตรวจทุกข้อความ/เฟรม และอ่าน track กลับก่อน retry หาก script ล้มหลัง append
ก่อนนำเข้า ตรวจเวลา SRT เทียบเสียงของคลิปเองทุกครั้ง (ทั้ง 16:9 และ 9:16)

ค้นชื่อ preset จริงด้วย `scripts/load_subtitle_preset.py --list` และใช้ dry run;
อย่าแทน `Mitr-Font` ด้วย `Mitr Font` เอง บน Resolve 21.1.0.17 helper อ่าน preset ผ่าน
Python/SQLite workaround (ไม่ใช่ native preset API) และ `--apply` ยังถูกบล็อกก่อนเขียนฐานข้อมูล

ภาพนิ่งจาก `ExportCurrentFrameAsStill` ไม่รวมแทร็กซับ — ตำแหน่งซับต้องตรวจจากไฟล์ render เท่านั้น

## ซิงก์หลายเครื่อง (Multi-PC)

ทุกเครื่องทำงานบน `main` เท่านั้น ก่อนเริ่มงาน: `git fetch origin --prune` แล้ว `git pull --ff-only origin main`
ถ้ามีไฟล์ที่ track ค้างหรือ local นำหน้า ให้ commit/stash ก่อน ห้าม `reset --hard`, `clean` หรือ force
โฟลเดอร์งานในเครื่อง (`backups/`, `work/`, `scripts/scratch/`, `.venv/`) ไม่อยู่ใน git

## ใช้กับ Hermes

Hermes รองรับ project-local skills ใน `skills/` แต่ต้อง trust โปรเจกต์ก่อน จากไดเรกทอรีนี้:

```bash
hermes skills trust
```

แล้วเริ่ม session ใหม่ หากยังไม่ trust สั่ง agent อ่าน SKILL.md ในโปรเจกต์โดยตรงได้
คู่มือ: https://hermes-agent.nousresearch.com/docs/user-guide/features/skills#project-local-skills

## ตรวจความครบของชุดและคลังความรู้ LLM Wiki

```bash
uv run --extra dev python -m pytest -q
# ทางเลือกแบบขนาน (ปรับจำนวน worker ตาม CPU ของเครื่อง เช่นไม่เกินครึ่งหนึ่งของ CPU):
# uv run --extra dev python -m pytest -q -n 4
uv run scripts/sync_readme_skills.py       # อัปเดตเวอร์ชันสกิลใน README
uv run scripts/refresh_skill_manifest.py   # หลังแก้ไฟล์ใน roles/ หรือ docs/
uv run scripts/verify_skill_bundle.py
python skills/llm-wiki/scripts/lint_vault.py wiki
python skills/llm-wiki/scripts/lint_vault.py docs/highlight/wiki
```

จัดการ environment ด้วย `uv` (`pyproject.toml` + `uv.lock`, Python 3.12) แยก optional extras: `media`, `asr`, `dev` (`skills/`, `work/`, `docs/related-skills/` ยังคงรันแบบเดิม)
ผลตรวจล่าสุดอยู่ที่ `docs/validation-report.json` Checksum ตรวจไบต์จริง ยอมรับเฉพาะความต่าง LF/CRLF ของไฟล์ข้อความ

การตรวจนี้ครอบคลุม **ชุด skills และเอกสาร** ไม่ใช่การตัดต่อคลิปให้เสร็จ สถานะงานตัดต่อต้องตรวจจากหลักฐานของงานนั้นและ Resolve จริง

## ขอบเขต

ต้องใช้ backend `davinci-resolve-mcp` ที่มีอยู่ หรือ scripting bridge ที่ตรวจการเชื่อมต่อจริงก่อนลงมือ
ไม่ได้รวม `release-check` ของ MCP server, implementation ของ YouTube downloader/Canva (มีเฉพาะคู่มือสกิล),
source footage, SRT ของคลิป, render หรือ Project.db

# เครื่องมือวิดีโอเสริม (ติดตั้ง 2026-12-04)

ชุดเครื่องมือที่ทีมติดตั้งบนเครื่องตัดต่อเพื่อใช้คู่กับ Resolve ส่วนที่เป็นสกิลถูก vendor ไว้ใน `skills/` และบันทึกแหล่งที่มาใน `skills-lock.json` ส่วนที่เป็นแอปหรือเครื่องมือ CLI ไม่ได้เก็บใน repo นี้

## สกิลใน `skills/`

| ชุด | แหล่งที่มา | สกิล | หมายเหตุ |
|---|---|---|---|
| FFmpeg Skill | `kajisho5/ffmpeg-skill` | `ffmpeg-skill` | ตัด/ซับ/LUFS/9:16 ด้วย FFmpeg ในเครื่อง ไม่ใช้ API key |
| Claude Shorts | `AgriciDaniel/claude-shorts` | `shorts` | คลิปยาว → shorts แนวตั้ง, Remotion captions ต้อง `npm install` ใน `skills/shorts/remotion` ก่อนใช้ upstream แนะนำ WSL บน Windows |
| Motion Skills (iart.ai) | `iart-ai/*-skills` 19 แพ็ก | 56 สกิล | ดู `skills-lock.json` (`source` ขึ้นต้นด้วย `iart-ai/`) |
| Three.js Skills | `CloudAI-X/threejs-skills` | `threejs-*` 12 สกิล | `threejs-animation` ชื่อชนกับแพ็ก `iart-ai/webgl-animation-skills` ตัวที่อยู่ใน repo คือของ iart |
| HyperFrames | `heygen-com/hyperframes` | อัปเดต `hyperframes`, `hyperframes-cli`, `hyperframes-registry`, `media-use` และเพิ่ม `figma`, `remotion-to-hyperframes`, `reverse-any-video`, `slideshow`, `style-sampling` | upstream ยุบสกิลเก่า (`hyperframes-animation`, `-core`, `-creative`, `-keyframes`, `general-video`) แล้ว แต่ repo ยังเก็บสำเนาเดิมไว้ |

`product-demo-video` (iart-ai/ecommerce-video-skills) มี frontmatter ที่ YAML parse ไม่ผ่านใน upstream จึงแก้ `description` เป็น block scalar ในสำเนาของเรา

ไม่ได้ vendor ไฟล์ภาพ/วิดีโอ, `node_modules` และ `package-lock.json` ใบอนุญาต upstream อยู่ใน `docs/upstream-licenses/`

## เครื่องมือนอก repo

| เครื่องมือ | ที่อยู่/วิธีใช้ |
|---|---|
| ReelMimic (`edenfunf/reelmimic`) | เว็บแอป ติดตั้งที่ `C:\Users\warit\OpenBot\Shared\tools\reelmimic` เปิดด้วย `start-py313.bat` (บังคับ Python 3.13 เพราะ `python` ของเครื่องเป็น 3.14 ที่ไม่มีแพ็กเกจ) แล้วเข้า http://localhost:4318 |
| yt-dlp | `py -3.13 -m pip install -U yt-dlp` (2026.11.23) ใช้กับคลิปที่มีสิทธิ์เท่านั้น |
| Whisper (`openai-whisper`) | ติดตั้งใน Python 3.13 (20250625), ใช้ `py -3.13` |
| Awesome Claude Video Skills | รายการอ้างอิง clone ไว้ที่ `C:\Users\warit\OpenBot\Shared\tools\awesome-claude-video-skills` |

สำเนาที่เครื่องโหลดจริงอยู่ที่ `~\.agents\skills` (ติดตั้งด้วย `npx skills add <repo> -g -y -s '*'`) ส่วน `ffmpeg-skill` เป็น OpenBot local skill ที่ติดตั้งให้ทั้ง 5 เอเจนต์

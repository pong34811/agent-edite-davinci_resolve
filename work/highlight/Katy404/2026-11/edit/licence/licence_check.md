# ตรวจที่มาและลิขสิทธิ์ไฟล์ประกอบ — KT404 Highlights 2026-11

ตรวจจากไฟล์ที่ใช้จริงใน `edit/enrich_plan.json`: SFX 314 ครั้ง (12 ไฟล์), GIF 92 ครั้ง (11 ไฟล์), BGM 56 ครั้ง (6 ไฟล์)

**ขอบเขต**: ไม่ใช้ Resolve, ไม่ดาวน์โหลด, ไม่ลบ/ย้ายไฟล์. ตรวจโฟลเดอร์ `G:/My Drive/Projects/2.1_sfx`, `3.gif`, `1.1 bgm`.

## สรุป
- **ไม่มีไฟล์ readme/licence ใด ๆ ในทั้งสามโฟลเดอร์** (os.scandir: 2.1_sfx 1750 ไฟล์, 3.gif 165 ไฟล์, 1.1 bgm 30 รายการ = WAV 28 + README + catalog)
- **BGM**: `README.md` + `bgm_catalog.json` ระบุที่มาเป็นวิดีโอชุด 【royalty free BGM】…｜cute background music ของช่อง **pepper mind(n.)** — ใช้ฟรีได้ แต่ **ต้องใส่เครดิต** (คำอธิบายช่องระบุว่าไม่ใส่เครดิตอาจถูกแจ้งลิขสิทธิ์; ลิขสิทธิ์เป็นของ @ppmindnmusic)
- **SFX / GIF: ไม่มีหลักฐานที่มาเลย** → ไม่ชัดทั้งหมด; บางไฟล์มีต้นกำเนิดจากสื่อภายนอก (เสี่ยง Content ID)
- สกิลโปรเจกต์ (`resolve-video-enrichment/references/asset-library-and-cues.md`) เดิมระบุไว้แล้วว่า catalog ไม่ได้ระบุลิขสิทธิ์ ให้รายงานเป็น licence-unverified

## ตารางตรวจ (ไฟล์ | ใช้กี่ครั้ง | ที่มา | หลักฐาน | สถานะ)

### BGM — `G:/My Drive/Projects/1.1 bgm`

| ไฟล์ | ใช้กี่ครั้ง | ที่มา | หลักฐาน (path/URL) | สถานะ |
|---|---|---|---|---|
| `bgm_chill_lounge_mocktale.wav` | 20 | วิดีโอชุด royalty-free BGM ของ pepper mind(n.) | `1.1 bgm/README.md`, `1.1 bgm/bgm_catalog.json` (original_name = ＂Mocktale 🍸＂) | **ใช้ได้ ถ้าใส่เครดิต** |
| `bgm_cute_cheerful_blossom_day.wav` | 12 | วิดีโอชุด royalty-free BGM ของ pepper mind(n.) | `1.1 bgm/README.md`, `1.1 bgm/bgm_catalog.json` (original_name = ＂Blossom Day 💐＂) | **ใช้ได้ ถ้าใส่เครดิต** |
| `bgm_cute_adventure_melody_island.wav` | 8 | วิดีโอชุด royalty-free BGM ของ pepper mind(n.) | `1.1 bgm/README.md`, `1.1 bgm/bgm_catalog.json` (original_name = ＂Melody Island 🏝️＂); ค้นเว็บพบ URL https://youtu.be/OcSH9sf5Ox4 | **ใช้ได้ ถ้าใส่เครดิต** |
| `bgm_8bit_retro_game_press_start.wav` | 8 | วิดีโอชุด royalty-free BGM ของ pepper mind(n.) | `1.1 bgm/README.md`, `1.1 bgm/bgm_catalog.json` (original_name = ＂Press Start 👾＂) | **ใช้ได้ ถ้าใส่เครดิต** |
| `bgm_chill_acoustic_guitar.wav` | 4 | วิดีโอชุด royalty-free BGM ของ pepper mind(n.) | `1.1 bgm/README.md`, `1.1 bgm/bgm_catalog.json` (original_name = [no copyright music] -.mp3) | **ไม่ชัด** (อ้าง no-copyright ในชื่อเท่านั้น ไม่มี URL/ลิขสิทธิ์) |
| `bgm_cute_sparkling_marble_soda.wav` | 4 | วิดีโอชุด royalty-free BGM ของ pepper mind(n.) | `1.1 bgm/README.md`, `1.1 bgm/bgm_catalog.json` (original_name = ＂Marble Soda 🥤＂) | **ใช้ได้ ถ้าใส่เครดิต** |

### SFX — `G:/My Drive/Projects/2.1_sfx`

| ไฟล์ | ใช้กี่ครั้ง | ที่มา | หลักฐาน (path/URL) | สถานะ |
|---|---|---|---|---|
| `bubble poping.mp3` | 78 | ไม่ทราบ (ไม่มี readme/licence; metadata encoder Lavf เท่านั้น) | ไฟล์ `2.1_sfx/bubble poping.mp3`; ไม่มี tag ที่บอกที่มา | **ไม่ชัด** (เสี่ยงต่ำ — เสียงทั่วไปจดจำไม่ได้) |
| `Balloon pop.mp3` | 75 | ไม่ทราบ (ไม่มี readme/licence; metadata encoder Lavf เท่านั้น) | ไฟล์ `2.1_sfx/Balloon pop.mp3`; ไม่มี tag ที่บอกที่มา | **ไม่ชัด** (เสี่ยงต่ำ — เสียงทั่วไปจดจำไม่ได้) |
| `confetti pop sound.mp3` | 62 | ไม่ทราบ (ไม่มี readme/licence; metadata encoder Lavf เท่านั้น) | ไฟล์ `2.1_sfx/confetti pop sound.mp3`; ไม่มี tag ที่บอกที่มา | **ไม่ชัด** (เสี่ยงต่ำ — เสียงทั่วไปจดจำไม่ได้) |
| `asian meme huh_.mp3` | 35 | เสียงมีม/แอนิเมะ | ID3 title=Huh sound effect / artist=Sound Effects; ปรากฏในรายการรวมมีม SFX (Speed711) ช่วง 8:04 | **ไม่ชัด** (เสี่ยง Content ID) |
| `_RUN_ vine effect sound.mp3` | 22 | เสียงมีมจาก Vine | ไม่มี metadata; ชื่อระบุ vine | **ไม่ชัด** (เสี่ยง Content ID) |
| `bonk doge.mp3` | 13 | มีม Doge/Cheems — เสียง bonk | Know Your Meme: เสียงนี้ใช้ใน SpongeBob ตอน Rock-a-Bye Bivalve | **เสี่ยง Content ID** (ทริปป์จากสื่อลิขสิทธิ์) |
| `correct (ding).mp3` | 11 | ไม่ทราบ (ไม่มี readme/licence; metadata encoder Lavf เท่านั้น) | ไฟล์ `2.1_sfx/correct (ding).mp3`; ไม่มี tag ที่บอกที่มา | **ไม่ชัด** (เสี่ยงต่ำ — เสียงทั่วไปจดจำไม่ได้) |
| `Bruh meme.mp3` | 6 | เสียงมีม Bruh | ไม่มี metadata | **ไม่ชัด** (เสี่ยง Content ID) |
| `Anime Wow.mp3` | 6 | เสียงแอนิเมะ wow | ไม่มี metadata | **ไม่ชัด** (เสี่ยง Content ID) |
| `BOING . MP3.mp3` | 3 | ไม่ทราบ (ไม่มี readme/licence; metadata encoder Lavf เท่านั้น) | ไฟล์ `2.1_sfx/BOING . MP3.mp3`; ไม่มี tag ที่บอกที่มา | **ไม่ชัด** (เสี่ยงต่ำ — เสียงทั่วไปจดจำไม่ได้) |
| `Cat laughing at you.mp3` | 2 | ไม่ทราบ (ไม่มี readme/licence; metadata encoder Lavf เท่านั้น) | ไฟล์ `2.1_sfx/Cat laughing at you.mp3`; ไม่มี tag ที่บอกที่มา | **ไม่ชัด** (เสี่ยงต่ำ — เสียงทั่วไปจดจำไม่ได้) |
| `Crowd Laughter (short).mp3` | 1 | ไม่ทราบ (ไม่มี readme/licence; metadata encoder Lavf เท่านั้น) | ไฟล์ `2.1_sfx/Crowd Laughter (short).mp3`; ไม่มี tag ที่บอกที่มา | **ไม่ชัด** (เสี่ยงต่ำ — เสียงทั่วไปจดจำไม่ได้) |

### Reaction GIF — `G:/My Drive/Projects/3.gif`

| ไฟล์ | ใช้กี่ครั้ง | ที่มา | หลักฐาน (path/URL) | สถานะ |
|---|---|---|---|---|
| `Reaction - Suspicious Tea Sip.gif` | 31 | ไม่ทราบ (ไม่มี readme/licence ในโฟลเดอร์) | ไฟล์ `3.gif/Reaction - Suspicious Tea Sip.gif` | **ไม่ชัด** (GIF ไม่มีเสียง จึงไม่ถูก Content ID ฝั่งเสียง) |
| `Reaction - Curious Peek.gif` | 28 | ไม่ทราบ (ไม่มี readme/licence ในโฟลเดอร์) | ไฟล์ `3.gif/Reaction - Curious Peek.gif` | **ไม่ชัด** (GIF ไม่มีเสียง จึงไม่ถูก Content ID ฝั่งเสียง) |
| `Cute - Happy Cat.gif` | 9 | ไม่ทราบ (ไม่มี readme/licence ในโฟลเดอร์) | ไฟล์ `3.gif/Cute - Happy Cat.gif` | **ไม่ชัด** (GIF ไม่มีเสียง จึงไม่ถูก Content ID ฝั่งเสียง) |
| `Anime - Shocked Reaction.gif` | 9 | ภาพแอนิเมะ (ลิขสิทธิ์อนิเมะ) | ไฟล์ `3.gif/Anime - Shocked Reaction.gif` | **ไม่ชัด** (เสี่ยงทางภาพ/ลิขสิทธิ์) |
| `Reaction - Crying Anime Boy.gif` | 4 | ภาพแอนิเมะ (ลิขสิทธิ์อนิเมะ) | ไฟล์ `3.gif/Reaction - Crying Anime Boy.gif` | **ไม่ชัด** (เสี่ยงทางภาพ/ลิขสิทธิ์) |
| `Anime - Thumbs Up.gif` | 3 | ภาพแอนิเมะ (ลิขสิทธิ์อนิเมะ) | ไฟล์ `3.gif/Anime - Thumbs Up.gif` | **ไม่ชัด** (เสี่ยงทางภาพ/ลิขสิทธิ์) |
| `Reaction - No Head Shake.gif` | 2 | ไม่ทราบ (ไม่มี readme/licence ในโฟลเดอร์) | ไฟล์ `3.gif/Reaction - No Head Shake.gif` | **ไม่ชัด** (GIF ไม่มีเสียง จึงไม่ถูก Content ID ฝั่งเสียง) |
| `Reaction - Surprised Cat Face.gif` | 2 | ไม่ทราบ (ไม่มี readme/licence ในโฟลเดอร์) | ไฟล์ `3.gif/Reaction - Surprised Cat Face.gif` | **ไม่ชัด** (GIF ไม่มีเสียง จึงไม่ถูก Content ID ฝั่งเสียง) |
| `Reaction - Thumbs Up Yeah.gif` | 2 | ไม่ทราบ (ไม่มี readme/licence ในโฟลเดอร์) | ไฟล์ `3.gif/Reaction - Thumbs Up Yeah.gif` | **ไม่ชัด** (GIF ไม่มีเสียง จึงไม่ถูก Content ID ฝั่งเสียง) |
| `Reaction - Spit Take Shock.gif` | 1 | ไม่ทราบ (ไม่มี readme/licence ในโฟลเดอร์) | ไฟล์ `3.gif/Reaction - Spit Take Shock.gif` | **ไม่ชัด** (GIF ไม่มีเสียง จึงไม่ถูก Content ID ฝั่งเสียง) |
| `Reaction - Angry Penguin.gif` | 1 | ไม่ทราบ (ไม่มี readme/licence ในโฟลเดอร์) | ไฟล์ `3.gif/Reaction - Angry Penguin.gif` | **ไม่ชัด** (GIF ไม่มีเสียง จึงไม่ถูก Content ID ฝั่งเสียง) |

## เพลง `bgm_cute_adventure_melody_island.wav` (ตรวจเป็นพิเศษ)
- **ที่มา**: ช่อง **pepper mind(n.)** — ค้นเว็บพบ URL https://youtu.be/OcSH9sf5Ox4 (บรรยายของผู้ใช้รายอื่นที่ใช้เพลงนี้); `bgm_catalog.json` ระบุ original_name = 【royalty free BGM】＂Melody Island 🏝️＂ ｜ cute background music.mp4
- **เงื่อนไขใช้งาน** (จากคำอธิบายวิดีโอของช่องเดียวกัน): ใช้เป็น BGM ในวิดีโอ/ไลฟ์สดได้ฟรี แต่ **ต้องใส่เครดิตในคำอธิบายหรือในวิดีโอ**; ไม่ใส่ถือเสี่ยงถูกแจ้งลิขสิทธิ์; ลิขสิทธิ์เป็นของ @ppmindnmusic
- **ใช้ใน**: 8 คลิป — v01-01, v01-02, v01-03, v01-04, v12-01, v12-02, v12-03, v12-04
- **ข้อสังเกต**: ไม่ได้เปิดหน้า YouTube โดยตรง (งานนี้ห้ามดาวน์โหลด) จึงยังไม่ยืนยันข้อความเงื่อนไขของวิดีโออันนี้ 100%

## รายการไฟล์เสี่ยง + ทดแทนที่มีในโฟลเดอร์เดียวกัน

**SFX** (`2.1_sfx/`)
| ไฟล์เสี่ยง | ทดแทนที่มีอยู่แล้ว |
|---|---|
| `bonk doge.mp3` | `Cartoon boing sfx.mp3`, `Jump(boing).mp3`, `Boing Boing.mp3` (เสียงการ์ตูนทั่วไป) |
| `asian meme huh_.mp3` | `Pop Sound Effect.mp3`, `Pop SFX.mp3` (เสียงทั่วไป) — เลี่ยง `Huh Cat.mp3`/`HUH_ Cat meme.mp3` เพราะยังเป็นเสียงมีม |
| `_RUN_ vine effect sound.mp3` | `Cartoon run take off.mp3`, `Popular Riser.mp3` |
| `Bruh meme.mp3` | `Wrong lie incorrect buzzer.mp3`, `oh no no no laugh.mp3` |
| `Anime Wow.mp3` | `idea (ding sound effect).mp3`, `DING! CLICK.mp3` (เสียงทั่วไป) |

**GIF** (`3.gif/`) — ใช้ชุดแมว/กระต่าย/คาปิบาราภายในโฟลเดอร์เดียวกันแทนแอนิเมะ/บุคคลจริง
| ไฟล์เสี่ยง | ทดแทนที่มีอยู่แล้ว |
|---|---|
| `Anime - Shocked Reaction.gif` | `ตกใจ - shocked-cat.gif`, `ตกใจ - cat-startled.gif` |
| `Reaction - Crying Anime Boy.gif` | `เศร้า - cute-teary.gif`, `เศร้า - sad-cat.gif` |
| `Reaction - Suspicious Tea Sip.gif` | `คิดหนัก - emm-thinking.gif`, `งง - confused-cat.gif` |
| `Reaction - Curious Peek.gif` | `งง - animal-kitty.gif`, `ทักทาย - kitten-kitty.gif` |
| `Cute - Happy Cat.gif`, `Reaction - Surprised Cat Face.gif`, `Reaction - Thumbs Up Yeah.gif`, `Reaction - No Head Shake.gif`, `Reaction - Spit Take Shock.gif`, `Reaction - Angry Penguin.gif` | ชุด prefix ไทยในโฟลเดอร์เดียวกัน เช่น `ดีใจ - happy-cat-day.gif`, `ขำ - lol-laugh.gif`, `ปฏิเสธ - thumbs-down-cat.gif`, `โกรธ - angry-cat.gif` |

> หมายเหตุ: ไฟล์ทดแทนทุกตัว **ยังไม่มีหลักฐานลิขสิทธิ์** เช่นกัน ข้อดีคือไม่ใช่เสียง/ภาพที่จดจำได้และมีที่มาจากสื่อต้นนอก

## สิ่งที่ตรวจไม่ได้
- ไม่เปิดหน้า YouTube/เว็บต้นทางโดยตรง (งานนี้ห้ามดาวน์โหลด) → เงื่อนไข pepper mind(n.) ยืนยันจากคำอธิบายวิดีโอตัวอื่นในช่องเดียวกัน + URL ที่ค้นเจอ
- ตรวจเฉพาะไฟล์ที่ enrich_plan ใช้จริง (12 SFX / 11 GIF / 6 BGM); ไม่ได้ตรวจ ~1.7k ไฟล์ที่เหลือใน 2.1_sfx
- ไม่ได้ตรวจเนื้อหาภาพ/เสียงจริงว่าตรงกับที่อ้างไหม

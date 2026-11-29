# QC ตำแหน่งภาพประกอบ (GIF overlay) — แก้ให้ตรง preset `vdo` (กลางจอแนวนอน)

วันที่ 2026-11-24 · ผู้ทำ: opencode (render-qc / backup editor) · โปรเจกต์ `KT404 Highlights 2026-11`

## ปัญหาที่ตรวจพบ
- ภาพแนบของผู้ใช้: GIF "Reaction - Suspicious Tea Sip" อยู่**มุมซ้ายบน**ของคลิปแนวนอน ไม่ตรง preset `vdo`
- อ่านค่าจริงจาก Resolve ก่อนแก้: GIF ทุกจุดอยู่ที่ Pan ≈ −710 ถึง −2632, Tilt ≈ 350, Zoom ≈ 0.2778/0.2188 (ไม่ใช่ค่ากลางจอ)
- QC เดิม (`edit/stills_qc.md`, `analyze_stills.py`) ค้นหา GIF เฉพาะมุมซ้ายบน และตรวจเฉพาะ `gifs[0]` จึงใช้รับรองตำแหน่งกลางจอไม่ได้

## ค่าที่ใช้ (preset `vdo` จาก `scripts/video_presets.json`)
`Pan=0.0`, `Tilt=32.28386473655701`, `ZoomX=ZoomY=0.42` (ZoomGang), transform อื่นเป็นค่าเริ่มต้น, `Opacity=100`, `CompositeMode=0`
- หมายเหตุ: Tilt 32.28 ไม่ใช่ 0 — เป็นค่าที่ผู้ใช้ load preset `vdo` ไว้จริง (เลย-centre ลงมาประมาณ 30 px) ห้ามเดาเป็น 0 และห้ามใช้ preset `short`

## สิ่งที่ทำ
1. สำรองโปรเจกต์ก่อนแก้: `backups/kt404_hl_2026-11_pre_gif_center_20261124_141016.drp` (1,885,769 ไบต์, ตรวจ zip แล้ว)
2. เขียนค่าตรง preset ลง **เฉพาะ timeline item ที่เป็นไฟล์ .gif** บนทุก track ของทั้ง 56 timeline (ไม่แตะซับ/เสียง/ภาพต้นฉบับ/ช่วงเวลา/ชื่อ)
3. อ่านกลับทุก item: **92/92 ตรง preset**, ไม่มี write failure และไม่มี readback mismatch; `SaveProject()` สำเร็จ
4. รายละเอียดแบบเครื่องอ่านได้: `edit/gif_center_fix.json`
   - GIF ทั้งหมด 92 จุด · เปลี่ยนโดยรอบนี้ 46 จุด · อีก 46 จุดอ่านแล้วตรง preset อยู่ก่อนแล้ว (อาจจากงานที่ทำพร้อมกัน) ·  verify 92/92

## ตรวจภาพจริง (ExportCurrentFrameAsStill หลังแก้)
- `ลักกี้ออก รวยแล้ว!-Arpiel Online-vdo` @ frame 996 — GIF "Suspicious Tea Sip" อยู่**กลางจอ**แล้ว (ก่อนหน้าอยู่มุมซ้ายบน ตาม [ภาพแนบเดิม])
- `อัญเชิญบอสวิเทอร์ 3 ตัว ไม่ไหวแล้ว-Minecraft-vdo` @ frame 4937 / 5483 — GIF อยู่กลางจอทั้ง 2 จุด
- ภาพเปรียบเทียบก่อนแก้: `edit/stills/v14-03_gif.jpg` (GIF อยู่ซ้ายบน)

## ข้อควรระวัง / ข้อจำกัด
- อ่าน `GetIsTrackEnabled` บน timeline ที่ไม่ active จะได้ `False` เสมอ (API quirk) เมื่อ activate จริงได้ `True` — ไม่ได้มี track ไหนถูกปิด
- รอบนี้ตรวจเฉพาะ **ตำแหน่ง/transform** ตามที่ผู้ใช้ขอ ไม่ได้ตัดสินเนื้อหาภาพ, ลิขสิทธิ์ GIF, หรือความเหมาะสมกับซับ/เหตุการณ์เกม
- ยังไม่ render วิดีโอจริง ยังไม่ commit และยังไม่อัปโหลด
- การเขียนใช้ค่าจาก preset ที่บันทึกในไฟล์ ไม่ได้อ่าน "Video Preset" จาก User.db โดยตรง (Resolve 21.1 ไม่มี API load named preset) — แต่ค่านี้มาจากการ capture คลิปที่ผู้ใช้ load preset `vdo` ไว้จริง

# ตรวจภาษาไทยและการแบ่งคำ SRT — 24 พฤศจิกายน 2026

ตรวจไฟล์ครบ 56 คลิป แก้ไฟล์ subs_final 11 ไฟล์ รวม 16 ช่วง จาก 3,294 เป็น 3,298 cue โดยเพิ่มเฉพาะขอบเขตการแบ่งคำและเว้นวรรค ไม่เติมหรือลบเนื้อความเดิมเมื่อไม่นับช่องว่าง

## สิ่งที่แก้

- v01-01 58.016–59.841 วินาที: YamadaYamada-c / han → Yamada / Yamada-chan
- v01-04 50.073–51.894 วินาที: ThankyouThanky / ouงั้นแสดงว่า → Thank you / Thank you / งั้นแสดงว่า
- v03-01 60.696–64.864 วินาที: Iseetheworlddi / fferentlybecau / sethecreatorga / veme, → I see the world / differently / because the / creator gave me,
- v03-01 64.897–67.712 วินาที: andmealone / ,aneyeforbeauty → and me alone, / an eye for beauty
- v03-01 68.130–70.211 วินาที: Anenemyhasbeen / defeated → An enemy has / been defeated
- v03-01 78.775–81.511 วินาที: Myfather / 'sdemisestills / addensme. → My father's / demise still / saddens me.
- v03-01 82.368–86.435 วินาที: Icouldhavemade / hisbodyastunni / ngworkofart → I could have / made his body / a stunning / work of art
- v04-04 13.007–15.007 วินาที: Congratulation / s → Congratulations
- v05-01 20.302–22.264 วินาที: KOFKingofFight / erKingof → KOF King of / Fighter King of
- v05-01 51.933–54.618 วินาที: อ่อDon / 'tStayin27อ๋อ → อ่อDon't / Stay in 27 อ๋อ
- v06-01 29.893–32.491 วินาที: AirComboAirCom / boเออๆ → Air Combo / Air Combo เออๆ
- v06-02 51.459–54.316 วินาที: เอ้าเอ้าเอ้าเอ / ้าโอเคเสร็จไป → เอ้าเอ้า / เอ้าเอ้า / โอเคเสร็จไป
- v07-01 24.402–28.273 วินาที: SupportFirstPe / akBigBankAirli / neเคบอกเลย → Support First / Peak Big Bank / Airline / เคบอกเลย
- v07-03 70.953–72.153 วินาที: SylasSylasSyla / s → Sylas Sylas / Sylas
- v08-03 17.335–19.697 วินาที: RankPatchRankR / ankPatchใช่ไหม → Rank Patch / Rank Rank Patch / ใช่ไหม
- v10-04 95.542–97.069 วินาที: สละชีพเพื่อชาต / ิ → สละชีพ / เพื่อชาติ

## ผลตรวจไฟล์จริงหลังแก้

- Lint ผ่าน 56/56 ไม่มี cue ทับกันหรือเวลาติดลบ
- เนื้อความเรียงต่อกันตรง subs_v5 เดิมครบ 56/56 เมื่อไม่นับช่องว่าง ไม่ได้เพิ่มคำถอดเสียงใหม่
- อีก 45 ไฟล์ตรง subs_v5 แบบข้อความทั้งไฟล์; subs_v5 ไม่ถูกเขียน
- สำรองต้นฉบับ 11 ไฟล์ไว้ใน before/ และมีสำเนาผลแก้ *.after.srt
- Congratulations คงเต็มคำ 15 ตัวละติน จงใจเกินเกณฑ์รวม 14 หนึ่งตัวเพื่อไม่หั่นชื่อ/คำภาษาอังกฤษ ถือ 1.5 วินาที; caption_lint นับเฉพาะตัวไทยจึงผ่าน

## ข้อจำกัดและจุดรอฟัง

- ไม่ได้ฟังเสียงยืนยันทุกคำ และไม่ได้เขียน Resolve รอบนี้
- แบ่งเวลาใหม่เฉพาะ 16 ช่วงภายในขอบเดิม ตามสัดส่วนข้อความ จึงยังเป็นเวลาประมาณ ไม่ใช่ word alignment และไม่ควรอ้างว่าตรงเสียงทุกเฟรม
- v02-04 9.749–10.249 วินาที: TheoyêuPhụngđi (ต้นทาง Descript: ต้องฟังว่าเป็นเสียงเกม ภาษาจริง หรือคำหลอน)
- v10-02 18.037–19.098 วินาที: Nãoéumaondademar,claro ยังอยู่ ต้องฟัง ไม่เปลี่ยนเป็นคำไทยโดยเดา
- v05-03 98.629 วินาที: Stunมอนให้อึ้ ต้นทางต้องฟังยืนยันคำท้าย
- v05-02 cue เดิม 62: ไปสักสิบคน ช่วง 52.737–52.767 วินาที ขอบ transcript เองยาวเพียง .010 วินาที จึงยังไม่ลบทิ้งหรือย้ายไปก่อนเสียง
- v01-02 cue เดิม 163: ไหน ช่วง 168.709–168.817 วินาที ต้องฟังปลายคลิปก่อนตัดสินใจ ไม่ลบคำพูดเพื่อแก้ซับกระพริบ
- 21 cue ที่ตัวสร้างตัดทิ้งใน 18 คลิป: ดู sub_v5_final_qc.md และ qc_text_coverage.json แยกจาก 20 cue ที่ตัวเทียบรายงาน; อาจซ้อนกัน ห้ามบวกจำนวนเป็นจำนวนคำผิด
- คะแนนเทียบ SRT กับ Descript ที่ใช้สร้าง SRT เป็นเพียงการตรวจความสอดคล้อง ไม่ใช่การฟังยืนยันความถูกต้อง

## ส่งต่อ

ผู้ใส่ซับควรใช้ subs_final เฉพาะ 11 ไฟล์ใน changes.json แล้วตรวจข้อความและเวลาอ่านกลับจาก Resolve; ห้ามใช้เลขลำดับ timeline จับคู่ ให้ใช้ชื่อ/candidate_timeline_map.json

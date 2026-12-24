"""Clean up backup timelines and rename main focus timelines to proper Thai titles.

Authorised explicitly by user: "อัปเดต Timelineหลัก เเละ ลบ Timeline สำรองทั้งหมด"
That was one finished job (tygarina_2026-09-30_Climbing). Default is a dry run; --apply needs --backup-dir.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.backup_drp import export_verified
from scripts.resolve_common import require_resolve

TARGET_MAP = [
    ("01_แกลงเพอนตงแตจดสตารท_Climbing-vdo", "แกล้งเพื่อนตั้งแต่จุดสตาร์ท_Climbing-vdo"),
    ("02_เชอกตงเปรยะหอยตองแตงกลางสายหมอก_Climbing-vdo", "เชือกตึงเปรี๊ยะห้อยต่องแต่งกลางสายหมอก_Climbing-vdo"),
    ("03_เหลอสองชวตเกาะหนาผาไว_Climbing-vdo", "เหลือสองชีวิตเกาะหน้าผาไว้_Climbing-vdo"),
    ("04_จงหวะกระโดดขามหบเหวสดเสยว_Climbing-vdo", "จังหวะกระโดดข้ามหุบเหวสุดเสียว_Climbing-vdo"),
    ("05_Highlight_Gaming_Climbing_Clutch", "Highlight_Gaming_Climbing_Clutch"),
    ("06_แกลงเพอนตงแตจดสตารท_Climbing-vdo_9x16", "แกล้งเพื่อนตั้งแต่จุดสตาร์ท_Climbing-vdo_9x16"),
    ("07_เชอกตงเปรยะหอยตองแตงกลางสายหมอก_Climbing-vdo_9x16", "เชือกตึงเปรี๊ยะห้อยต่องแต่งกลางสายหมอก_Climbing-vdo_9x16"),
    ("08_เหลอสองชวตเกาะหนาผาไว_Climbing-vdo_9x16", "เหลือสองชีวิตเกาะหน้าผาไว้_Climbing-vdo_9x16"),
    ("09_จงหวะกระโดดขามหบเหวสดเสยว_Climbing-vdo_9x16", "จังหวะกระโดดข้ามหุบเหวสุดเสียว_Climbing-vdo_9x16"),
    ("10_Highlight_Gaming_Climbing_Clutch_9x16", "Highlight_Gaming_Climbing_Clutch_9x16"),
]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--apply", action="store_true", help="delete and rename (default: list only)")
    ap.add_argument("--backup-dir", type=Path, help="<footage folder>/_work/backups; required with --apply")
    a = ap.parse_args(argv)
    if a.apply and a.backup_dir is None:
        ap.error("--apply needs --backup-dir")
    r = require_resolve()
    pm = r.GetProjectManager()
    proj = pm.GetCurrentProject()
    if proj.GetName() != "tygarina_2026-09-30_Climbing":
        proj = pm.LoadProject("tygarina_2026-09-30_Climbing")
    mp = proj.GetMediaPool()

    print(f"=== Project: {proj.GetName()} ===")
    
    # 1. Identify and delete backup timelines (_original_bak)
    bak_tls = []
    for i in range(1, proj.GetTimelineCount() + 1):
        tl = proj.GetTimelineByIndex(i)
        if tl.GetName().endswith("_original_bak"):
            bak_tls.append(tl)

    print(f"Found {len(bak_tls)} backup timelines to delete.")
    for tl in bak_tls:
        print(f"  Backup timeline: {tl.GetName()}")
    if not a.apply:
        print("dry run; use --apply --backup-dir <folder> to delete them and rename")
        return
    export_verified(pm, proj, a.backup_dir / f"{proj.GetName()}-before-cleanup-{time.strftime('%Y%m%d-%H%M%S')}.drp")

    if bak_tls:
        ok = mp.DeleteTimelines(bak_tls)
        print(f"DeleteTimelines returned: {ok}")
        time.sleep(1.0)

    # 2. Rename remaining main timelines
    print("\nRenaming focus timelines to clean original Thai titles...")
    for old_prefix, new_name in TARGET_MAP:
        found = False
        for i in range(1, proj.GetTimelineCount() + 1):
            tl = proj.GetTimelineByIndex(i)
            if tl.GetName() == old_prefix:
                tl.SetName(new_name)
                print(f"  Renamed: {old_prefix} -> {new_name}")
                found = True
                break
        if not found:
            print(f"  Warning: Timeline with name {old_prefix} not found (may already be renamed)")

    time.sleep(1.0)
    pm.SaveProject()
    print("\nProject saved successfully.")

    # 3. Read back and verify final timelines
    print(f"\nFinal Timeline Count: {proj.GetTimelineCount()}")
    for i in range(1, proj.GetTimelineCount() + 1):
        tl = proj.GetTimelineByIndex(i)
        v_names = [tl.GetTrackName("video", v) for v in range(1, tl.GetTrackCount("video") + 1)]
        print(f"  [{i}] {tl.GetName()} -> video tracks: {v_names}")


if __name__ == "__main__":
    main()

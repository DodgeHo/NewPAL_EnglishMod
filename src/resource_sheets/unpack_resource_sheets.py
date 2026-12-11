from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime
from pathlib import Path
from PIL import Image

OUT_DIR = Path(r"E:\SteamLibrary\steamapps\common\EnglishTranslation_MOD\newpal_work\hook_mod\resource_sheets")
BACKUP_ROOT = Path(r"E:\SteamLibrary\steamapps\common\EnglishTranslation_MOD\newpal_work\backups")


def main() -> None:
    ap = argparse.ArgumentParser(description="Unpack edited sprite sheets back into Resource/*.png")
    ap.add_argument("--sheets-dir", type=Path, default=OUT_DIR, help="Directory containing edited sheet_*.png")
    ap.add_argument("--apply", action="store_true", help="Write unpacked PNGs into NewPAL/Resource (backs up originals first)")
    args = ap.parse_args()

    manifest = json.loads((OUT_DIR / "sheets_manifest.json").read_text(encoding="utf-8"))
    res_dir = Path(manifest["resource_dir"])
    staged_dir = OUT_DIR / "unpacked_preview"
    staged_dir.mkdir(parents=True, exist_ok=True)

    backup_dir = None
    if args.apply:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_dir = BACKUP_ROOT / f"resource_pngs_before_{ts}"
        backup_dir.mkdir(parents=True, exist_ok=False)

    total = 0
    for sheet_name, info in manifest["sheets"].items():
        sheet_path = args.sheets_dir / sheet_name
        if not sheet_path.exists():
            print(f"SKIP missing {sheet_path}")
            continue
        sheet_im = Image.open(sheet_path).convert("RGBA")
        exp_w, exp_h = info["size"]
        if sheet_im.size != (exp_w, exp_h):
            print(f"Resizing edited {sheet_name} from {sheet_im.size} back to exact {(exp_w, exp_h)}")
            sheet_im = sheet_im.resize((exp_w, exp_h), Image.Resampling.LANCZOS)

        for entry in info["entries"]:
            fn = entry["file"]
            sbox = tuple(entry["sheet_box"])
            orig_w, orig_h = entry["orig_size"]
            cbox = entry["orig_crop_box"]
            tile = sheet_im.crop(sbox)

            if info["crop_alpha"]:
                full = Image.new("RGBA", (orig_w, orig_h), (0, 0, 0, 0))
                full.paste(tile, (cbox[0], cbox[1]))
            else:
                full = tile

            assert full.size == (orig_w, orig_h)
            full.save(staged_dir / fn, "PNG")
            if args.apply:
                dst = res_dir / fn
                if dst.exists() and not (backup_dir / fn).exists():
                    shutil.copy2(dst, backup_dir / fn)
                full.save(dst, "PNG")
            total += 1

    print(f"Unpacked {total} PNGs to {staged_dir}" + (f" and applied to {res_dir} (backup: {backup_dir})" if args.apply else " (dry-run only)"))


if __name__ == "__main__":
    main()

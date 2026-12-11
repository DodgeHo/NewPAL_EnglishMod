from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
MANIFEST_PATH = HERE / "sheets_manifest.json"
DEFAULT_TARGET_RES = Path(r"E:\SteamLibrary\steamapps\common\NewPAL\Resource")


def main() -> None:
    parser = argparse.ArgumentParser(description="Unpack translated NewPAL_Patch sprite sheets.")
    parser.add_argument("--sheets-dir", type=Path, default=HERE / "_en_output")
    parser.add_argument("--target-res", type=Path, default=DEFAULT_TARGET_RES)
    parser.add_argument("--apply", action="store_true", help="Write unpacked PNGs into target-res (with backup).")
    args = parser.parse_args()

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    unpacked_dir = args.sheets_dir / "unpacked"
    unpacked_dir.mkdir(parents=True, exist_ok=True)

    written = []
    for sheet_name, info in manifest["sheets"].items():
        sheet_path = args.sheets_dir / sheet_name
        if not sheet_path.exists():
            print(f"[SKIP] Missing translated sheet: {sheet_path}")
            continue
        sheet_im = Image.open(sheet_path).convert("RGBA")
        exp_w, exp_h = info["size"]
        if sheet_im.size != (exp_w, exp_h):
            raise ValueError(f"{sheet_name}: expected {exp_w}x{exp_h}, got {sheet_im.size}")

        for entry in info["entries"]:
            fn = entry["file"]
            box = tuple(entry["sheet_box"])
            orig_w, orig_h = entry["orig_size"]
            crop_box = tuple(entry["orig_crop_box"])

            cell = sheet_im.crop(box)
            if info.get("crop_alpha", False):
                out_im = Image.new("RGBA", (orig_w, orig_h), (0, 0, 0, 0))
                out_im.paste(cell, (crop_box[0], crop_box[1]))
            else:
                out_im = cell
            if out_im.size != (orig_w, orig_h):
                raise ValueError(f"{fn}: expected {orig_w}x{orig_h}, got {out_im.size}")
            out_path = unpacked_dir / fn
            out_im.save(out_path, "PNG")
            written.append(out_path)

    print(f"Unpacked {len(written)} sprites into {unpacked_dir}")
    if args.apply and written:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        bak_dir = HERE / "backups" / f"np_res_before_{ts}"
        bak_dir.mkdir(parents=True, exist_ok=True)
        for src in written:
            dst = args.target_res / src.name
            if dst.exists():
                shutil.copy2(dst, bak_dir / src.name)
            shutil.copy2(src, dst)
        print(f"Applied {len(written)} sprites to {args.target_res} (backup: {bak_dir})")


if __name__ == "__main__":
    main()

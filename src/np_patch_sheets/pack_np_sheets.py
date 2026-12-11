from __future__ import annotations

import json
from pathlib import Path
from PIL import Image

RES_DIR = Path(r"D:\Downloads\NewPAL_Patch\Resource")
OUT_DIR = Path(__file__).resolve().parent

SHEETS = {
    "np_sheet_01_options.png": {
        "cols": 4,
        "crop_alpha": False,
        "files": [
            "np_option_off_0.png", "np_option_off_1.png", "np_option_off_2.png", "np_option_off_3.png",
            "np_option_on_0.png", "np_option_on_1.png", "np_option_on_2.png", "np_option_on_3.png",
        ],
    },
    "np_sheet_02_gu_menu.png": {
        "cols": 3,
        "crop_alpha": False,
        "files": [
            "np_gu_menu_2_add_v2.png", "np_gu_menu_2_craft_v2.png",
            "np_gu_menu_3_add_v2.png", "np_gu_menu_3_quantity_v2.png", "np_gu_menu_3_craft_v2.png",
        ],
    },
    "np_sheet_03_map_labels.png": {
        "cols": 4,
        "crop_alpha": False,
        "files": [
            *[f"np_lr_label_{i:02d}_v1.png" for i in range(13)],
            "np_map_label_498_v1.png",
            "np_map_label_499_v1.png",
            "np_map_label_502_v1.png",
            "np_map_label_518_v1.png",
        ],
    },
}


def pack_sheet(sheet_name: str, filenames: list[str], cols: int, crop_alpha: bool = False) -> dict:
    items = []
    for fn in filenames:
        p = RES_DIR / fn
        if not p.exists():
            raise FileNotFoundError(f"Missing sprite: {p}")
        im = Image.open(p).convert("RGBA")
        orig_w, orig_h = im.size
        crop_box = (0, 0, orig_w, orig_h)
        if crop_alpha:
            bbox = im.getbbox()
            if bbox:
                x0 = max(0, bbox[0] - 4)
                y0 = max(0, bbox[1] - 4)
                x1 = min(orig_w, bbox[2] + 4)
                y1 = min(orig_h, bbox[3] + 4)
                crop_box = (x0, y0, x1, y1)
                im = im.crop(crop_box)
        items.append((fn, im, (orig_w, orig_h), crop_box))

    cell_w = max(im.width for _, im, _, _ in items)
    cell_h = max(im.height for _, im, _, _ in items)
    pad = 8
    rows = (len(items) + cols - 1) // cols
    sheet_w = cols * (cell_w + pad) + pad
    sheet_h = rows * (cell_h + pad) + pad

    canvas = Image.new("RGBA", (sheet_w, sheet_h), (0, 0, 0, 0))
    entries = []
    for idx, (fn, im, (orig_w, orig_h), crop_box) in enumerate(items):
        r = idx // cols
        c = idx % cols
        dx = pad + c * (cell_w + pad)
        dy = pad + r * (cell_h + pad)
        canvas.paste(im, (dx, dy))
        entries.append({
            "file": fn,
            "sheet_box": [dx, dy, dx + im.width, dy + im.height],
            "orig_size": [orig_w, orig_h],
            "orig_crop_box": list(crop_box),
        })

    out_path = OUT_DIR / sheet_name
    canvas.save(out_path, "PNG")
    print(f"Packed {sheet_name}: {sheet_w}x{sheet_h}, {len(entries)} sprites")
    return {"sheet": sheet_name, "size": [sheet_w, sheet_h], "crop_alpha": crop_alpha, "entries": entries}


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {"resource_dir": str(RES_DIR), "sheets": {}}
    for sheet_name, cfg in SHEETS.items():
        manifest["sheets"][sheet_name] = pack_sheet(
            sheet_name, cfg["files"], cols=cfg["cols"], crop_alpha=cfg["crop_alpha"]
        )
    manifest_path = OUT_DIR / "sheets_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {manifest_path}")


if __name__ == "__main__":
    main()

from __future__ import annotations

import json
from pathlib import Path
from PIL import Image

RES_DIR = Path(r"E:\SteamLibrary\steamapps\common\NewPAL\Resource")
OUT_DIR = Path(r"E:\SteamLibrary\steamapps\common\EnglishTranslation_MOD\newpal_work\hook_mod\resource_sheets")

SHEETS = {
    "sheet_01_main_menu_buttons.png": [
        "003_BTN_UseItem0.png", "003_BTN_UseItem1.png", "003_BTN_UseItem2.png",
        "004_BTN_Load0.png", "004_BTN_Load1.png", "004_BTN_Load2.png",
        "005_BTN_Save0.png", "005_BTN_Save1.png", "005_BTN_Save2.png",
        "006_BTN_Equ0.png", "006_BTN_Equ1.png", "006_BTN_Equ2.png",
        "007_BTN_Skill0.png", "007_BTN_Skill1.png", "007_BTN_Skill2.png",
        "008_BTN_State0.png", "008_BTN_State1.png",
        "009_BTN_Option_0.png", "009_BTN_Option_1.png", "009_BTN_Option_2.png",
        "GU_ADD_0.png", "GU_ADD_1.png", "GU_ADD_2.png",
        "GU_FIN_0.png", "GU_FIN_1.png", "GU_FIN_2.png",
        "Buy_0.png", "Buy_1.png",
        "Sell_0.png", "Sell_1.png",
        "NewGame_0.png", "NewGame_1.png",
        "CONTINUE_0.png", "CONTINUE_1.png",
        "Exit_0.png", "Exit_1.png",
        "OtherGames.png", "OtherGamesClick.png",
        "HintWebIcon.png", "HintWebIconClick.png",
        "NButton.png", "NButtonClick.png",
    ],
    "sheet_02_battle_menu_FM.png": [
        f"FM_{i:02d}_{s}.png" for i in range(1, 10) for s in range(3)
    ],
    "sheet_03_rolename_levelup.png": [
        "RoleName_0.png", "RoleName_1.png", "RoleName_2.png", "RoleName_3.png", "RoleName_4.png",
        "9050_0.png", "9050_1.png", "9050_2.png", "9050_3.png", "9050_4.png",
        "9015_2.png", "9015_4.png",
    ],
    "sheet_04_equip_slots_Stat.png": [
        "Stat0.png", "Stat1.png", "Stat2.png", "Stat3.png", "Stat4.png", "Stat5.png",
    ],
    "sheet_05_title_loading.png": [
        "Title.png", "Loading0.png",
    ],
    "sheet_06_options_shops_badges.png": [
        "9006_2.png", "9006_3.png", "9006_4.png", "9017_4.png", "9017_6.png",
        *[f"9009_{i}.png" for i in range(10)],
    ],
    "sheet_07_status_bg_9060.png": [
        "9060.png",
    ],
}


def pack_sheet(sheet_name: str, filenames: list[str], cols: int, crop_alpha: bool = False) -> dict:
    items = []
    for fn in filenames:
        p = RES_DIR / fn
        if not p.exists():
            continue
        im = Image.open(p).convert("RGBA")
        orig_w, orig_h = im.size
        crop_box = (0, 0, orig_w, orig_h)
        if crop_alpha:
            bbox = im.getbbox()
            if bbox:
                # Pad 4px around non-transparent region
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
    manifest["sheets"]["sheet_01_main_menu_buttons.png"] = pack_sheet(
        "sheet_01_main_menu_buttons.png", SHEETS["sheet_01_main_menu_buttons.png"], cols=6, crop_alpha=False
    )
    manifest["sheets"]["sheet_02_battle_menu_FM.png"] = pack_sheet(
        "sheet_02_battle_menu_FM.png", SHEETS["sheet_02_battle_menu_FM.png"], cols=6, crop_alpha=False
    )
    manifest["sheets"]["sheet_03_rolename_levelup.png"] = pack_sheet(
        "sheet_03_rolename_levelup.png", SHEETS["sheet_03_rolename_levelup.png"], cols=5, crop_alpha=False
    )
    manifest["sheets"]["sheet_04_equip_slots_Stat.png"] = pack_sheet(
        "sheet_04_equip_slots_Stat.png", SHEETS["sheet_04_equip_slots_Stat.png"], cols=3, crop_alpha=True
    )
    manifest["sheets"]["sheet_05_title_loading.png"] = pack_sheet(
        "sheet_05_title_loading.png", SHEETS["sheet_05_title_loading.png"], cols=2, crop_alpha=False
    )
    manifest["sheets"]["sheet_06_options_shops_badges.png"] = pack_sheet(
        "sheet_06_options_shops_badges.png", SHEETS["sheet_06_options_shops_badges.png"], cols=5, crop_alpha=False
    )
    manifest["sheets"]["sheet_07_status_bg_9060.png"] = pack_sheet(
        "sheet_07_status_bg_9060.png", SHEETS["sheet_07_status_bg_9060.png"], cols=1, crop_alpha=False
    )
    (OUT_DIR / "sheets_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

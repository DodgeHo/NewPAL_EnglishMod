# NewPAL UI 图片批量英化拼接图与 AI 提示词

所有待翻译文字图片已拼接到以下 7 张透明底 PNG 中（无文字的纯装饰图/格子图已自动排除）：
- 目录：`E:\SteamLibrary\steamapps\common\EnglishTranslation_MOD\newpal_work\hook_mod\resource_sheets\`
- 翻译完成后，将同名图片放回该目录（或任意指定目录），即可用 `unpack_resource_sheets.py --apply` 自动备份原图并精确切回 `NewPAL\Resource\`。

> **通用注意事项**：请务必保留图片原始分辨率、透明背景（RGBA）以及每个按钮/图标在网格中的精确位置与边框大小；只替换其中的中文文字为英文，不要移动或缩放图标本身。

---

## 1. `sheet_01_main_menu_buttons.png`（主菜单 / 商店 / 标题按钮，884×722，6 列）

**Prompt（可直接复制给图片编辑 AI）：**
```text
Edit this UI sprite sheet (884x722, transparent background) by replacing ONLY the Traditional Chinese text on each button with clean, readable English text in a matching classical fantasy style (preserving each button's exact position, size, parchment/stone/gold texture, hover red/yellow glow, disabled gray look, and transparent background). Do not move or resize any grid cell.

Replace the text row by row (left to right, 6 columns per row):
Row 1:
- Col 1-3 (normal, hover-red, disabled-gray): "Items"
- Col 4-6 (normal, hover-red, disabled-gray): "Load"

Row 2:
- Col 1-3 (normal, hover-red, disabled-gray): "Save"
- Col 4-6 (normal, hover-red, disabled-gray): "Equip"

Row 3:
- Col 1-3 (normal, hover-red, disabled-gray): "Magic"
- Col 4-5 (normal, hover-red): "Status"
- Col 6 (normal): "System"

Row 4:
- Col 1-2 (hover-red, disabled-gray): "System"
- Col 3-5 (normal, hover-red, disabled-gray): "Add Gu"
- Col 6 (normal): "Refine Gu"

Row 5:
- Col 1-2 (hover-red, disabled-gray): "Refine Gu"
- Col 3-4 (normal, hover-red): "Buy"
- Col 5-6 (normal, hover-red): "Sell"

Row 6 (title screen text buttons, normal + yellow-glow hover):
- Col 1-2: "New Game"
- Col 3-4: "Load Game"
- Col 5-6: "Exit"

Row 7 (round icon badges; leave Col 5-6 blank dark boxes untouched):
- Col 1-2 (color, gray): "More" (or "Others")
- Col 3-4 (color, gray): "Guide"
- Col 5-6: keep completely unchanged.
```

---

## 2. `sheet_02_battle_menu_FM.png`（战斗八角图标，416×348，6 列）

**Prompt：**
```text
Edit this battle-menu UI sprite sheet (416x348, transparent background) by replacing ONLY the Traditional Chinese text at the bottom of each octagonal icon with concise, bold English labels matching each state's color (cyan-outline normal, blue-outline hover, gray disabled). Preserve every icon graphic, octagon border, exact cell position, and transparent background.

Replace row by row (left to right, 6 columns per row):
Row 1:
- Col 1-3 (sword icon): "Attack"
- Col 4-6 (yin-yang icon): "Magic"

Row 2:
- Col 1-3 (pouch icon): "Items"
- Col 4-6 (shield/guard icon): "Defend"

Row 3:
- Col 1-3 (three-figures icon): "Combo"
- Col 4-6 (octagon): "Throw"

Row 4:
- Col 1-3 (armor icon): "Equip"
- Col 4-6 (octagon): "Auto"

Row 5:
- Col 1-3 (octagon): "Flee"
```

---

## 3. `sheet_03_rolename_levelup.png`（角色名牌与升级横幅，1038×200，5 列）

**Prompt：**
```text
Edit this UI sprite sheet (1038x200, transparent background) by replacing ONLY the Traditional Chinese text with matching stylized English text while preserving the wooden nameplates, scroll banners, exact cell positions, and transparent background. Leave the green and red arrows in Row 3 completely unchanged.

Replace row by row (left to right):
Row 1 (wooden character nameplates):
- Col 1: "Li Xiaoyao"
- Col 2: "Lin Yueru"
- Col 3: "Zhao Ling'er"
- Col 4: "Anu"
- Col 5: "Witch Queen"

Row 2 (level-up scroll banners):
- Col 1: "Xiaoyao Level Up!"
- Col 2: "Ling'er Level Up!"
- Col 3: "Yueru Level Up!"
- Col 4: "Anu Level Up!"
- Col 5: "Witch Queen Level Up!"

Row 3:
- Green arrow and red arrow: keep completely unchanged.
```

---

## 4. `sheet_04_equip_slots_Stat.png`（装备栏位圆形徽章，248×168，3 列）

**Prompt：**
```text
Edit this UI sprite sheet (248x168, transparent background) by replacing ONLY the Traditional Chinese text inside the 6 golden circular badges with concise, centered English labels in a matching white-fill with dark-brown outline style. Preserve the golden circles, exact positions, and transparent background.

Row 1 (left to right):
- Col 1: "Head"
- Col 2: "Cape"
- Col 3: "Armor"

Row 2 (left to right):
- Col 1: "Weapon"
- Col 2: "Accessory" (or "Relic")
- Col 3: "Boots"
```

---

## 5. `sheet_05_title_loading.png`（标题主图与读取画面，1304×496，2 列）

**Prompt：**
```text
Edit this 2-panel image (1304x496, each panel 640x480) by translating/replacing ONLY the Chinese title/loading text with matching classical Chinese-fantasy English typography while preserving all background artwork, characters, and composition:
- Left panel (Title screen): replace the Chinese game title "新仙劍奇俠傳" with "The Legend of Sword and Fairy" (or "New Chinese Paladin") in a matching calligraphic/gold-edged style, and translate any Chinese copyright/subtitle text into clean English.
- Right panel (Loading screen): replace the Chinese loading text with "Loading..." in a matching style.
```

---

## 6. `sheet_06_options_shops_badges.png`（系统选项 / 商店牌匾 / 仙术属性徽章，1328×1088，5 列）

- **Row 1**：
  - Col 1-3（`9006_2.png`、`9006_3.png`、`9006_4.png`）：系统设置弹窗三态（`音樂` → `Music`、`音效` → `SFX`、`離開遊戲` → `Exit Game`，分别对应第 1/2/3 项红光高亮，保留右侧两个滑条）。
  - Col 4（`9017_4.png`）：`當` → `Pawn`（当铺）。
  - Col 5（`9017_6.png`）：`藥` → `Herbs`（药铺）。
- **Row 2（`9009_0..4.png` 仙术分类徽章）**：
  - `9009_0`（`療`）：`Heal`
  - `9009_1`（`絕`）：`Ult.`（或 `Special`）
  - `9009_2`（`輔`）：`Buff`（或 `Support`）
  - `9009_3`（`劍`）：`Sword`
  - `9009_4`（`巫`）：`Hex`（或 `Witch`）
- **Row 3（`9009_5..9.png` 五行属性徽章）**：
  - `9009_5`（`風`）：`Wind`
  - `9009_6`（`雷`）：`Bolt`（或 `Thunder`）
  - `9009_7`（`冰`）：`Ice`
  - `9009_8`（`火`）：`Fire`
  - `9009_9`（`土`）：`Earth`

---

## 7. `sheet_07_status_bg_9060.png`（状态/装备界面底图 `9060.png`，656×496）

- **左侧卷轴（从上到下 9 项属性）**：
  - `修行` → `Level`
  - `經歷` → `EXP`
  - `體力` → `HP`
  - `真氣` → `MP`
  - `武術` → `ATK`
  - `靈力` → `MAG`
  - `防禦` → `DEF`
  - `身法` → `AGI`
  - `吉運` → `LUK`
- **右上弧形 6 枚圆形徽章（与 `sheet_04` 一致）**：
  - `頭戴` → `Head`
  - `披掛` → `Cape`
  - `身穿` → `Armor`
  - `手持` → `Weapon`
  - `配戴` → `Accessory`
  - `腳穿` → `Boots`


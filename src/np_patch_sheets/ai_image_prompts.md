# NewPAL-Community-Patch (v0.3.3) 新增 UI 贴图英化交接说明

以下 **3 张拼接图**（共 **30 个含文字精灵**）来自 `NewPAL-Community-Patch v0.3.3` 新增的 `Resource\np_*.png`，均按 `sheets_manifest.json` 精确拼接，保持 RGBA 透明通道。

**通用铁律（务必严格遵守）：**
1. **绝不移动、缩放、裁剪任何格子**，输出 PNG 必须与输入拼接图**像素尺寸完全一致**且保留 **RGBA 透明背景**。
2. 仅替换每个精灵上的中文文字为对应英文，**保留原有羊皮纸/木牌/石纹底图、边框花纹、音量条、数量箭头（`◀ ▶`）及高亮态的白色填充 + 橙红发光风格**。
3. 完成后放入 `_en_output/` 目录（保持同名），运行：
   ```bash
   python unpack_np_sheets.py --sheets-dir _en_output --apply
   ```
   即可自动校验尺寸、拆分并备份后写回 `E:\SteamLibrary\steamapps\common\NewPAL\Resource\`。

---

## 1. `np_sheet_01_options.png`（`808×472`，8 张，`4×2`）

系统设置扩展菜单（每张 `192×224`），保留右侧两个深棕音量条不动，将左侧 4 行文字改为经典暗棕衬线体（高亮行维持白字 + 橙红发光）：

- **第 1 行**（`np_option_off_0.png` ～ `off_3.png`）：
  - 第 1 项：`音樂` → `Music`
  - 第 2 项：`音效` → `SFX`
  - 第 3 项：`不遇敵  關` → `No Enc.  Off`（或 `Safe  Off`，注意不要压到边框）
  - 第 4 项：`離開遊戲` → `Exit Game`
  - 高亮位置：`0`→第1项、`1`→第2项、`2`→第3项、`3`→第4项（含 `Off` 一起高亮）。
- **第 2 行**（`np_option_on_0.png` ～ `on_3.png`）：
  - 与第 1 行完全一致，仅第 3 项右侧开关文字为 `開` → `On`（即 `No Enc.  On` / `Safe  On`）。

---

## 2. `np_sheet_02_gu_menu.png`（`656×336`，5 张，`3×2`）

炼蛊皿批量操作菜单（每张 `208×156`），暗棕衬线体（高亮行白字 + 橙红发光）：

- `np_gu_menu_2_add_v2.png`（第1行高亮）/ `np_gu_menu_2_craft_v2.png`（第2行高亮）：
  - 第 1 行：`加入蟲物` → `Add Gu`
  - 第 2 行：`蟲物煉化` → `Refine Gu`
- `np_gu_menu_3_add_v2.png`（第1行高亮）/ `np_gu_menu_3_quantity_v2.png`（第2行高亮）/ `np_gu_menu_3_craft_v2.png`（第3行高亮）：
  - 第 1 行：`加入蟲物` → `Add Gu`
  - 第 2 行：`數量 ◀  ▶` → `Qty  ◀  ▶`（**务必保留两个深棕三角形 `◀` 和 `▶` 的位置与颜色不动**，中间留空给程序动态绘制数字；`quantity` 版仅高亮 `Qty`）
  - 第 3 行：`蟲物煉化` → `Refine Gu`

---

## 3. `np_sheet_03_map_labels.png`（`384×158`，17 张，`4×5`）

小地图地点标签（米白色细体字居中在红棕底牌上，单牌宽度较窄 `46px–86px`，请使用紧凑无衬线/衬线小字居中排版）：

| 格号 (行,列) | 文件名 | 原文 | 建议英文 |
|---|---|---|---|
| (1,1) | `np_lr_label_00_v1.png` | 洞外 | `Outside` |
| (1,2) | `np_lr_label_01_v1.png` | 主洞 | `Main Cave` |
| (1,3) | `np_lr_label_02_v1.png` | 上方短通道 | `Upper Short Path` |
| (1,4) | `np_lr_label_03_v1.png` | 上方旧洞 | `Upper Old Cave` |
| (2,1) | `np_lr_label_04_v1.png` | 左侧支洞 | `Left Side Cave` |
| (2,2) | `np_lr_label_05_v1.png` | 右侧支洞 | `Right Side Cave` |
| (2,3) | `np_lr_label_06_v1.png` | 圆形支洞 | `Round Side Cave` |
| (2,4) | `np_lr_label_07_v1.png` | 主洞 | `Main Cave` |
| (3,1) | `np_lr_label_08_v1.png` | 斜向通道 | `Slanted Path` |
| (3,2) | `np_lr_label_09_v1.png` | 狭长通道 | `Narrow Path` |
| (3,3) | `np_lr_label_10_v1.png` | 小曲支洞 | `Winding Cave` |
| (3,4) | `np_lr_label_11_v1.png` | 左侧支洞 | `Left Side Cave` |
| (4,1) | `np_lr_label_12_v1.png` | 大殿 | `Main Hall` |
| (4,2) | `np_map_label_498_v1.png` | 主洞 | `Main Cave` |
| (4,3) | `np_map_label_499_v1.png` | 上层通道 | `Upper Path` |
| (4,4) | `np_map_label_502_v1.png` | 洞外入口 | `Cave Entrance` |
| (5,1) | `np_map_label_518_v1.png` | 罗刹大殿 | `Rakshasa Hall` |

---

## 附：可直接发给图像/脚本 AI 的 Prompt

> 请处理 `E:\NewPAL_EnglishMod\src\np_patch_sheets\` 目录下的 3 张 RGBA 精灵拼接图（`np_sheet_01_options.png`、`np_sheet_02_gu_menu.png`、`np_sheet_03_map_labels.png`），严格按照同目录的 `sheets_manifest.json` 和 `ai_image_prompts.md` 对照表，擦除中文文字并替换为对应英文，保持原图总尺寸、每格位置、透明通道、边框花纹、音量条与 `◀ ▶` 箭头完全不变，将结果输出到 `_en_output/` 下同名文件，最后运行 `python unpack_np_sheets.py --sheets-dir _en_output` 校验无报错。

# NewPAL-Community-Patch v0.3.3 新增贴图 · 英化版

3 张拼接图（30 个精灵）已英文化，尺寸 / 格子位置 / RGBA 透明通道与输入完全一致。
已用 `unpack_np_sheets.py` 试跑校验通过：`Unpacked 30 sprites`，无尺寸报错。

- 生成脚本：`../render_np_sheets.py`（确定性合成，可重跑、可改文案与字号）
- 明细：`_report.txt`（每张精灵的行位置 / 字号 / 是否走高亮处理）

## 装回游戏

```bash
cd E:\NewPAL_EnglishMod\src\np_patch_sheets
python unpack_np_sheets.py --sheets-dir _en_output --apply
```

不带 `--apply` 只做校验并输出到 `_en_output/unpacked/`。

## 三张表分别怎么处理的

**`np_sheet_01_options.png`（8 张 192×224）**
四行菜单：Music / SFX / No Enc. / Exit Game，第三行的开关单独画成 `Off` / `On`（按 `np_option_off_*` / `_on_*` 区分）。
高亮行按文件名尾号定位（0→第1行 … 3→第4行），高亮时第 3 行的 `Off/On` 一起高亮。
普通行是暗棕字，高亮行是白字 + 橙红描边 + 柔光；四行统一字号，避免粗细不一。

**`np_sheet_02_gu_menu.png`（5 张 208×156）**
按行投影自动切行（2 行 / 3 行两种面板），文案 Add Gu / Qty / Refine Gu。
`Qty` 行只替换左侧文字，抹除范围到 x=103 为止，`◀ ▶` 两个三角原样保留。
高亮行（白字橙红光）由文件名判定：`2_add`→第1行、`2_craft`→第2行、`3_add`→第1行、`3_quantity`→第2行、`3_craft`→第3行。

**`np_sheet_03_map_labels.png`（17 张，46–86px 宽）**
两种牌面分别处理：
- 13 张「红底牌 + 米白字」：按与底色的色差检出字，整块牌面内缩重铺，再居中排英文；
- 4 张「红笔刷 + 米白字」（`np_map_label_*`）：笔刷形状不规则，整块按笔刷色重铺成干净底再写字。
透明通道原样保留，牌面圆角不会被填充啃掉。

## 已知妥协

- **地图标签（sheet_03）字号被宽度压得很小**：`Main Cave` 这类 9 字符词要塞进 38px 内宽，
  实际只有 7–8px 高，放大看笔画会挤；游戏中按原比例显示时能认读，但确实比中文原文细弱。
  若你更看重可读性，可以把长词改成缩写（`Main Cv.` 之类），脚本里改 `MAP_LABELS` 即可。
- **4 张笔刷型标签**重铺后是干净的直角色块，和其余圆角牌面略有风格差。
- **sheet_01 高亮行的柔光比原图偏淡偏粉**：原图是白字外一圈饱和橙红，这边是白字 + 橙红描边 + 高斯柔光，
  叠加在暖色羊皮纸上会显得发粉。要更狠可以调 `HOVER_GLOW` 与 `glow_r`。
- 抹字区域比周围羊皮纸略亮（`retexture` 只补了高频纹理，没做整体色调回归）。

## 改文案 / 字号

```bash
python render_np_sheets.py      # 全部重跑
python render_np_sheets.py 3    # 只重跑第三张
```
文案在 `do_sheet01` 的 `labels`、`MAP_LABELS` 字典里；字体常量 `F_SERIF` / `F_NARROW` 在文件顶部。

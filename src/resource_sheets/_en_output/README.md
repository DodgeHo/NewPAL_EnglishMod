# 英文 UI 图片（由脚本直接合成，非 AI 生图）

## 这批文件是什么

`ai_image_prompts.md` 里那 7 张待翻译拼接图，已经用脚本把中文换成英文，尺寸、透明通道、
格子位置与 manifest 完全一致（已校验：7 张尺寸全部匹配、RGBA 保留）。

- 生成脚本：`../render_english_sheets.py`（确定性合成，可重跑、可改文案）
- 输出目录：本目录 `_en_output/`
- 预览：`_preview_all.png`（棋盘底，便于看透明区）
- 明细：`_report.txt`（每个精灵的包围盒 / 字号 / 取色）

## 怎么装回游戏

```bash
cd E:\SteamLibrary\steamapps\common\EnglishTranslation_MOD\newpal_work\hook_mod\resource_sheets
python unpack_resource_sheets.py --sheets-dir _en_output --apply
```

会先备份原图到 `newpal_work\backups\resource_pngs_before_<时间戳>\`，再按 manifest 精确切回
`NewPAL\Resource\`。想先看效果就去掉 `--apply`（只写 `unpacked_preview\`）。

## 做法（为什么不喂给图片 AI）

提示词里要求「绝不移动/缩放任何格子」——生成式图片编辑做不到这种像素级保位，
出来必然错格。所以改成：

1. 用 manifest 精确裁出每个精灵；
2. 按状态识别中文笔画（常态深棕、悬停红字+柔光、禁用灰字、标题白字+红光），
   用最近邻/拉普拉斯填充把笔画抹掉，必要时补回纸张/木纹的高频细节；
3. 用 Palatino Bold / Arial Black / Script MT Bold 在原文字矩形内排英文，
   悬停态补一层暖色柔光，发光字按原笔画本色取色（`_report.txt` 里每个徽章都有 col）。

英文文案取自 `ai_image_prompts.md`。

## 各表要点

| 表 | 内容 | 备注 |
| --- | --- | --- |
| 01 | 主菜单按钮 42 枚 | 常态/悬停/禁用三态共用同一文字矩形 |
| 02 | 战斗八角图标 27 枚 | 按行密度切出文字带，避开青色边框 |
| 03 | 角色名牌 + 升级横幅 10 枚 | 名牌文字用满木牌内区 |
| 04 | 装备栏徽章 6 枚 | 按字形抹除，保金色渐变 |
| 05 | 标题页 + 读取画面 | 标题带用重度模糊重建，再叠英文 |
| 06 | 设置弹窗 3 / 商店牌匾 2 / 仙术五行徽章 10 | 徽章整盘按本色重绘，保发光色 |
| 07 | 状态界面底图 | 左列 9 项属性 + 右上 6 枚圆形徽章 |

## 已知妥协（看图时心里有数）

- **sheet_01 右下 More / Guide 两个圆图标**：中文占了大半张图，抹字必然伤到游戏手柄/书
  的原画，现在是「糊掉的底图 + 清晰英文」。要完美只能重画这两枚图标。
- **sheet_01 的 Buy / Sell / Add Gu / Refine Gu**：原字是 2×2 大字，抹除后面板中段略平。
- **悬停态按钮**：红字自带柔光，与原图光晕叠加后偏亮，属风格化差异。
- **sheet_06 设置弹窗**：高亮那一行自带一大片红色柔光，只能整条重铺；重铺区比周围略浅，
  放大能看出，640×480 实机上不明显。
- **sheet_06 五行徽章 / sheet_07 六枚圆徽章**：整盘按金属本色重绘，木纹/金面细节被推平，
  换来的是干净底子 + 原色发光英文。
- **sheet_07 左上属性列**：英文比原来两个汉字宽，`Accessory`、`Weapon` 这类长词缩得较小。

## 想改文案 / 字号 / 字体

改脚本顶部的 `PALETTE`、`F_*` 字体常量与各表 `*_LABELS` 字典，然后：

```bash
python render_english_sheets.py      # 全部重跑
python render_english_sheets.py 6    # 只重跑第 6 张
```

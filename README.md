# NewPAL English Mod (`v0.3.3.1`)

**[English](#english) | [简体中文](#简体中文)**

---

<a id="english"></a>
## Overview

**NewPAL English Mod** is a runtime English localization mod for the Steam release of *New Chinese Paladin* (`新仙剑奇侠传`, `NewPAL_Release.exe`), developed on top of [**NewPAL-Community-Patch**](https://github.com/lihang801290-design/NewPAL-Community-Patch/) (`v0.3.3`).

- **Current Version**: `0.3.3.1`
- **Versioning Policy**: This mod tracks the upstream `NewPAL-Community-Patch` base version. As long as upstream remains on `0.3.3`, releases of this localization mod will stay in the `0.3.3.x` series until upstream updates or freezes its branch.
- **Upstream Base**: Built for and compatible with `NewPAL-Community-Patch v0.3.3` (`NewPAL_Release.exe` + `Resource/np_*.png`).

### Key Features

1. **Runtime Dialogue Hook (`winmm.dll`)**:
   - Proxies `WINMM.dll` and hooks `DrawDialogueBox` (`RVA 0x09FC60`), `DrawGlyph` (`RVA 0x0A3070`), `LineWrapCheck` (`RVA 0x0A0BA2`), and `DrawSegment` (`RVA 0x09F2D0`).
   - Chains seamlessly onto `NewPAL-Community-Patch`'s existing `0x09FC60` detour (`0x1426000`) so both community-patch features and English dialogue localization work together without modifying `talk*.dat` on disk.
   - Replaces matched `%C...%Q` strings from `newpal_en_patch.tsv` with pixel-exact word-wrapped English and proportional ASCII kerning.
2. **Items, Magic, Monsters & System UI**:
   - Translated `gitem.dat`, `gmagic.dat`, `gmon.dat` (with `geindex.dat` offsets preserved/verified and `%%` delimiter alignment fixed), plus `zh-Hans/StringDB.txt` and `zh-Hant/StringDB.txt`.
3. **Translated UI & Map Sprites (`Resource/*.png`)**:
   - Includes `105` translated base game UI/menu/battle/status PNGs and `30` translated `NewPAL-Community-Patch` UI/map-label PNGs (`np_option_*`, `np_gu_menu_*`, `np_lr_label_*`, `np_map_label_*`).

### Installation (Steam Version)

> **Back up your Steam game directory and save files before installing.**

1. Install [**NewPAL-Community-Patch v0.3.3**](https://github.com/lihang801290-design/NewPAL-Community-Patch/) into your Steam *NewPAL* directory (`NewPAL_Release.exe` + all `Resource/np_*.png`).
2. Copy all contents of [`mod/`](mod/) from this repository into your Steam *NewPAL* directory (e.g. `E:\SteamLibrary\steamapps\common\NewPAL\`), overwriting matching files.
3. Launch the game through Steam.

### Directory Layout

- [`mod/`](mod/): Ready-to-install mod files (`winmm.dll`, `newpal_en_patch.tsv`, `gitem.dat`, `gmagic.dat`, `gmon.dat`, `geindex.dat`, `zh-Hans/StringDB.txt`, `zh-Hant/StringDB.txt`, and `Resource/*.png`).
- [`src/`](src/): `winmm.dll` C proxy/hook source (`winmm_proxy.c`, `build_dll.bat`), data-patching scripts, base sprite-sheet tools (`resource_sheets/`), and `NewPAL-Community-Patch` sprite-sheet tools (`np_patch_sheets/`).
- [`review/`](review/): Side-by-side Chinese/English translation review tables (`review_talk_translations.tsv`, `review_ui_items_magic_mon.tsv`, etc.).

### License & Copyright

This is a **non-commercial fan project** for owners of the legitimate Steam release. It follows the upstream [**Non-Commercial License for Project-Owned Content · v1**](LICENSE.md#english) and Softstar's [**Chinese Paladin Fan Works & Copyright Guidelines**](LICENSE.md#english) (`《仙剑奇侠传同人作品及版权规范声明》`). See [`LICENSE.md`](LICENSE.md) for full terms.

---

<a id="简体中文"></a>
## 简体中文

**NewPAL English Mod** 是基于 [**NewPAL-Community-Patch**](https://github.com/lihang801290-design/NewPAL-Community-Patch/)（`v0.3.3`）开发的《新仙剑奇侠传》Steam 版运行时英化衍生补丁。

- **当前版本**：`0.3.3.1`
- **版本号规则**：版本号紧跟上游 `NewPAL-Community-Patch` 基线。只要上游停留在 `0.3.3`，本英化补丁将持续使用 `0.3.3.x`，直到对方更新基线版本或封板。
- **上游致谢**：本项目的兼容性适配、新增系统设置与地图/炼蛊 UI 英化均基于 [lihang801290-design/NewPAL-Community-Patch](https://github.com/lihang801290-design/NewPAL-Community-Patch/)（`v0.3.3`）制作。

### 主要内容

1. **运行时英文对话 Hook（`winmm.dll`）**：
   - 通过代理 `WINMM.dll` 挂载 `DrawDialogueBox`（`RVA 0x09FC60`）、`DrawGlyph`（`RVA 0x0A3070`）、`LineWrapCheck`（`RVA 0x0A0BA2`）与 `DrawSegment`（`RVA 0x09F2D0`）。
   - 自动识别并串联 `NewPAL-Community-Patch` 在 `0x09FC60` 处已有的跳板（`0x1426000`），在不修改磁盘 `talk*.dat` 的前提下实现双补丁共存、按像素宽自动英文换行与半角比例字距。
2. **物品 / 仙术 / 怪物 / 系统文本**：
   - 替换并校验 `gitem.dat`、`gmagic.dat`、`gmon.dat`（已修复 `%%` 后置空格导致的 `GeData` 指令错位）与 `geindex.dat`，并英化 `zh-Hans/StringDB.txt` 与 `zh-Hant/StringDB.txt`。
3. **UI 与地图贴图英化（`Resource/*.png`）**：
   - 包含 `105` 张原版界面/战斗/状态贴图，以及 `30` 张 `NewPAL-Community-Patch` 新增的设置菜单（`np_option_*`）、炼蛊批量菜单（`np_gu_menu_*`）与小地图标签（`np_lr_label_*`、`np_map_label_*`）。

### 安装方法（Steam 正版）

> **安装前请先备份 Steam 原版游戏目录及存档。**

1. 先将 [**NewPAL-Community-Patch v0.3.3**](https://github.com/lihang801290-design/NewPAL-Community-Patch/) 的 `NewPAL_Release.exe` 与 `Resource/np_*.png` 安装到 Steam 游戏目录。
2. 再将本仓库 [`mod/`](mod/) 目录下的全部内容覆盖复制到游戏目录（如 `E:\SteamLibrary\steamapps\common\NewPAL\`）。
3. 通过 Steam 启动游戏即可。

### 目录结构

- [`mod/`](mod/)：可直接覆盖安装的成品补丁文件。
- [`src/`](src/)：`winmm.dll` 源码与编译脚本、数据构建脚本，以及原版/`NewPAL-Community-Patch` 贴图拼接与回填工具。
- [`review/`](review/)：中英对照校对表。

### 开源许可与版权声明

本项目为面向 Steam 正版玩家的**非商业粉丝二次创作**，采用上游项目的《项目自有内容非商业使用许可 · v1》并遵守大宇资讯/软星科技《仙剑奇侠传同人作品及版权规范声明》。完整双语条款请见 [`LICENSE.md`](LICENSE.md#简体中文)。

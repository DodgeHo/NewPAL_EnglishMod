# -*- coding: utf-8 -*-
"""
把 5 张中文 UI 拼接图中的文字替换成英文，输出到 _en_output/。
依赖 manifest 的精确定位；格子尺寸/位置/透明底保持不变。
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "_en_output")
os.makedirs(OUT, exist_ok=True)

F = r"C:\Windows\Fonts"
F_SERIF = os.path.join(F, "palab.ttf")       # Palatino Linotype Bold
F_BOLD = os.path.join(F, "ariblk.ttf")       # Arial Black（不存在则回退）
if not os.path.exists(F_BOLD):
    F_BOLD = os.path.join(F, "seguisb.ttf")
F_SCRIPT = os.path.join(F, "SCRIPTBL.TTF")   # Script MT Bold

PALETTE = {
    "dark": (74, 27, 6),
    "hover": (206, 26, 20),
    "glow": (255, 226, 140),
    "disabled": (118, 114, 108),
    "bright": (255, 246, 220),
    "bright_glow": (255, 226, 110),
}

# ------------------------------------------------------------------ helpers

def dilate(mask, r=1):
    m = mask.copy()
    for _ in range(r):
        p = np.zeros_like(m)
        p[1:, :] |= m[:-1, :]
        p[:-1, :] |= m[1:, :]
        p[:, 1:] |= m[:, :-1]
        p[:, :-1] |= m[:, 1:]
        m |= p
    return m


def erode(mask, r=1):
    m = mask.copy()
    for _ in range(r):
        p = m.copy()
        p[1:, :] &= m[:-1, :]
        p[:-1, :] &= m[1:, :]
        p[:, 1:] &= m[:, :-1]
        p[:, :-1] &= m[:, 1:]
        m = p
    return m


def components(mask):
    h, w = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    out = []
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys, xs):
        if seen[y0, x0]:
            continue
        stack = [(y0, x0)]
        seen[y0, x0] = True
        pts = []
        while stack:
            y, x = stack.pop()
            pts.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        arr = np.array(pts)
        cm = np.zeros_like(mask)
        cm[arr[:, 0], arr[:, 1]] = True
        out.append((len(pts), (arr[:, 0].min(), arr[:, 1].min(),
                               arr[:, 0].max(), arr[:, 1].max()), cm))
    return out


def keep_big(mask, min_area=14, min_h=3):
    res = np.zeros_like(mask)
    for area, bbox, cm in components(mask):
        if area >= min_area and (bbox[2] - bbox[0] + 1) >= min_h:
            res |= cm
    return res


def keep_center(mask, min_area=14, min_h=3, tol=1):
    """丢弃贴着边缘的连通域（外框装饰），保留中间的文字块。"""
    h, w = mask.shape
    res = np.zeros_like(mask)
    for area, bbox, cm in components(mask):
        y0, x0, y1, x1 = bbox
        if area < min_area or (y1 - y0 + 1) < min_h:
            continue
        if x0 <= tol or y0 <= tol or x1 >= w - 1 - tol or y1 >= h - 1 - tol:
            continue
        res |= cm
    return res


def inset_mask(mask, px):
    if px <= 0:
        return mask
    m = mask.copy()
    h, w = m.shape
    m[:px, :] = False
    m[h - px:, :] = False
    m[:, :px] = False
    m[:, w - px:] = False
    return m


def inpaint_nn(rgba, mask, smooth=1):
    """用最近已知像素向外扩散填充，再在掩膜内做几轮平滑。
    比 Laplace 更贴合原有明暗（黑底保持黑、金边保持金），适合小图标。"""
    a = rgba.astype(np.float64)
    if not mask.any():
        return a
    val = a.copy()
    known = ~mask
    unknown = mask.copy()
    guard = 0
    while unknown.any() and guard < 200:
        guard += 1
        acc = np.zeros_like(val)
        cnt = np.zeros(unknown.shape)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            sv = np.roll(val, (dy, dx), (0, 1))
            sk = np.roll(known, (dy, dx), (0, 1))
            sel = unknown & sk
            acc[sel] += sv[sel]
            cnt[sel] += 1
        fill = unknown & (cnt > 0)
        if not fill.any():
            break
        val[fill] = acc[fill] / cnt[fill][:, None]
        known |= fill
        unknown &= ~fill
    out = val
    for _ in range(smooth):
        avg = (np.roll(out, 1, 0) + np.roll(out, -1, 0) +
               np.roll(out, 1, 1) + np.roll(out, -1, 1)) * 0.25
        out = out.copy()
        out[mask] = avg[mask]
    return out


def inpaint(rgba, mask, iters=300):
    """premultiplied 空间 Laplace 填充：透明处自然补透明，不产生硬边。"""
    a = rgba.astype(np.float64)
    m = mask
    if not m.any():
        return a
    alpha = a[..., 3] / 255.0
    pm = a[..., :3] * alpha[..., None]

    def solve(arr):
        known = ~m
        if not known.any():
            arr = arr.copy()
            arr[m] = 0.0
            return arr
        arr = arr.copy()
        arr[m] = arr[known].mean(axis=0)
        for _ in range(iters):
            avg = (np.roll(arr, 1, 0) + np.roll(arr, -1, 0) +
                   np.roll(arr, 1, 1) + np.roll(arr, -1, 1)) * 0.25
            arr[m] = avg[m]
        return arr

    pm = solve(pm)
    alpha = solve(alpha)
    alpha = np.clip(alpha, 0, 1)
    rgb = np.where(alpha[..., None] > 1e-6, pm / np.maximum(alpha[..., None], 1e-6), 0)
    return np.dstack([np.clip(rgb, 0, 255), np.clip(alpha * 255, 0, 255)])


def fit_font(text, font_path, box_w, box_h, rw=0.96, rh=0.90, start=None):
    size = start or max(6, int(box_h))
    while size >= 5:
        f = ImageFont.truetype(font_path, size)
        bb = f.getbbox(text)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if tw <= box_w * rw and th <= box_h * rh:
            return f, tw, th
        size -= 1
    return ImageFont.truetype(font_path, 5), 0, 0


def draw_label(img, box, text, font_path, fill, size=None,
               stroke=None, stroke_w=0, glow=None, glow_r=0, align="center"):
    x0, y0, x1, y1 = box
    f, tw, th = fit_font(text, font_path, x1 - x0, y1 - y0, start=size)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    if align == "left":
        cx = x0 + 1
        kw = dict(font=f, anchor="lm")
    else:
        kw = dict(font=f, anchor="mm")
    if stroke and stroke_w:
        kw.update(stroke_width=stroke_w, stroke_fill=stroke)
    d.text((cx, cy), text, fill=fill, **kw)
    if glow:
        g = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dg = ImageDraw.Draw(g)
        dg.text((cx, cy), text, fill=glow, font=f, anchor="mm",
                stroke_width=stroke_w + 1, stroke_fill=glow)
        layer = Image.alpha_composite(g.filter(ImageFilter.GaussianBlur(glow_r)), layer)
    return Image.alpha_composite(img, layer), f.size


def sample_color(rgba, mask, dark=True, pct=18):
    px = rgba[mask & (rgba[..., 3] > 128)][:, :3]
    if len(px) == 0:
        return None
    lum = px.mean(axis=1)
    k = max(1, len(px) * pct // 100)
    sel = px[np.argsort(lum)[:k]] if dark else px[np.argsort(lum)[-k:]]
    return tuple(int(v) for v in np.median(sel, axis=0))


# ------------------------------------------------------------------ masks

def mask_state(rgba, state, kind="button"):
    """按状态生成文字掩膜（去掉外框）。"""
    r, g, b = rgba[..., 0], rgba[..., 1], rgba[..., 2]
    mx = rgba[..., :3].max(axis=2)
    mn = rgba[..., :3].min(axis=2)
    sat = (mx - mn) / np.maximum(mx, 1)
    lum = rgba[..., :3].mean(axis=2)
    alpha = rgba[..., 3]
    bg = np.median(lum[alpha > 128])

    if state == "normal":
        m = lum < bg * 0.55
    elif state == "hover":
        m = ((g < 110) & (b < 110) & (r > 110)) | (lum < bg * 0.30)
    elif state == "disabled":
        m = lum < bg * 0.72
    else:  # bright
        m = lum > bg * 1.35

    m = m & (alpha > 90)
    return keep_center(m, min_area=12, min_h=3, tol=2)


def bbox_of(mask, pad=1):
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None
    return (int(xs.min()) - pad, int(ys.min()) - pad,
            int(xs.max()) + 1 + pad, int(ys.max()) + 1 + pad)


def union_bbox(boxes):
    boxes = [b for b in boxes if b]
    if not boxes:
        return None
    return (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes))


# ------------------------------------------------------------------ io

def sprite(img, entry):
    x0, y0, x1, y1 = entry["sheet_box"]
    return np.array(img.crop((x0, y0, x1, y1)).convert("RGBA")).astype(np.float64)


def put(img, entry, arr):
    x0, y0, x1, y1 = entry["sheet_box"]
    img.paste(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA"), (x0, y0))


# ------------------------------------------------------------------ sheet 01

S01_LABELS = {
    "003_BTN_UseItem": "Items", "004_BTN_Load": "Load", "005_BTN_Save": "Save",
    "006_BTN_Equ": "Equip", "007_BTN_Skill": "Magic", "008_BTN_State": "Status",
    "009_BTN_Option": "System", "GU_ADD": "Add Gu", "GU_FIN": "Refine Gu",
    "Buy": "Buy", "Sell": "Sell",
}
S01_TEXT = {"NewGame": "New Game", "CONTINUE": "Load Game", "Exit": "Exit"}
S01_ICON = {"OtherGames": "More", "HintWebIcon": "Guide"}


def base_of(stem):
    b = stem.rstrip("0123456789").rstrip("_")
    if b.endswith("Click"):
        b = b[:-5]
    return b


def do_sheet01(man, report):
    name = "sheet_01_main_menu_buttons.png"
    img = Image.open(os.path.join(BASE, name)).convert("RGBA")
    groups = {}
    for e in man["sheets"][name]["entries"]:
        stem = e["file"][:-4]
        groups.setdefault(base_of(stem), []).append((stem, e))

    for base, items in groups.items():
        if base in ("NButton",):
            continue
        if base in S01_LABELS:
            text, font, style = S01_LABELS[base], F_SERIF, "button"
        elif base in S01_TEXT:
            text, font, style = S01_TEXT[base], F_SCRIPT, "text"
        elif base in S01_ICON:
            text, font, style = S01_ICON[base], F_BOLD, "icon"
        else:
            report.append((name, base, "SKIP"))
            continue

        states = {}
        for stem, e in items:
            states[stem] = (e, sprite(img, e))

        # 用「常态」那张定出统一的文字矩形与字形掩膜，各状态共用，保证位置一致
        ref_stem = next((s for s in states if s.endswith("0")), next(iter(states)))
        a_ref = states[ref_stem][1]
        h, w = a_ref.shape[:2]
        ins = {"button": 8, "text": 5, "icon": 6}[style]
        if style == "icon":
            bbs = {"OtherGames": (1, 22, 70, 78), "HintWebIcon": (6, 8, 74, 74)}
            m_ref = np.zeros((h, w), dtype=bool)
            x0, y0, x1, y1 = bbs.get(base, (2, 6, w - 2, h - 2))
            m_ref[max(0, y0):min(h, y1), max(0, x0):min(w, x1)] = True
        else:
            main = "normal" if style == "button" else "bright"
            m_ref = keep_center(inset_mask(mask_state(a_ref, main), ins), 12, 3, tol=ins)
        bb = bbox_of(m_ref, pad=2)
        if bb is None:
            report.append((name, base, "NO RECT"))
            continue
        bb = (max(bb[0], 1), max(bb[1], 1), min(bb[2], w - 1), min(bb[3], h - 1))
        rect = np.zeros((h, w), dtype=bool)
        rect[max(0, bb[1] - 4):bb[3] + 4, max(0, bb[0] - 4):bb[2] + 4] = True
        mdil = dilate(m_ref, 1) if style != "icon" else m_ref

        for stem, (e, a) in states.items():
            state = {"0": "normal", "1": "hover", "2": "disabled"}.get(stem[-1], "normal")
            if style == "text":
                state = "bright" if stem[-1] == "0" else "brightglow"
            if style == "icon":
                mx = a[..., :3].max(axis=2)
                mn = a[..., :3].min(axis=2)
                sat = (mx - mn) / np.maximum(mx, 1)
                m = ((mx > 175) & (sat < 0.5)) & (a[..., 3] > 90) & rect
                m = dilate(m, 3)
            elif style == "text":
                m = dilate(mdil, 2) & rect
            else:
                key = "bright" if state == "brightglow" else state
                m = (mask_state(a, key) | mdil) & rect
            if style == "icon":
                m = keep_big(m, 10, 3)
            else:
                m = dilate(keep_center(m, 10, 3, tol=0), 2)
            a2 = inpaint(a, m)
            out = Image.fromarray(a2.clip(0, 255).astype(np.uint8), "RGBA")
            if style == "icon":
                out, fs = draw_label(out, bb, text, font, fill=(255, 255, 255, 255),
                                     stroke=(0, 0, 0, 255), stroke_w=1)
            elif state == "bright":
                out, fs = draw_label(out, bb, text, font, fill=PALETTE["bright"] + (255,),
                                     stroke=(0, 0, 0, 200), stroke_w=1,
                                     glow=PALETTE["bright_glow"] + (60,), glow_r=1.0)
            elif state == "brightglow":
                out, fs = draw_label(out, bb, text, font, fill=(255, 240, 170, 255),
                                     stroke=(64, 38, 4, 255), stroke_w=1,
                                     glow=(255, 195, 40, 130), glow_r=1.1)
            elif state == "hover":
                out, fs = draw_label(out, bb, text, font, fill=PALETTE["hover"] + (255,),
                                     stroke=PALETTE["glow"] + (255,), stroke_w=1,
                                     glow=(255, 200, 70, 145), glow_r=1.4)
            elif state == "disabled":
                out, fs = draw_label(out, bb, text, font, fill=PALETTE["disabled"] + (255,))
            else:
                out, fs = draw_label(out, bb, text, font, fill=PALETTE["dark"] + (255,))
            put(img, e, np.array(out).astype(np.float64))
        report.append((name, base, f"{text} bb={bb}"))

    img.save(os.path.join(OUT, name))
    print("saved", name)


# ------------------------------------------------------------------ sheet 02

S02_LABELS = {"FM_01": "Attack", "FM_02": "Magic", "FM_03": "Items", "FM_04": "Defend",
              "FM_05": "Combo", "FM_06": "Throw", "FM_07": "Equip", "FM_08": "Auto",
              "FM_09": "Flee"}


def mask_fm(rgba):
    """青色/蓝色字：按行密度挑出文字带，避开八角边框（边框也是青色细线）。"""
    r, g, b = rgba[..., 0], rgba[..., 1], rgba[..., 2]
    h, w = rgba.shape[:2]
    cy = (b - r > 40) & (rgba[..., 3] > 60)
    prof = cy.sum(axis=1)
    rows = np.zeros(h, dtype=bool)
    lo, hi = int(h * 0.28), int(h * 0.98)
    rows[lo:hi] = prof[lo:hi] > max(8, int(w * 0.16))
    return keep_big(cy & rows[:, None], 10, 3)


def do_sheet02(man, report):
    name = "sheet_02_battle_menu_FM.png"
    img = Image.open(os.path.join(BASE, name)).convert("RGBA")
    groups = {}
    for e in man["sheets"][name]["entries"]:
        stem = e["file"][:-4]
        groups.setdefault(stem[:-2], []).append((stem, e))
    for base, items in groups.items():
        text = S02_LABELS[base]
        states = {}
        for stem, e in items:
            states[stem] = (e, sprite(img, e))
        # 以三张里字形最清楚的那张（常态=青色）定掩膜，三态共用
        ref = next((s for s in states if s.endswith("0")), next(iter(states)))
        a_ref = states[ref][1]
        h, w = a_ref.shape[:2]
        m_ref = keep_big(mask_fm(a_ref), 10, 3)
        if not m_ref.any():
            m_ref = keep_big(mask_fm(states[next(iter(states))][1]), 6, 2)
        ys, xs = np.nonzero(m_ref)
        bb = (int(xs.min()) - 1, int(ys.min()) - 1, int(xs.max()) + 2, int(ys.max()) + 2)
        rect = np.zeros((h, w), dtype=bool)
        rect[max(0, bb[1] - 4):min(h, bb[3] + 4), max(0, bb[0] - 3):min(w, bb[2] + 3)] = True
        mdil = dilate(m_ref, 3) & rect

        for stem, (e, a) in states.items():
            m = keep_big(dilate(mdil, 1) & rect, 8, 2)
            a2 = inpaint_nn(a, m, smooth=2)
            out = Image.fromarray(a2.clip(0, 255).astype(np.uint8), "RGBA")
            if stem.endswith("2"):
                fill = (200, 200, 198, 255)
            elif stem.endswith("1"):
                fill = (74, 130, 255, 255)
            else:
                fill = (96, 232, 230, 255)
            out, fs = draw_label(out, bb, text, F_BOLD, fill=fill,
                                 stroke=(0, 0, 0, 255), stroke_w=1)
            put(img, e, np.array(out).astype(np.float64))
        report.append((name, base, f"{text} bb={bb}"))
    img.save(os.path.join(OUT, name))
    print("saved", name)


# ------------------------------------------------------------------ sheet 03

def mask_bright_wood(rgba, floor=None):
    lum = rgba[..., :3].mean(axis=2)
    a = rgba[..., 3]
    bg = np.median(lum[a > 128])
    return keep_center((lum > max(180, bg * 1.5)) & (a > 100), 12, 3, tol=2)


def mask_dark_banner(rgba):
    lum = rgba[..., :3].mean(axis=2)
    a = rgba[..., 3]
    bg = np.median(lum[a > 128])
    return keep_center((lum < bg * 0.62) & (a > 100), 12, 3, tol=2)


def do_sheet03(man, report):
    name = "sheet_03_rolename_levelup.png"
    img = Image.open(os.path.join(BASE, name)).convert("RGBA")
    roles = ["Li Xiaoyao", "Lin Yueru", "Zhao Ling'er", "Anu", "Witch Queen"]
    ups = ["Xiaoyao Level Up!", "Ling'er Level Up!", "Yueru Level Up!",
           "Anu Level Up!", "Witch Queen Level Up!"]
    entries = [e for e in man["sheets"][name]["entries"] if not e["file"].startswith("9015")]
    # 先抹除并算出每组统一字号
    plan, fsize = [], {}
    for e in entries:
        stem = e["file"][:-4]
        a = sprite(img, e)
        h, w = a.shape[:2]
        if stem.startswith("RoleName"):
            text, m = roles[int(stem[-1])], dilate(inset_mask(mask_bright_wood(a), 3), 3)
            key, fill, stroke = "name", (255, 238, 190, 255), (52, 22, 8, 255)
        else:
            text, m = ups[int(stem[-1])], dilate(inset_mask(mask_dark_banner(a), 3), 3)
            key, fill, stroke = "up", PALETTE["dark"] + (255,), None
        bb = bbox_of(m, pad=2)
        if key == "name":  # 名牌横向空间比汉字占的宽，允许用满木牌内区
            bb = (int(w * 0.12), bb[1], int(w * 0.88), bb[3])
        a2 = inpaint_nn(a, m, smooth=2)
        out = Image.fromarray(a2.clip(0, 255).astype(np.uint8), "RGBA")
        f, tw, th = fit_font(text, F_SERIF, bb[2] - bb[0], bb[3] - bb[1])
        fsize[key] = f.size if key not in fsize else min(fsize[key], f.size)
        plan.append((e, out, text, bb, key, fill, stroke))
        put(img, e, np.array(out).astype(np.float64))

    for e, out, text, bb, key, fill, stroke in plan:
        out, fs = draw_label(out, bb, text, F_SERIF, fill=fill,
                             stroke=stroke, stroke_w=1 if stroke else 0,
                             size=fsize[key])
        put(img, e, np.array(out).astype(np.float64))
        report.append((name, e["file"], f"{text} bb={bb} fs={fs}"))
    img.save(os.path.join(OUT, name))
    print("saved", name)


# ------------------------------------------------------------------ sheet 04

def mask_stat(rgba):
    mx = rgba[..., :3].max(axis=2)
    mn = rgba[..., :3].min(axis=2)
    sat = (mx - mn) / np.maximum(mx, 1)
    m = ((sat < 0.22) & (mx > 200)) | (mx < 95)
    return keep_big(m & (rgba[..., 3] > 90), 10, 3)


def do_sheet04(man, report):
    name = "sheet_04_equip_slots_Stat.png"
    img = Image.open(os.path.join(BASE, name)).convert("RGBA")
    labels = ["Head", "Cape", "Armor", "Weapon", "Accessory", "Boots"]
    # 统一字号：取能放进任一枚徽章的最大值
    entries = man["sheets"][name]["entries"]
    fsize = None
    for e in entries:
        i = int(e["file"][4:-4])
        a = sprite(img, e)
        h, w = a.shape[:2]
        bb = (10, int(h * 0.26), w - 9, int(h * 0.70))
        mx = a[..., :3].max(axis=2)
        mn = a[..., :3].min(axis=2)
        sat = (mx - mn) / np.maximum(mx, 1)
        m = keep_center(((sat < 0.28) & (mx > 170)) | (mx < 110), 10, 3, tol=2)
        a2 = inpaint_nn(a, dilate(m, 3), smooth=2)
        out = Image.fromarray(a2.clip(0, 255).astype(np.uint8), "RGBA")
        f, tw, th = fit_font(labels[i], F_SERIF, bb[2] - bb[0], bb[3] - bb[1])
        fsize = f.size if fsize is None else min(fsize, f.size)
        put(img, e, np.array(out).astype(np.float64))
    for e in entries:
        i = int(e["file"][4:-4])
        a = sprite(img, e)
        h, w = a.shape[:2]
        bb = (10, int(h * 0.26), w - 9, int(h * 0.70))
        out = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")
        out, fs = draw_label(out, bb, labels[i], F_SERIF, fill=(255, 253, 246, 255),
                             stroke=(92, 50, 14, 255), stroke_w=1, size=fsize)
        put(img, e, np.array(out).astype(np.float64))
        report.append((name, e["file"], f"{labels[i]} fs={fs}"))
    img.save(os.path.join(OUT, name))
    print("saved", name)


# ------------------------------------------------------------------ main

def main(only=None):
    man = json.load(open(os.path.join(BASE, "sheets_manifest.json"), encoding="utf-8"))
    report = []
    jobs = {"1": do_sheet01, "2": do_sheet02, "3": do_sheet03, "4": do_sheet04,
            "5": lambda m, r: do_sheet05(m, r), "6": lambda m, r: do_sheet06(m, r),
            "7": lambda m, r: do_sheet07(m, r)}
    for k, fn in jobs.items():
        if only and only != k:
            continue
        fn(man, report)
    with open(os.path.join(OUT, "_report.txt"), "w", encoding="utf-8") as f:
        for r in report:
            f.write(" | ".join(str(x) for x in r) + "\n")




# ------------------------------------------------------------------ sheet 05

def do_sheet05(man, report, variant="script"):
    name = "sheet_05_title_loading.png"
    img = Image.open(os.path.join(BASE, name)).convert("RGBA")
    font_path = {"script": F_SCRIPT, "italic": os.path.join(F, "palabi.ttf"),
                 "bold": F_SERIF}[variant]
    for e in man["sheets"][name]["entries"]:
        a = sprite(img, e)
        h, w = a.shape[:2]
        lum = a[..., :3].mean(axis=2)
        r, g, b = a[..., 0], a[..., 1], a[..., 2]

        # 标题带：原字带大面积红色柔光，抠不干净；改用重度模糊版覆盖该带，
        # 保留原来大尺度的明暗分布，去掉字形。
        y0, y1 = int(h * 0.075), int(h * 0.415)
        base = Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGBA")
        ba = np.array(base.filter(ImageFilter.GaussianBlur(28))).astype(np.float64)
        a2 = a.copy()
        for y in range(y0, y1):
            edge = min(y - y0, (y1 - 1) - y) / 10.0
            k = min(1.0, edge)
            a2[y] = ba[y] * k + a[y] * (1 - k)
        out = Image.fromarray(a2.clip(0, 255).astype(np.uint8), "RGBA")

        d = ImageDraw.Draw(out)
        l1, l2 = "The Legend of", "Sword and Fairy"
        size1 = int(38 * 640 / w)
        size2 = int(50 * 640 / w)
        f1 = ImageFont.truetype(font_path, size1)
        f2 = ImageFont.truetype(font_path, size2)
        cx = w // 2
        ty1, ty2 = int(h * 0.185), int(h * 0.29)
        for txt, fnt, yy, sw in ((l1, f1, ty1, 2), (l2, f2, ty2, 2)):
            glow = Image.new("RGBA", out.size, (0, 0, 0, 0))
            dg = ImageDraw.Draw(glow)
            dg.text((cx, yy), txt, font=fnt, anchor="mm", fill=(255, 40, 30, 210),
                    stroke_width=sw + 2, stroke_fill=(255, 40, 30, 190))
            out = Image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(3.2)), out)
            layer = Image.new("RGBA", out.size, (0, 0, 0, 0))
            ImageDraw.Draw(layer).text((cx, yy), txt, font=fnt, anchor="mm",
                                       fill=(252, 250, 245, 255), stroke_width=sw,
                                       stroke_fill=(120, 10, 8, 255))
            out = Image.alpha_composite(out, layer)

        # 版权行：整行重写（原 © 与中文挤在一处，只换中文会错位）
        oa = np.array(out).astype(np.float64)
        m2 = np.zeros((h, w), dtype=bool)
        m2[int(h * 0.945):int(h * 0.995), int(w * 0.645):w - 4] = True
        oa = inpaint_nn(oa, m2, smooth=4)
        out = Image.fromarray(oa.clip(0, 255).astype(np.uint8), "RGBA")
        d = ImageDraw.Draw(out)
        f3 = ImageFont.truetype(os.path.join(F, "segoeui.ttf"), max(6, int(8.4 * 640 / w)))
        d.text((w - 8, int(h * 0.975)), "© 2001-2017 SOFTSTAR ENTERTAINMENT INC.",
               font=f3, anchor="rm", fill=(226, 224, 220, 255))
        put(img, e, np.array(out).astype(np.float64))
        report.append((name, e["file"], f"title {variant} {size1}/{size2}"))
    img.save(os.path.join(OUT, name))
    print("saved", name)




# ------------------------------------------------------------------ 新增：06 / 07

def cluster_boxes(mask, gap=6, min_area=12):
    """把相邻连通域合并成一组（一个字/一行），返回 bbox 列表（y0,x0,y1,x1）。"""
    comps = [c for c in components(mask) if c[0] >= min_area]
    boxes = [list(c[1]) for c in comps]
    changed = True
    while changed:
        changed = False
        out = []
        while boxes:
            b = boxes.pop()
            merged = False
            for i, o in enumerate(out):
                if not (b[1] - gap > o[3] or o[1] - gap > b[3] or
                        b[0] - gap > o[2] or o[0] - gap > b[2]):
                    out[i] = [min(b[0], o[0]), min(b[1], o[1]),
                              max(b[2], o[2]), max(b[3], o[3])]
                    merged = True
                    changed = True
                    break
            if not merged:
                out.append(b)
        boxes = out
    return [tuple(b) for b in boxes]


def retexture(arr, mask, src_box, radius=3, weight=0.9):
    """把一块干净区域的「高频细节」贴回被推平的地方，恢复纸张/木纹质感。"""
    x0, y0, x1, y1 = src_box
    patch = arr[y0:y1, x0:x1, :3]
    base = np.array(Image.fromarray(patch.clip(0, 255).astype(np.uint8))
                    .filter(ImageFilter.GaussianBlur(radius))).astype(np.float64)
    grain = patch - base
    gh, gw = grain.shape[:2]
    out = arr.copy()
    ys, xs = np.nonzero(mask & (arr[..., 3] > 40))
    if len(ys) == 0:
        return out
    out[ys, xs, :3] = np.clip(out[ys, xs, :3] + grain[ys % gh, xs % gw] * weight, 0, 255)
    return out


def rect_mask(shape, box):
    h, w = shape
    m = np.zeros((h, w), dtype=bool)
    x0, y0, x1, y1 = box
    m[max(0, y0):min(h, y1), max(0, x0):min(w, x1)] = True
    return m


def band_split(mask, min_count=6, gap=3, min_h=14):
    """按行投影把文字切成若干行块，返回 [(y0,y1), ...]。"""
    prof = mask.sum(axis=1)
    rows = [y for y in range(len(prof)) if prof[y] >= min_count]
    if not rows:
        return []
    groups = [[rows[0]]]
    for y in rows[1:]:
        if y - groups[-1][-1] <= gap:
            groups[-1].append(y)
        else:
            groups.append([y])
    out = []
    for g in groups:
        y0, y1 = g[0], g[-1] + 1
        if y1 - y0 >= min_h:
            out.append((y0, y1))
    return out


def ellipse_mask(shape, cx, cy, rx, ry):
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w]
    return (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2) <= 1.0


def do_sheet06(man, report):
    name = "sheet_06_options_shops_badges.png"
    img = Image.open(os.path.join(BASE, name)).convert("RGBA")
    entries = man["sheets"][name]["entries"]

    # ---- 系统设置弹窗三态（三行菜单，光标行高亮）
    dlg_hi = {"9006_2": 0, "9006_3": 1, "9006_4": 2}
    dlg_labels = ["Music", "SFX", "Exit Game"]
    plan = []
    for e in entries:
        stem = e["file"][:-4]
        if stem not in dlg_hi:
            continue
        a = sprite(img, e)
        h, w = a.shape[:2]
        lum = a[..., :3].mean(axis=2)
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        reg = rect_mask((h, w), (26, 60, 160, 200))
        m = ((lum < 62) | ((r > 135) & (g < 105) & (b < 95)) |
             ((lum > 200) & (b > 150))) & reg & (a[..., 3] > 90)
        m = keep_big(m, 8, 2)
        # 去掉横长的装饰笔画（笔刷纹），只留字
        keep = np.zeros_like(m)
        for area, bb2, cm in components(m):
            y0, x0, y1, x1 = bb2
            ww, hh = x1 - x0 + 1, y1 - y0 + 1
            if ww > 46 and hh < 24:
                continue
            keep |= cm
        m = keep
        bands = band_split(m, min_count=5, gap=4, min_h=14)
        bands = [bb for bb in bands if 80 <= bb[0] <= 200][:3]
        plan.append((e, a, m, bands, dlg_hi[stem]))

    # 统一字号：按最窄的一行（含 Exit Game）算
    fs_common = 99
    for e, a, m, bands, hi in plan:
        for i, (y0, y1) in enumerate(bands):
            f, tw, th = fit_font(dlg_labels[i], F_SERIF, 152 - 30, y1 - y0 + 4)
            fs_common = min(fs_common, f.size)

    for e, a, m, bands, hi in plan:
        h, w = a.shape[:2]
        mm = np.zeros((h, w), dtype=bool)
        right = [112, 112, 152]
        for i, (y0, y1) in enumerate(bands):
            if i == hi:      # 高亮行自带一大片红色柔光，整条抹掉最干净
                mm[max(0, y0 - 4):min(h, y1 + 4), 26:min(w, right[min(i, 2)])] = True
            else:
                sub = m.copy()
                sub[:max(0, y0 - 5), :] = False
                sub[min(h, y1 + 5):, :] = False
                mm |= sub
        md = dilate(mm, 3)
        a2 = inpaint_nn(a, md, smooth=2)
        a2 = retexture(a2, md, (40, 66, 140, 94), radius=3, weight=0.85)
        # 抹除区整体偏亮/偏暗时，按面板羊皮纸中位数把亮度校回去
        ref = np.median(a[62:196, 30:150, :3].mean(axis=2))
        for i, (y0, y1) in enumerate(bands):
            ys0, ys1 = max(0, y0 - 4), min(h, y1 + 4)
            xs0, xs1 = 26, min(w, right[min(i, 2)])
            block = a2[ys0:ys1, xs0:xs1, :3]
            d = ref - np.median(block.mean(axis=2))
            a2[ys0:ys1, xs0:xs1, :3] = np.clip(block + d * 0.8, 0, 255)
        out = Image.fromarray(a2.clip(0, 255).astype(np.uint8), "RGBA")
        for i, (y0, y1) in enumerate(bands):
            bb = (28, y0 - 3, 152, y1 + 3)
            if i == hi:
                out, fs = draw_label(out, bb, dlg_labels[i], F_SERIF,
                                     fill=PALETTE["hover"] + (255,),
                                     stroke=PALETTE["glow"] + (255,), stroke_w=1,
                                     glow=(255, 195, 70, 150), glow_r=1.5,
                                     size=fs_common)
            else:
                out, fs = draw_label(out, bb, dlg_labels[i], F_SERIF,
                                     fill=PALETTE["dark"] + (255,), size=fs_common)
        put(img, e, np.array(out).astype(np.float64))
        report.append((name, e["file"], f"dialog bands={bands} fs={fs_common}"))

    # ---- 商店牌匾（单字大徽）
    for stem, label in (("9017_4", "Pawn"), ("9017_6", "Herbs")):
        e = next(x for x in entries if x["file"][:-4] == stem)
        a = sprite(img, e)
        h, w = a.shape[:2]
        lum = a[..., :3].mean(axis=2)
        circ = ellipse_mask((h, w), w / 2, h * 0.505, w * 0.30, h * 0.21)
        m = keep_big((lum < 100) & circ & (a[..., 3] > 90), 25, 5)
        if not m.any():
            m = keep_big((lum < 115) & circ & (a[..., 3] > 90), 25, 5)
        col = sample_color(a, m, dark=True)
        a2 = inpaint_nn(a, dilate(m, 2), smooth=3)
        out = Image.fromarray(a2.clip(0, 255).astype(np.uint8), "RGBA")
        ys, xs = np.nonzero(m)
        cx, cy = int((xs.min() + xs.max()) / 2), int((ys.min() + ys.max()) / 2)
        bb = (cx - 68, cy - 38, cx + 68, cy + 38)
        out, fs = draw_label(out, bb, label, F_SERIF, fill=tuple(col) + (255,))
        put(img, e, np.array(out).astype(np.float64))
        report.append((name, e["file"], f"{label} bb={bb} fs={fs} col={col}"))

    # ---- 仙术 / 五行徽章
    labels = ["Heal", "Ult.", "Buff", "Sword", "Hex",
              "Wind", "Bolt", "Ice", "Fire", "Earth"]
    badges = [(x["file"][:-4], x) for x in entries if x["file"].startswith("9009")]
    box = (26, 26, 132, 96)
    fs_common = 99
    for stem, e in badges:
        lab = labels[int(stem[-1])]
        f, tw, th = fit_font(lab, F_SERIF, box[2] - box[0], box[3] - box[1])
        fs_common = min(fs_common, f.size)

    for stem, e in badges:
        idx = int(stem[-1])
        a = sprite(img, e)
        h, w = a.shape[:2]
        ell = ellipse_mask((h, w), w / 2, h / 2, w * 0.365, h * 0.365)
        ring = ellipse_mask((h, w), w / 2, h / 2, w * 0.26, h * 0.26)
        mx = a[..., :3].max(axis=2)
        mn = a[..., :3].min(axis=2)
        sat = (mx - mn) / np.maximum(mx, 1)
        m = (((mx >= 200) & (sat >= 0.78)) |
             ((mx >= 240) & (sat < 0.28) & ell)) & (a[..., 3] > 90)
        m = keep_big(m, 8, 2)
        md = dilate(m, 4)

        dish = np.median(a[ell & ~ring & ~md][:, :3], axis=0)
        px = a[m][:, :3]
        if len(px) == 0:
            col = tuple(int(v) for v in dish)
        else:
            s2 = (px.max(axis=1) - px.min(axis=1)) / np.maximum(px.max(axis=1), 1)
            k = max(20, int(len(px) * 0.25))
            sel = px[np.argsort(s2)[-k:]]          # 最饱和的那部分即笔画本色
            col = tuple(int(v) for v in np.median(sel, axis=0))

        a2 = inpaint_nn(a, md, smooth=3)
        L = np.array(Image.fromarray(np.clip(a2[..., :3].mean(axis=2), 0, 255)
                                     .astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))
                     ).astype(np.float64)
        rec = dish[None, None, :] * (L / np.maximum(dish.mean(), 1))[..., None]
        a2[..., :3] = np.where(ell[..., None], np.clip(rec, 0, 255), a2[..., :3])
        # 字有一小截压在框内唇上，用框色抹掉，避免留下彩色小碎点
        outer = md & ~ell
        if outer.any():
            lip = ellipse_mask((h, w), w / 2, h / 2, w * 0.44, h * 0.44) & ~ell & ~md
            if lip.any():
                frame_col = np.median(a[lip][:, :3], axis=0)
                a2[..., :3] = np.where(outer[..., None],
                                       np.clip(frame_col, 0, 255), a2[..., :3])

        out = Image.fromarray(a2.clip(0, 255).astype(np.uint8), "RGBA")
        body = tuple(int(c + (255 - c) * 0.50) for c in col)
        out, fs = draw_label(out, box, labels[idx], F_SERIF,
                             fill=body + (255,), stroke=col + (255,), stroke_w=1,
                             glow=col + (150,), glow_r=2.6, size=fs_common)
        put(img, e, np.array(out).astype(np.float64))
        report.append((name, e["file"], f"{labels[idx]} fs={fs} col={col}"))

    img.save(os.path.join(OUT, name))
    print("saved", name)


def do_sheet07(man, report):
    name = "sheet_07_status_bg_9060.png"
    img = Image.open(os.path.join(BASE, name)).convert("RGBA")
    labels = ["Level", "EXP", "HP", "MP", "ATK", "MAG", "DEF", "AGI", "LUK"]
    badges = [("Head", 390, 34), ("Cape", 462, 39), ("Armor", 526, 75),
              ("Weapon", 584, 130), ("Accessory", 596, 199), ("Boots", 592, 272)]

    for e in man["sheets"][name]["entries"]:
        a = sprite(img, e)
        h, w = a.shape[:2]
        lum = a[..., :3].mean(axis=2)

        # ---- 左侧卷轴 9 项属性
        reg = rect_mask((h, w), (16, 55, 118, 400))
        m = keep_big((lum < 120) & reg & (a[..., 3] > 90), 12, 4)
        bands = [bb for bb in band_split(m, 4, 4, 12) if 60 <= bb[0] <= 360]
        bands = bands[:9]
        if len(bands) < 9:
            report.append((name, e["file"], f"only {len(bands)} bands"))
        md = np.zeros((h, w), dtype=bool)
        for y0, y1 in bands:
            md[max(0, y0 - 3):min(h, y1 + 3), 20:76] = True
        md = dilate(md, 1)
        col = sample_color(a, m, dark=True)
        a2 = inpaint_nn(a, md, smooth=2)
        a2 = retexture(a2, md, (96, 58, 176, 92), radius=2, weight=0.75)
        out = Image.fromarray(a2.clip(0, 255).astype(np.uint8), "RGBA")
        fs_common = 99
        for i, (y0, y1) in enumerate(bands):
            if i >= len(labels):
                break
            f, tw, th = fit_font(labels[i], F_SERIF, 116, max(14, y1 - y0 + 6))
            fs_common = min(fs_common, f.size)
        for i, (y0, y1) in enumerate(bands):
            if i >= len(labels):
                break
            bb = (24, y0 - 4, 140, y1 + 4)
            out, fs = draw_label(out, bb, labels[i], F_SERIF,
                                 fill=tuple(col) + (255,), size=fs_common, align="left")
        report.append((name, e["file"], f"labels={len(bands)} fs={fs_common} col={col}"))

        # ---- 右上 6 枚圆形徽章
        fs_b = 99
        for lab, cx, cy in badges:
            f, tw, th = fit_font(lab, F_SERIF, 40, 20)
            fs_b = min(fs_b, f.size)
        for lab, cx, cy in badges:
            yy, xx = np.mgrid[0:h, 0:w]
            disc = ((xx - cx) ** 2 + (yy - cy) ** 2) <= 27 ** 2
            inner = ((xx - cx) ** 2 + (yy - cy) ** 2) <= 23 ** 2
            mb = (lum < 95) & disc & (a[..., 3] > 90)
            mb = keep_big(mb, 1, 1)
            # 第二遍：只补回零星的小残点，避免把金色明暗当字吃掉
            resid = (lum < 132) & inner & (a[..., 3] > 90)
            small = np.zeros_like(resid)
            for area, bb2, cm in components(resid):
                if area <= 60:
                    small |= cm
            mb = mb | small
            bcol = sample_color(a, mb, dark=True) or (94, 46, 12)
            arr = np.array(out).astype(np.float64)
            gold = np.median(arr[(disc & ~inner & ~mb)][:, :3], axis=0) if (disc & ~inner & ~mb).any() else np.array([246, 232, 160.])
            arr = inpaint_nn(arr, dilate(mb, 2), smooth=2)
            L = np.array(Image.fromarray(np.clip(arr[..., :3].mean(axis=2), 0, 255)
                                         .astype(np.uint8)).filter(ImageFilter.GaussianBlur(5))
                         ).astype(np.float64)
            rec = gold[None, None, :] * (L / max(gold.mean(), 1))[..., None]
            arr[..., :3] = np.where(inner[..., None], np.clip(rec, 0, 255), arr[..., :3])
            out = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA")
            if mb.any():
                ys2, xs2 = np.nonzero(mb)
                cx = int((xs2.min() + xs2.max()) / 2)
                cy = int((ys2.min() + ys2.max()) / 2)
            bb = (cx - 21, cy - 9, cx + 21, cy + 10)
            out, fs = draw_label(out, bb, lab, F_SERIF,
                                 fill=tuple(bcol) + (255,), size=fs_b)
            report.append((name, e["file"], f"badge {lab} fs={fs}"))

        put(img, e, np.array(out).astype(np.float64))

    img.save(os.path.join(OUT, name))
    print("saved", name)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)

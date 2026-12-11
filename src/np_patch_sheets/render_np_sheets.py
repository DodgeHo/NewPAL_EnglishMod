# -*- coding: utf-8 -*-
"""
NewPAL-Community-Patch v0.3.3 新增 UI 贴图英化。
读 sheets_manifest.json 精确裁切 → 抹掉中文 → 原位排英文 → 输出到 _en_output/。
格子尺寸 / 位置 / 透明通道完全不动。
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "_en_output")
os.makedirs(OUT, exist_ok=True)

F = r"C:\Windows\Fonts"
F_SERIF = os.path.join(F, "palab.ttf")                       # Palatino Linotype Bold
F_NARROW = os.path.join(F, "LiberationSansNarrow-Bold.ttf")  # 地图标签用窄体

DARK = (58, 28, 10)
HOVER_FILL = (255, 252, 240)
HOVER_GLOW = (255, 96, 26)

# ---------------------------------------------------------------- masks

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


def keep_big(mask, min_area=10, min_h=3):
    res = np.zeros_like(mask)
    for area, bbox, cm in components(mask):
        if area >= min_area and (bbox[2] - bbox[0] + 1) >= min_h:
            res |= cm
    return res


def rect_mask(shape, box):
    h, w = shape
    x0, y0, x1, y1 = box
    m = np.zeros((h, w), dtype=bool)
    m[max(0, y0):min(h, y1), max(0, x0):min(w, x1)] = True
    return m


def bbox_of(mask, pad=1):
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None
    return (int(xs.min()) - pad, int(ys.min()) - pad,
            int(xs.max()) + 1 + pad, int(ys.max()) + 1 + pad)


# ---------------------------------------------------------------- fill

def inpaint_nn(rgba, mask, smooth=1):
    """最近已知像素向外扩散填充，再在掩膜内平滑。"""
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


def retexture(arr, mask, src_box, radius=3, weight=0.8):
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


# ---------------------------------------------------------------- text

def fit_font(text, font_path, box_w, box_h, rw=0.98, rh=0.92, start=None):
    size = start or max(6, int(box_h) + 2)
    while size >= 5:
        f = ImageFont.truetype(font_path, size)
        bb = f.getbbox(text)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        if tw <= box_w * rw and th <= box_h * rh:
            return f, tw, th
        size -= 1
    return ImageFont.truetype(font_path, 5), 0, 0


def draw_label(img, box, text, font_path, fill, size=None, stroke=None, stroke_w=0,
               glow=None, glow_r=0, align="center"):
    x0, y0, x1, y1 = box
    f, tw, th = fit_font(text, font_path, x1 - x0, y1 - y0, start=size)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if align == "left":
        cx, cy, anchor = x0 + 1, (y0 + y1) / 2, "lm"
    else:
        cx, cy, anchor = (x0 + x1) / 2, (y0 + y1) / 2, "mm"
    kw = dict(font=f, anchor=anchor)
    if stroke and stroke_w:
        kw.update(stroke_width=stroke_w, stroke_fill=stroke)
    d.text((cx, cy), text, fill=fill, **kw)
    if glow:
        g = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dg = ImageDraw.Draw(g)
        dg.text((cx, cy), text, fill=glow, font=f, anchor=anchor,
                stroke_width=stroke_w + 2, stroke_fill=glow)
        layer = Image.alpha_composite(g.filter(ImageFilter.GaussianBlur(glow_r)), layer)
    return Image.alpha_composite(img, layer), f.size


def sample_color(rgba, mask, dark=True, pct=20):
    px = rgba[mask & (rgba[..., 3] > 90)][:, :3]
    if len(px) == 0:
        return None
    lum = px.mean(axis=1)
    k = max(1, len(px) * pct // 100)
    sel = px[np.argsort(lum)[:k]] if dark else px[np.argsort(lum)[-k:]]
    return tuple(int(v) for v in np.median(sel, axis=0))


# ---------------------------------------------------------------- io

def sprite(img, entry):
    x0, y0, x1, y1 = entry["sheet_box"]
    return np.array(img.crop((x0, y0, x1, y1)).convert("RGBA")).astype(np.float64)


def put(img, entry, arr):
    x0, y0, x1, y1 = entry["sheet_box"]
    img.paste(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA"), (x0, y0))


def text_layers(rgba, box, highlighted):
    """在一行里抹掉中文：普通行抹暗字，高亮行额外抹白字+橙红柔光。"""
    h, w = rgba.shape[:2]
    x0, y0, x1, y1 = box
    reg = rect_mask((h, w), (x0, y0, x1, y1))
    lum = rgba[..., :3].mean(axis=2)
    r, g, b = rgba[..., 0], rgba[..., 1], rgba[..., 2]
    if highlighted:
        m = ((lum < 110) | ((lum > 225) & (b > 170)) |
             ((r > 195) & (g > 70) & (g < 190) & (b < 130))) & reg
    else:
        m = (lum < 110) & reg
    m = keep_big(m & (rgba[..., 3] > 90), 8, 3)
    return dilate(m, 2 if not highlighted else 3)


# ---------------------------------------------------------------- sheet 01

OPT_LINES = [(60, 95, 24, 92), (98, 130, 24, 92),
             (130, 162, 24, 116), (162, 198, 24, 154)]
OPT_SWITCH = (130, 162, 124, 162)


def do_sheet01(man, report):
    name = "np_sheet_01_options.png"
    img = Image.open(os.path.join(BASE, name)).convert("RGBA")
    for e in man["sheets"][name]["entries"]:
        stem = e["file"][:-4]
        hi = int(stem[-1])
        is_on = stem.startswith("np_option_on")
        labels = ["Music", "SFX", "No Enc.", "Exit Game"]
        sw = "On" if is_on else "Off"
        a = sprite(img, e)
        h, w = a.shape[:2]

        masks = []
        for i, bb in enumerate(OPT_LINES):
            masks.append(text_layers(a, (bb[2], bb[0], bb[3], bb[1]), i == hi))
        sw_mask = text_layers(a, (OPT_SWITCH[2], OPT_SWITCH[0], OPT_SWITCH[3], OPT_SWITCH[1]),
                              hi == 2)
        m = np.zeros((h, w), dtype=bool)
        for mm in masks:
            m |= mm
        m |= sw_mask

        a2 = inpaint_nn(a, m, smooth=2)
        a2 = retexture(a2, m, (30, 40, 150, 58), radius=3, weight=0.8)

        out = Image.fromarray(a2.clip(0, 255).astype(np.uint8), "RGBA")
        fs_common = 99
        for i, bb in enumerate(OPT_LINES):
            f, tw, th = fit_font(labels[i], F_SERIF, bb[3] - bb[2], bb[1] - bb[0])
            fs_common = min(fs_common, f.size)
        f, tw, th = fit_font(sw, F_SERIF, OPT_SWITCH[3] - OPT_SWITCH[2],
                             OPT_SWITCH[1] - OPT_SWITCH[0])
        fs_common = min(fs_common, f.size)
        for i, bb in enumerate(OPT_LINES):
            bx = (bb[2], bb[0], bb[3], bb[1])
            if i == hi:
                out, fs = draw_label(out, bx, labels[i], F_SERIF,
                                     fill=HOVER_FILL + (255,), stroke=HOVER_GLOW + (255,),
                                     stroke_w=1, glow=HOVER_GLOW + (160,), glow_r=2.8,
                                     size=fs_common)
            else:
                out, fs = draw_label(out, bx, labels[i], F_SERIF, fill=DARK + (255,),
                                     size=fs_common)
        sbx = (OPT_SWITCH[2], OPT_SWITCH[0], OPT_SWITCH[3], OPT_SWITCH[1])
        if hi == 2:
            out, fs2 = draw_label(out, sbx, sw, F_SERIF, fill=HOVER_FILL + (255,),
                                  stroke=HOVER_GLOW + (255,), stroke_w=1,
                                  glow=HOVER_GLOW + (160,), glow_r=2.8, size=fs_common)
        else:
            out, fs2 = draw_label(out, sbx, sw, F_SERIF, fill=DARK + (255,), size=fs_common)
        put(img, e, np.array(out).astype(np.float64))
        report.append((name, e["file"], f"hi={hi} on={is_on}"))
    img.save(os.path.join(OUT, name))
    print("saved", name)


# ---------------------------------------------------------------- sheet 02

def do_sheet02(man, report):
    name = "np_sheet_02_gu_menu.png"
    img = Image.open(os.path.join(BASE, name)).convert("RGBA")
    for e in man["sheets"][name]["entries"]:
        stem = e["file"][:-4]
        three = "_3_" in stem
        if stem.endswith("quantity_v2"):
            hi = 1
        elif stem.endswith("craft_v2"):
            hi = 2 if three else 1
        else:
            hi = 0
        labels = ["Add Gu", "Qty", "Refine Gu"] if three else ["Add Gu", "Refine Gu"]

        a = sprite(img, e)
        h, w = a.shape[:2]
        lum = a[..., :3].mean(axis=2)
        al = a[..., 3]
        # 行投影切出菜单行（避开上下边框）
        reg = rect_mask((h, w), (36, 25, 170, 132))
        dark = (lum < 115) & reg & (al > 90)
        dark = keep_big(dark, 6, 3)
        prof = dark.sum(axis=1)
        bands, cur = [], None
        for y in range(h):
            if prof[y] > 3:
                cur = [y, y] if cur is None else [cur[0], y]
            elif cur:
                bands.append(tuple(cur))
                cur = None
        if cur:
            bands.append(tuple(cur))
        bands = [b for b in bands if b[1] - b[0] >= 12]
        if len(bands) > len(labels):
            bands = bands[:len(labels)]

        m = np.zeros((h, w), dtype=bool)
        for i, (y0, y1) in enumerate(bands):
            x1 = 103 if (three and i == 1) else 168
            m |= text_layers(a, (36, y0 - 2, x1, y1 + 4), i == hi)
        a2 = inpaint_nn(a, m, smooth=2)
        a2 = retexture(a2, m, (40, 12, 170, 24), radius=3, weight=0.7)

        out = Image.fromarray(a2.clip(0, 255).astype(np.uint8), "RGBA")
        fs_common = 99
        for i, (y0, y1) in enumerate(bands):
            x1 = 103 if (three and i == 1) else 168
            f, tw, th = fit_font(labels[i], F_SERIF, x1 - 36, y1 - y0 + 2)
            fs_common = min(fs_common, f.size)
        for i, (y0, y1) in enumerate(bands):
            x1 = 103 if (three and i == 1) else 168
            bx = (36, y0 - 2, x1, y1 + 2)
            if i == hi:
                out, fs = draw_label(out, bx, labels[i], F_SERIF, fill=HOVER_FILL + (255,),
                                     stroke=HOVER_GLOW + (255,), stroke_w=1,
                                     glow=HOVER_GLOW + (160,), glow_r=2.8, size=fs_common)
            else:
                out, fs = draw_label(out, bx, labels[i], F_SERIF, fill=DARK + (255,),
                                     size=fs_common)
        put(img, e, np.array(out).astype(np.float64))
        report.append((name, e["file"], f"bands={bands} hi={hi} fs={fs_common}"))
    img.save(os.path.join(OUT, name))
    print("saved", name)


# ---------------------------------------------------------------- sheet 03

MAP_LABELS = {
    "np_lr_label_00_v1": "Outside", "np_lr_label_01_v1": "Main Cave",
    "np_lr_label_02_v1": "Upper Short Path", "np_lr_label_03_v1": "Upper Old Cave",
    "np_lr_label_04_v1": "Left Side Cave", "np_lr_label_05_v1": "Right Side Cave",
    "np_lr_label_06_v1": "Round Side Cave", "np_lr_label_07_v1": "Main Cave",
    "np_lr_label_08_v1": "Slanted Path", "np_lr_label_09_v1": "Narrow Path",
    "np_lr_label_10_v1": "Winding Cave", "np_lr_label_11_v1": "Left Side Cave",
    "np_lr_label_12_v1": "Main Hall", "np_map_label_498_v1": "Main Cave",
    "np_map_label_499_v1": "Upper Path", "np_map_label_502_v1": "Cave Entrance",
    "np_map_label_518_v1": "Rakshasa Hall",
}


def do_sheet03(man, report):
    name = "np_sheet_03_map_labels.png"
    img = Image.open(os.path.join(BASE, name)).convert("RGBA")
    for e in man["sheets"][name]["entries"]:
        stem = e["file"][:-4]
        text = MAP_LABELS[stem]
        a = sprite(img, e)
        h, w = a.shape[:2]
        al = a[..., 3]
        med = np.median(a[al > 120][:, :3], axis=0)
        dist = np.sqrt(((a[..., :3] - med) ** 2).sum(axis=2))
        m = keep_big((dist > 45) & (al > 120), 4, 2)
        bb = bbox_of(m, pad=1)
        if bb is None:
            continue
        brush = (bb[2] - bb[0]) * (bb[3] - bb[1]) > 0.75 * w * h
        if brush:
            # 「红笔刷底 + 米白字」：整块重铺成笔刷色的干净底，再写字
            r_, g_, b_ = a[..., 0], a[..., 1], a[..., 2]
            sm = (r_ > 95) & (r_ < 190) & (g_ < 115) & (b_ < 105) & (al > 120)
            stroke = (np.median(a[sm][:, :3], axis=0) if sm.sum() > 30
                      else np.array([132, 66, 52.0]))
            m = rect_mask((h, w), (bb[0] - 2, bb[1] - 1, bb[2] + 2, bb[3] + 1)) & (al > 60)
            a2 = a.copy()
            a2[m, :3] = stroke
            noise = np.random.default_rng(3).normal(0, 4, (int(m.sum()), 3))
            a2[m, :3] = np.clip(a2[m, :3] + noise, 0, 255)
            a2[m, 3] = np.maximum(a2[m, 3], 250)
        else:
            ab = bbox_of(al > 60, pad=0) or (0, 0, w, h)
            inner = rect_mask((h, w), (ab[0] + 3, ab[1] + 2, ab[2] - 3, ab[3] - 2))
            mm = (inner | dilate(m, 1)) & (al > 200)
            a2 = inpaint_nn(a, mm, smooth=2)
        a2[..., 3] = a[..., 3]      # 牌面本来是实心，别让填充改动透明通道
        out = Image.fromarray(a2.clip(0, 255).astype(np.uint8), "RGBA")
        if brush:
            box = (max(1, bb[0] - 1), max(1, bb[1] - 1),
                   min(w - 1, bb[2] + 1), min(h - 1, bb[3] + 1))
        else:
            ab2 = bbox_of(al > 60, pad=0) or (0, 0, w, h)
            box = (ab2[0] + 6, ab2[1] + 3, ab2[2] - 6, ab2[3] - 3)
        f0, tw0, th0 = fit_font(text, F_NARROW, box[2] - box[0], box[3] - box[1])
        sw = 1 if f0.size >= 11 else 0
        out, fs = draw_label(out, box, text, F_NARROW, fill=(246, 232, 205, 255),
                             stroke=(86, 32, 26, 255), stroke_w=sw)
        report.append((name, e["file"], f"{text} fs={fs} brush={bool(brush)}"))
        put(img, e, np.array(out).astype(np.float64))
        continue
        put(img, e, np.array(out).astype(np.float64))
        report.append((name, e["file"], f"{text} fs={fs} bb={bb}"))
    img.save(os.path.join(OUT, name))
    print("saved", name)


# ---------------------------------------------------------------- main

def main(only=None):
    man = json.load(open(os.path.join(BASE, "sheets_manifest.json"), encoding="utf-8"))
    report = []
    jobs = {"1": do_sheet01, "2": do_sheet02, "3": do_sheet03}
    for k, fn in jobs.items():
        if only and only != k:
            continue
        fn(man, report)
    with open(os.path.join(OUT, "_report.txt"), "w", encoding="utf-8") as f:
        for r in report:
            f.write(" | ".join(str(x) for x in r) + "\n")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)

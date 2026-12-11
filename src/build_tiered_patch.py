from __future__ import annotations

import csv
import difflib
import json
import re
import sys
from pathlib import Path

HOOK_DIR = Path(r"E:\SteamLibrary\steamapps\common\EnglishTranslation_MOD\newpal_work\hook_mod")
sys.path.insert(0, str(HOOK_DIR))
import build_full_dos98_patch as base

WORK = base.WORK
GAME = base.GAME

PRIOR_SOURCES = {
    "talk1.dat": WORK / "experimental_repack_talk1_manual_pass13_talk1_final27" / "talk1.dat",
    "talk2.dat": WORK / "experimental_repack_talk2_pass20_final59" / "talk2.dat",
    "talk3.dat": WORK / "experimental_repack_talk3_pass6" / "talk3.dat",
    "talk4.dat": WORK / "experimental_repack_talk4_pass6" / "talk4.dat",
    "talk7.dat": WORK / "experimental_repack" / "talk7.dat",
    "talk8.dat": WORK / "experimental_repack_talk8_pickups" / "talk8.dat",
}

PARTICLES_RE = re.compile(r"[啊呀呢吧嘛啦喔哦咧囉嗎了]+")


def fuzzy_norm_zh(s: str) -> str:
    s = base.norm_zh(s)
    # Normalize common variant characters with identical meaning
    trans = str.maketrans({
        "妳": "你",
        "她": "他",
        "牠": "它",
        "裡": "里",
        "裏": "里",
        "著": "着",
        "麼": "么",
        "哪": "那",
        "地": "的",
        "得": "的",
    })
    s = s.translate(trans)
    s = PARTICLES_RE.sub("", s)
    return s


def main() -> None:
    speakers, dos_exact, dos_norm, oldmsg_map = base.load_dos98_tables()
    from build_winmm import DING_TRANSLATIONS

    # Build fuzzy-normalized DOS/98 lookup
    fuzzy_dos_map: dict[str, str] = {}
    for nz, en in dos_norm.items():
        fz = fuzzy_norm_zh(nz)
        if len(fz) >= 4:
            fuzzy_dos_map.setdefault(fz, en)
    fuzzy_keys = list(fuzzy_dos_map.keys())
    # Bucket by length for fast SequenceMatcher
    by_len: dict[int, list[str]] = {}
    for fk in fuzzy_keys:
        by_len.setdefault(len(fk), []).append(fk)

    matched_entries: dict[bytes, tuple[str, str]] = {}
    review_rows: list[dict] = []
    still_missing: list[dict] = []
    tier_counts: dict[str, int] = {}

    for fname in base.TALK_FILES:
        orig_msgs = base.find_messages((GAME / fname).read_bytes())
        prep_msgs = base.find_messages(PRIOR_SOURCES[fname].read_bytes())
        assert len(orig_msgs) == len(prep_msgs), f"Count mismatch in {fname}"

        for msg, pmsg in zip(orig_msgs, prep_msgs):
            txt = msg["text"]
            if not base.CJK_RE.search(txt):
                continue
            raw = msg["raw"]

            # Tier 0: Ding curated
            if fname == "talk1.dat" and msg["index"] in DING_TRANSLATIONS:
                en = base.clean_en(DING_TRANSLATIONS[msg["index"]])
                if base.is_valid_english_target(en):
                    matched_entries[raw] = (en, "ding_curated")
                    tier_counts["ding_curated"] = tier_counts.get("ding_curated", 0) + 1
                    continue

            # Tier 1: Exact DOS/98
            res = base.try_translate_dos98(txt, speakers, dos_exact, dos_norm, oldmsg_map)
            if res:
                en, src = res
                matched_entries.setdefault(raw, (en, src))
                tier_counts[src] = tier_counts.get(src, 0) + 1
                continue

            # Tier 2: Fuzzy DOS/98 (modal particles, 你/妳, punctuation, >=0.88 similarity)
            m = re.match(r"^(%C\d)([^%]+?)：(%N%C\d)(.+)%Q$", txt, re.DOTALL)
            if m:
                c1, spk_zh, mid, body_zh = m.groups()
                spk_en = speakers.get(spk_zh.strip())
                body_clean = re.sub(r"%[CNLPKQBASD][0-9]?", "", body_zh).strip()
            else:
                m2 = re.match(r"^(%C\d)(.+)%Q$", txt, re.DOTALL)
                c1, spk_en, mid = (m2.group(1), None, "") if m2 else ("%C6", None, "")
                body_clean = re.sub(r"%[CNLPKQBASD][0-9]?", "", m2.group(2) if m2 else txt).strip()

            fz = fuzzy_norm_zh(body_clean)
            fuzzy_hit = None
            sim_score = 0.0
            if len(fz) >= 4 and (spk_en is not None or not m):
                if fz in fuzzy_dos_map:
                    fuzzy_hit = fuzzy_dos_map[fz]
                    sim_score = 1.0
                elif len(fz) >= 7:
                    best_r = 0.0
                    best_k = None
                    for l in range(max(4, len(fz) - 3), len(fz) + 4):
                        for cand_k in by_len.get(l, ()):
                            r = difflib.SequenceMatcher(None, fz, cand_k).quick_ratio()
                            if r >= 0.88:
                                r_full = difflib.SequenceMatcher(None, fz, cand_k).ratio()
                                if r_full > best_r:
                                    best_r = r_full
                                    best_k = cand_k
                    if best_k and best_r >= 0.88:
                        fuzzy_hit = fuzzy_dos_map[best_k]
                        sim_score = round(best_r, 3)

            if fuzzy_hit:
                cand = f"{c1}{spk_en}:{mid}{fuzzy_hit}%Q" if spk_en else f"{c1}{fuzzy_hit}%Q"
                if base.is_valid_english_target(cand):
                    matched_entries.setdefault(raw, (cand, "dos98_fuzzy"))
                    tier_counts["dos98_fuzzy"] = tier_counts.get("dos98_fuzzy", 0) + 1
                    review_rows.append({
                        "file": fname,
                        "message_index": msg["index"],
                        "tier": "dos98_fuzzy",
                        "similarity": sim_score,
                        "text_zh": txt,
                        "translation_en": cand,
                    })
                    continue

            # Tier 3: Prior NewPAL pass (1-to-1 aligned experimental_repack_*)
            ptxt = base.clean_en(pmsg["text"])
            if base.is_valid_english_target(ptxt):
                matched_entries.setdefault(raw, (ptxt, "newpal_prior_pass"))
                tier_counts["newpal_prior_pass"] = tier_counts.get("newpal_prior_pass", 0) + 1
                review_rows.append({
                    "file": fname,
                    "message_index": msg["index"],
                    "tier": "newpal_prior_pass",
                    "similarity": "",
                    "text_zh": txt,
                    "translation_en": ptxt,
                })
                continue

            # Tier 4: Still untranslated
            tier_counts["still_untranslated"] = tier_counts.get("still_untranslated", 0) + 1
            still_missing.append({
                "file": fname,
                "message_index": msg["index"],
                "raw_hex": raw.hex(),
                "text_zh": txt,
                "prior_text": pmsg["text"],
            })

    print("Tier breakdown:", json.dumps(tier_counts, indent=2))
    print(f"Total unique_keys={len(matched_entries)}, review_rows={len(review_rows)}, still_untranslated={len(still_missing)}")
    for r in still_missing[:20]:
        print(f"  MISSING [{r['file']}#{r['message_index']}] {r['text_zh']}")

    # Write intermediate files
    (HOOK_DIR / "still_missing_raw.json").write_text(
        json.dumps(still_missing, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    review_path = HOOK_DIR / "review_talk_translations.tsv"
    with review_path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["file", "message_index", "tier", "similarity", "text_zh", "translation_en"])
        for r in review_rows:
            w.writerow([r["file"], r["message_index"], r["tier"], r["similarity"], r["text_zh"], r["translation_en"]])

    tsv_lines = ["# NewPAL Route 1 Full English Patch TSV (Tier 0+1+2+3)"]
    for raw, (en, _src) in sorted(matched_entries.items(), key=lambda kv: kv[0]):
        tsv_lines.append(f"{raw.hex()}\t{en}")
    (HOOK_DIR / "newpal_en_patch.tsv").write_text("\n".join(tsv_lines) + "\n", encoding="ascii")


if __name__ == "__main__":
    main()

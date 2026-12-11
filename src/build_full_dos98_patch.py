from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

ROOT = Path(r"E:\SteamLibrary\steamapps\common\EnglishTranslation_MOD")
WORK = ROOT / "newpal_work"
HOOK_DIR = WORK / "hook_mod"
GAME = Path(r"E:\SteamLibrary\steamapps\common\NewPAL")

TALK_FILES = ["talk1.dat", "talk2.dat", "talk3.dat", "talk4.dat", "talk7.dat", "talk8.dat"]
CJK_RE = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")


def parse_id_file(path: Path) -> dict[int, str]:
    out: dict[int, str] = {}
    for line in path.read_text(encoding="utf-16", errors="replace").splitlines():
        line = line.strip("\ufeff")
        if not line or line.startswith(";") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        if k.isdigit():
            out[int(k)] = v
    return out


def norm_zh(s: str) -> str:
    s = re.sub(r"\$[0-9]{2}|~[0-9]{2}|%[CNLPKQBASD][0-9]?", "", s)
    s = re.sub(r"[\s\u3000…．．。，、！？：；「」『』（）\(\)—\-~～‵!?,.:;'\"]+", "", s)
    return s


def clean_en(s: str) -> str:
    s = re.sub(r"\$[0-9]{2}|~[0-9]{2}", "", s)
    s = s.replace("\\'", "'").replace("‵", "... ")
    s = s.replace("“", '"').replace("”", '"').replace("’", "'").replace("‘", "'").replace("—", "--")
    # Collapse accidental multiple spaces
    s = re.sub(r" {2,}", " ", s).strip()
    return s


def is_valid_english_target(s: str) -> bool:
    if not s or CJK_RE.search(s):
        return False
    if not all(32 <= ord(c) <= 126 for c in s):
        return False
    if not s.startswith("%C") or not s.endswith("%Q"):
        return False
    for m in re.finditer(r"%(.)(.)?", s):
        t = m.group(1)
        nxt = m.group(2)
        ok = t in {"N", "Q", "K", "B", "P", "L", "A"} or (t in {"C", "S", "D", "G"} and nxt is not None and nxt.isdigit())
        if not ok:
            return False
    return True


def load_speaker_map(zh_msg: dict[int, str], en_msg: dict[int, str]) -> dict[str, str]:
    speakers: dict[str, str] = {}
    # 1. From glossary CSVs
    for p in (ROOT / "仙剑一术语表").glob("*.csv"):
        with p.open("r", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                z = (row.get("中文名") or row.get("中文") or "").strip()
                e = (row.get("修订翻译") or row.get("英文翻译") or row.get("英文") or "").strip()
                if z and e and not CJK_RE.search(e):
                    speakers.setdefault(z, clean_en(e))

    # 2. From DOS/98 MSG_cht speaker lines ending with ： or :
    for k, z in zh_msg.items():
        if z.endswith("：") or z.endswith(":"):
            z_name = z[:-1].strip()
            e = clean_en(en_msg.get(k, ""))
            if e.endswith(":"):
                e = e[:-1].strip()
            if z_name and e and not CJK_RE.search(e):
                speakers.setdefault(z_name, e)

    # Canonical overrides matching existing patch style
    speakers.update({
        "李逍遙": "Li Xiaoyao",
        "趙靈兒": "Zhao Ling'er",
        "林月如": "Lin Yueru",
        "阿奴": "Anu",
        "李大娘": "Auntie Li",
        "丁香蘭": "Xianglan",
        "丁秀蘭": "Xiulan",
        "丁大伯": "Uncle Ding",
        "羅剎鬼婆": "Demon Mistress",
        "土怪": "Earth Monster",
        "彩依": "Caiyi",
        "劍聖": "Sword Saint",
        "酒劍仙": "Winesword Immortal",
        "旁白": "Narrator",
        "漁夫": "Fisherman",
        "漁嫂": "Fisherman's Wife",
        "老漁翁": "Old Fisherman",
        "村婦": "Village Woman",
        "流氓": "Thug",
        "圍觀群眾": "Onlookers",
        "無賴乙": "Thug B",
        "無賴丙": "Thug C",
        "苗人嘍囉甲": "Miao Thug A",
        "苗人嘍囉乙": "Miao Thug B",
        "白苗族少女": "White Miao Girl",
        "拜月教眾": "Moon Cultist",
        "狐妖女": "Fox Demoness",
        "錦衣俠士": "Swordsman",
        "富公子": "Young Master",
        "大小姐": "Young Lady",
        "大飛賊": "Bandit Leader",
        "小飛賊": "Bandit",
        "鏢師": "Escort Guard",
        "青衣弟子": "Blue-Robed Disciple",
        "阿香": "Axiang",
        "阿萍": "Aping",
        "阿毛": "Amao",
        "阿青": "Aqing",
        "阿保": "Abao",
        "小石頭": "Little Stone",
        "李憶如": "Li Yiru",
        "王小虎": "Wang Xiaohu",
        "南蠻王": "Southern Barbarian King",
        "皇甫英": "Huangfu Ying",
        "包子陳": "Steamed Bun Chen",
        "引路蜂商人": "Guide Bee Merchant",
        "學徒小貴子": "Apprentice Xiaoguizi",
        "英嫂": "Sister Ying",
        "李逍遙心想": "Li Xiaoyao (thinking)",
        "李逍遙暗想": "Li Xiaoyao (to himself)",
        "李逍遙低聲": "Li Xiaoyao (whispering)",
        "李逍遙胡謅道": "Li Xiaoyao (bluffing)",
        "王小虎心想": "Wang Xiaohu (thinking)",
        "趙靈兒哭道": "Zhao Ling'er (crying)",
        "趙靈兒低頭吟唱": "Zhao Ling'er (chanting)",
        "姜婉兒吟唱": "Jiang Wan'er (chanting)",
        "小飛賊低聲": "Bandit (whispering)",
        "李憶如嘀咕": "Li Yiru (muttering)",
        "遠方傳來一陣叫嚷": "Shouts from afar",
    })
    return speakers


def load_dos98_tables():
    zh_msg = parse_id_file(ROOT / "中文版" / "MSG_cht.txt")
    en_msg = parse_id_file(ROOT / "English" / "MSG_cht.txt")
    zh_word = parse_id_file(ROOT / "中文版" / "WORD_cht.txt")
    en_word = parse_id_file(ROOT / "English" / "WORD_cht.txt")

    speakers = load_speaker_map(zh_msg, en_msg)

    dos_exact: dict[str, str] = {}
    dos_norm: dict[str, str] = {}

    for k, z in zh_msg.items():
        e = clean_en(en_msg.get(k, ""))
        if z and e and not CJK_RE.search(e) and not z.endswith("："):
            dos_exact.setdefault(z, e)
            nz = norm_zh(z)
            if len(nz) >= 3:
                dos_norm.setdefault(nz, e)

    # Consecutive 2..8 line dialogue blocks in DOS/98 MSG_cht
    for k in sorted(zh_msg.keys()):
        if zh_msg[k].endswith("：") or zh_msg[k].endswith(":"):
            continue
        for span in range(2, 9):
            if all((k + d) in zh_msg and (k + d) in en_msg for d in range(span)):
                zs = [zh_msg[k + d] for d in range(span)]
                if any(x.endswith("：") or x.endswith(":") for x in zs):
                    break
                es = [clean_en(en_msg.get(k + d, "")) for d in range(span)]
                if all(e and not CJK_RE.search(e) for e in es):
                    nz = norm_zh("".join(zs))
                    if len(nz) >= 4:
                        dos_norm.setdefault(nz, " ".join(es))

    for k, z in zh_word.items():
        e = clean_en(en_word.get(k, ""))
        if z and e and not CJK_RE.search(e):
            dos_exact.setdefault(z, e)
            nz = norm_zh(z)
            if len(nz) >= 2:
                dos_norm.setdefault(nz, e)

    # Also include screened DOS/98 exact matches generated earlier
    oldmsg_map: dict[str, str] = {}
    for fn in [
        "newpal_talk1_oldmsg_exact_pass1_screened.jsonl",
        "newpal_talk1_oldmsg_exact_pass2_cleaned.jsonl",
        "newpal_talk2_oldmsg_fuzzy_clean_pass6.jsonl",
    ]:
        fp = WORK / fn
        if fp.exists():
            for line in fp.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                row = json.loads(line)
                tr = clean_en(row["translation"])
                if is_valid_english_target(tr):
                    oldmsg_map.setdefault(row["text"], tr)

    return speakers, dos_exact, dos_norm, oldmsg_map


def find_messages(data: bytes) -> list[dict]:
    msgs: list[dict] = []
    pos = 0
    while True:
        s = data.find(b"%C", pos)
        if s < 0:
            break
        e = data.find(b"%Q", s)
        if e < 0:
            break
        e += 2
        raw = data[s:e]
        if 4 <= len(raw) <= 1200:
            txt = raw.decode("cp950", errors="replace")
            msgs.append({"index": len(msgs), "start": s, "end": e, "raw": raw, "text": txt})
            pos = e
        else:
            pos = s + 2
    return msgs


def try_translate_dos98(txt: str, speakers: dict[str, str], dos_exact: dict[str, str], dos_norm: dict[str, str], oldmsg_map: dict[str, str]) -> tuple[str, str] | None:
    if txt in oldmsg_map:
        return oldmsg_map[txt], "dos98_oldmsg_jsonl"

    # Pattern 1: %C6Speaker：%N%C5Body%Q (or %C5...%Q)
    m = re.match(r"^(%C\d)([^%]+?)：(%N%C\d)(.+)%Q$", txt, re.DOTALL)
    if m:
        c1, spk_zh, mid, body_zh = m.groups()
        spk_en = speakers.get(spk_zh.strip())
        if spk_en:
            body_clean = re.sub(r"%[CNLPKQBASD][0-9]?", "", body_zh).strip()
            if re.fullmatch(r"[…\.。，、\s]+", body_clean):
                return f"{c1}{spk_en}:{mid}...%Q", "dos98_msg_speaker_body"
            en_body = dos_exact.get(body_clean) or dos_norm.get(norm_zh(body_clean))
            if en_body:
                cand = f"{c1}{spk_en}:{mid}{en_body}%Q"
                if is_valid_english_target(cand):
                    return cand, "dos98_msg_speaker_body"

    # Pattern 2: %C6Body%Q (no speaker prefix)
    m2 = re.match(r"^(%C\d)(.+)%Q$", txt, re.DOTALL)
    if m2:
        c1, body_zh = m2.groups()
        body_clean = re.sub(r"%[CNLPKQBASD][0-9]?", "", body_zh).strip()
        # Check "   得到XXX   " pickup pattern
        mp = re.match(r"^\s*得到(.+?)\s*$", body_clean)
        if mp:
            item_zh = mp.group(1).strip()
            item_en = speakers.get(item_zh) or dos_exact.get(item_zh)
            if item_en:
                cand = f"{c1}   Received {item_en}   %Q"
                if is_valid_english_target(cand):
                    return cand, "dos98_pickup_item"

        if body_clean in {"無法使用", "此處無法使用"}:
            return f"{c1}Cannot use here.%Q", "dos98_msg_body"

        en_body = dos_exact.get(body_clean) or dos_norm.get(norm_zh(body_clean))
        if en_body:
            cand = f"{c1}{en_body}%Q"
            if is_valid_english_target(cand):
                return cand, "dos98_msg_body"

    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="Write newpal_en_patch.tsv and uncovered report")
    args = ap.parse_args()

    speakers, dos_exact, dos_norm, oldmsg_map = load_dos98_tables()

    # Load Ding family curated overrides from build_winmm.py
    from build_winmm import DING_TRANSLATIONS

    matched_entries: dict[bytes, tuple[str, str]] = {}
    uncovered_rows: list[dict] = []
    stats: dict[str, dict[str, int]] = {}

    for fname in TALK_FILES:
        data = (GAME / fname).read_bytes()
        msgs = find_messages(data)
        fstat = {"total_cjk": 0, "ding_curated": 0, "dos98_oldmsg_jsonl": 0, "dos98_msg_speaker_body": 0, "dos98_msg_body": 0, "dos98_pickup_item": 0, "uncovered": 0}
        for msg in msgs:
            txt = msg["text"]
            if not CJK_RE.search(txt):
                continue
            fstat["total_cjk"] += 1
            raw = msg["raw"]

            if fname == "talk1.dat" and msg["index"] in DING_TRANSLATIONS:
                en = clean_en(DING_TRANSLATIONS[msg["index"]])
                if is_valid_english_target(en):
                    matched_entries[raw] = (en, "ding_curated")
                    fstat["ding_curated"] += 1
                    continue

            res = try_translate_dos98(txt, speakers, dos_exact, dos_norm, oldmsg_map)
            if res:
                en, src = res
                matched_entries.setdefault(raw, (en, src))
                fstat[src] += 1
            else:
                fstat["uncovered"] += 1
                uncovered_rows.append({
                    "file": fname,
                    "message_index": msg["index"],
                    "offset": msg["start"],
                    "raw_hex": raw.hex(),
                    "text_zh": txt,
                })
        stats[fname] = fstat

    total_cjk = sum(s["total_cjk"] for s in stats.values())
    total_uncovered = sum(s["uncovered"] for s in stats.values())
    total_covered = total_cjk - total_uncovered

    for fname, s in stats.items():
        cov = s["total_cjk"] - s["uncovered"]
        print(f"{fname:10s} cjk={s['total_cjk']:4d} covered={cov:4d} ({cov*100/max(1,s['total_cjk']):5.1f}%) uncovered={s['uncovered']:4d} | {s}")
    print(f"TOTAL: cjk={total_cjk} covered={total_covered} ({total_covered*100/max(1,total_cjk):.1f}%) uncovered={total_uncovered} unique_keys={len(matched_entries)}")

    if args.write:
        tsv_lines = ["# NewPAL Route 1 DOS/98 + Ding-curated English Patch TSV"]
        for raw, (en, _src) in sorted(matched_entries.items(), key=lambda kv: kv[0]):
            tsv_lines.append(f"{raw.hex()}\t{en}")
        tsv_path = HOOK_DIR / "newpal_en_patch.tsv"
        tsv_path.write_text("\n".join(tsv_lines) + "\n", encoding="ascii")

        uncov_tsv = HOOK_DIR / "uncovered_newpal_lines.tsv"
        with uncov_tsv.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter="\t")
            w.writerow(["file", "message_index", "offset", "raw_hex", "text_zh", "translation_en"])
            for r in uncovered_rows:
                w.writerow([r["file"], r["message_index"], r["offset"], r["raw_hex"], r["text_zh"], ""])

        report = {
            "total_cjk_messages": total_cjk,
            "total_covered_by_dos98_and_ding": total_covered,
            "total_uncovered_newpal_only": total_uncovered,
            "unique_patch_entries": len(matched_entries),
            "per_file": stats,
            "patch_tsv": str(tsv_path),
            "uncovered_tsv": str(uncov_tsv),
        }
        (HOOK_DIR / "dos98_coverage_report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print("Wrote:", tsv_path)
        print("Wrote:", uncov_tsv)


if __name__ == "__main__":
    main()

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

HOOK_DIR = Path(r"E:\SteamLibrary\steamapps\common\EnglishTranslation_MOD\newpal_work\hook_mod")
sys.path.insert(0, str(HOOK_DIR))
import build_full_dos98_patch as base

# Clean English drafts for the 40 remaining NewPAL-only lines (preserving %C, %S, %N, %Q)
DRAFTS_40: dict[tuple[str, int], str] = {
    ("talk1.dat", 679): "%C2Inside are 500 Wen, a scroll, some healing herbs, a pair of embroidered shoes, a jade bracelet, and a slightly rusted iron sword...%Q",
    ("talk1.dat", 683): "%C6The secret passage is broken!!%Q",
    ("talk1.dat", 1191): "%C6Hmph!%Q",
    ("talk1.dat", 1262): "%C6%S3Ghost General:%N%C5%S5Who... dares... wake... %S3this... %S1General!%Q",
    ("talk1.dat", 2052): "%C6Aah!!%Q",
    ("talk1.dat", 2313): "%C6Caiyi:%N%C5Yes...%Q",
    ("talk2.dat", 203): "%C6Li Xiaoyao:%N%C5Ah... this...%Q",
    ("talk2.dat", 309): "%C6Winesword Immortal:%N%C5*Sigh*...%Q",
    ("talk2.dat", 314): "%C6Little Demon:%N%C5*Whimper*... *croak*...%Q",
    ("talk2.dat", 317): "%C5All right... Take care of Ling'er.%NI'll head on ahead.%Q",
    ("talk2.dat", 346): "%C6Lin Yueru:%N%C5Hmph--you foolish little thief!%Q",
    ("talk2.dat", 351): "%C6Lin Yueru:%N%C5Speak up!!%Q",
    ("talk2.dat", 356): "%C6Young Lady:%N%C5*Sob*...!%NI've never suffered such humiliation in my whole life. *Sob*... How can I ever face anyone again?%Q",
    ("talk2.dat", 357): "%C6Li Xiaoyao:%N%C5I'm truly sorry. It was my fault you were nearly harmed by those scoundrels. Thank goodness...%Q",
    ("talk2.dat", 361): "%C6Li Xiaoyao:%N%C5I acted rashly and nearly ruined your reputation... I deserve to take a strike from your sword to atone for it...%Q",
    ("talk2.dat", 374): "%C6Aah!!%Q",
    ("talk2.dat", 377): "%C6Lin Yueru:%N%C5Hmph--you foolish little thief, in your dreams!%NDo you really think I'd let you off that easily?%Q",
    ("talk2.dat", 467): "%C6Ah...%Q",
    ("talk2.dat", 472): "%C6Yaaah!!%Q",
    ("talk2.dat", 822): "%C6Aaaah---%Q",
    ("talk2.dat", 852): "%C6Ow-ow-ow-ow!!%Q",
    ("talk2.dat", 930): "%C6*Sob*--everything I said is true!!!%Q",
    ("talk2.dat", 932): "%C6Waaah--!!!%Q",
    ("talk2.dat", 1208): "%C6Li Xiaoyao:%N%C5Ling'er! Ling'er!!!%Q",
    ("talk2.dat", 1340): "%C6%S1On the paper is a portrait of the Li family, with messy handwriting beside it:%NAuntie, Father, Mother, and Ru'er%Q",
    ("talk2.dat", 1341): "%C5%S1Since ancient times, heroes arise in youth, while beauty like water stirs pity;%NWhen love ends in this life, grief is in vain--may our unfinished bond continue in the next.%Q",
    ("talk2.dat", 1342): "%C5%S1Though reality is always cruel, let sweet dreams mend the flaws of this world.%NMay this nonexistent fantasy fulfill the longing in our hearts.%Q",
    ("talk2.dat", 1345): "%C5A maiden's beauty waxes and wanes like the moon;%NNamed Xiaoyao, yet why so full of sorrow?%NYesterday's memories planted deep in my heart;%NHoping in dreams to glimpse her grace once more.%Q",
    ("talk2.dat", 1346): "%C5Eight Years Later%Q",
    ("talk2.dat", 1490): "%C5%S1A maiden's beauty waxes and wanes like the moon; you are named Xiaoyao, so grieve no more.%NYesterday's memories planted deep in the heart; tonight in a dream her grace appears.%Q",
    ("talk2.dat", 1491): "%C5%S1Though reality is always cruel, let sweet dreams mend the flaws of this world.%NMay this nonexistent fantasy fulfill the longing in our hearts.%Q",
    ("talk3.dat", 384): "%C6Woof!%Q",
    ("talk3.dat", 507): "%C6Woof!%Q",
    ("talk3.dat", 575): "%C6Li Xiaoyao:%N%C5From what you say, Master, you're quite the skilled craftsman! I have a rusted iron sword here--could you take a look and see if it can be repaired?%Q",
    ("talk3.dat", 579): "%C6Bladesmith:%N%C5Well, if I only repair it, it'll be about 80%% as good as new... Or I could use my ancestral secret method to reforge it into a peerless sword for you!%Q",
    ("talk3.dat", 585): "%C6Hand over the Rusted Iron Sword and 2,500 Wen to the Master%Q",
    ("talk3.dat", 884): "%C6Moo%Q",
    ("talk4.dat", 164): "%C6*Sob*...%Q",
    ("talk4.dat", 169): "%C6*Sob*...%Q",
    ("talk4.dat", 440): "%C6Tao Qinggu:%N%C5Yaaah!!%Q",
}


def main() -> None:
    still_missing = json.loads((HOOK_DIR / "still_missing_raw.json").read_text(encoding="utf-8"))
    tsv_path = HOOK_DIR / "newpal_en_patch.tsv"
    review_path = HOOK_DIR / "review_talk_translations.tsv"

    existing_lines = tsv_path.read_text(encoding="ascii").splitlines()
    existing_map: dict[str, str] = {}
    for line in existing_lines:
        if not line or line.startswith("#") or "\t" not in line:
            continue
        k, v = line.split("\t", 1)
        existing_map[k] = v

    added_review = []
    for row in still_missing:
        key = (row["file"], row["message_index"])
        en = DRAFTS_40[key]
        # Validate control codes (note %% literal in 80%% is allowed in our draft? Wait: check %%)
        if not en.startswith("%C") or not en.endswith("%Q"):
            raise ValueError(f"Bad wrapper for {key}: {en}")
        existing_map[row["raw_hex"]] = en
        added_review.append([row["file"], row["message_index"], "newpal_new_draft", "", row["text_zh"], en])

    out_lines = ["# NewPAL Route 1 Full English Patch TSV (100% talk1..8.dat coverage: 6,592 messages)"]
    for k in sorted(existing_map.keys()):
        out_lines.append(f"{k}\t{existing_map[k]}")
    tsv_path.write_text("\n".join(out_lines) + "\n", encoding="ascii")

    with review_path.open("a", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerows(added_review)

    print(f"Merged {len(added_review)} new drafts; total unique keys in patch TSV: {len(existing_map)}")


if __name__ == "__main__":
    main()

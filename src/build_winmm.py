from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

ROOT = Path(r"E:\SteamLibrary\steamapps\common\EnglishTranslation_MOD")
HOOK_DIR = ROOT / "newpal_work" / "hook_mod"
GAME_DIR = Path(r"E:\SteamLibrary\steamapps\common\NewPAL")

VCVARS32 = Path(r"C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat")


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
        if 4 <= len(raw) <= 800:
            msgs.append({"index": len(msgs), "start": s, "end": e, "raw": raw})
            pos = e
        else:
            pos = s + 2
    return msgs


def validate_english(text: str) -> None:
    if not text.startswith("%C") or not text.endswith("%Q"):
        raise ValueError(f"missing %C/%Q wrapper: {text!r}")
    for m in re.finditer(r"%(.)(.)?", text):
        t = m.group(1)
        nxt = m.group(2)
        ok = t in {"N", "Q", "K", "B"} or (t in {"C", "S"} and nxt is not None and nxt.isdigit())
        if not ok:
            raise ValueError(f"invalid control code in {text!r}: %{t}{nxt or ''}")


# Ding family full cluster (Xianglan 134..142, Xiulan 143..156, Uncle Ding 157..164)
# Using clean natural English with ZERO length constraints!
DING_TRANSLATIONS: dict[int, str] = {
    134: "%C6Xianglan:%N%C5Brother Li... good morning... I... I wanted to...%Q",
    135: "%C6Li Xiaoyao:%N%C5Oh? What is it? Go ahead and tell me!%Q",
    136: "%C6Xianglan:%N%C5N-nothing...%Q",
    137: "%C6Xianglan:%N%C5Brother Li, I made a pot of Laba porridge at home.%NIf you and Auntie Li are free, please come over after dinner to try it.%Q",
    138: "%C6Li Xiaoyao:%N%C5Sure! Of course! Everyone knows how good your cooking is.%NAuntie still talks about the red bean soup you made last time!%Q",
    139: "%C6Xianglan:%N%C5Huh... why is one of our burlap sacks missing?%NCould a cat have dragged it away?%Q",
    140: "%C6Xianglan:%N%C5Heehee... you have to come, okay!%Q",
    141: "%C6Xianglan:%N%C5Brother Li! Hurry back home!%NAuntie Li seems to be very ill...%Q",
    142: "%C6Xianglan:%N%C5Brother Li! How is Auntie Li's illness?%NIs it serious, or does she need help right away?%Q",
    143: "%C6Xiulan:%N%C5Brother Li, what got you up so early today?%Q",
    144: "%C6Li Xiaoyao:%N%C5Ah, morning, Xiulan! Up early helping Uncle Ding water the vegetables?%Q",
    145: "%C6Xiulan:%N%C5Well, someone has to work--unlike you.%NMy sister got up before dawn to cook a huge pot of sweet porridge.%NGuess who she made it for?%Q",
    146: "%C6Xiulan:%N%C5I have something to give you.%NCome find me later to get it.%Q",
    147: "%C6Xiulan:%N%C5Brother Li... morning.%Q",
    148: "%C6Xiulan:%N%C5In such a rush for it? Heehee! Look...%NI sewed these cloth boots myself. Try them on and see if they fit!%Q",
    149: "%C6Li Xiaoyao:%N%C5Oh! Thank you!%Q",
    150: "%C6   Received Cloth Boots   %Q",
    151: "%C6Li Xiaoyao:%N%C5I'll go show these off to Xiaohu--%Nhe'll be green with envy!%Q",
    152: "%C6Xiulan:%N%C5Don't tell my dad or my sister that I sewed those cloth boots for you, okay?%Q",
    153: "%C6Xiulan:%N%C5I heard from my sister that Auntie Li fell ill!%NIs it true?%Q",
    154: "%C6Xiulan:%N%C5Is there anything I can help with?%Q",
    155: "%C6Xiulan:%N%C5Oh no... how could this happen?%Q",
    156: "%C6Xiulan:%N%C5How serious is Auntie Li's illness?%Q",
    157: "%C6Uncle Ding:%N%C5Young people ought to work hard instead of lazing around all day!%Q",
    158: "%C6Uncle Ding:%N%C5Auntie Li has had it rough--widowed all these years, running the inn alone and raising you.%NYou ought to be a dutiful nephew to her!%Q",
    159: "%C6Uncle Ding:%N%C5Not that I like lecturing you, but at your age you should stop fooling around,%Nfind a real job, and live an honest life...%Q",
    160: "%C6Li Xiaoyao:%N%C5Yes, Uncle Ding, I understand!%Q",
    161: "%C6Uncle Ding:%N%C5Stop flirting with my two girls all the time!%NI only have the two of them!%Q",
    162: "%C6Li Xiaoyao:%N%C5I didn't! Uncle Ding, don't let old age muddle you--%Nit's your two precious daughters who keep fawning over Auntie and me!%Q",
    163: "%C6Uncle Ding:%N%C5*Sigh* I can't even be bothered to argue with you...%Q",
    164: "%C6Uncle Ding:%N%C5Not that I like lecturing you, but at your age you should stop fooling around,%Nfind a real job, and live an honest life...%Q",
}


def build_tsv() -> Path:
    talk1 = (GAME_DIR / "talk1.dat").read_bytes()
    msgs = find_messages(talk1)
    lines = ["# NewPAL Route 1 English Patch TSV (key_hex\\tenglish_text)"]
    for idx, en in sorted(DING_TRANSLATIONS.items()):
        validate_english(en)
        raw_hex = msgs[idx]["raw"].hex()
        lines.append(f"{raw_hex}\t{en}")
    tsv_path = HOOK_DIR / "newpal_en_patch.tsv"
    tsv_path.write_text("\n".join(lines) + "\n", encoding="ascii")
    print(f"Wrote {len(DING_TRANSLATIONS)} entries to {tsv_path}")
    return tsv_path


def generate_winmm_exports() -> Path:
    import pefile

    sys_winmm = Path(r"C:\Windows\SysWOW64\winmm.dll")
    if not sys_winmm.exists():
        sys_winmm = Path(r"C:\Windows\System32\winmm.dll")
    pe = pefile.PE(str(sys_winmm))
    names: list[str] = []
    for sym in pe.DIRECTORY_ENTRY_EXPORT.symbols:
        if sym.name:
            name = sym.name.decode("ascii")
            # Skip non-identifier names if any
            if name.isidentifier():
                names.append(name)

    inc_lines = ["/* Auto-generated from system winmm.dll */"]
    for name in names:
        inc_lines.append(f"static FARPROC p_{name} = NULL;")
        inc_lines.append(f"__declspec(naked) void wrap_{name}(void) {{ __asm {{ jmp dword ptr [p_{name}] }} }}")
    inc_lines.append("static void resolve_winmm_exports(HMODULE h) {")
    for name in names:
        inc_lines.append(f'    p_{name} = GetProcAddress(h, "{name}");')
    inc_lines.append("}")
    (HOOK_DIR / "winmm_exports.inc").write_text("\n".join(inc_lines) + "\n", encoding="ascii")

    def_lines = ["LIBRARY winmm", "EXPORTS"]
    for name in names:
        def_lines.append(f"    {name}=wrap_{name}")
    def_path = HOOK_DIR / "winmm_proxy.def"
    def_path.write_text("\n".join(def_lines) + "\n", encoding="ascii")
    print(f"Generated {len(names)} winmm export wrappers")
    return def_path


def compile_dll() -> Path:
    if not VCVARS32.exists():
        raise FileNotFoundError(f"vcvars32.bat not found at {VCVARS32}")
    dll_path = HOOK_DIR / "winmm.dll"
    c_path = HOOK_DIR / "winmm_proxy.c"
    def_path = generate_winmm_exports()

    bat_path = HOOK_DIR / "build_dll.bat"
    bat_path.write_text(
        f'@echo off\r\n'
        f'call "{VCVARS32}" >nul\r\n'
        f'if errorlevel 1 exit /b 1\r\n'
        f'cl /nologo /O2 /W3 /LD /MD "{c_path}" /Fe:"{dll_path}" '
        f'/Fo:"{HOOK_DIR / "winmm_proxy.obj"}" '
        f'/link /DEF:"{def_path}" user32.lib kernel32.lib\r\n',
        encoding="ascii",
    )
    res = subprocess.run(["cmd.exe", "/c", str(bat_path)], capture_output=True, text=True)
    if res.returncode != 0:
        print(res.stdout)
        print(res.stderr)
        raise RuntimeError(f"MSVC build failed with rc={res.returncode}")
    print(res.stdout.strip())
    print(f"Built {dll_path} ({dll_path.stat().st_size} bytes)")
    return dll_path


if __name__ == "__main__":
    build_tsv()
    compile_dll()

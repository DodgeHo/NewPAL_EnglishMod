#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/*
 * NewPAL Runtime English Translation Hook (Route 1)
 * - Full-export proxy for WINMM.dll -> SysWOW64\winmm.dll
 * - Hooks DrawDialogueBox (RVA 0x09FC60) in NewPAL_Release.exe:
 *     Replaces matched %C...%Q dialogue strings in-memory with pixel-exact word-wrapped English
 * - Hooks DrawGlyph (RVA 0x0A3070) in NewPAL_Release.exe:
 *     Applies proportional kerning / tighter advance to half-width ASCII glyphs in English dialogues
 * - Hooks LineWrapCheck (RVA 0x0A0BA2) in NewPAL_Release.exe:
 *     Bypasses naive byte-count mid-word wrapping for English dialogues
 * - Leaves all talk*.dat files 100% original and untouched on disk
 */

typedef void* (__cdecl *PFN_calloc)(size_t count, size_t size);
typedef void (__cdecl *PFN_free)(void* ptr);
typedef void (__cdecl *PFN_DrawDialogueBox)(void);
typedef int (__fastcall *PFN_DrawGlyph)(
    void* this_obj, void* edx_unused,
    void* dst_surf, void* glyph_surf, int x, int y,
    uint32_t a5, uint32_t a6, uint32_t a7, uint32_t a8, uint32_t a9, uint32_t a10);
typedef void (__cdecl *PFN_DrawSegment)(
    void* dst_surf, int x_off, int y_off, uint32_t c1, uint32_t c2, const char* text, uint32_t shadow);

static HMODULE g_real_winmm = NULL;
static uintptr_t g_exe_base = 0;
static PFN_calloc g_game_calloc = NULL;
static PFN_free g_game_free = NULL;
static PFN_DrawDialogueBox g_orig_draw_dlg = NULL;
static PFN_DrawGlyph g_orig_draw_glyph = NULL;
static PFN_DrawSegment g_orig_draw_seg = NULL;

static uint8_t* g_tramp_dlg = NULL;
static uint8_t* g_tramp_glyph = NULL;
static uint8_t* g_tramp_seg = NULL;
static uintptr_t g_wrap_continue_en = 0;
static uintptr_t g_wrap_continue_cjk = 0;

static int g_hook_dlg_ok = 0;
static int g_hook_glyph_ok = 0;
static int g_hook_wrap_ok = 0;
static int g_hook_seg_ok = 0;
static volatile int g_in_english_dlg = 0;
static int g_cur_line_y = -1;
static int g_cur_line_x = 0;
static int g_seg_px = 0;
static char g_mod_dir[MAX_PATH] = {0};

#include "winmm_exports.inc"

typedef struct {
    uint64_t hash;
    uint32_t key_len;
    uint32_t val_len;
    uint8_t* key;
    char* val;
} PatchEntry;

static PatchEntry* g_table = NULL;
static size_t g_table_cap = 0;
static size_t g_table_count = 0;

static uint64_t fnv1a_64(const uint8_t* data, size_t len) {
    uint64_t h = 14695981039346656037ULL;
    for (size_t i = 0; i < len; ++i) {
        h ^= data[i];
        h *= 1099511628211ULL;
    }
    return h;
}

static int hex_val(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

static void table_init(size_t cap) {
    g_table_cap = cap;
    g_table_count = 0;
    g_table = (PatchEntry*)calloc(cap, sizeof(PatchEntry));
}

static void table_insert(const uint8_t* key, uint32_t key_len, const char* val, uint32_t val_len) {
    if (!g_table || key_len == 0) return;
    if ((g_table_count + 1) * 2 >= g_table_cap) {
        size_t new_cap = g_table_cap * 2;
        PatchEntry* new_tbl = (PatchEntry*)calloc(new_cap, sizeof(PatchEntry));
        if (!new_tbl) return;
        for (size_t i = 0; i < g_table_cap; ++i) {
            if (g_table[i].key) {
                size_t idx = (size_t)(g_table[i].hash & (new_cap - 1));
                while (new_tbl[idx].key) idx = (idx + 1) & (new_cap - 1);
                new_tbl[idx] = g_table[i];
            }
        }
        free(g_table);
        g_table = new_tbl;
        g_table_cap = new_cap;
    }
    uint64_t h = fnv1a_64(key, key_len);
    size_t idx = (size_t)(h & (g_table_cap - 1));
    while (g_table[idx].key) {
        if (g_table[idx].hash == h && g_table[idx].key_len == key_len &&
            memcmp(g_table[idx].key, key, key_len) == 0) {
            return;
        }
        idx = (idx + 1) & (g_table_cap - 1);
    }
    uint8_t* kcopy = (uint8_t*)malloc(key_len);
    char* vcopy = (char*)malloc(val_len + 1);
    if (!kcopy || !vcopy) {
        free(kcopy);
        free(vcopy);
        return;
    }
    memcpy(kcopy, key, key_len);
    memcpy(vcopy, val, val_len);
    vcopy[val_len] = '\0';
    g_table[idx].hash = h;
    g_table[idx].key_len = key_len;
    g_table[idx].val_len = val_len;
    g_table[idx].key = kcopy;
    g_table[idx].val = vcopy;
    g_table_count++;
}

static const PatchEntry* table_find(const uint8_t* key, uint32_t key_len) {
    if (!g_table || g_table_count == 0 || key_len == 0) return NULL;
    uint64_t h = fnv1a_64(key, key_len);
    size_t idx = (size_t)(h & (g_table_cap - 1));
    while (g_table[idx].key) {
        if (g_table[idx].hash == h && g_table[idx].key_len == key_len &&
            memcmp(g_table[idx].key, key, key_len) == 0) {
            return &g_table[idx];
        }
        idx = (idx + 1) & (g_table_cap - 1);
    }
    return NULL;
}

static void load_tsv_patches(void) {
    char tsv_path[MAX_PATH];
    snprintf(tsv_path, sizeof(tsv_path), "%s\\newpal_en_patch.tsv", g_mod_dir);
    FILE* f = fopen(tsv_path, "rb");
    if (!f) return;

    table_init(4096);
    char line[8192];
    while (fgets(line, sizeof(line), f)) {
        size_t len = strlen(line);
        while (len > 0 && (line[len - 1] == '\n' || line[len - 1] == '\r')) {
            line[--len] = '\0';
        }
        if (len == 0 || line[0] == '#') continue;

        char* tab = strchr(line, '\t');
        if (!tab) continue;
        *tab = '\0';
        const char* hex_str = line;
        const char* val_str = tab + 1;
        size_t hex_len = strlen(hex_str);
        if (hex_len == 0 || (hex_len % 2) != 0 || hex_len > 4096) continue;

        uint8_t key_buf[2048];
        size_t klen = hex_len / 2;
        int ok = 1;
        for (size_t i = 0; i < klen; ++i) {
            int hi = hex_val(hex_str[i * 2]);
            int lo = hex_val(hex_str[i * 2 + 1]);
            if (hi < 0 || lo < 0) {
                ok = 0;
                break;
            }
            key_buf[i] = (uint8_t)((hi << 4) | lo);
        }
        if (!ok) continue;

        size_t vlen = strlen(val_str);
        table_insert(key_buf, (uint32_t)klen, val_str, (uint32_t)vlen);
    }
    fclose(f);
}

static int est_char_px(char c, int half_w) {
    int base12 = 9;
    if (c == 'i' || c == 'l' || c == '!' || c == '.' || c == ',' ||
        c == ':' || c == ';' || c == '\'' || c == '|') {
        base12 = 5;
    } else if (c == ' ') {
        base12 = 6;
    } else if (c == 'j' || c == 'r' || c == 't' || c == 'f' ||
               c == '(' || c == ')' || c == '[' || c == ']' || c == '-' || c == '"') {
        base12 = 7;
    } else if (c == 'm' || c == 'w' || c == 'M' || c == 'W' || c == '@') {
        base12 = 12;
    } else if (c >= 'A' && c <= 'Z') {
        base12 = 10;
    }
    int px = (base12 * half_w + 11) / 12;
    return px < 4 ? 4 : px;
}

static int ctrl_code_len(const char* s) {
    if (s[0] != '%') return 0;
    char c = s[1];
    if (c == 'N' || c == 'L' || c == 'K' || c == 'P' || c == 'B' || c == 'A' || c == 'Q' || c == 'a') {
        return 2;
    }
    if ((c == 'C' || c == 'S' || c == 'D' || c == 'G') && s[2] >= '0' && s[2] <= '9') {
        return 3;
    }
    if (c == 'C' || c == 'D' || c == 'G' || c == 'S') {
        return 2;
    }
    return 0;
}

/*
 * Word-wrap English text using %N so no line exceeds max_width_px.
 * Preserves existing %N / %P breaks and %C / %S / %Q control codes.
 */
static size_t word_wrap_english(const char* src, size_t src_len, char* dst, size_t dst_cap, int max_width_px, int half_w) {
    if (max_width_px <= 32) max_width_px = 360;
    int limit_px = max_width_px - 6;

    size_t i = 0;
    size_t out = 0;
    int line_px = 0;
    int last_space_out = -1;
    int line_px_at_space = 0;

    while (i < src_len && out + 4 < dst_cap) {
        if (src[i] == '%') {
            int clen = ctrl_code_len(src + i);
            if (clen > 0 && i + (size_t)clen <= src_len) {
                for (int k = 0; k < clen; ++k) dst[out++] = src[i + k];
                if (src[i + 1] == 'N' || src[i + 1] == 'L' || src[i + 1] == 'K' || src[i + 1] == 'P') {
                    line_px = 0;
                    last_space_out = -1;
                }
                i += (size_t)clen;
                continue;
            }
        }

        char ch = src[i];
        int cw = est_char_px(ch, half_w);

        if (ch == ' ') {
            last_space_out = (int)out;
            line_px_at_space = line_px;
            dst[out++] = ch;
            line_px += cw;
            i++;
            continue;
        }

        if (line_px + cw > limit_px && last_space_out >= 0) {
            /* Replace that last space with %N (2 bytes), shifting the current word right by 1 byte */
            size_t tail_bytes = out - (size_t)(last_space_out + 1);
            if (out + 2 < dst_cap) {
                memmove(dst + last_space_out + 2, dst + last_space_out + 1, tail_bytes);
                dst[last_space_out] = '%';
                dst[last_space_out + 1] = 'N';
                out += 1;
                line_px = (line_px - line_px_at_space - est_char_px(' ', half_w));
                if (line_px < 0) line_px = 0;
                last_space_out = -1;
            }
        }

        dst[out++] = ch;
        line_px += cw;
        i++;
    }
    dst[out] = '\0';
    return out;
}

static int is_pure_ascii_str(const char* s) {
    if (!s || !s[0]) return 0;
    for (const unsigned char* p = (const unsigned char*)s; *p; ++p) {
        if (*p >= 0x80) return 0;
    }
    return 1;
}

static const char* find_pct_q(const char* s, size_t max_len) {
    for (size_t i = 0; i + 1 < max_len; ++i) {
        if (s[i] == '%' && s[i + 1] == 'Q') {
            return s + i + 2;
        }
    }
    return NULL;
}

static int __fastcall Hook_DrawGlyph(
    void* this_obj, void* edx_unused,
    void* dst_surf, void* glyph_surf, int x, int y,
    uint32_t a5, uint32_t a6, uint32_t a7, uint32_t a8, uint32_t a9, uint32_t a10)
{
    (void)edx_unused;
    if (!g_in_english_dlg || !glyph_surf) {
        return g_orig_draw_glyph(this_obj, NULL, dst_surf, glyph_surf, x, y, a5, a6, a7, a8, a9, a10);
    }

    int half_w = *(int*)(g_exe_base + 0x13B830);
    if (half_w <= 0) half_w = 12;

    int w = *(int*)((uint8_t*)glyph_surf + 0x08);
    int h = *(int*)((uint8_t*)glyph_surf + 0x0C);
    int pitch = *(int*)((uint8_t*)glyph_surf + 0x10);
    uint8_t* pixels = *(uint8_t**)((uint8_t*)glyph_surf + 0x14);

    /* Only apply proportional kerning to narrow (half-width ASCII) glyph surfaces */
    if (w > 0 && w <= half_w + 4 && h > 0 && pixels && pitch >= w * 4) {
        int min_x = w;
        int max_x = -1;
        for (int row = 0; row < h; ++row) {
            const uint8_t* row_ptr = pixels + row * pitch;
            for (int col = 0; col < w; ++col) {
                if (row_ptr[col * 4 + 3] > 24) {
                    if (col < min_x) min_x = col;
                    if (col > max_x) max_x = col;
                }
            }
        }

        if (max_x < 0) {
            /* Space character: still let original clean up glyph_surf, return narrow space advance */
            g_orig_draw_glyph(this_obj, NULL, dst_surf, glyph_surf, x, y, a5, a6, a7, a8, a9, a10);
            int space_w = half_w / 2;
            if (space_w < 4) space_w = 4;
            g_seg_px += space_w;
            return space_w;
        }

        int trim_left = (min_x > 1) ? (min_x - 1) : 0;
        int ink_w = (max_x - min_x + 1) + 2;
        if (ink_w < 4) ink_w = 4;
        if (ink_w > w) ink_w = w;

        /*
         * Always shift pixels left inside the single-use glyph_surf rather than
         * passing (x - trim_left), which can fall below dst_surf->clip_rect.x
         * at the start of any line and trigger the engine's left-clip bug.
         */
        if (trim_left > 0) {
            int keep_w = w - trim_left;
            if (keep_w > 0) {
                for (int row = 0; row < h; ++row) {
                    uint8_t* row_ptr = pixels + row * pitch;
                    memmove(row_ptr, row_ptr + trim_left * 4, (size_t)keep_w * 4);
                    memset(row_ptr + keep_w * 4, 0, (size_t)trim_left * 4);
                }
            }
        }

        g_orig_draw_glyph(this_obj, NULL, dst_surf, glyph_surf, x, y, a5, a6, a7, a8, a9, a10);
        g_seg_px += ink_w;
        return ink_w;
    }

    int adv = g_orig_draw_glyph(this_obj, NULL, dst_surf, glyph_surf, x, y, a5, a6, a7, a8, a9, a10);
    g_seg_px += adv;
    return adv;
}

static void __cdecl Hook_DrawSegment(
    void* dst_surf, int x_off, int y_off, uint32_t c1, uint32_t c2, const char* text, uint32_t shadow)
{
    if (!g_in_english_dlg) {
        g_orig_draw_seg(dst_surf, x_off, y_off, c1, c2, text, shadow);
        return;
    }

    int half_w = *(int*)(g_exe_base + 0x13B830);
    if (half_w <= 0) half_w = 12;

    int use_x = x_off;
    if (y_off != g_cur_line_y || x_off <= half_w) {
        g_cur_line_y = y_off;
        g_cur_line_x = x_off;
        use_x = x_off;
    } else {
        use_x = g_cur_line_x;
    }

    g_seg_px = 0;
    g_orig_draw_seg(dst_surf, use_x, y_off, c1, c2, text, shadow);
    g_cur_line_x += g_seg_px;
}

static __declspec(naked) void Hook_LineWrapCheck(void) {
    __asm {
        cmp dword ptr [g_in_english_dlg], 0
        je do_cjk
        jmp dword ptr [g_wrap_continue_en]
    do_cjk:
        mov ecx, dword ptr [ebp-0x18]
        add ecx, dword ptr [ebp-0x10]
        jmp dword ptr [g_wrap_continue_cjk]
    }
}

static void __cdecl Hook_DrawDialogueBox(void) {
    uint8_t* dlg = *(uint8_t**)(g_exe_base + 0x13E690);
    int half_w = *(int*)(g_exe_base + 0x13B830);
    if (half_w <= 0) half_w = 12;

    int any_english = 0;
    while (dlg) {
        char* cur = *(char**)(dlg + 0x3C);
        if (cur && cur[0] == '%' && cur[1] == 'C') {
            size_t full_len = strlen(cur);
            const PatchEntry* hit = table_find((const uint8_t*)cur, (uint32_t)full_len);
            size_t matched_len = full_len;
            if (!hit) {
                const char* q_end = find_pct_q(cur, full_len);
                if (q_end) {
                    size_t q_len = (size_t)(q_end - cur);
                    hit = table_find((const uint8_t*)cur, (uint32_t)q_len);
                    matched_len = q_len;
                }
            }
            if (hit && g_game_calloc && g_game_free) {
                char wrapped[4096];
                int max_w = (int)(*(uint16_t*)(dlg + 0x22));
                size_t wrapped_len = word_wrap_english(
                    hit->val, hit->val_len, wrapped, sizeof(wrapped), max_w, half_w);
                size_t tail_len = full_len - matched_len;
                size_t new_size = wrapped_len + tail_len + 1;
                char* new_buf = (char*)g_game_calloc(1, new_size);
                if (new_buf) {
                    memcpy(new_buf, wrapped, wrapped_len);
                    if (tail_len > 0) {
                        memcpy(new_buf + wrapped_len, cur + matched_len, tail_len);
                    }
                    new_buf[wrapped_len + tail_len] = '\0';
                    void* old_alloc = *(void**)(dlg + 0x38);
                    if (old_alloc) {
                        g_game_free(old_alloc);
                    }
                    *(void**)(dlg + 0x38) = new_buf;
                    *(char**)(dlg + 0x3C) = new_buf;
                    *(char**)(dlg + 0x40) = new_buf;
                }
                any_english = 1;
            } else if (is_pure_ascii_str(cur)) {
                any_english = 1;
            }
        } else if (is_pure_ascii_str(cur)) {
            any_english = 1;
        }
        dlg = *(uint8_t**)(dlg + 0x48);
    }

    g_in_english_dlg = any_english;
    g_cur_line_y = -1;
    g_cur_line_x = 0;
    g_orig_draw_dlg();
    g_in_english_dlg = 0;
}

static int patch_jmp_with_trampoline(
    uintptr_t rva, const uint8_t* expected, size_t nbytes, void* hook_fn, uint8_t** out_tramp)
{
    uint8_t* target = (uint8_t*)(g_exe_base + rva);
    if (memcmp(target, expected, nbytes) != 0) return 0;

    uint8_t* tramp = (uint8_t*)VirtualAlloc(NULL, 32, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
    if (!tramp) return 0;

    memcpy(tramp, target, nbytes);
    tramp[nbytes] = 0xE9;
    int32_t back_rel = (int32_t)((target + nbytes) - (tramp + nbytes + 5));
    memcpy(tramp + nbytes + 1, &back_rel, 4);
    *out_tramp = tramp;

    DWORD old_prot = 0;
    if (!VirtualProtect(target, nbytes, PAGE_EXECUTE_READWRITE, &old_prot)) return 0;
    target[0] = 0xE9;
    int32_t hook_rel = (int32_t)((uint8_t*)hook_fn - (target + 5));
    memcpy(target + 1, &hook_rel, 4);
    for (size_t i = 5; i < nbytes; ++i) target[i] = 0x90;
    VirtualProtect(target, nbytes, old_prot, &old_prot);
    FlushInstructionCache(GetCurrentProcess(), target, nbytes);
    return 1;
}

static void install_hooks(void) {
    HMODULE hExe = GetModuleHandleA(NULL);
    if (!hExe) return;
    g_exe_base = (uintptr_t)hExe;

    g_game_calloc = *(PFN_calloc*)(g_exe_base + 0x10D35C);
    g_game_free   = *(PFN_free*)(g_exe_base + 0x10D368);

    /* 1. DrawDialogueBox (RVA 0x09FC60) */
    static const uint8_t exp_dlg[9] = {0x55, 0x8B, 0xEC, 0x81, 0xEC, 0xB8, 0x01, 0x00, 0x00};
    uint8_t* dlg_target = (uint8_t*)(g_exe_base + 0x09FC60);
    if (patch_jmp_with_trampoline(0x09FC60, exp_dlg, 9, (void*)Hook_DrawDialogueBox, &g_tramp_dlg)) {
        g_orig_draw_dlg = (PFN_DrawDialogueBox)g_tramp_dlg;
        g_hook_dlg_ok = 1;
    } else if (dlg_target[0] == 0xE9) {
        /* Chain onto an existing JMP detour (e.g. NewPAL-Community-Patch at 0x09FC60) */
        int32_t existing_rel = 0;
        memcpy(&existing_rel, dlg_target + 1, 4);
        uintptr_t existing_dest = (uintptr_t)(dlg_target + 5 + existing_rel);
        DWORD old_prot = 0;
        if (VirtualProtect(dlg_target, 5, PAGE_EXECUTE_READWRITE, &old_prot)) {
            int32_t hook_rel = (int32_t)((uint8_t*)Hook_DrawDialogueBox - (dlg_target + 5));
            dlg_target[0] = 0xE9;
            memcpy(dlg_target + 1, &hook_rel, 4);
            VirtualProtect(dlg_target, 5, old_prot, &old_prot);
            FlushInstructionCache(GetCurrentProcess(), dlg_target, 5);
            g_orig_draw_dlg = (PFN_DrawDialogueBox)existing_dest;
            g_hook_dlg_ok = 1;
        }
    }

    /* 2. DrawGlyph (RVA 0x0A3070) */
    static const uint8_t exp_glyph[9] = {0x55, 0x8B, 0xEC, 0x81, 0xEC, 0xD4, 0x00, 0x00, 0x00};
    if (patch_jmp_with_trampoline(0x0A3070, exp_glyph, 9, (void*)Hook_DrawGlyph, &g_tramp_glyph)) {
        g_orig_draw_glyph = (PFN_DrawGlyph)g_tramp_glyph;
        g_hook_glyph_ok = 1;
    }

    /* 3. LineWrapCheck (RVA 0x0A0BA2): 8b 4d e8 03 4d f0 */
    uint8_t* wrap_target = (uint8_t*)(g_exe_base + 0x0A0BA2);
    static const uint8_t exp_wrap[6] = {0x8B, 0x4D, 0xE8, 0x03, 0x4D, 0xF0};
    if (memcmp(wrap_target, exp_wrap, 6) == 0) {
        g_wrap_continue_cjk = g_exe_base + 0x0A0BA8;
        g_wrap_continue_en  = g_exe_base + 0x0A0BBA;
        DWORD old_prot = 0;
        if (VirtualProtect(wrap_target, 6, PAGE_EXECUTE_READWRITE, &old_prot)) {
            wrap_target[0] = 0xE9;
            int32_t rel = (int32_t)((uint8_t*)Hook_LineWrapCheck - (wrap_target + 5));
            memcpy(wrap_target + 1, &rel, 4);
            wrap_target[5] = 0x90;
            VirtualProtect(wrap_target, 6, old_prot, &old_prot);
            FlushInstructionCache(GetCurrentProcess(), wrap_target, 6);
            g_hook_wrap_ok = 1;
        }
    }

    /* 4. DrawSegment (RVA 0x09F2D0): 55 8b ec 68 fe ff 00 00 */
    static const uint8_t exp_seg[8] = {0x55, 0x8B, 0xEC, 0x68, 0xFE, 0xFF, 0x00, 0x00};
    if (patch_jmp_with_trampoline(0x09F2D0, exp_seg, 8, (void*)Hook_DrawSegment, &g_tramp_seg)) {
        g_orig_draw_seg = (PFN_DrawSegment)g_tramp_seg;
        g_hook_seg_ok = 1;
    }
}

static void init_real_winmm(void) {
    if (g_real_winmm) return;
    char sysdir[MAX_PATH];
    UINT n = GetSystemDirectoryA(sysdir, sizeof(sysdir));
    if (n > 0 && n + 12 < MAX_PATH) {
        strcat_s(sysdir, sizeof(sysdir), "\\winmm.dll");
        g_real_winmm = LoadLibraryA(sysdir);
        if (g_real_winmm) {
            resolve_winmm_exports(g_real_winmm);
        }
    }
}

static void write_init_log(void) {
    char log_path[MAX_PATH];
    snprintf(log_path, sizeof(log_path), "%s\\newpal_en_hook.log", g_mod_dir);
    FILE* f = fopen(log_path, "wb");
    if (f) {
        fprintf(f, "real_winmm=%p exe_base=0x%08x dlg=%d glyph=%d wrap=%d seg=%d patch_entries=%zu\n",
                (void*)g_real_winmm, (unsigned)g_exe_base,
                g_hook_dlg_ok, g_hook_glyph_ok, g_hook_wrap_ok, g_hook_seg_ok, g_table_count);
        fclose(f);
    }
}

BOOL APIENTRY DllMain(HMODULE hModule, DWORD ul_reason_for_call, LPVOID lpReserved) {
    (void)lpReserved;
    if (ul_reason_for_call == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(hModule);
        GetModuleFileNameA(hModule, g_mod_dir, sizeof(g_mod_dir));
        char* slash = strrchr(g_mod_dir, '\\');
        if (slash) *slash = '\0';
        init_real_winmm();
        load_tsv_patches();
        install_hooks();
        write_init_log();
    } else if (ul_reason_for_call == DLL_PROCESS_DETACH) {
        if (g_real_winmm) {
            FreeLibrary(g_real_winmm);
            g_real_winmm = NULL;
        }
    }
    return TRUE;
}

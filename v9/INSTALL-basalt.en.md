# basalt install, v9 edition (readable by AI and humans)

> Applies to: the v9 template packed into a basalt `.basalt` pack.
> Status: **verified (2026-12-20, 5096, Basalt v0.10.0 + Qwen3.8-FN-NVFP4-DQ6_K)** —
> the official pack patched with v9 cleanly; `/props` returns 31,868 characters (template file 31,996 bytes), `froggeric True`, `arthur-strict-v9 True`;
> measured v0.1 easy **102/105**, v1.3 hard **90/100** (code 11/11, speed 5/5, tools 37/39, vision 3/6).
> The procedure is byte-identical to v8.1, template swapped to v9. For Strata / LM Studio / oMLX see `v9/INSTALL.en.md`.

## 0. Understand first (same as v8.1, repeated so you don't have to jump)

basalt has no external-template entry point: the template lives inside the `.basalt` file
(`tokenizer/chat_template.jinja` section). Swapping = appending the new template (~30KB)
at the next 2 MiB boundary past EOF ＋ one more same-named record in the header
(later duplicate wins) ＋ `n_sections + 1` ＋ updated `file_bytes`.
Cost: 64 KiB header rewrite ＋ 30KB append, seconds; the 123G of weights untouched.
The Strata flow (overwrite an external file) fails silently here and falls back to the
built-in template without an error — trust only `/props`.

## 1. Pre-checks

```bash
# 1a. Confirm the pack path and size (NVFP4-DQ6_K ≈ 123G)
ls -l /path/to/Qwen3.8-FN-NVFP4-DQ6_K.basalt
# 1b. Stop serve first, or the patch races it
ss -ltn | grep :8080   # anything there = still running, stop it
# 1c. Patch script ＋ v9 template (script: arhtur-opencode/_data/staging/basalt-5060/patch-basalt-template.py)
ls patch-basalt-template.py /path/to/no-pit-qwen38/v9/chat_template.jinja
head -1 /path/to/no-pit-qwen38/v9/chat_template.jinja   # must read strict-v9
```

## 2. Run (seconds, weights untouched)

```bash
# 2a. Point PACK / TEMPLATE inside the script at your pack and the v9 template
python3 patch-basalt-template.py
# Expected: PATCH_OK old=(off,size) new_off=... bytes=... total=...
# The script backs up the header automatically: <pack>.hdr-bak and <pack>.size-bak
```

## 3. Verify (all three, or it didn't take)

```bash
# 3a. File grows ~30KB
ls -l <pack>
# 3b. Restart serve (template is read at startup)
# 3c. Check the template once it's up:
curl -s http://127.0.0.1:8080/props | python3 -c "
import json,sys
t=json.load(sys.stdin)['chat_template']
print(len(t), 'froggeric' in t, 'arthur-strict-v9' in t)"
# Expected: length 31xxx+ (5096 v0.10.0 measured 31,868 characters; template file 31,996 bytes), froggeric True, version string True
```

Version string False = still on the old template: wrong pack in the script,
serve not restarted, or silent fallback. `/props` is the only truth.

## 4. Roll back (only if broken, same as v8.1)

```bash
python3 - <<'PY'
import shutil
P='<pack>'   # your pack path here
hdr=open(P+'.hdr-bak','rb').read()
size=int(open(P+'.size-bak').read())
with open(P,'r+b') as f:
    f.seek(0); f.write(hdr); f.truncate(size)
print('REVERTED', size)
PY
```

## 5. Legacy server-side patches (v0.6 era; NOT needed on v0.10.0)

> The 2026-12-20 5096 run on Basalt **v0.10.0** did **not** apply these two old patches: config `alias` matches the client-sent model name, and `response_format` / grammar / tool calling work natively. Kept for legacy 0.6.x only.

| Patch | Goes to | Effect |
|---|---|---|
| auto JSON | `serve/handler.py` | No tools, no format hint, question wants JSON → inject `json_object` constraint; switch `BASALT_AUTO_JSON=1` |
| extra model names | `serve/service.py` | alias must match what clients send (`BASALT_EXTRA_NAMES`), else 404 |

## 6. Known traps (copied from v8.1, they still bite)
1. After `pkill`, :8080 may still be held → wait for `ss -ltn | grep :8080` to clear before starting.
2. `~/basalt/*.json` mixes with `*.totals.json` (server-written stats); exclude them from globs.
3. After swapping packs, the alias must match client-sent names or you get 404.
4. v9's only delta vs v8.1: a ~2KB longer template (flow＋fidelity); the append stays seconds-level, no impact.

## 7. 5096 verification record (2026-12-20: DQ6_K / DQ8)

- Pack: `Qwen3.8-FN-NVFP4-DQ6_K.basalt` (official NVFP4-DQ6_K; 131,684,400,380 bytes after v9 patch).
- Engine / setup: Basalt v0.10.0 (commit `a4cfc94f79`) + ESP cvec (layers 4–44, project, per-layer); ctx 524288, kv int8, kv-resident 32768, vision dynamic, max-running 1, spec 8.
- Scores (DQ6_K): v0.1 **102/105** (ability 87 / code 10 / speed 5); v1.3 **90/100** (ability 74 / code 11 / speed 5). Full report: no-pit-llm-test-100 repo `reports/2026-12-20-5096-basalt-dq6k-100test.md`.
- DQ8: `Qwen3.8-FN-NVFP4-DQ8.basalt` (official NVFP4-DQ8; 132,368,071,932 bytes after v9 patch; loaded 85.5GiB in 40.8s); best-of-retest (single run + failed-item retests) v0.1 **104/105** (ability 89 / code 10 / speed 5); v1.3 **94/100** (ability 78 / code 11 / speed 5; tools 39/39, vision 5/6); single-run 99/105 and 88/100; report: `reports/2026-12-20-5096-basalt-dq8-100test.md`.

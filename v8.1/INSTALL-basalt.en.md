# basalt Install (readable by AI and humans)

> Applies to: installing the v8.1 template into a basalt `.basalt` pack.
> Does not apply to: Strata (see main README usage), SGLang / Pennyroyal (same).

## 0. What makes the basalt format special

`.basalt` is a self-contained single bundle: weights, tokenizer, output
template (chat template) and drafter all live inside one 123G file:

```
64 KiB header: magic BASALTMF, version, n_sections, file_bytes
then SectionEntry[128]: name[64], offset, bytes, sha256[32], reserved[16]
data stored 2 MiB-aligned
```

Key mechanism: the table builder overwrites by dict
(`sections[name] = ...`), so **a later same-named section wins**.
Swapping the template = appending the new template (~30KB) at the next
2 MiB boundary past EOF + one same-named header record + `n_sections + 1` +
updated `file_bytes`. Cost: rewrite 64 KiB header + append 30KB, seconds;
the 123G weights are untouched, not one bit moved.

| | Strata (old) | basalt (now) |
|---|---|---|
| Template lives in | tokenizer dir `chat_template.jinja` (external file) | **inside the `.basalt` file** (`tokenizer/chat_template.jinja` section) |
| How to swap | overwrite file → restart | **patch the pack** (append same-named section + edit header) → restart |
| On model change | template file stays | **template travels with the pack** — re-patch every new pack |
| `--tokenizer` flag | the template entry point | **mock engine only**, real models ignore it (says so in `--help`) |
| Real models read | tokenizer dir | in-pack `tokenizer/chat_template.jinja` (source `serve/server.py:299`; falls back to builtin when absent) |

One line: basalt has no "external template" entry point. The Strata way
fails silently here — and because the builtin fallback raises no error,
you won't know you're running the old template. `/props` is the only
source of truth (see §3).

## 1. Preflight (AI: run it; humans: here's the idea)

```bash
# 1a. Confirm pack path and size (NVFP4-DQ6_K ≈ 123G)
ls -l /storage/llm/basalt-packs/packs/Qwen3.8-FN-NVFP4-DQ6_K.basalt
# 1b. Make sure no server is writing to that pack (stop serve first)
ss -ltn | grep :8080   # anything here = still running, stop it
# 1c. Confirm you have the patch script + new template
ls patch-basalt-template.py v8.1/chat_template.jinja
```

Human version: stop the service first, then touch the file. That's it.

## 2. Run (seconds; weights untouched)

```bash
# 2a. Point PACK / TEMPLATE inside the script at your pack and the v8.1 template
python3 patch-basalt-template.py
# Expected: PATCH_OK old=(off,size) new_off=... bytes=... total=...
# The script backs up the header automatically: <pack>.hdr-bak and <pack>.size-bak
# Mechanics: append template (~30KB) at the next 2 MiB boundary, add one
# same-named header section; later section wins, picked up on next start.
# Old section stays in the file; harmless.
```

Human version: this adds 30KB; the 123G of weights is never touched, and
failure is reversible.

## 3. Verify (AI: three checkpoints; humans: read the last line)

```bash
# 3a. File grew ~30KB
ls -l <pack>
# 3b. Restart serve (template is read at startup; no restart = no change)
# 3c. After startup, verify the template:
curl -s http://127.0.0.1:8080/props | python3 -c "
import json,sys
t=json.load(sys.stdin)['chat_template']
print(len(t), 'froggeric' in t, 'arthur-strict-v8.1' in t)"
# Expected: length ~29591+, froggeric True, version string True
```

A False version string means the old template is still live: check whether
the patch pointed at the wrong pack, or serve wasn't restarted. Note the
builtin fallback never errors — `/props` is the only truth.

### A/B check (mock engine; production untouched)

To settle "was it ever applied", open a temp port with the mock engine for
comparison (production keeps running): only the mock engine reads the
external `--tokenizer` file while real models read the in-pack template —
different `/props` lengths prove the entries differ.

## 4. Roll back (only when broken)

```bash
# Restore the 64 KiB header and truncate to the original length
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

## 5. Two more patches on every engine upgrade

After a basalt upgrade, re-apply these two server-side patches (restart
afterwards, otherwise it's as if you did nothing):

| Patch | Goes into | Effect |
|---|---|---|
| auto-JSON (`basalt-auto-json-v3.py`) | `serve/handler.py` | no tools, no format asked, JSON wanted → auto-inject `json_object` grammar constraint; switch `BASALT_AUTO_JSON=1` |
| extra names (`basalt-extra-names-patch.py`) | `serve/service.py` | alias and `BASALT_EXTRA_NAMES` must match what clients send, else 404 |

## 6. Gotchas (only writable after stepping in them)

1. After `pkill`, :8080 may still be held → wait for `ss -ltn | grep :8080` to go empty before starting, or it exits immediately.
2. `~/basalt/*.json` mixes with `*.totals.json` (server-written stats); exclude them from globs.
3. After swapping packs, aliases must match client-sent names, else 404.
4. **Never** use the Strata file-overwrite method on basalt — unread is unread.

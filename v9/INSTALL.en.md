# v9 install (readable by AI and humans)

> Applies to: the v9 template on five engines. Learn which entry point your engine reads — the wrong procedure fails silently.
> Status: Strata verified (5090/5060); oMLX verified (reload＋probe); LM Studio files placed (takes effect on next load); Pennyroyal verified (5092, same-container swap＋restart); basalt in production on 5094/5096 (2026-12-20/21, Basalt v0.10.0 + NVFP4-DQ8 + v9-basalt + ESP, 2 slots: best-of-retest v0.1 104/105, v1.3 94/100); full install (engine, pack, ESP, systemd, CPU/concurrency tuning) in `INSTALL-basalt.en.md`.

## 0. First understand: one template, four entry points

| Engine | Where the template lives | How to swap | Then |
|---|---|---|---|
| Strata | pack's `tokenizer/chat_template.jinja` (external file) | Overwrite the file | Restart the service (`--stop` then start; `--restart` is a no-op when choices are unchanged) |
| basalt (full steps: `INSTALL-basalt.en.md`, in production 2026-12-20) | Inside the `.basalt` file (`tokenizer/chat_template.jinja` section) | Patch the pack itself (append same-named section at the tail ＋ fix the header with `v9/patch-basalt-template.py`; see `INSTALL-basalt.en.md`) | Restart; verify with `/props` (a fallback to the built-in template is silent) |
| LM Studio | Model dir's `chat_template.jinja` (external file) | Overwrite the file | Takes effect on next model load (zero risk while idle) |
| oMLX | The `chat_template` key inside `tokenizer_config.json` (**NOT** the standalone `.jinja` in the model dir — that one is decoration) | Back up the json → set the `chat_template` key → save | Restart oMLX (models load on demand; HTOL probe decides) |
| Pennyroyal (SGLang / Docker, 5092 verified) | In-container path (three bind-mounted host files); entry is the `chat-template.sh` pointer ＋ SHA check | Same-container content swap → restart same container (no compose — the compose file is an older generation and would downgrade) | Pointer SHA matches ＋ HTOL probe |

## 1. Strata (verified: 5090/5060, UD-Q4_K_XL; 5094 moved to Basalt)

```bash
cd ~/Strata-data/packs/unsloth-ud-q4_k_xl/tokenizer
cp chat_template.jinja chat_template.jinja.bak-pre-v9   # back up first (skip if a bak exists)
cp /path/to/no-pit-qwen38/v9/chat_template.jinja chat_template.jinja
head -1 chat_template.jinja   # must read strict-v9, otherwise stop
# restart (three flags + key guard; add --parallel/--gpu per machine: none for 5090, --gpu 0 --parallel 1 for 5060)
strata launch --stop --preset qwen38-udq4
env -u STRATA_API_KEY STRATA_UNDECLARED_TOOL_CALLS=call STRATA_PF_FUSED_Q50=1 STRATA_PF_F16=1 \
  strata launch --preset qwen38-udq4 --access lan --no-api-key --parallel 2 --yes --no-tui
```

Verify (all three, otherwise not installed):
1. `head -1` watermark reads `strict-v9`.
2. Daemon env has `STRATA_UNDECLARED_TOOL_CALLS=call` (`tr '\0' '\n' < /proc/$PID/environ | grep STRATA`).
3. Placeholder probe (the `{"answer": B}` question): must answer `{"answer": true}`;
   or run the 100 v1.2 tool subset (12 questions, 8/12 on 5094 v9 vs 0/12 naked).

Bundled settings (ship with the template, or prefill halves / tools snap):
- `STRATA_UNDECLARED_TOOL_CALLS=call` (without it, an undeclared tool name arrives as plain text and the agent snaps).
- `STRATA_PF_FUSED_Q50=1`＋`STRATA_PF_F16=1` (mandatory for UD-Q4; add to the boot unit too).
- Never hand-edit top-level run-config keys: launch rewrites them away (only `user_args` survives). Env vars go through the parent env or the systemd unit, never the json.

## 2. basalt (in production 2026-12-20/21: 5094, 5096, Basalt v0.10.0 + NVFP4-DQ8)

Full install (engine, pack, ESP, systemd, CPU limits and concurrency tuning) is in **`INSTALL-basalt.en.md`**. Fastest path:

```bash
python3 v9/patch-basalt-template.py --pack <pack.basalt> --template v9/chat_template.jinja
```

Append a same-named section at the pack tail ＋ fix the header (seconds, weights untouched) → restart → verify `/props` shows `arthur-strict-v9` (31,868 chars).
Note: the Strata "overwrite an external file" flow fails silently here; `--tokenizer` is mock-engine only.

## 3. LM Studio (files placed; takes effect on next load; 27B ×2: bartowski was v8, JonathanColetti was v6.2)

```bash
cd ~/.lmstudio/models/<org>/<Qwen3.8-27B-GGUF>
cp chat_template.jinja chat_template.jinja.bak-pre-v9
cp /path/to/no-pit-qwen38/v9/chat_template.jinja chat_template.jinja
head -1 chat_template.jinja   # strict-v9
```

- Takes effect on next model load in LM Studio; swapping while idle is zero-risk.
- The 27B shares the Qwen tool-call family (`<tool_call><function=>` XML), so v9 carries over;
  27B-specific verification runs are still pending.

## 4. oMLX (verified; Mac Studio, mac-qwen3.8 = Uncensored-oQ5e-mtp)

```bash
python3 - <<'EOF'
import json, shutil
p = ~/.omlx/models/mlx-community/Qwen3.8-Flash-Next-Uncensored-oQ5e-mtp/tokenizer_config.json
shutil.copy(p, p + '.bak-pre-v9')
d = json.load(open(p))
d['chat_template'] = open('/path/to/no-pit-qwen38/v9/chat_template.jinja', encoding='utf-8').read()
json.dump(d, open(p, 'w'), indent=2)
EOF
/Applications/oMLX.app/Contents/MacOS/omlx-cli restart   # models load on demand; slow lane covered by 5060 meanwhile
```

- Key trap: NEVER settle for swapping the standalone `.jinja` in the model dir — oMLX does not read it (verified: swapped, still copied `{"answer": B}` verbatim).
- Verify: same placeholder probe must answer `{"answer": true}` (verified).

## 5. Pennyroyal (SGLang / Docker; 5092 verified, pennyroyal-v321-tuned)

Three pieces, miss one and it refuses to start or silently serves the old template:
1. Template proper: host `~/pennyroyal/templates/froggeric-v22.5-arthur-strict-v9.jinja`
   (byte-identical v9; watermark `strict-v9`).
2. Pointer `~/pennyroyal/templates/chat-template.sh`: the `CHAT_TEMPLATE` path AND the
   hard-coded SHA must both name the new file (one wrong char and the entrypoint refuses;
   that gatekeeper beats a silent wrong-template run any day).
   The doubled `templates/templates` path is intentional: it resolves *inside* the container
   (`/opt/pennyroyal/configs/pennyroyal/templates/...`), where all three files are bind-mounted.
3. Compose mount: mirror an existing v6/v6.2/v8 entry for the v9 file
   (`read_only`, `create_host_path: false` — copy verbatim).

Critical choice (paid for in blood, 2026-12-12):
- A hand-built container (like this one, `docker run --name`, image v3.2.1) must NOT go through
  `docker compose up`: the compose file is one generation behind (default image v3.1.7, a downgrade;
  different serve script), and a new container name fights the old one over `:8082`.
- Correct move: same-container in-place swap — overwrite the already-mounted template path
  with the v9 bytes (keep `.bak-real-*`), point the SHA at it, then
  `docker restart <name>` (mounts unchanged, image unchanged, the only delta is template bytes).
  The filename lies (v8 name, v9 content); the pointer comment says so; rollback = restore both files, restart.
- Compose rebuild only if the container was compose-built in the first place.

Verify: after restart, `{"answer": B}` probes must answer `{"answer": true}`;
SGLang takes minutes to load, fast lane stands on 5090 and 5094 meanwhile.

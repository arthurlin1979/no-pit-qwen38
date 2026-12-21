# No-Pit Qwen3.8

[中文版](./README.md) | English

![House bird](assets/pet.jpg)

> 🆕 Current: Strata → **v9** (live on 5090/5060, full 100 v1.2 at **88/100**);
> basalt → **v9** as well (**current on 5094/5096**: Basalt v0.10.0 + NVFP4-DQ8 + v9-basalt + ESP, best-of-retest easy v0.1 **104/105**, hard v1.3 **94/100**; DQ6_K single run 102/105, 90/100; template embedded in the `.basalt` pack).
> History: v8.1 / v8 / v7 retained, see table below; see the [v9 release notes](./v9/RELEASE.en.md) and [basalt install guide](./v9/INSTALL-basalt.en.md) (full install + CPU/concurrency tuning).
> v7 (2026-10-26) retained.

This project improves the output templates (chat template) of the Qwen3.8
model series. Qwen3.8 models are highly capable, but their format following
is unstable: the heavier the quantization, the more frequent tool call
format errors become, often accompanied by anomalous characters and
aborted conversations. This project addresses these issues through
customized output templates.

Scope: any inference engine accepting Jinja templates (Strata / basalt /
LM Studio / llama.cpp / vLLM / SGLang / oMLX). Strata and basalt are this
project's primary validation platforms (Strata → v9, basalt → v9-basalt;
same rules, different packaging: Strata overwrites a tokenizer file, basalt embeds the template in the `.basalt` pack).

## Upstream

* Base template: [froggeric/Qwen-Fixed-Chat-Templates](https://huggingface.co/froggeric/Qwen-Fixed-Chat-Templates) (v22.5, `855bffc`, Apache-2.0, by Frédéric Guigand)
* Original model template: [Qwen/Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B) (Qwen team, Alibaba Cloud)
* This project is an independent derivative work, not a GitHub fork; license chain in [NOTICE](./NOTICE).

## Versions

| Version | Target | Contents | Path |
|---|---|---|---|
| v6 | Well-behaved models (NVFP4 etc.) | Traditional-Chinese rule＋SERIAL RULE (one tool call per turn)＋output-contract | `v6/` |
| v6.2 | Small-quant + uncensored models (recommended default) | v6＋empty-think cleanup＋unclosed-think auto-split＋MUST-close-thinking | `v6.2/` |
| v6.2-alt | Experimental reference | v6.2＋7 unverified extras; effectiveness varies, verify independently | `v6.2-alt/` |
| v7 | Qwen3.8-Next-Flash needing JSON discipline | v6.2＋conditional output contract (fires on JSON tasks only) | `v7/` |
| v8 | v7＋trigger gaps＋code tasks＋empty-param ban (needs Strata ≥0.2.13.1 / engine ≥0.1.59.1; tuned for UD-IQ4_XS-v31 rev d9620119, also eats IQ3_S) | v7＋JSON-skeleton / Chinese-phrasing triggers＋post-tool-half contract＋CODE contract＋mandatory non-empty params | `v8/` |
| v8.1 | basalt legacy (history; use v9-basalt for current basalt; rules byte-identical to v8, template embedded in the `.basalt` pack) | v8 proper + basalt install guide (`INSTALL-basalt.md` EN+ZH, readable by AI and humans) | `v8.1/` |
| v9-basalt | basalt-only (**verified 2026-12-20, in production on 5094/5096**: Basalt v0.10.0 + NVFP4-DQ8 (best-of-retest easy 104/105, hard 94/100; single-run 99/105, 88/100) / NVFP4-DQ6_K (single run 102/105, 90/100); rules byte-identical to v9) | Full install: engine v0.10.0 → pack → v9 patch → ESP → config → systemd → verify, plus CPU limits and 4-way concurrency tuning (`INSTALL-basalt.en.md` + `v9/patch-basalt-template.py`) | `v9/` |
| v9 | v8＋tool-flow discipline＋fidelity rules (current default for Strata and basalt; UD-Q4_K_XL / NVFP4-DQ6_K / NVFP4-DQ8 verified on 5090/5094/5060/5096) | v8＋tool-flow discipline / fidelity rules / arg fidelity＋first-need-first / verbatim triggers / skeleton placeholders | `v9/` |

## Tested scope

All targets are Qwen3.8-Next-Flash; Qwen3.6-35B serves as a large-parameter control.

| Hardware | Model | Quantization | Engine |
|---|---|---|---|
| RTX PRO 6000 | Qwen3.8-Next-Flash uncensored-modelopt | NVFP4 (uncensored) | SGLang v3.0.1 |
| RTX 5090 (host 5090) | Qwen3.8-Next-Flash | UD-Q4_K_XL (Strata v9, full 100 v1.2: 88/100) | Strata |
| RTX 5090 (host 5094/5096, current) | Qwen3.8-Next-Flash | NVFP4-DQ8 (Basalt v0.10.0, v9-basalt + ESP; best-of-retest easy v0.1 104/105, hard v1.3 94/100; single-run 99/105, 88/100) | Basalt |
| RTX 5060 Ti 16G | Qwen3.8-Next-Flash | UD-Q4_K_XL (Strata v9, full 100 v1.2: 88/100; single GPU＋RAM spill) | Strata |
| RTX 5090 (host 5096, comparison) | Qwen3.8-Next-Flash | NVFP4-DQ6_K (Basalt v0.10.0, v9-basalt + ESP; single run easy v0.1 102/105, hard v1.3 90/100) | Basalt |
| Mac Studio (oMLX) | Qwen3.8-Flash-Next Uncensored-oQ5e | oQ5 (v9 live, HTOL-005 verified) | oMLX |
| Mac Studio (LM Studio) | Qwen3.8-27B (incl. JonathanColetti uncensored) | Q6_K / IQ4_XS (v9 staged, takes effect on next load) | LM Studio |
| Mac Studio (oMLX) | Jundot OQ4-mtp (historical config) | OQ4 | oMLX |
| Mac Studio (LM Studio, control) | Qwen3.6-35B | Q6_K | LM Studio |

## Measured scores (bench harness: 100 v1.2 / v0.1, temp 1.0, seed 42; pass@1 is a snapshot, publish with pass@3)

| suite | naked (no contract) | v9 | delta |
|---|---|---|---|
| v0.1 classic (105) | 74 (60+10+4, 5060) | **101** (86+10+5, 5060) | +27 (ability 60→86) |
| 100 v1.2 (100) | 64 (51+9+4, 5060) | **88** (74+9+5, 5094; 5060 same) | +24 (ability 51→74) |

What came back is format points (28 fenced-JSON questions) and tool looping (20 turn-limit/miscall).
Remainder: semantic (vision/counting), code-functional (model intelligence, out of template scope);
scattered flips across same-seed reruns (HTOL-005: 3/3 single probes, 0/2 inside subsets) are engine dice.
Subsets: 5090 v8 (Q033–Q042) 10/10; 5094 v9 12 tool questions 8/12 → v9.1 same subset 10/12.
History: 114 subset v7 6/7 → v8 7/7 (EXT-036, EXT-044 flipped);
basalt (NVFP4-DQ6_K, 89 questions): bare 59 → template 85 → auto-JSON 87 (ties Strata).

### Basalt v0.10.0 + NVFP4-DQ6_K (5096, v9-basalt + ESP; 2026-12-20, pass@1 single run)

| Paper | Score | ability | code | speed |
|---|---:|---:|---:|---:|
| v0.1 classic (105) | **102/105** | 87/89 | 10/11 | 5/5 |
| v1.3 hard (100) | **90/100** | 74/84 | 11/11 | 5/5 |

- Tools 37/39 (TOL-012, HTOL-010 unexpected-tool); vision 3/6 (HIMG-009, IMG-006, R9I-01 semantic); 5 other semantic/format misses.
- Speed: per-question decode median 98.8 (v0.1) / 82.7 (v1.3) tok/s; SPD prefill 32K 5,606–6,174, 128K–192K ~8.1k tok/s (5/5 PASS).

### Basalt v0.10.0 + NVFP4-DQ8 (5096, v9-basalt + ESP; 2026-12-20, best-of-retest = single run + failed-item retests)

| Paper | Best merged | Single run | ability | code | speed |
|---|---:|---:|---:|---:|---:|
| v0.1 classic (105) | **104/105** | 99/105 | 89/89 | 10/11 | 5/5 |
| v1.3 hard (100) | **94/100** | 88/100 | 78/84 | 11/11 | 5/5 |

- All 18 failed rows from the single run were retested once: 11 flipped to PASS, 7 remain FAIL. Best merged still fails only v0.1 `EXT-048` (code) and six v1.3 items (HIMG-009, HOPS-004, HMATH-010, HDF-002, HDF-008, HFMT-011). Tools 39/39, vision 5/6.
- Speed (original full single run): ability weighted 106.2 / 97.5 tok/s, medians 101.4 / 79.7 tok/s; SPD prefill 32K 6.1–6.7k, 128K–192K ~8.9–9.0k tok/s (speed 5/5 after retests).
- Same-host comparison: DQ6_K single-run 102/105 and 90/100; DQ8 best merged is +2 / +4 questions, while DQ8 single-run is 2–3 lower (DQ6_K was not retested, so not like-for-like); DQ8 decode is slightly slower and SPD prefill ~10–11% faster.
- Same-host Q5 comparison (5096, 1 slot, same runner): single run v0.1 102 vs 99, v1.3 90 vs 88; best merged Q5 and DQ8 both **104 / 94**; full-run mean decode Q5 50.2 / 47.7 tok/s vs DQ8 91.6 / 83.0 tok/s (Q5 slower by 42–45%); Q5 loads 115–116GiB (RAM ~89GiB), DQ8 85.5GiB (RAM ~59GiB).

### Speed (server-side measured)

| config | prefill | decode | TTFT short prompt |
|---|---|---|---|
| 5060 single 16G (RAM spill) | ~1200 tok/s (32K 29s → 192K 163s, linear) | 39–46 tok/s (reasoning and answer share one stream) | 0.9s |
| 5090 single 32G (shared with live lane traffic; reference only) | 1437 tok/s (3.5K small prompt) | 26–66 tok/s (depends on concurrency) | ~1–2s server-side (queues when parallel-2 saturates; 60s observed) |
| basalt-era same card (5060) | — | — | 14s (KV choked) |
| Basalt 5096 (NVFP4-DQ6_K + v9 + ESP, 2026-12-20) | 5.6–6.2k (32K) → 8.1k (128K–192K) tok/s | median 98.8 / 82.7 tok/s | — |
| Basalt 5096 (NVFP4-DQ8 + v9 + ESP, 2026-12-20) | 6.1–6.7k (32K) → 8.9–9.0k (128K–192K) tok/s | median 101.4 / 79.7 tok/s | — |

### Basalt v0.10.0 install, CPU limits and concurrency (current on 5094/5096)

- Full install steps: engine v0.10.0 → download pack → v9 patch → ESP → config → systemd → verify, see [`v9/INSTALL-basalt.en.md`](./v9/INSTALL-basalt.en.md) (Chinese: [`INSTALL-basalt.md`](./v9/INSTALL-basalt.md)); v9 patch script [`v9/patch-basalt-template.py`](./v9/patch-basalt-template.py).
- Current config: Basalt v0.10.0 + `Qwen3.8-FN-NVFP4-DQ8.basalt` (v9-basalt + ESP), `max-running=2`, `max-queue=1`, `queue-timeout=60`, 512K context; ESP cvec layers 4–44 (project, per-layer).
- CPU limits: `engine.pool-workers: 8` + systemd `CPUQuota=800%`, `CPUWeight=50`; 8 workers with 600% throttle (5094 measured decode down to 37–44 tok/s), so align worker count with the quota.
- Concurrency (5096 DQ8, `max-running=8` test host, median of 3 rounds, essay task): total throughput at 1 / 2 / 4 / 6 / 8 concurrent = 90.9 / 106.0 (1.17×) / 121.0 (1.33×) / 136.0 (1.50×) / 142.8 (1.57×) tok/s; per-request decode 125.7 / 74.5 / 42.7 / 31.3 / 25.3 tok/s; 4-way is usable and every slot keeps the full 524K context.
- Single request vs configured slots: `max-running=2` is nearly free (-5.9% / +0.4%); 4 slots slow single requests by 11–13%; 8 slots by 37–41% (expert cache squeezed by KV).

## Changes (project modifications only)

Base: `froggeric/Qwen-Fixed-Chat-Templates` v22.5 (459 lines, Apache-2.0,
by Frédéric Guigand). v6 differs from upstream in only 7 hunks; everything
else is byte-identical — see `v6/v6_vs_upstream.diff`. The first-line version
string serves as a watermark: model updates may overwrite custom templates,
so verify it before loading.

* SERIAL RULE: at most one `<tool_call>` block per turn. Measured: stock
  emits 2 calls in one turn vs exactly 1 under v6, preventing format
  corruption from concurrent calls by small models.
* Traditional-Chinese rule: Chinese output uniformly uses Traditional Chinese
  (Taiwan conventions). The rule previously lived in the serve layer with a
  faulty trigger condition and never fired; moved into the template so all
  clients are covered.
* Output-contract: raw JSON / source-only requests return only the requested
  payload, without Markdown fences or commentary.
* v6.2 adds three items: omit empty `<think></think>` wrappers in history,
  auto-split unclosed thinking at `<tool_call>`, and mandatory thinking
  closure before tool calls.
* v7 adds one item: conditional output contract. When the last user message
  contains `json` and no tools are requested, 7 JSON output rules are
  appended to system; tool and plain-chat requests are unaffected.
* v8 adds three items: trigger scope widened to all user messages; trigger
  signals add JSON skeletons plus Chinese phrasings （只輸出／僅輸出／僅包含／
  只回傳／僅回傳／輸出以下／回傳以下）; post-tool-half of tooled
  conversations also gets the contract (first turn untouched). Plus a CODE
  contract (code-only tasks) and a ban on empty-string required params.
  Tool-format protections unchanged.
* v9 adds three groups: tool-flow discipline (list needs before acting, never repeat a finished call,
  gather all N inputs before answering, stop and report when stuck); fidelity rules
  (identifiers verbatim, numbers verbatim, request wording, success translated, double-check arithmetic,
  exact copy); verbatim triggers （exactly as written／一字不差／逐字） and skeleton-placeholder
  reading (bare B/N/S is a type, not a value). Plus arg-name fidelity and first-need-first
  inside the tool-format block.

Per-block details and evidence status: [BLOCKS.md](./BLOCKS.md).

## Known limitations (verified by measurement)

* Simplified-character leak (簡體滲漏): roughly 1 in 4 long-form Chinese
  outputs contain Simplified characters, on every version tested. This is a
  model-level limitation templates cannot fix; short outputs are clean.
* Thinking-budget exhaustion (思考脹滿): uncensored models may spend their
  entire token budget thinking on long tasks with zero content output, under
  any template. Requires engine-side budget enforcement.
* The 7 alt extras: none beat baseline in isolation tests. Reference only.

## Usage

```bash
# Strata (primary): overwrite the pack's tokenizer template, then restart (verified: 5090/5060, Strata ≥0.2.13.1; 5094 moved to Basalt), using v9
cp ./v9/chat_template.jinja Strata-data/packs/unsloth-ud-q4_k_xl/tokenizer/chat_template.jinja
# Back up the original first, and check the first-line watermark reads strict-v9 (older strict-v8/v9.1/v9.2 in .bak files)
systemctl --user restart strata-qwen38-udq4
# Full four-engine procedure: v9/INSTALL.md (incl. verified basalt, LM Studio, the oMLX embedded-template trap)
# UD-IQ4_XS-v31, same with pack name swapped to unsloth-ud-iq4_xs-v31; also needs STRATA_PF_FUSED_Q50=1＋STRATA_PF_F16=1 (without it prefill halves)
# Each pack has its own tokenizer dir: iq3_s and unsloth-ud-iq4_xs-v31 are independent; swapping one never touches the other
# basalt (primary): template goes inside the pack — do NOT overwrite files; full install, patch, ESP, systemd, CPU and concurrency tuning in v9/INSTALL-basalt.en.md
# vLLM
vllm serve <model> --chat-template ./v8/chat_template.jinja --tool-call-parser qwen3_xml --reasoning-parser qwen3
# SGLang (0.5.x ignores in-directory templates; pass explicitly)
python -m sglang.launch_server --model-path <model> --chat-template ./v8/chat_template.jinja
# llama.cpp
llama-server -m <model.gguf> --jinja --chat-template-file ./v8/chat_template.jinja
```

### LM Studio (two verified methods, 2026-11-17)

1. Model-directory method (GGUF dirs such as `bartowski/*`): back up, then overwrite `chat_template.jinja` with v9; takes effect on next load.
2. Per-model JSON override: in `~/.lmstudio/.internal/user-concrete-model-default-config/<publisher>/<repo>/<file>.gguf.json`, add `llm.load.promptTemplate` under `load.fields` (paste full text＋`stopStrings: []` — without it LM Studio silently falls back; see the v7 lesson). Then `lms unload`＋`lms load` (or next load).

### Pennyroyal (SGLang, verified 2026-11-17: 5092 Qwen3.8 NVFP4)

Pennyroyal runs SGLang, which ignores in-model-directory templates — all three pieces must change together (miss one and it silently won't apply):

```bash
# 1. Drop the template into the host template dir (back up the old one first)
cp ./v8/chat_template.jinja /home/arthur/pennyroyal/templates/froggeric-v22.5-arthur-strict-v8.jinja
# 2. Repoint chat-template.sh and update its SHA (it checksums; a mismatch refuses to start — back up chat-template.sh first)
#    CHAT_TEMPLATE=.../templates/froggeric-v22.5-arthur-strict-v8.jinja
#    set SHA to the new file's sha256sum
# 3. Add one mount to compose (mirror the existing v6/v6.2 entries) mapping the host file into the container at the same name:
#      - type: bind
#        source: ${PENNYROYAL_TEMPLATE_HOST:-/home/arthur/pennyroyal/templates}/froggeric-v22.5-arthur-strict-v8.jinja
#        target: /opt/pennyroyal/configs/pennyroyal/templates/froggeric-v22.5-arthur-strict-v8.jinja
# 4. Recreate and verify (SGLang takes minutes to load):
docker compose -f /home/arthur/pennyroyal/docker/pennyroyal/compose.yaml up -d
# Verify: a keyword-less JSON test returning raw means it took. Watch out for doubled filename prefixes (write templates/ only once).
```

### oMLX (Mac, mac-qwen3.8 on v9)

⚠️ oMLX does NOT read the model directory's standalone `chat_template.jinja` (that file is decoration);
it uses the `chat_template` key embedded in `tokenizer_config.json`. Overwriting the standalone file is silently ignored —
verified by test (it kept copying `{"answer": B}` verbatim). See `v9/INSTALL.md` for the exact procedure.

Legacy reference: well-behaved models use `./v6/chat_template.jinja`.

## File layout

* `v6/`: v6 build + diff vs upstream
* `v6.2/`: v6.2 build + diff vs v6 (`v62_vs_v6.diff`)
* `v6.2-alt/`: experimental reference build
* `v7/`: v7 build + diff vs v6.2 (`v7_vs_v62.diff`) + release notes (`RELEASE.en.md`)
* `v8/`: v8 build (Strata current default) + diff vs v7 (`v8_vs_v7.diff`) + release notes (`RELEASE.en.md`, with pinned applicable versions)
* `v8.1/`: v8.1 build (basalt legacy; current basalt uses v9-basalt; rules identical to v8) + release notes (`RELEASE.en.md`) + basalt install guide (`INSTALL-basalt.md`, EN: `INSTALL-basalt.en.md`)
* `v9/`: v9 build (Strata / LM Studio / oMLX / basalt current default) + diff vs v8 (`v9_vs_v8.diff`) + release notes (`RELEASE.md`, EN: `RELEASE.en.md`) + four-engine install guides (`INSTALL.md`, `INSTALL-basalt.md`, EN versions of both) + basalt v9 patch script (`patch-basalt-template.py`)
* `lab/strict-v6.1.jinja`: retired v6.1 experiment draft

## Measured speed (history: old engines/quants, reference only; current numbers under 〈Measured scores〉 above)

RTX 5060 Ti 16G (IQ2_XS, Strata), full 110-question run (Ability 100 + Think-off 10, 2026-10-19):

| Item | Value |
|---|---|
| 110-question generation speed (median) | 51.0 tok/s |
| 110-question generation speed (average) | 47.2 tok/s |
| Range | 7.8 – 72.3 tok/s |
| JSON-discipline recheck (7 questions) latency | 4–8s |

5094 RTX 5090 (UD-IQ4_XS-v31＋v8, Strata 0.2.13.1 / engine 0.1.59.1, 2026-11-17):

| Item | Value |
|---|---|
| 114 (ability 89) | 88/89 (only genuine miss EXT-030, a cross-model hard question) |
| house 100＋10 | 94/110 (Ability 85＋Agent 9/10; A07 partially completed 5/10) |
| 128K cold-read prefill | ≈5500 tok/s (Q5_0 needs `STRATA_PF_FUSED_Q50=1`, otherwise halves) |
| warm short-reply decode | ≈150–270 tok/s |

Pull requests welcome.

## License

Apache-2.0, see [LICENSE](./LICENSE) and [NOTICE](./NOTICE).

## The no-pit family

Sibling "no-pit" open-source repos, cross-linked from every homepage:

| Repo | What it covers |
|---|---|
| [no-pit-llm-test-100](https://github.com/arthurlin1979/no-pit-llm-test-100) | LLM agent exam: hard v1.3 (100 items) + easy v0.1 (105 items), scorer and benchmark reports |
| [no-pit-qwen38](https://github.com/arthurlin1979/no-pit-qwen38) (this repo) | Qwen3.8 output templates (chat template) |
| [no-pit-qwen4](https://github.com/arthurlin1979/no-pit-qwen4) | Qwen4-35B-A3B output-discipline contract (encoder injection + tool discipline) |
| [no-pit-glm](https://github.com/arthurlin1979/no-pit-glm) | GLM-5.3-Flash three-layer defense (output discipline + OpenAI-compatible proxy) |
| [no-pit-deepseek](https://github.com/arthurlin1979/no-pit-deepseek) | DeepSeek V4.1 Flash / Maya-DS output contract, slots cache and reapply scripts |
| [no-pit-google-workspace](https://github.com/arthurlin1979/no-pit-google-workspace) | Google Workspace integration field guide for AI agents |

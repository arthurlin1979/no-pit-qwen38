# v9 release notes

Qwen3.8 Jinja, ninth edition (v9).

## Scope (same as v8)
- Inference engine: Strata v0.2.13.1 and up / engine v0.1.59.1 and up; Basalt v0.10.0 (template embedded in the `.basalt` pack, full steps in `INSTALL-basalt.en.md`).
- Model: Unsloth `Qwen3.8-Flash-Next-GGUF` (UD-Q4_K_XL verified on hosts 5090/5094/5060; UD-IQ4_XS / IQ3_S should carry over directly, pending test); Basalt packs `Qwen3.8-FN-NVFP4-DQ8` / `NVFP4-DQ6_K` (verified on 5094/5096).
- All v8 rules untouched; this edition only adds, never changes existing triggers.

## Additions (vs v8; portable subset of no-pit-deepseek v1.6)
1. **Tool-flow discipline** (applies whenever tools are present, no extra trigger): list every distinct need before the first call, check before acting, never repeat a finished call with the same arguments, every turn is a new needed call or the final answer, stop and report when stuck, gather all N pieces before answering.
   Maps to v1.6: Call checklist / Check-before-act / Plan-first / No premature final.
2. **Fidelity rules** (ride the JSON / tool contracts): identifiers verbatim, quote tool numbers/strings verbatim, request wording in user-facing fields, translate success signals into task values, recompute arithmetic twice, copy whitespace exactly.
   Maps to v1.6: Verbatim-identifiers / Tool-result fidelity / Answer-from-spec / Request-words-win / Recompute once / Whitespace-exact.
3. **Tool-argument fidelity + first-need-first** (inside the tool format block, same level as SERIAL): argument names/values exactly as the schema declares (singular/plural, numbers stay numbers); the first call serves the first listed need.
4. **Verbatim trigger**: exactly as written / 一字不差 / 逐字 / verbatim also ignite fidelity (fixes non-JSON copy tasks such as HDF-002 style reorder).
5. **Skeleton placeholders**: a bare B / N / S is a type, not a value (boolean / number / string); fill in a correctly typed value, never emit the letter itself (emitting it is invalid JSON, e.g. HTOL-005).
6. **Not taken**: Pending-list / Nth-reading / Enumerate (deepseek-mock-specific semantics).

## Verification
- 5090 v8 subset (Q033–Q042＋SPD64): 10/10＋5/5 (v8 baseline).
- 5094 v9 subset (12 failed tool questions): 8/12; R2T-04 / HTOL-010 changed failure mode but still failed; HIMG / HMATH semantic (out of scope).
- Full 100 v1.2 (5094 v9): **88/100** (ability 74＋code 9＋speed 5).
  Results: `~/no-pit-llm-test-100/results/run-20261211-5094strata-v9-v12.json` (external bench repo).
- 5094 v9.1 subset (same 12): 10/12; R2T-04, HTOL-010 flipped to PASS (full trajectories verified by hand); only HIMG-009 / HMATH-010 remain (semantic, out of scope).
- Basalt v0.10.0 (5096, NVFP4-DQ6_K official pack + strict-v9 + ESP, 2026-12-20): easy v0.1 **102/105** (ability 87 / code 10 / speed 5); hard v1.3 **90/100** (ability 74 / code 11 / speed 5; tools 37/39, vision 3/6).
- Basalt v0.10.0 (5096, NVFP4-DQ8 official pack + strict-v9 + ESP, 2026-12-20): best-of-retest (single run + failed-item retests) easy v0.1 **104/105** (ability 89 / code 10 / speed 5); hard v1.3 **94/100** (ability 78 / code 11 / speed 5; tools 39/39, vision 5/6); single-run 99/105 and 88/100. Since the evening of 2026-12-20 both 5094 and 5096 run DQ8 + v9-basalt + ESP.
- Basalt v0.10.0 Q5 vs DQ8 same-host comparison (5096, 1 slot, same runner): single run v0.1 102 vs 99, v1.3 90 vs 88; best merged both **104 / 94**; full-run mean decode Q5 50.2 / 47.7 tok/s vs DQ8 91.6 / 83.0 tok/s (Q5 slower by 42–45%); Q5 loads 115–116GiB (RAM ~89GiB), DQ8 85.5GiB (RAM ~59GiB).
- Basalt v0.10.0 concurrency (5096 DQ8, `max-running=8` test host, median of 3 rounds, essay task): total throughput at 1 / 2 / 4 / 6 / 8 concurrent = 90.9 / 106.0 (1.17×) / 121.0 (1.33×) / 136.0 (1.50×) / 142.8 (1.57×) tok/s; per-request decode 125.7 / 74.5 / 42.7 / 31.3 / 25.3 tok/s; 4-way is usable and every slot keeps the full 524K context.
- Basalt v0.10.0 CPU limits: `engine.pool-workers: 8` + systemd `CPUQuota=800%` / `CPUWeight=50` (8 workers with 600% throttle); full install and tuning in `INSTALL-basalt.en.md`.
- 5060 v9.2 subset (14 questions incl. placeholder / verbatim targets): R2T-04 / HTOL-010 / HDF-002 / HOPS-004 PASS; HTOL-005 single probes 3/3 PASS but 0/2 inside subsets.
- Known limitation: identical seed + params still flip across runs (R2T-04 / HDF-002 / HTOL-005 / IMG-006 / SPD-64000 flipped between reruns; HTOL-005 alone is 3/3). The seed does not pin this engine's internals (MTP speculative decoding); pass@1 is a snapshot, publish with pass@3.
- Fleet state: 5090 / 5060 Strata v9＋ESP＋undeclared=call＋PF_FUSED_Q50/F16 (5060 limited to GPU0＋parallel 1); 5094 / 5096 Basalt v0.10.0＋DQ8＋v9-basalt＋ESP; 5092 Pennyroyal v3.3.1＋v9.

## Speed (Strata＋UD-Q4_K_XL, server-side measurements)
- 5060 single 16G (RAM spill, all prefill through it): 32K in 29s → 64K 54s → 128K 106s →
  160K 134s → 192K 163s, steady ~1200 tok/s prefill (linear, no decay).
- Decode: 39–46 tok/s (server `predicted_per_second`; reasoning and answer text share
  one autoregressive stream at one speed — thinking doesn't slow per-token rate,
  it only spends token budget first; `enable_thinking: false` is ignored by this model).
- TTFT for short prompts ~0.9s. Basalt-era same card: TTFT 14s (KV choked, not the card).
- 5090 single-32G (shared with live lane traffic; reference only, same below): decode 26–66 tok/s (swings with concurrency);
  prefill 1437 tok/s (3.5K small prompt); TTFT ~1–2s server-side,
  but clients queue when parallel-2 saturates (observed a 60s wait).
- Single GPU beats split dual-GPU for smoke (1.6s vs 2.8s; cross-card sync overhead).

## v9 effect (scores, 100 v1.2 / v0.1, harness params fixed, seed 42)
| suite | naked (5060, this morning) | v9 (5060, tonight) | delta |
|---|---|---|---|
| v0.1 (105) | 74 (60+10+4) | **101** (86+10+5) | +27 (ability 60→86) |
| v1.2 (100) | 64 (51+9+4) | **88** (74+9+5) | +24 (ability 51→74) |
- What came back is format points (28 JSON-fence questions) and tool looping (20 turn-limit/miscall).
- 5094 v9 full run also 88/100 (74+9+5): consistent across machines.
- Remainder: 8 semantic + 2 code-functional (model intelligence, out of template scope);
  scattered flips are engine dice (see note above).

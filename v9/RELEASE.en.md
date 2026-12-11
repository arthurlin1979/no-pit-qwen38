# v9 release notes

Qwen3.8 Jinja, ninth edition (v9).

## Scope (same as v8)
- Inference engine: Strata v0.2.13.1 and up / engine v0.1.59.1 and up.
- Model: Unsloth `Qwen3.8-Flash-Next-GGUF` (UD-Q4_K_XL verified on hosts 5090/5094/5060; UD-IQ4_XS / IQ3_S should carry over directly, pending test).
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
- 5060 v9.2 subset (14 questions incl. placeholder / verbatim targets): R2T-04 / HTOL-010 / HDF-002 / HOPS-004 PASS; HTOL-005 single probes 3/3 PASS but 0/2 inside subsets.
- Known limitation: identical seed + params still flip across runs (R2T-04 / HDF-002 / HTOL-005 / IMG-006 / SPD-64000 flipped between reruns; HTOL-005 alone is 3/3). The seed does not pin this engine's internals (MTP speculative decoding); pass@1 is a snapshot, publish with pass@3.
- Fleet state: 5090 / 5094 / 5060 all v9＋ESP＋undeclared=call＋PF_FUSED_Q50/F16; 5060 limited to GPU0＋parallel 1.

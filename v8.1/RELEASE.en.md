# v8.1 Release Notes: built for basalt

Qwen3.8 Jinja v8.1.

## Relationship to v8 (one line)

Template rules are byte-identical (the diff is one version-string line).
The difference is entirely in **installation**: v8 targets Strata
(external file overwrite); v8.1 targets basalt (template embedded inside
the pack). Same rules, different packaging — hence 8.1, not 9.

## Why basalt needs its own version

basalt packs everything into one `.basalt` file: weights, tokenizer, and
the output template (chat template). Its `--tokenizer` flag only serves
the mock engine; real models always read the in-pack
`tokenizer/chat_template.jinja` section.

So the Strata way (overwrite the tokenizer-directory file → restart) is
**silently ignored** on basalt — you end up running the old template
without knowing it (caught via a `/props` length mismatch).

## basalt measured results (5060 Ti 16G, NVFP4-DQ6_K)

Suite: fleet-standard 89 ability questions, temp 1.0 / seed 42 / reasoning low.

| Setup | Score | Notes |
|---|---|---|
| Bare (no template, no contract) | 59/89 | 30 failed; 26 from JSON wrapped in fences breaking the scorer; plus concurrent tool calls judged turn-limit |
| In-pack v8 template (runner untouched) | 85/89 | Zero client changes; every client gets the contract |
| Pack template + server auto-JSON | 87/89 | Ties Strata; failing names differ per run (sampling noise) |

Key finding: **across four runs, no question failed consistently**
(at least one pass: 89/89). The 59 is not an intelligence score — it is
a "bare exam, protocol misaligned" record. Qwen3.8 is smart; its output
format is sloppy. Fix the template and the agent stops looking dumb.

## basalt bonus: less memory, bigger quants fit

basalt runs NVFP4-DQ6_K (123G pack) stably on a 5060 Ti 16G. Speed is not
the point (single-shot latency on par with Strata; bursts belong to 5092
pennyroyal) — memory efficiency is: the same card fits bigger quants under
basalt, and real-world runs feel much smoother. (Exact VRAM numbers TBD.)

## Known limits (same as v8)

* The contract fires on detectable JSON intent; prompts that want JSON but
  never mention format stay invisible to the template.
* Simplified-character leak and thinking-budget exhaustion are model-level;
  templates cannot fix them (see main README known limits).

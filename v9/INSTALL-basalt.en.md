# basalt install, v9 edition (readable by AI and humans)

> Applies to: **Basalt v0.10.0 + v9-basalt template + ESP** (template embedded in the `.basalt` pack).
> Status: **verified / in production (2026-12-20–21, hosts 5094 and 5096: RTX 5090 32GB, 186/188GB RAM)** —
> `Qwen3.8-FN-NVFP4-DQ8.basalt` (official pack patched to strict-v9) + ESP, `max-running=2`, 512K context, active and healthy.
> Scores: DQ8 best-of-retest (single run + failed-item retests) easy v0.1 **104/105**, hard v1.3 **94/100** (single run 99/105, 88/100); DQ6_K single run 102/105, 90/100.
> Only swapping the template? Jump to [§3](#3-download-the-pack-and-patch-v9); full install starts at §1.

## 0. Understand first: where basalt keeps the template

basalt has no external-template entry point: the template lives inside the `.basalt` file
(`tokenizer/chat_template.jinja` section). Swapping = appending the new template (~32KB for v9)
at the next 2 MiB boundary past EOF + one more same-named record in the header
(later duplicate wins) + `n_sections + 1` + updated `file_bytes`.
Cost: 64 KiB header rewrite + 32KB append, seconds; the 123G of weights are untouched.

The Strata flow (overwrite an external file) fails silently here and falls back to the
built-in template without an error — **trust only `/props`**.

## 1. Hardware and software requirements

- **GPU**: NVIDIA Blackwell (SM120). This fleet uses RTX 5090 32GB; RTX PRO 6000 96GB also works.
- **Host RAM**: DQ8 uses `resident-experts`, keeping experts in system RAM; measured RSS is **128–141GB** on 186/188GB hosts. Budget 160GB-class RAM and leave room for page cache.
  - For reference: DQ6_K / Q5 load smaller; Q5 is ~115–116GiB (RAM ~89GiB), DQ8 is ~85.5GiB (RAM ~59GiB).
- **Disk**: DQ8 original pack is 132,367,747,589 bytes (~123GiB); patched 132,368,071,932 bytes; keep a backup copy.
- **OS / driver**: Linux x86-64 (glibc ≥ 2.38), NVIDIA driver R580+, CUDA 13 cuBLAS; `uv`, Python 3.12–3.14 (handled by `uv sync`).
- **Engine**: Basalt **v0.10.0** (commit `a4cfc94f79`).

## 2. Install the Basalt v0.10.0 engine

```bash
# 2a. Official Linux x64 release (GitHub: jesdga95/basalt)
curl -L -o /tmp/basalt-v0.10.0-linux-x64.tar.gz \
  https://github.com/jesdga95/basalt/releases/download/v0.10.0/basalt-v0.10.0-linux-x64.tar.gz
mkdir -p ~/basalt
tar -xzf /tmp/basalt-v0.10.0-linux-x64.tar.gz -C ~/basalt --strip-components=1

# 2b. Python environment and checks
cd ~/basalt
uv sync
bin/basalt --version    # expect v0.10.0
bin/basalt doctor       # checks driver / GPU / cuBLAS / Python packages
```

## 3. Download the pack and patch v9

```bash
# 3a. Official NVFP4-DQ8 pack (~123GiB; HF: jesdga/Qwen3.8-Flash-Next-Basalt)
mkdir -p ~/basalt-downloads
uv tool run --from huggingface-hub hf download jesdga/Qwen3.8-Flash-Next-Basalt \
  Qwen3.8-FN-NVFP4-DQ8.basalt --local-dir ~/basalt-downloads
sha256sum ~/basalt-downloads/Qwen3.8-FN-NVFP4-DQ8.basalt
# Expected original sha256: c96e8f301df7156d0ee7cf6158dd210bbeec4ef8a80418a427826955d0e3fe69
# (original size 132,367,747,589 bytes; DQ6_K is 131,682,300,939 bytes and also works, but this fleet currently uses DQ8)

# 3b. Stop the service first, or the patch races serve
systemctl --user stop basalt-8080.service 2>/dev/null || true
ss -ltn | grep :8080     # anything there = still running, deal with it first

# 3c. Patch with this repo's v9 script (defaults to v9/chat_template.jinja)
python3 /path/to/no-pit-qwen38/v9/patch-basalt-template.py \
  --pack ~/basalt-downloads/Qwen3.8-FN-NVFP4-DQ8.basalt \
  --template /path/to/no-pit-qwen38/v9/chat_template.jinja
# Expected: PATCH_OK old=(off,size) new_off=... bytes=31996 total=132368071932
# The script keeps the original header backups: <pack>.hdr-bak and <pack>.size-bak (never overwritten on rerun)
```

- The v9 template file is 31,996 bytes; its first-line watermark is `arthur-strict-v9` (the script checks and warns).
- Switching packs (DQ6_K ↔ DQ8) requires patching the new pack again; the template travels with the pack.

## 4. ESP control vector (optional; enabled in this fleet)

This fleet uses the ESP (experimental speed projection) from the Strata control package:

```bash
mkdir -p ~/basalt/esp
cp /path/to/strata-control/data/experimental-speed-projection/Qwen3.8-Flash-Next-experimental-speed-projection.gguf \
   ~/basalt/esp/
sha256sum ~/basalt/esp/Qwen3.8-Flash-Next-experimental-speed-projection.gguf
# Expected: ef0724c5b79297e481017be85769832bc26eb220c984ecba2b0e1b0c8426312b
```

- File size 483,520 bytes; available from Strata control 0.1.85's `data/experimental-speed-projection/` or this fleet's backup.
- Settings: `control-vector-scaled: "<absolute path>:1.0"`, `control-vector-layer-range: [4, 44]`, `cvec-mode: "project"`, `cvec-dir: "per-layer"`.

## 5. Configure `~/basalt/basalt_config.json`

Current production config on 5094 / 5096 (change paths and alias to yours):

```json
{
  "version": 2,
  "models": [
    {
      "model": "/home/arthur/basalt-downloads/Qwen3.8-FN-NVFP4-DQ8.basalt",
      "alias": "qwen3.8-flash-next-unsloth-ud-q5_k_xl",
      "gpu": "0",
      "max-context": 524288,
      "kv": "int8",
      "kv-resident": 32768,
      "rope-scaling": "yarn",
      "rope-scale": 2,
      "vision": "dynamic"
    }
  ],
  "engine": {
    "resident-experts": true,
    "vram-reserve-mib": 700,
    "max-running": 2,
    "spec": 8,
    "prefill": "auto",
    "fit-max-tokens": true,
    "reasoning-budget-tokens": 4096,
    "script-filter": "auto",
    "conversation-cache-mib": 65536,
    "conversation-cache-slots": 32,
    "control-vector-scaled": "/home/arthur/basalt/esp/Qwen3.8-Flash-Next-experimental-speed-projection.gguf:1.0",
    "control-vector-layer-range": [4, 44],
    "cvec-mode": "project",
    "cvec-dir": "per-layer",
    "prompt-cache": 10,
    "checkpoint-pool-mib": 8192,
    "pool-workers": 8
  },
  "server": {
    "host": "0.0.0.0",
    "port": 8080,
    "max-queue": 1,
    "queue-timeout": 60
  }
}
```

- **`alias` must match the model name clients send** (this fleet's opencodex / LiteLLM sends `qwen3.8-flash-next-unsloth-ud-q5_k_xl`), otherwise 404.
- `max-running: 2` + `max-queue: 1` + `queue-timeout: 60`: 2 running slots + 1 queued; overflow gets 429, waiting past 60s gets 503. For steady 4-way concurrency see §8.
- `pool-workers: 8` is for the 12-core Ryzen 9 9900X; 5096 (6-core 7500F) currently uses auto (measured 5). **Write your value explicitly instead of relying on auto.**
- `max-context: 524288` with `kv: int8` and `kv-resident: 32768`; every slot keeps the full 524K ceiling.

## 6. systemd user service

```bash
mkdir -p ~/.config/systemd/user/basalt-8080.service.d ~/basalt/logs

cat > ~/.config/systemd/user/basalt-8080.service <<'EOF'
[Unit]
Description=Basalt Qwen3.8-Flash-Next NVFP4-DQ8 v9+ESP (port 8080, 512K, max-running 2)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory=/home/arthur/basalt
ExecStart=/home/arthur/basalt/bin/basalt serve --config /home/arthur/basalt/basalt_config.json
Restart=always
RestartSec=30
TimeoutStartSec=1800
StandardOutput=append:/home/arthur/basalt/logs/basalt-8080.log
StandardError=append:/home/arthur/basalt/logs/basalt-8080.log

[Install]
WantedBy=default.target
EOF

cat > ~/.config/systemd/user/basalt-8080.service.d/20-oom-omit.conf <<'EOF'
[Service]
ManagedOOMPreference=omit
EOF

cat > ~/.config/systemd/user/basalt-8080.service.d/30-memlock.conf <<'EOF'
[Service]
LimitMEMLOCK=infinity
EOF

cat > ~/.config/systemd/user/basalt-8080.service.d/cpu-limit.conf <<'EOF'
[Service]
CPUQuota=800%
CPUWeight=50
EOF

systemctl --user daemon-reload
systemctl --user enable --now basalt-8080.service
# If linger is not enabled yet (keep running after logout):
# loginctl enable-linger arthur
```

- `CPUQuota=800%` = an 8-logical-CPU time cap (100% = 1 CPU), matching `pool-workers: 8`; `CPUWeight=50` lets other work (CI etc.) win under contention.
- On a 6-core host use `pool-workers: 5` + `CPUQuota=500%` (or 600%, verifying no throttling).

## 7. Verify (all of them, or it isn't installed)

```bash
# 7a. Service and load
systemctl --user is-active basalt-8080.service
curl -s http://127.0.0.1:8080/health | python3 -m json.tool | head -n 20

# 7b. The template really took v9 (only source of truth)
curl -s http://127.0.0.1:8080/props | python3 -c "
import json,sys
t=json.load(sys.stdin)['chat_template']
print(len(t), 'froggeric' in t, 'arthur-strict-v9' in t)"
# Expect: 31868 True True (template file 31,996 bytes; /props returns 31,868 chars)

# 7c. Version, model and grammar constraint
curl -s http://127.0.0.1:8080/v1/status | python3 -c "
import json,sys
d=json.load(sys.stdin)
print(d.get('model'), d.get('max_context'), d.get('cache_max_tokens'))
print(d.get('grammar'), d.get('constrained_decoding'))"

# 7d. CPU limits and worker count
systemctl --user show basalt-8080.service -p CPUQuotaPerSecUSec -p CPUWeight
cat /sys/fs/cgroup/user.slice/user-$(id -u).slice/user@$(id -u).service/app.slice/basalt-8080.service/cpu.max 2>/dev/null || true
# Expect: cpu.max=800000 100000 (8 cores); metrics pool_workers=8

# 7e. Minimal smoke (replace alias with yours)
curl -s http://127.0.0.1:8080/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"qwen3.8-flash-next-unsloth-ud-q5_k_xl","messages":[{"role":"user","content":"Reply OK only."}],"max_tokens":16}'
```

- Version string `False` = still on the old template: wrong pack in the script, serve not restarted, or silent fallback.
- Startup log shows `slots N × up to 524288 ctx`, `expert_slots`, `kv ...`, `pool workers`, etc.

## 8. CPU and concurrency tuning (Basalt 0.10 highlights)

### 8.1 Limiting CPU threads

- `pool-workers` (`basalt_config.json` → `engine.pool-workers`): number of expert-pool workers; this fleet uses **8** on the 9900X, auto = 5 on the 7500F. Explicit beats auto.
- systemd `CPUQuota` / `CPUWeight`: `CPUQuota=800%` caps at 8 logical CPUs, `CPUWeight=50` lowers priority.
- **Measured lesson**: 8 workers with `CPUQuota=600%` throttles hard (decode drops to 37–44 tok/s, `throttled_usec` climbs fast); 800% restores normal. Align worker count with the quota.

### 8.2 Concurrency (5096 DQ8, `max-running=8` test host, median of 3 rounds)

| Simultaneous requests | Essay total throughput (tok/s) | Factor | Essay per-request decode | Counting total throughput | Counting per-request decode |
|---:|---:|---:|---:|---:|---:|
| 1 | 90.9 | 1.00× | 125.7 | 161.6 | 321.2 |
| 2 | 106.0 | 1.17× | 74.5 | 170.4 | 141.3 |
| 4 | 121.0 | 1.33× | 42.7 | 201.0 | 85.3 |
| 6 | 136.0 | 1.50× | 31.3 | 211.3 | 60.6 |
| 8 | 142.8 | 1.57× | 25.3 | 204.9 | 44.4 |

- **4-way concurrency is genuinely usable**: total essay throughput is 33% above single-stream, while each request still gets 42.7 tok/s; every slot keeps the full 524K context.
- 2 slots cost almost nothing when idle (single-request -5.9% / +0.4%); 4 slots slow single requests by -13.2% / -11.3%; 8 slots by -36.7% / -40.9%.
- Cost: KV VRAM grows 1.4GiB (1 slot) → 2.7 (2) → 5.3 (4) → 10.5 (8), and expert cache shrinks from 8,751 to 5,029 slots; counting throughput plateaus at 6–8 concurrent.
- Recommendation: for steady multi-user use set `max-running: 2`–`4`; tune `max-queue` for bursts (currently 1, timeout 60s). Configuring 4 slots while sending only 1 request is ~11–13% slower than 2 slots.

### 8.3 NVFP4-DQ8 vs Q5 (same host 5096, 1 slot, same runner)

| Item | UD-Q5_K_XL | NVFP4-DQ8 |
|---|---:|---:|
| Single run v0.1 / 105 | 102 | 99 |
| Single run v1.3 / 100 | 90 | 88 |
| Best merged (single + failed-item retests) v0.1 / v1.3 | **104 / 94** | **104 / 94** |
| Full-run mean decode (v0.1 / v1.3) | 50.2 / 47.7 tok/s | **91.6 / 83.0 tok/s** (Q5 slower by 42–45%) |
| SPD prefill 128K / 192K | 19.77s / 28.54s | **14.50s / 21.56s** (Q5 slower by 32–36%) |
| Load size | 115.1–116.4GiB (RAM ~89GiB) | 85.5GiB (RAM ~59GiB) |

- On paper Q5 looks closer to BF16 (KLD 0.0255, top-1 94.82% vs DQ8 KLD 0.0561, top-1 92.25%), but in our 100-question best-merged tests they tie while DQ8 is much faster; both 5094 and 5096 now run DQ8.

## 9. Legacy server-side patches (v0.6 era; NOT needed on v0.10.0)

> The 2026-12-20 run on Basalt **v0.10.0** did **not** apply these two old patches: config `alias` matches the client-sent model name, and `response_format` / grammar / tool calling work natively. Kept for legacy 0.6.x only.

| Patch | Goes to | Effect |
|---|---|---|
| auto JSON | `serve/handler.py` | No tools, no format hint, question wants JSON → inject `json_object` constraint; switch `BASALT_AUTO_JSON=1` |
| extra model names | `serve/service.py` | alias must match what clients send (`BASALT_EXTRA_NAMES`), else 404 |

## 10. Known traps

1. Patching while serve is running, or `pkill` leaving 8080 bound → check `ss -ltn | grep :8080` first.
2. `~/basalt/*.json` also matches `*.totals.json`; exclude it from globs.
3. After switching packs, `alias` must match the client-sent name or you get 404; re-patch v9 on the new pack too.
4. Leaving `pool-workers` unset lets auto guess from the CPU (11 on 9900X, 5 on 7500F); set it explicitly and pair with a systemd quota.
5. `CPUQuota=600%` with 8 workers throttles; use 800% for 8 workers.
6. Silent fallback to the built-in template never errors; only `/props` tells you.
7. DQ8 experts live in host RAM; RSS reaches 128–141GB, so don't crowd it with other RAM-heavy services.
8. `reasoning-budget-tokens: 4096` is this fleet's current value; too small ends answers early, too large spends the token budget.

## 11. Roll back

```bash
# Restore the original pack header and length (pre-patch .hdr-bak / .size-bak)
python3 - <<'PY'
P = '/home/arthur/basalt-downloads/Qwen3.8-FN-NVFP4-DQ8.basalt'
hdr = open(P + '.hdr-bak', 'rb').read()
size = int(open(P + '.size-bak').read())
with open(P, 'r+b') as f:
    f.seek(0); f.write(hdr); f.truncate(size)
print('REVERTED', size)
PY

# Config and systemd unit rollback: restore backups, then
systemctl --user daemon-reload
systemctl --user restart basalt-8080.service
```

## 12. Test record and references

- 5094 / 5096: Basalt v0.10.0 + `Qwen3.8-FN-NVFP4-DQ8.basalt` (v9-basalt + ESP, patched 132,368,071,932 bytes), `max-running=2`, `max-queue=1`, `queue-timeout=60`, 512K, `pool-workers: 8` (5094) / auto 5 (5096), with `CPUQuota=800%` / `CPUWeight=50` on 5094.
- `/props`: 31,868 chars, `froggeric True`, `arthur-strict-v9 True`; both active, NRestarts=0, two-slot smoke OK.
- Full reports in `arhtur-opencode/reports/`: `2026-12-20-5096-basalt-dq6k-100test.md`, `2026-12-20-5096-basalt-dq8-100test.md`, `2026-12-20-5096-dq8-concurrency-kv-research.md`, `2026-12-20-5094-q5-switch-and-5094-5096-cleanup.md`.
- Basalt releases: <https://github.com/jesdga95/basalt/releases>
- Model packs: <https://huggingface.co/jesdga/Qwen3.8-Flash-Next-Basalt>

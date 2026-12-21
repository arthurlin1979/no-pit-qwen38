# basalt 安裝 v9 版（AI 跟人類共讀版）

> 適用：**Basalt v0.10.0＋v9-basalt 模板＋ESP**（模板包在 `.basalt` pack 裡）。
> 狀態：**已實測／量產（2026-12-20～21，5094、5096：RTX 5090 32GB、186／188GB RAM）**——
> `Qwen3.8-FN-NVFP4-DQ8.basalt`（官方 pack patch strict-v9）＋ESP，`max-running=2`、512K context，服務 active、healthy。
> 成績：DQ8 最佳合併（原始單次＋失敗題重測）v0.1 簡單 **104/105**、v1.3 困難 **94/100**（原始單次 99/105、88/100）；DQ6_K 單次 102/105、90/100。
> 只換模板的人：直接跳到 [§3 patch](#3-下載模型-pack-並-patch-v9)；完整安裝從 §1 開始。

## 0. 先搞懂：basalt 的模板住在哪

basalt 沒有外掛模板入口：模板包在 `.basalt` 檔裡（`tokenizer/chat_template.jinja` 區段）。
換模板＝檔尾下一個 2 MiB 邊界附加新模板（v9 約 32KB）＋表頭追加一筆同名紀錄
（同名區段後者勝）＋`n_sections + 1`＋更新 `file_bytes`。
成本：改 64 KiB 表頭＋附加 32KB，秒級；123G 權重一個 bit 都不動。

拿 Strata 那套（覆寫外部檔）在這裡會靜默失效，退回內建模板不報錯——**只信 `/props`**。

## 1. 硬體與軟體需求

- **GPU**：NVIDIA Blackwell（SM120）。本隊用 RTX 5090 32GB；RTX PRO 6000 96GB 也可。
- **主機 RAM**：DQ8 用 `resident-experts` 把 experts 放系統 RAM，實測 RSS 約 **128～141GB**（186／188GB 機器）；建議至少 160GB 等級，並留 page cache 空間。
  - 對照：DQ6_K／Q5 載入較小，Q5 約 115～116GiB（RAM 約 89GiB）；DQ8 約 85.5GiB（RAM 約 59GiB）。
- **磁碟**：DQ8 原版 pack 132,367,747,589 bytes（約 123GiB）；patch 後 132,368,071,932 bytes；另留一份備份較安全。
- **OS／驅動**：Linux x86-64（glibc ≥ 2.38）、NVIDIA driver R580+、CUDA 13 cuBLAS；`uv`、Python 3.12–3.14（`uv sync` 會處理）。
- **引擎版本**：Basalt **v0.10.0**（commit `a4cfc94f79`）。

## 2. 安裝 Basalt v0.10.0 引擎

```bash
# 2a. 下載官方 Linux x64 release（GitHub: jesdga95/basalt）
curl -L -o /tmp/basalt-v0.10.0-linux-x64.tar.gz \
  https://github.com/jesdga95/basalt/releases/download/v0.10.0/basalt-v0.10.0-linux-x64.tar.gz
mkdir -p ~/basalt
tar -xzf /tmp/basalt-v0.10.0-linux-x64.tar.gz -C ~/basalt --strip-components=1

# 2b. Python 環境與檢查
cd ~/basalt
uv sync
bin/basalt --version    # 期望 v0.10.0
bin/basalt doctor       # 檢查 driver／GPU／cuBLAS／Python 套件
```

## 3. 下載模型 pack 並 patch v9

```bash
# 3a. 下載官方 NVFP4-DQ8 pack（約 123GiB；官方 HF: jesdga/Qwen3.8-Flash-Next-Basalt）
mkdir -p ~/basalt-downloads
uv tool run --from huggingface-hub hf download jesdga/Qwen3.8-Flash-Next-Basalt \
  Qwen3.8-FN-NVFP4-DQ8.basalt --local-dir ~/basalt-downloads
sha256sum ~/basalt-downloads/Qwen3.8-FN-NVFP4-DQ8.basalt
# 期望原始 sha256：c96e8f301df7156d0ee7cf6158dd210bbeec4ef8a80418a427826955d0e3fe69
# （原始大小 132,367,747,589 bytes；DQ6_K 為 131,682,300,939 bytes，可互換但本隊現行用 DQ8）

# 3b. 先停服務，否則 patch 會跟 serve 打架
systemctl --user stop basalt-8080.service 2>/dev/null || true
ss -ltn | grep :8080     # 有東西＝還在跑，先處理

# 3c. 用本 repo 的 v9 patch 腳本（預設吃 v9/chat_template.jinja）
python3 /path/to/no-pit-qwen38/v9/patch-basalt-template.py \
  --pack ~/basalt-downloads/Qwen3.8-FN-NVFP4-DQ8.basalt \
  --template /path/to/no-pit-qwen38/v9/chat_template.jinja
# 期望：PATCH_OK old=(off,size) new_off=... bytes=31996 total=132368071932
# 腳本會保留原始表頭備份：<pack>.hdr-bak、<pack>.size-bak（重跑不會覆蓋第一次備份）
```

- v9 模板檔 31,996 bytes，第一行浮水印是 `arthur-strict-v9`；腳本會檢查並警告。
- 換 pack（例如 DQ6_K↔DQ8）就要對新 pack 重 patch 一次，模板跟著 pack 走。

## 4. ESP control vector（選用，但本隊現行配置有開）

本隊用 Strata control 套件裡的 ESP（experimental speed projection）：

```bash
mkdir -p ~/basalt/esp
cp /path/to/strata-control/data/experimental-speed-projection/Qwen3.8-Flash-Next-experimental-speed-projection.gguf \
   ~/basalt/esp/
sha256sum ~/basalt/esp/Qwen3.8-Flash-Next-experimental-speed-projection.gguf
# 期望：ef0724c5b79297e481017be85769832bc26eb220c984ecba2b0e1b0c8426312b
```

- 檔案大小 483,520 bytes；可在 Strata control 0.1.85 的 `data/experimental-speed-projection/` 或本隊備份取得。
- 設定：`control-vector-scaled: "<絕對路徑>:1.0"`、`control-vector-layer-range: [4, 44]`、`cvec-mode: "project"`、`cvec-dir: "per-layer"`。

## 5. 設定 `~/basalt/basalt_config.json`

以下是 5094／5096 現行量產設定（把路徑與 alias 換成你的）：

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

- **`alias` 要對上 client 送出的模型名**（本隊 opencodex／LiteLLM 送 `qwen3.8-flash-next-unsloth-ud-q5_k_xl`），否則 404。
- `max-running: 2`＋`max-queue: 1`＋`queue-timeout: 60`：2 個執行槽＋1 個排隊，超過回 429、等超過 60 秒回 503。要常態 4 併發見 §7。
- `pool-workers: 8` 是 12 核 Ryzen 9 9900X 的設定；5096（6 核 7500F）目前靠 auto（實測 5）。**不要靠 auto 猜**，明寫你的值。
- `max-context: 524288` 搭配 `kv: int8`、`kv-resident: 32768`；每槽都保有完整 524K 上限。

## 6. systemd 使用者服務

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
# 若尚未開 linger（登出後仍常駐）：
# loginctl enable-linger arthur
```

- `CPUQuota=800%`＝8 個邏輯 CPU 的執行時間上限（100%＝1 個 CPU），對齊 `pool-workers: 8`；`CPUWeight=50` 讓其他工作（CI 等）在競爭時優先。
- 6 核機器可改 `pool-workers: 5`＋`CPUQuota=500%`（或 600%，但要確認沒有節流）。

## 7. 驗證（三缺一即沒裝好）

```bash
# 7a. 服務與載入
systemctl --user is-active basalt-8080.service
curl -s http://127.0.0.1:8080/health | python3 -m json.tool | head -n 20

# 7b. 模板真的吃到 v9（唯一真相）
curl -s http://127.0.0.1:8080/props | python3 -c "
import json,sys
t=json.load(sys.stdin)['chat_template']
print(len(t), 'froggeric' in t, 'arthur-strict-v9' in t)"
# 期望：31868 True True（模板檔 31,996 bytes；/props 回傳 31,868 字元）

# 7c. 版本、模型與語法約束
curl -s http://127.0.0.1:8080/v1/status | python3 -c "
import json,sys
d=json.load(sys.stdin)
print(d.get('model'), d.get('max_context'), d.get('cache_max_tokens'))
print(d.get('grammar'), d.get('constrained_decoding'))"

# 7d. CPU 限制與 worker 數
systemctl --user show basalt-8080.service -p CPUQuotaPerSecUSec -p CPUWeight
cat /sys/fs/cgroup/user.slice/user-$(id -u).slice/user@$(id -u).service/app.slice/basalt-8080.service/cpu.max 2>/dev/null || true
# 期望：cpu.max=800000 100000（8 核）；metrics 的 pool_workers=8

# 7e. 最小 smoke（把 alias 換成你的）
curl -s http://127.0.0.1:8080/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"qwen3.8-flash-next-unsloth-ud-q5_k_xl","messages":[{"role":"user","content":"Reply OK only."}],"max_tokens":16}'
```

- 版本字串 `False`＝還在吃舊模板：檢查 patch 指錯 pack、serve 沒重啟，或模板被退回內建。
- 看啟動 log 可確認 `slots N × up to 524288 ctx`、`expert_slots`、`kv ...`、`pool workers` 等行。

## 8. CPU 與並發調校（Basalt 0.10 重點）

### 8.1 CPU 執行序限制

- `pool-workers`（`basalt_config.json` → `engine.pool-workers`）：控制 expert pool 的 worker 數；本隊 9900X 設 **8**，7500F auto 為 5。明寫比 auto 可控。
- systemd `CPUQuota`／`CPUWeight`：`CPUQuota=800%` 上限 8 個邏輯 CPU、`CPUWeight=50` 降權。
- **實測教訓**：8 個 worker 配 `CPUQuota=600%` 會被嚴重節流（decode 掉到 37–44 tok/s、`throttled_usec` 快速累積）；改 800% 後恢復正常。worker 數與 quota 要對齊。

### 8.2 並發（5096 DQ8、`max-running=8` 測試機、3 輪中位數）

| 同時請求 | 文章題總吞吐（tok/s） | 倍數 | 文章題每請求 decode | 計數題總吞吐 | 計數題每請求 decode |
|---:|---:|---:|---:|---:|---:|
| 1 | 90.9 | 1.00× | 125.7 | 161.6 | 321.2 |
| 2 | 106.0 | 1.17× | 74.5 | 170.4 | 141.3 |
| 4 | 121.0 | 1.33× | 42.7 | 201.0 | 85.3 |
| 6 | 136.0 | 1.50× | 31.3 | 211.3 | 60.6 |
| 8 | 142.8 | 1.57× | 25.3 | 204.9 | 44.4 |

- **4 併發真實可用**：總吞吐比單發高 33%（文章題），每請求仍有 42.7 tok/s；每槽照樣 524K context。
- 2 併發幾乎無損（單發只慢 -5.9%／+0.4%）；4 併發單發慢 -13.2%／-11.3%；8 併發單發慢 -36.7%／-40.9%。
- 代價：KV VRAM 由 1.4GiB（1 槽）→2.7（2）→5.3（4）→10.5（8），expert cache 由 8,751 slots 降到 5,029 slots；8 併發計數題總吞吐已進入平台（6～8 併發差不多）。
- 建議：常態多人用可設 `max-running: 2`～`4`；`max-queue` 視 burst 調（目前 1、timeout 60 秒）。設定 4 槽但實際只送 1 條，單發會比 2 槽慢約 11～13%。

### 8.3 NVFP4-DQ8 vs Q5（同機 5096、1 槽、同 runner）

| 項目 | UD-Q5_K_XL | NVFP4-DQ8 |
|---|---:|---:|
| 原始單次 v0.1／105 | 102 | 99 |
| 原始單次 v1.3／100 | 90 | 88 |
| 最佳合併（原始＋失敗題重測）v0.1／v1.3 | **104／94** | **104／94** |
| 完整單次平均 decode（v0.1／v1.3） | 50.2／47.7 tok/s | **91.6／83.0 tok/s**（Q5 慢 42～45%） |
| SPD prefill 128K／192K | 19.77s／28.54s | **14.50s／21.56s**（Q5 慢 32～36%） |
| 載入大小 | 115.1～116.4GiB（RAM 約 89GiB） | 85.5GiB（RAM 約 59GiB） |

- 官方紙面 Q5 KLD 0.0255／top-1 94.82% 比 DQ8 KLD 0.0561／top-1 92.25% 更接近 BF16，但實際 100 題最佳合併同分，DQ8 又快非常多；本隊 5094／5096 現行都用 DQ8。

## 9. 舊版 server 端補丁（v0.6 時代；v0.10.0 不需要）

> 2026-12-20 在 Basalt **v0.10.0** 實測時**未貼**這兩個舊補丁：config 以 `alias` 對齊客戶端模型名即可，`response_format`／grammar 與工具呼叫由 v0.10.0 內建支援。以下僅供舊版 0.6.x 參考。

| 補丁 | 貼到哪 | 作用 |
|---|---|---|
| 自動 JSON | `serve/handler.py` | 沒工具、沒帶格式、題面要 JSON → 自動塞 `json_object` 語法約束；開關 `BASALT_AUTO_JSON=1` |
| 額外模型名 | `serve/service.py` | alias 與 `BASALT_EXTRA_NAMES` 對上客戶端送的名字，否則 404 |

## 10. 常見坑

1. patch 前沒停 serve，或 `pkill` 後 8080 還沒放掉 → 先 `ss -ltn | grep :8080` 確認空了。
2. `~/basalt/*.json` 會混到 `*.totals.json`，glob 要排除。
3. 換 pack 後 `alias` 沒對上客戶端送的名字 → 404；換 pack 也要重 patch v9。
4. `pool-workers` 沒明寫時 auto 依 CPU 猜（9900X 抓 11、7500F 抓 5）；要限 CPU 請明寫並搭配 systemd quota。
5. `CPUQuota=600%` 配 8 個 worker 會節流；8 worker 用 800%。
6. 模板退回內建時**不會報錯**，只看 `/props` 版本字串。
7. DQ8 的 experts 住主機 RAM，RSS 會到 128～141GB；不要跟其他吃 RAM 的服務硬擠。
8. `reasoning-budget-tokens: 4096` 是本隊現行值；太小會提早收尾，太大吃 token 預算。

## 11. 回滾

```bash
# 還原 pack 原始表頭與長度（patch 前的 .hdr-bak／.size-bak）
python3 - <<'PY'
P = '/home/arthur/basalt-downloads/Qwen3.8-FN-NVFP4-DQ8.basalt'
hdr = open(P + '.hdr-bak', 'rb').read()
size = int(open(P + '.size-bak').read())
with open(P, 'r+b') as f:
    f.seek(0); f.write(hdr); f.truncate(size)
print('REVERTED', size)
PY

# 設定與 systemd unit 回滾：還原備份後
systemctl --user daemon-reload
systemctl --user restart basalt-8080.service
```

## 12. 實測紀錄與參考

- 5094／5096：Basalt v0.10.0（`v0.10.0`）＋`Qwen3.8-FN-NVFP4-DQ8.basalt`（v9-basalt＋ESP，patched 132,368,071,932 bytes），`max-running=2`、`max-queue=1`、`queue-timeout=60`、512K、`pool-workers: 8`（5094）／auto 5（5096），5094 另套 `CPUQuota=800%`／`CPUWeight=50`。
- `/props`：模板 31,868 字元、`froggeric True`、`arthur-strict-v9 True`；兩台皆 active、NRestarts=0、雙槽 smoke OK。
- 完整測試報告在 `arhtur-opencode/reports/`：`2026-12-20-5096-basalt-dq6k-100test.md`、`2026-12-20-5096-basalt-dq8-100test.md`、`2026-12-20-5096-dq8-concurrency-kv-research.md`、`2026-12-20-5094-q5-switch-and-5094-5096-cleanup.md`。
- Basalt releases：<https://github.com/jesdga95/basalt/releases>
- 模型 packs：<https://huggingface.co/jesdga/Qwen3.8-Flash-Next-Basalt>

# 推薦設定（2026-12-03 現行，5094＋5060 實機抓回）

> 去識別化過：API key、絕對路徑已改成範例值，照自己機器改。
> 模板版本：pack 內 v8.1（`/props` 驗過 `arthur-strict-v8.1`）。

## basalt 5094（RTX 5090 32G，uncensored NVFP4-DQ6_K）

`basalt_5094.json`（vram-reserve 較寬裕，pool-workers 開滿）：

```json
{
  "version": 2,
  "models": [
    {
      "model": "<你的pack路徑>/Qwen3.8-FN-Uncensored-NVFP4-DQ6_K.basalt",
      "gpu": "0",
      "alias": "qwen3.8-flash-next-unsloth-ud-iq4_xs-v31",
      "kv": "int8",
      "max-context": 262144,
      "parallel": 1,
      "spec": 7,
      "reasoning-effort": "low",
      "reasoning-budget-tokens": 2048,
      "mmap-experts": true,
      "resident-experts": true,
      "prefill": "auto",
      "vram-reserve-mib": 700,
      "ple-io": "direct",
      "pool-workers": 15,
      "fit-max-tokens": true,
      "conversation-cache-mib": 2048,
      "vision": "dynamic"
    }
  ],
  "engine": {
    "resident-experts": true
  },
  "server": {
    "port": 8080,
    "host": "0.0.0.0"
  }
}
```

systemd（`basalt-8080.service`，開機自啟；注意 5094 決議開機只起 basalt，
strata 不再自啟）：

```ini
ExecStart=<venv>/python -m serve.server --engine-bin <basalt>/bin/basalt \
  --config /home/arthur/basalt/basalt_5094.json --api-key <你的key> --fit-max-tokens
Environment=BASALT_AUTO_JSON=1
Environment=BASALT_EXTRA_NAMES=5094-qwen3.8
```

`BASALT_AUTO_JSON=1` 是伺服器自動 JSON（§5 補丁）；沒它，題面要 JSON
但請求沒帶格式時不會自動約束。`BASALT_EXTRA_NAMES` 讓不同客戶端送的
不同模型名都能通（否則 404），客戶端零改動。

實測佔用：VRAM 29.0 GiB（dense 13.8＋專家＋KV 4.0）、RAM 專家 39.4 GiB。

## basalt 5060（RTX 5060 Ti 16G，uncensored NVFP4-DQ6_K）

`basalt_5060_unc.json`（16G 卡專用：vram-reserve 收到 300，另加
`kv-resident` 鎖 KV 常駐，spec 6）：

```json
{
  "version": 2,
  "models": [
    {
      "model": "<你的pack路徑>/Qwen3.8-FN-Uncensored-NVFP4-DQ6_K.basalt",
      "gpu": "0",
      "kv": "int8",
      "max-context": 262144,
      "parallel": 1,
      "spec": 6,
      "reasoning-effort": "low",
      "reasoning-budget-tokens": 2048,
      "mmap-experts": true,
      "resident-experts": true,
      "prefill": "auto",
      "vram-reserve-mib": 300,
      "alias": "5060-qwen3.8",
      "fit-max-tokens": true,
      "vision": "dynamic",
      "kv-resident": 32768,
      "conversation-cache-mib": 2048
    }
  ],
  "engine": {
    "resident-experts": true
  },
  "server": {
    "port": 8080,
    "host": "0.0.0.0"
  }
}
```

systemd 同 5094 形狀，`BASALT_EXTRA_NAMES=5060-qwen3.8`。

注意：單卡 16G 跑 NVFP4 的前提是整張卡淨空（Strata 佔 15G 時三次全敗，
停服後一次就過）。

## Strata（5094 回滾／對照用，現已停用）

`strata-udiq4xs.service`（unit 殼還在，config 本體已清；回滾時需重建
config）。關鍵只有三行：

```ini
ExecStart=<venv>/python serve/server.py --engine strata \
  --config <你的strata json> --port 8080
Environment=STRATA_PF_FUSED_Q50=1
Environment=STRATA_PF_F16=1
```

沒有 `STRATA_PF_FUSED_Q50=1`，Q5_0 down 層 prefill 慢一半。
這是 serve 側環境變數，不是模板的事，但 v8 的 114／house 分數都是
在這 flag 開啟下測得的——照抄設定時別漏。

## Pennyroyal（5092，SGLang v3.1.7，uncensored NVFP4）

5092 是艦隊的併發主力（`MAX_RUNNING_REQUESTS=4`＋batching 吃 burst），
跟 basalt 拼單發延遲是不同分工。模板三件套缺一件就靜默吃不到：

```bash
# 1. 模板檔放 host 模板目錄（先備份舊版）
cp ./v8/chat_template.jinja /home/arthur/pennyroyal/templates/froggeric-v22.5-arthur-strict-v8.jinja
# 2. 指針檔換路徑＋換 SHA（有校驗，錯了 serve 直接拒啟；先備份 chat-template.sh）
#    chat-template.sh 內容形狀：
#    CHAT_TEMPLATE=.../templates/froggeric-v22.5-arthur-strict-v8.jinja
#    SHA 改成新檔的 sha256sum
# 3. compose 加一條 bind（對照既有 v6／v6.2 的寫法）：
#      - type: bind
#        source: ${PENNYROYAL_TEMPLATE_HOST:-/home/arthur/pennyroyal/templates}/froggeric-v22.5-arthur-strict-v8.jinja
#        target: /opt/pennyroyal/configs/pennyroyal/templates/froggeric-v22.5-arthur-strict-v8.jinja
# 4. 重建＋驗（SGLang 載入約數分鐘）：
docker compose -f /home/arthur/pennyroyal/docker/pennyroyal/compose.yaml up -d
```

關鍵啟動參數（`serve-flash-next-frspec.sh.v317-16k`，已驗）：

| 參數 | 值 | 說明 |
|---|---|---|
| 模型 | `/models/uncensored-modelopt-nvfp4`（draft `/models/incoai-…-DFlash2`） | 去審查 NVFP4 |
| context | 524288 | YaRN 外推（rope factor 2.0，見 TARGET_OVERRIDES） |
| compute／KV | bfloat16／fp8_e4m3 | 5092 pennyroyal 配方，勿照抄到 32G 卡 |
| page／併發 | 64／4 | burst 主力就靠這 4 槽 |
| 模板 | `--chat-template` 顯式指定 | 0.5.x 會忽略模型目錄內模板，不指定＝沒吃到 |

注意：上游不支援 32G 卡，硬跑 stock sglang 等於重調一整套。524K 也裝不進
32G（basalt 檔 262144 是算術，不是保守）。

### 5092 磁碟佈局：NVMe 跑正線，HDD 做備份

| 位置 | 內容 | 大小 | 角色 |
|---|---|---|---|
| `/home/arthur/sglang-models/uncensored-modelopt-nvfp4`（NVMe 1.8T） | 正線模型（126G） | 126G | 生產，SGLang 直接讀 |
| `/storage/llm/basalt-packs/packs/`（HDD 17T） | basalt pack 兩顆（未審查＋已審查 NVFP4-DQ6_K，各 123G）＋patch 備份（`.hdr-bak`／`.size-bak`） | 246G | 分發源＋回滾（5090／5094／5060 從這裡拉） |
| `/storage/llm/5092/pennyroyal/` | configs／image／models／reports／units | 126G | pennyroyal 完整備份 |
| `/storage/llm/5092/strata/` | config／models／packs／RESTORE.md | 386G | Strata 退役封存（含回滾文件） |
| `/storage/llm/5060/` | configs／models／packs／reports／runtime／units＋封存 tar | 250G | 5060 整機備份 |

一句話：NVMe 只放正在跑的那一份，HDD（17T，用 2.6T）是全艦備份庫。
換 pack、回滾、重裝都從 `/storage/llm/` 拿，不用重新下載。

## oMLX（Mac Studio 本機保底；現況：oQ5e 跑原廠模板）

先誠實講現況：Mac 上 `Qwen3.8-Flash-Next-Uncensored-oQ5e-mtp` 那顆，
`chat_template.jinja` 經查是原廠模板（9KB，無 `SERIAL RULE`、無版號浮水印），
不是我們的 v8。要上 v8，覆寫模型目錄那份即生效（per-request 讀模板，
不用重啟，當初 v6.2→v8 已驗過這條路）。

oMLX server 關鍵設定（`~/.omlx/settings.json`，現行）：

| 項 | 值 | 說明 |
|---|---|---|
| port | 8000，常駐 | 本機保底（斷網、零搶卡），不是智力擔當 |
| max_context_window | 262144 | 跟艦隊對齊 |
| max_concurrent_requests | 4 | 跟 5092 同級 |
| memory_guard | aggressive（soft 0.85／hard 0.95） | Mac 記憶體守衛，別關 |
| hot／ssd cache | 160G／180G | SSD 快取上限 |

Mac 的價值＝本機保底，不是跑分：89 題 oQ5e 80 分 vs basalt unc 85–87，
decode 也只有人家零頭。不斷網、零搶卡才是它存在的理由。

## 版本對照（抓回當下）

| 機器 | 引擎 | pack | context | spec | alias |
|---|---|---|---|---|---|
| 5094 | basalt 0.6.0 | Uncensored NVFP4-DQ6_K（123G，含 v8.1 模板） | 262144 | 7 | 舊 id＋`5094-qwen3.8` |
| 5060 | basalt 0.6.0 | 同上 | 262144 | 6 | `5060-qwen3.8` |
| 5092 | Pennyroyal（SGLang v3.1.7） | uncensored-modelopt-nvfp4（FR-Spec） | 524288 | —（併發 4） | `pennyroyal` |
| Mac | oMLX | Uncensored-oQ5e-mtp（原廠模板，v8 待裝） | 262144 | —（併發 4） | 本機保底 |

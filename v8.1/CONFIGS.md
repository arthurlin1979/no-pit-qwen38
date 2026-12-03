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

## 版本對照（抓回當下）

| 機器 | 引擎 | pack | context | spec | alias |
|---|---|---|---|---|---|
| 5094 | basalt 0.6.0 | Uncensored NVFP4-DQ6_K（123G，含 v8.1 模板） | 262144 | 7 | 舊 id＋`5094-qwen3.8` |
| 5060 | basalt 0.6.0 | 同上 | 262144 | 6 | `5060-qwen3.8` |

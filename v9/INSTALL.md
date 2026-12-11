# v9 安裝（AI 跟人類共讀版）

> 適用：v9 模板裝到四種引擎。先看懂你的引擎吃哪個入口，拿錯做法會靜默失效。
> 狀態：Strata 已驗（5090／5094／5060）；oMLX 程序已確認、重啟驗證中；
> LM Studio 檔案已就位（待下次載入生效）；basalt 為推測（fleet 已無 basalt 可測）。

## 0. 先搞懂：同一個模板，四種入口

| 引擎 | 模板住哪 | 怎麼換 | 換完要做什麼 |
|---|---|---|---|
| Strata | pack 內 `tokenizer/chat_template.jinja`（外部檔） | 覆寫檔案 | 重啟服務（`--stop` 再起；`--restart` 在 choices 相同時是 no-op） |
| basalt（完整手順見 `INSTALL-basalt.md`，未實測） | 包在 `.basalt` 檔裡（`tokenizer/chat_template.jinja` 區段） | 改 pack 本體（檔尾附加同名區段＋改表頭，見 v8.1/INSTALL-basalt.md，同手順換 v9 模板） | 重啟；用 `/props` 驗（退回內建模板不報錯） |
| LM Studio | 模型目錄的 `chat_template.jinja`（外部檔） | 覆寫檔案 | 下次載入模型生效（閒置中換＝零風險） |
| oMLX | `tokenizer_config.json` 內嵌的 `chat_template` 鍵（**不是**模型目錄那個獨立 `.jinja`，那只是擺設） | 備份 json → 改 `chat_template` 鍵的值 → 存檔 | 重啟 oMLX（`omlx-cli restart`；模型隨叫隨載） |

## 1. Strata（已驗：5090／5094／5060，UD-Q4_K_XL）

```bash
cd ~/Strata-data/packs/unsloth-ud-q4_k_xl/tokenizer
cp chat_template.jinja chat_template.jinja.bak-pre-v9   # 先備份（已有 bak 就跳過）
cp /path/to/no-pit-qwen38/v9/chat_template.jinja chat_template.jinja
head -1 chat_template.jinja   # 必須是 strict-v9，否則停手
# 重啟（三旗＋key 隔離；parallel／gpu 按機器加：5090/5094 不加 --gpu，5060 加 --gpu 0 --parallel 1）
strata launch --stop --preset qwen38-udq4
env -u STRATA_API_KEY STRATA_UNDECLARED_TOOL_CALLS=call STRATA_PF_FUSED_Q50=1 STRATA_PF_F16=1 \
  strata launch --preset qwen38-udq4 --access lan --no-api-key --parallel 2 --yes --no-tui
```

驗收（三缺一即沒裝上）：
1. `head -1` 浮水印 `strict-v9`。
2. daemon 環境有 `STRATA_UNDECLARED_TOOL_CALLS=call`（`tr '\0' '\n' < /proc/$PID/environ | grep STRATA`）。
3. 打一題佔位符探針（`{"answer": B}` 題）：回 `{"answer": true}` 才算數；
   或跑 100 v1.2 tools 子集（12 題，5094 v9 實測 8/12，對照裸奔 0/12）。

附帶設定（與模板同批上，否則 prefill 慢一半／工具斷頭）：
- `STRATA_UNDECLARED_TOOL_CALLS=call`（不開的話，未宣告工具名會被當普通文字，agent 直接斷頭）。
- `STRATA_PF_FUSED_Q50=1`＋`STRATA_PF_F16=1`（UD-Q4 必開；開機自啟 unit 也要加，見 fleet 報告）。
- run config 手加頂層鍵會被 launch 重寫吃掉：環境變數一律走父行程 env 或 systemd unit，不寫 json。

## 2. basalt（推測，未實測；fleet 已退役，留給還有 basalt 的人）

照 v8.1/INSTALL-basalt.md 的手順，只是模板換成 `v9/chat_template.jinja`：
pack 檔尾附加同名區段＋改表頭（秒級，權重不動）→ 重啟 → `/props` 驗模板雜湊。
注意：Strata 那套「覆寫外部檔」在這裡靜默失效；`--tokenizer` 只給 mock engine 用。

## 3. LM Studio（檔案已就位，待下次載入；27B 兩顆：bartowski 原 v8、JonathanColetti 原 v6.2）

```bash
cd ~/.lmstudio/models/<org>/<Qwen3.8-27B-GGUF>
cp chat_template.jinja chat_template.jinja.bak-pre-v9
cp /path/to/no-pit-qwen38/v9/chat_template.jinja chat_template.jinja
head -1 chat_template.jinja   # strict-v9
```

- 下次在 LM Studio 載入模型即生效；閒置中換檔零風險。
- 27B 與 Flash-Next 同屬 Qwen 工具呼叫格式（`<tool_call><function=>` XML），v9 通吃；
  27B 專屬驗證尚未跑（待補）。

## 4. oMLX（程序已確認；Mac Studio，mac-qwen3.8＝Uncensored-oQ5e-mtp）

```bash
python3 - <<'EOF'
import json, shutil
p = ~/.omlx/models/mlx-community/Qwen3.8-Flash-Next-Uncensored-oQ5e-mtp/tokenizer_config.json
shutil.copy(p, p + '.bak-pre-v9')
d = json.load(open(p))
d['chat_template'] = open('/path/to/no-pit-qwen38/v9/chat_template.jinja', encoding='utf-8').read()
json.dump(d, open(p, 'w'), indent=2)
EOF
/Applications/oMLX.app/Contents/MacOS/omlx-cli restart   # 模型隨叫隨載；slow lane 暫靠 5060
```

- 關鍵坑：絕對不要只換模型目錄的獨立 `.jinja`——oMLX 不讀它，換了靜默無效（已實測：換完照抄 `{"answer": B}`）。
- 驗收：同上佔位符探針回 `{"answer": true}`。

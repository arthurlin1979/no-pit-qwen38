# v9 安裝（AI 跟人類共讀版）

> 適用：v9 模板裝到五種引擎。先看懂你的引擎吃哪個入口，拿錯做法會靜默失效。
> 狀態：Strata 已驗（5090／5060）；oMLX 已驗（重啟＋探針）；
> LM Studio 檔案已就位（待下次載入生效）；Pennyroyal／SGLang 已驗（5092 ，同容器內容替換＋重啟）；
> basalt 已於 2026-12-20／21 在 5094、5096 量產（Basalt v0.10.0＋NVFP4-DQ8＋v9-basalt＋ESP，2 槽）：最佳合併 v0.1 104/105、v1.3 94/100；完整安裝（引擎、pack、ESP、systemd、CPU／並發調校）見 `INSTALL-basalt.md`。
> 四／五種入口總表：

## 0. 先搞懂：同一個模板，四種入口

| 引擎 | 模板住哪 | 怎麼換 | 換完要做什麼 |
|---|---|---|---|
| Strata | pack 內 `tokenizer/chat_template.jinja`（外部檔） | 覆寫檔案 | 重啟服務（`--stop` 再起；`--restart` 在 choices 相同時是 no-op） |
| basalt（完整手順見 `INSTALL-basalt.md`，2026-12-20 已實測） | 包在 `.basalt` 檔裡（`tokenizer/chat_template.jinja` 區段） | 改 pack 本體（檔尾附加同名區段＋改表頭，用 `v9/patch-basalt-template.py`，見 `INSTALL-basalt.md`） | 重啟；用 `/props` 驗（退回內建模板不報錯） |
| LM Studio | 模型目錄的 `chat_template.jinja`（外部檔） | 覆寫檔案 | 下次載入模型生效（閒置中換＝零風險） |
| oMLX | `tokenizer_config.json` 內嵌的 `chat_template` 鍵（**不是**模型目錄那個獨立 `.jinja`，那只是擺設） | 備份 json → 改 `chat_template` 鍵的值 → 存檔 | 重啟 oMLX（模型隨叫隨載；HTOL 探針驗） |
| Pennyroyal（SGLang／Docker，5092 已驗） | 容器內路徑（三個 bind 掛載的 host 檔），入口是 `chat-template.sh` 指針＋SHA 校驗 | 同容器內容替換 → 重啟同容器（`docker restart`，禁 compose——compose 檔是舊代 image，會降級＋搶端口） | 指針 SHA 對上＋HTOL 探針 `{"answer": true}` |

## 1. Strata（已驗：5090／5060，UD-Q4_K_XL；5094 已改跑 Basalt）

```bash
cd ~/Strata-data/packs/unsloth-ud-q4_k_xl/tokenizer
cp chat_template.jinja chat_template.jinja.bak-pre-v9   # 先備份（已有 bak 就跳過）
cp /path/to/no-pit-qwen38/v9/chat_template.jinja chat_template.jinja
head -1 chat_template.jinja   # 必須是 strict-v9，否則停手
# 重啟（三旗＋key 隔離；parallel／gpu 按機器加：5090 不加 --gpu，5060 加 --gpu 0 --parallel 1）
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

## 2. basalt（2026-12-20／21 已實測：5094、5096 Basalt v0.10.0＋NVFP4-DQ8）

完整安裝、ESP、systemd、CPU 限制與並發調校見 **`INSTALL-basalt.md`**。最快路徑：

```bash
python3 v9/patch-basalt-template.py --pack <pack.basalt> --template v9/chat_template.jinja
```

pack 檔尾附加同名區段＋改表頭（秒級，權重不動）→ 重啟 → `/props` 驗 `arthur-strict-v9`（31,868 字元）。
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

## 4. oMLX（已驗；Mac Studio，mac-qwen3.8＝Uncensored-oQ5e-mtp）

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
- 驗收：同上佔位符探針回 `{"answer": true}`（已驗）。

## 5. Pennyroyal（SGLang／Docker；5092 已驗，pennyroyal-v321-tuned）

三件套（缺一件拒啟，或靜默吃錯模板）：
1. 模板本體：host `~/pennyroyal/templates/froggeric-v22.5-arthur-strict-v9.jinja`
  （= 本 repo v9 原樣；水印 `strict-v9`）。
2. 指針 `~/pennyroyal/templates/chat-template.sh`：`CHAT_TEMPLATE` 路徑＋
   硬編碼 SHA 二者都要對上新檔（錯一位 serve 直接拒啟——這是守門員不是 bug）。
   容器內解出來的路徑是 `/opt/pennyroyal/configs/pennyroyal/templates/...`
   （`templates/...` 疊字是故意的：host 在 `templates/` 下，容器內還要再進一層）。
3. compose 掛載：host 檔 bind 進容器同名路徑（對照既有 v6／v6.2／v8 三條寫第四條；
   `read_only`＋`create_host_path: false` 照抄）。

關鍵抉擇（2026-12-12 實測血淚）：
- 手工建的容器（像本站這顆，`docker run --name`、image v3.2.1）**不要**走
  `docker compose up`：compose 檔還是舊代（image 預設 v3.1.7，會降級；
  serve 腳本也不同代），而且新容器名會跟舊容器搶 `:8082`。
- 正確做法：同容器原地處理——新模板內容直接蓋掉已掛載的舊模板路徑
  （原檔先 `.bak-real-v*`；內容 SHA 照算照填進指針），然後
  `docker restart <name>` 同一顆（掛載不變、image 不變，唯一的變因是模板位元組）。
  檔名會說謊（v8 路徑裝 v9 內容），以指針註解＋水印為準；回滾＝還原兩檔＋重啟。
- 只有「容器本來就是 compose 建的」才走 compose 重建。

驗收：重啟後 `{"answer": B}` 探針回 `{"answer": true}` 即吃到；
SGLang 載入約數分鐘，期間 fast lane 暫靠 5090＋5094。

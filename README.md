# 不踩坑-qwen3.8

[English](./README.en.md) | 中文版

![鎮站之鳥](assets/pet.jpg)

> 🆕 現行版本：Strata 請用 **v9**（5090／5060 已上，100 v1.2 全量 **88/100**）；
> basalt 也請用 **v9**（**5094／5096 現行**：Basalt v0.10.0＋NVFP4-DQ8＋v9-basalt＋ESP，最佳合併簡單 v0.1 **104/105**、困難 v1.3 **94/100**；DQ6_K 單次 102/105、90/100；模板包在 `.basalt` pack）。
> 歷史版本：v8.1／v8／v7 保留，見下表；詳見 [v9 版自述](./v9/RELEASE.md) 與 [basalt 安裝手冊](./v9/INSTALL-basalt.md)（完整安裝＋CPU／並發調校）。

本專案用於改善 Qwen3.8 系列模型的輸出模板（chat template）。Qwen3.8
模型能力優秀，但格式遵循（format following）不穩定：量化（quantization）
程度越小，工具呼叫（tool call）格式錯誤越頻繁，常伴隨異常字元與對話
異常中斷。本專案透過客製輸出模板修正上述問題。

適用範圍：所有支援 Jinja 模板的推理引擎（Strata / basalt / LM Studio /
llama.cpp / vLLM / SGLang / oMLX）。其中 Strata、basalt 為本專案主力驗證平台
（Strata 與 basalt 皆用 v9，規則相同、包裝不同：Strata 覆寫 tokenizer，basalt 包進 `.basalt` pack）。

## 上游出處（upstream）

* 基底模板：[froggeric/Qwen-Fixed-Chat-Templates](https://huggingface.co/froggeric/Qwen-Fixed-Chat-Templates)（v22.5，`855bffc`，Apache-2.0，原作者 Frédéric Guigand）
* 原始模型模板：[Qwen/Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B)（阿里 Qwen 團隊）
* 本專案為獨立衍生作品，非 GitHub fork；授權鏈見 [NOTICE](./NOTICE)。

## 版本說明

| 版本 | 適用對象 | 內容概要 | 位置 |
|---|---|---|---|
| v6 | NVFP4 等格式遵循良好的模型 | 繁體中文規則＋單發限制（SERIAL RULE）＋輸出契約（output-contract） | `v6/` |
| v6.2 | 小量化＋破解（uncensored）模型（預設建議版本） | v6＋空思考清理＋未閉合思考自動斷句＋動用工具前關閉思考 | `v6.2/` |
| v6.2-alt | 實驗參考用 | v6.2＋7 項尚未證實效益的附加項；效果因人而異，請自行驗證 | `v6.2-alt/` |
| v7 | 需 JSON 輸出紀律的 Qwen3.8-Next-Flash | v6.2＋條件式輸出契約（conditional output contract，僅 JSON 任務觸發） | `v7/` |
| v8 | v7＋觸發死角＋程式碼題＋空參數禁令（需 Strata ≥0.2.13.1／engine ≥0.1.59.1；為 UD-IQ4_XS-v31 rev d9620119 處理，亦吃 IQ3_S） | v7＋JSON 骨架／中文句式觸發＋有工具後半段契約＋CODE 契約＋必填禁空字串 | `v8/` |
| v8.1 | basalt 舊版（歷史；現行 basalt 請用 v9-basalt；規則與 v8 一字相同，只差包裝：模板包進 `.basalt` pack） | v8 本體＋basalt 安裝章節（`INSTALL-basalt.md` 中英版，AI＋人類共讀） | `v8.1/` |
| v9-basalt | basalt 專用（**2026-12-20 已實測，5094／5096 量產**：Basalt v0.10.0＋NVFP4-DQ8（最佳合併簡單 104/105、困難 94/100；原始單次 99/105、88/100）／NVFP4-DQ6_K（單次 102/105、90/100）；規則與 v9 一字相同） | 完整安裝：引擎 v0.10.0→pack→v9 patch→ESP→config→systemd→驗證，含 CPU 限制與 4 併發調校（`INSTALL-basalt.md` 中英版＋`v9/patch-basalt-template.py`） | `v9/` |
| v9 | v8＋工具流程紀律＋保真規則（Strata 與 basalt 現行預設；UD-Q4_K_XL／NVFP4-DQ6_K／NVFP4-DQ8 在 5090／5094／5060／5096 驗證） | v8＋tool-flow discipline／fidelity rules／參數保真＋首需優先／verbatim 觸發／骨架佔位符 | `v9/` |

## 實測範圍

本專案對齊目標為 Qwen3.8-Next-Flash；另以 Qwen3.6-35B 作大參數對照。

| 硬體 | 模型 | 量化 | 推理引擎 |
|---|---|---|---|
| RTX PRO 6000 | Qwen3.8-Next-Flash uncensored-modelopt | NVFP4（去審查版，uncensored） | SGLang v3.0.1 |
| RTX 5090（5090） | Qwen3.8-Next-Flash | UD-Q4_K_XL（Strata v9，100 v1.2 全量 88／100） | Strata |
| RTX 5090（5094／5096，現行） | Qwen3.8-Next-Flash | NVFP4-DQ8（Basalt v0.10.0，v9-basalt＋ESP；最佳合併簡單 v0.1 104／105、困難 v1.3 94／100；原始單次 99／105、88／100） | Basalt |
| RTX 5060 Ti 16G | Qwen3.8-Next-Flash | UD-Q4_K_XL（Strata v9，100 v1.2 全量 88／100；單卡＋RAM spill） | Strata |
| RTX 5090（5096，對照） | Qwen3.8-Next-Flash | NVFP4-DQ6_K（Basalt v0.10.0，v9-basalt＋ESP；單次簡單 v0.1 102／105、困難 v1.3 90／100） | Basalt |
| Mac Studio（oMLX） | Qwen3.8-Flash-Next Uncensored-oQ5e | oQ5（v9 已上，HTOL-005 驗過） | oMLX |
| Mac Studio（LM Studio） | Qwen3.8-27B（含 JonathanColetti 去審查版，uncensored） | Q6_K／IQ4_XS（v9 已就位，待載入生效） | LM Studio |
| Mac Studio（oMLX） | Jundot OQ4-mtp（歷史配置） | OQ4 | oMLX |
| Mac Studio（LM Studio，對照組） | Qwen3.6-35B | Q6_K | LM Studio |

## 實測成績（測試 harness：100 v1.2／v0.1，temp 1.0、seed 42；pass@1 為快照，發布口徑 pass@3）

| 卷 | 裸奔（無合約） | v9 | 差值 |
|---|---|---|---|
| v0.1 經典卷（105） | 74（60+10+4，5060） | **101**（86+10+5，5060） | +27（ability 60→86） |
| 100 v1.2（100） | 64（51+9+4，5060） | **88**（74+9+5，5094；5060 同分） | +24（ability 51→74） |

搬回的是格式分（28 題 JSON 圍欄）＋工具打轉（20 個 turn-limit／miscall）。
殘留：語義錯（看圖／純算）、code 功能錯（模型智力，模板外）；
零星翻轉（同 seed 跨跑：HTOL-005 單題 3/3、全跑 0/2）屬引擎骰子。
子集：5090 v8（Q033–Q042）10/10；5094 v9 tools 12 題 8/12→v9.1 同子集 10/12。
歷史：114 子集 v7 6/7→v8 7/7（EXT-036、EXT-044 翻紅）；
basalt（NVFP4-DQ6_K，89 題）：裸考 59 → 模板 85 → 自動JSON 87（追平 Strata）。

### Basalt v0.10.0＋NVFP4-DQ6_K（5096，v9-basalt＋ESP；2026-12-20，pass@1 單次）

| 卷 | 分數 | ability | code | speed |
|---|---:|---:|---:|---:|
| v0.1 經典卷（105） | **102/105** | 87/89 | 10/11 | 5/5 |
| v1.3 困難卷（100） | **90/100** | 74/84 | 11/11 | 5/5 |

- 工具 37/39（TOL-012、HTOL-010 unexpected-tool）；視覺 3/6（HIMG-009、IMG-006、R9I-01 語義錯）；其餘語義／格式錯 5 題。
- 速度：decode 中位 98.8（v0.1）／82.7（v1.3）tok/s；SPD prefill 32K 5,606–6,174、128K–192K 約 8.1k tok/s（5/5 PASS）。

### Basalt v0.10.0＋NVFP4-DQ8（5096，v9-basalt＋ESP；2026-12-20，最佳合併＝原始單次＋失敗題重測）

| 卷 | 最佳合併分數 | 原始單次 | ability | code | speed |
|---|---:|---:|---:|---:|---:|
| v0.1 經典卷（105） | **104/105** | 99/105 | 89/89 | 10/11 | 5/5 |
| v1.3 困難卷（100） | **94/100** | 88/100 | 78/84 | 11/11 | 5/5 |

- 原始單次失敗 18 列各重測 1 次：11 列轉 PASS、7 列仍 FAIL；最佳合併只掛 v0.1 `EXT-048`（code）與 v1.3 六題（HIMG-009、HOPS-004、HMATH-010、HDF-002、HDF-008、HFMT-011）。工具 39/39、視覺 5/6。
- 速度（原始完整單次）：ability weighted 106.2／97.5 tok/s、中位 101.4／79.7 tok/s；SPD prefill 32K 6.1–6.7k、128K–192K 約 8.9–9.0k tok/s（重測後兩卷 speed 5/5）。
- 同機對照：DQ6_K 原始單次 102/105、90/100；DQ8 最佳合併高 2／4 題，但原始單次低 2–3 題（DQ6_K 未重測，口徑不同）；DQ8 decode 略慢、SPD prefill 約快 10–11%。
- 同機對照 Q5（5096，1 槽，同 runner）：原始單次 v0.1 102 vs 99、v1.3 90 vs 88；最佳合併 Q5 與 DQ8 同為 **104／94**；完整單次平均 decode Q5 50.2／47.7 tok/s vs DQ8 91.6／83.0 tok/s（Q5 慢 42～45%）；Q5 載入 115–116GiB／RAM 約 89GiB，DQ8 85.5GiB／RAM 約 59GiB。

### 速度（server 端實測）

| 配置 | prefill | 解碼 | TTFT 短問 |
|---|---|---|---|
| 5060 單 16G（RAM spill） | ~1200 tok/s（32K 29 秒→192K 163 秒，線性） | 39–46 tok/s（思考與正文同速） | 0.9 秒 |
| 5090 單 32G（與 lane 流量共用，供參考） | 1437 tok/s（3.5K 小 prompt） | 26–66 tok/s（看併發） | server 端約 1–2 秒（併發打滿會排隊，曾排 60 秒） |
| basalt 時代同卡（5060） | — | — | 14 秒（KV 被壓爆） |
| Basalt 5096（NVFP4-DQ6_K＋v9＋ESP，2026-12-20） | 5.6–6.2k（32K）→8.1k（128K–192K）tok/s | 中位 98.8／82.7 tok/s | — |
| Basalt 5096（NVFP4-DQ8＋v9＋ESP，2026-12-20） | 6.1–6.7k（32K）→8.9–9.0k（128K–192K）tok/s | 中位 101.4／79.7 tok/s | — |

### Basalt v0.10.0 安裝、CPU 限制與並發（5094／5096 現行）

- 完整安裝手順：引擎 v0.10.0 → 下載 pack → v9 patch → ESP → config → systemd → 驗證，見 [`v9/INSTALL-basalt.md`](./v9/INSTALL-basalt.md)（英文 [`INSTALL-basalt.en.md`](./v9/INSTALL-basalt.en.md)）；v9 patch 腳本 [`v9/patch-basalt-template.py`](./v9/patch-basalt-template.py)。
- 現行配置：Basalt v0.10.0＋`Qwen3.8-FN-NVFP4-DQ8.basalt`（v9-basalt＋ESP），`max-running=2`、`max-queue=1`、`queue-timeout=60`、512K context；ESP cvec layers 4–44（project、per-layer）。
- CPU 限制：`engine.pool-workers: 8`＋systemd `CPUQuota=800%`、`CPUWeight=50`；8 worker 配 600% 會被節流（5094 實測 decode 掉到 37–44 tok/s），worker 數與 quota 要對齊。
- 並發（5096 DQ8，`max-running=8` 測試機，3 輪中位數，文章題）：1／2／4／6／8 併發總吞吐 90.9／106.0（1.17×）／121.0（1.33×）／136.0（1.50×）／142.8（1.57×）tok/s；每請求 decode 125.7／74.5／42.7／31.3／25.3 tok/s；4 併發可用、每槽維持 524K context。
- 單發 × 設定槽數：`max-running=2` 幾乎無損（-5.9%／+0.4%）；4 槽單發慢 11–13%；8 槽慢 37–41%（expert cache 被 KV 排擠）。

## 修改內容（僅列本專案的變更）

基底為 `froggeric/Qwen-Fixed-Chat-Templates` v22.5（459 行，Apache-2.0，
原作者 Frédéric Guigand）。v6 相對於上游僅 7 個差異塊（hunk），其餘逐字
相同，完整差異見 `v6/v6_vs_upstream.diff`。模板第一行版本字串為浮水印
（watermark），因模型更新可能覆寫客製模板，載入前請核對。

* 單發限制（SERIAL RULE）：每輪僅允許一個工具呼叫（tool call）區塊。
  實測：上游原版單輪發出 2 個呼叫，v6 僅發出 1 個，可避免小模型併發
  呼叫導致的格式損毀。
* 繁體中文規則（Traditional-Chinese rule）：中文輸出統一採用繁體中文
  （台灣慣例）。原規則置於服務層但觸發條件錯誤而從未生效，移入模板後
  所有客戶端均適用。
* 輸出契約（output-contract）：請求 raw JSON／純原始碼時，僅輸出請求的
  內容，不附加 Markdown 標記與說明文字。
* v6.2 新增三項：歷史紀錄中省略空的思考（think）包裝、未閉合思考遇
  工具呼叫時自動斷句、動用工具前必須關閉思考區塊。
* v7 新增一項：條件式輸出契約（conditional output contract）。最後一則
  使用者訊息含 `json` 且無工具呼叫時，於 system 尾端附加 7 條 JSON 輸出
  規則；工具題與普通對話不受影響。
* v8 新增三項：觸發範圍擴為全部使用者訊息；觸發訊號加 JSON 骨架、
  中文句式（只輸出／僅輸出／僅包含／只回傳／僅回傳／輸出以下／回傳以下）；
  有工具對話在已有 tool 結果後半段也上契約（首輪不動）。另加 CODE 契約
  （程式碼題）與必填參數禁空字串。工具題與普通對話保護照舊。
* v9 新增三組：工具流程紀律（開工前列清單、不重打完工 call、收齊 N 件才交卷、
  卡住停報）；保真規則（識別字一字不差、數值逐字引、request 原話、success 翻譯、
  算術雙算、逐字複製）；verbatim 觸發（exactly as written／一字不差／逐字）＋
  骨架佔位符解讀（裸 B／N／S 是型別不是值）。工具格式區另加參數一字不差與首需優先。

各區塊詳細說明與實證狀態請見 [BLOCKS.md](./BLOCKS.md)。

## 已知限制（經實測確認）

* 簡體字滲漏（simplified-character leak）：長篇中文輸出約四分之一機率
  出現簡體字，各版本皆然，屬模型本身限制，模板無法根治；短篇輸出正常。
* 思考預算耗盡（thinking-budget exhaustion）：破解版模型處理長篇任務時，
  可能將全部 token 消耗於思考過程而無正文輸出，更換模板無法改善，需
  推理引擎側的預算控制機制。
* alt 版 7 個附加項：隔離測試均未超越基線，僅供實驗參考。

## 使用方式

```bash
# Strata（主力之一）：覆寫對應 pack 的 tokenizer 模板後重啟服務（已驗：5090／5060，Strata ≥0.2.13.1；5094 已改跑 Basalt），用 v9
cp ./v9/chat_template.jinja Strata-data/packs/unsloth-ud-q4_k_xl/tokenizer/chat_template.jinja
# 先備份原檔，並核對第一行浮水印是 strict-v9（舊版 strict-v8／v9.1／v9.2 見該檔 .bak）
# 重啟必須 --stop 再起（--restart 在 choices 相同時是 no-op）；附上三旗＋key 隔離；5060 另加 --gpu 0 --parallel 1，見 v9/INSTALL.md
# UD-IQ4_XS-v31 同理（pack 名換成 unsloth-ud-iq4_xs-v31；另需 STRATA_PF_FUSED_Q50=1＋STRATA_PF_F16=1，不開 prefill 慢一半）
# 不同 pack 各放各的 tokenizer 目錄是獨立的，換一台不會動到另一台
# basalt：模板包進 pack，不能直接覆寫檔案；完整安裝、patch、ESP、systemd、CPU 與並發調校見 v9/INSTALL-basalt.md
# vLLM（模板改 v9）
vllm serve <model> --chat-template ./v9/chat_template.jinja --tool-call-parser qwen3_xml --reasoning-parser qwen3
# SGLang（注意：0.5.x 版會忽略模型目錄內模板，須顯式指定；模板改 v9）
python -m sglang.launch_server --model-path <model> --chat-template ./v9/chat_template.jinja
# llama.cpp（模板改 v9）
llama-server -m <model.gguf> --jinja --chat-template-file ./v9/chat_template.jinja
```

### LM Studio（兩種裝法；v9 已就位，待下次載入生效）

1. 模型目錄法（GGUF 目錄，如 `bartowski/*`）：備份原檔，覆寫目錄內 `chat_template.jinja` 為 v9，下次載入生效。
2. 單模型 JSON 覆寫法：`~/.lmstudio/.internal/user-concrete-model-default-config/<publisher>/<repo>/<file>.gguf.json` 的 `load.fields` 加 `llm.load.promptTemplate`（全文貼入＋`stopStrings: []`，少了它 LM Studio 會靜默 fallback，見 v7 血淚）。改完 `lms unload`＋`lms load`（或下次載入）。

### Pennyroyal（SGLang，2026-11-17 已驗：5092 Qwen3.8 NVFP4）

Pennyroyal 用 SGLang 跑，0.5.x 會忽略模型目錄內模板，必須三件一起改（缺一件就吃不到）：

```bash
# 1. 模板檔放進 host 模板目錄（先備份舊版）
cp ./v8/chat_template.jinja /home/arthur/pennyroyal/templates/froggeric-v22.5-arthur-strict-v8.jinja
# 2. 指針檔換路徑＋換 SHA（有校驗，錯了 serve 直接拒啟；先備份 chat-template.sh）
#    CHAT_TEMPLATE=.../templates/froggeric-v22.5-arthur-strict-v8.jinja
#    SHA 改成新檔的 sha256sum
# 3. compose 加一條 mount（對照既有 v6/v6.2 的寫法），把 host 檔案掛進容器同名路徑：
#      - type: bind
#        source: ${PENNYROYAL_TEMPLATE_HOST:-/home/arthur/pennyroyal/templates}/froggeric-v22.5-arthur-strict-v8.jinja
#        target: /opt/pennyroyal/configs/pennyroyal/templates/froggeric-v22.5-arthur-strict-v8.jinja
# 4. 重建容器並驗（SGLang 載入約數分鐘）：
docker compose -f /home/arthur/pennyroyal/docker/pennyroyal/compose.yaml up -d
# 驗：無關鍵字 JSON 測試回 raw 即吃到；注意檔名別疊字（templates/ 只寫一次前綴）
```

### oMLX（Mac，mac-qwen3.8 已上 v9）

⚠️ oMLX 不讀模型目錄裡的獨立 `chat_template.jinja`（那只是擺設），吃的是
`tokenizer_config.json` 內嵌的 `chat_template` 鍵。覆寫獨立檔靜默無效。

```bash
python3 - <<'EOF'
import json, shutil
p = ~/.omlx/models/mlx-community/Qwen3.8-Flash-Next-Uncensored-oQ5e-mtp/tokenizer_config.json
shutil.copy(p, p + '.bak-pre-v9')
d = json.load(open(p))
d['chat_template'] = open('/path/to/no-pit-qwen38/v9/chat_template.jinja', encoding='utf-8').read()
json.dump(d, open(p, 'w'), indent=2)
EOF
# 重啟 oMLX（模型隨叫隨載）；驗：HTOL 式探針（裸 B 佔位 → 填布林值）回正確才算吃到
```

舊版對照：`~/.omlx/models/Jundot/Qwen3.8-Flash-Next-oQ4e-mtp/chat_template.jinja` 時代的做法（直接覆寫）已失效，勿用。

舊版對照：格式遵循良好的模型請使用 `./v6/chat_template.jinja`。

## 檔案結構

* `v6/`：v6 成品＋與上游的差異比對
* `v6.2/`：v6.2 成品＋與 v6 的差異比對（`v62_vs_v6.diff`）
* `v6.2-alt/`：實驗參考版成品
* `v7/`：v7 成品＋與 v6.2 的差異比對（`v7_vs_v62.diff`）＋版自述（`RELEASE.md`）
* `v8/`：v8 成品（Strata 現行預設）＋與 v7 的差異比對（`v8_vs_v7.diff`）＋版自述（`RELEASE.md`，含適用版本釘死）
* `v8.1/`：v8.1 成品（basalt 舊版；現行 basalt 用 v9-basalt；規則與 v8 相同）＋版自述（`RELEASE.md`）＋basalt 安裝章節（`INSTALL-basalt.md`，中英版）
* `v9/`：v9 成品（Strata／LM Studio／oMLX／basalt 現行預設）＋與 v8 的差異比對（`v9_vs_v8.diff`）＋版自述（`RELEASE.md` 中英）＋四引擎安裝章節（`INSTALL.md`、`INSTALL-basalt.md`，皆中英版）＋basalt v9 patch 腳本（`patch-basalt-template.py`）
* `lab/strict-v6.1.jinja`：已退役的 v6.1 實驗草稿

## 歷史速度（舊引擎／舊量化，僅供對照；現行數字見上文〈實測成績〉）

5060 Ti 16G（IQ2_XS，Strata，110 題完整跑，2026-10-19）：中位數 51.0 tok/s，平均 47.2 tok/s，區間 7.8–72.3 tok/s。
5094 RTX 5090（UD-IQ4_XS-v31＋v8，2026-11-17）：114 ability 88／89；house 94／110；
128K 冷讀 prefill 約 5500 tok/s；暖 decode（短回）約 150～270 tok/s。

歡迎提出改進建議（Pull Request）。

## 授權

Apache-2.0，見 [LICENSE](./LICENSE) 與 [NOTICE](./NOTICE)。

## no-pit 家族

同系列「不踩坑」開放原始碼 repo，首頁互相連結：

| Repo | 內容 |
|---|---|
| [no-pit-llm-test-100](https://github.com/arthurlin1979/no-pit-llm-test-100) | LLM agent 考卷：困難版 v1.3（100 題）＋簡單版 v0.1（105 題）、判分與實測報告 |
| [no-pit-qwen38](https://github.com/arthurlin1979/no-pit-qwen38) （本 repo） | Qwen3.8 系列輸出模板（chat template） |
| [no-pit-qwen4](https://github.com/arthurlin1979/no-pit-qwen4) | Qwen4-35B-A3B 輸出紀律合約（encoder 注入＋工具紀律） |
| [no-pit-glm](https://github.com/arthurlin1979/no-pit-glm) | GLM-5.3-Flash 三層防護（輸出紀律＋OpenAI 相容 proxy） |
| [no-pit-deepseek](https://github.com/arthurlin1979/no-pit-deepseek) | DeepSeek V4.1 Flash／Maya-DS 輸出合約、slots cache 與重套腳本 |
| [no-pit-google-workspace](https://github.com/arthurlin1979/no-pit-google-workspace) | Google Workspace 整合踩坑指南（AI agent 角度） |

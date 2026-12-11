# 不踩坑-qwen3.8

[English](./README.en.md) | 中文版

![鎮站之鳥](assets/pet.jpg)

> 🆕 v9 上線：v8 規則全留，新增工具流程紀律＋保真規則（deepseek v1.6 可移植子集），
> Strata 請用 v9（5090／5094／5060 已上，100 v1.2 全量 88/100）。見 [v9 版自述](./v9/RELEASE.md)。
> 🆕 v8.1 上線：v8 規則不動，為 basalt 包裝（模板包進 `.basalt` pack）。
> Strata 請用 v9，basalt 請用 v8.1。見 [v8.1 版自述](./v8.1/RELEASE.md)。
> 🆕 v8 上線（2026-11-17）：v7＋觸發覆蓋擴大（JSON 骨架／中文句式／有工具後半段），
> EXT-036＋EXT-044 由 FAIL 轉 PASS。見 [v8 版自述](./v8/RELEASE.md)。
> v7（2026-10-26）仍保留。

本專案用於改善 Qwen3.8 系列模型的輸出模板（chat template）。Qwen3.8
模型能力優秀，但格式遵循（format following）不穩定：量化（quantization）
程度越小，工具呼叫（tool call）格式錯誤越頻繁，常伴隨異常字元與對話
異常中斷。本專案透過客製輸出模板修正上述問題。

適用範圍：所有支援 Jinja 模板的推理引擎（Strata / basalt / LM Studio /
llama.cpp / vLLM / SGLang / oMLX）。其中 Strata、basalt 為本專案主力驗證平台
（Strata 用 v9，basalt 用 v8.1，規則相同、包裝不同）。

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
| v8.1 | basalt 專用（現行預設；規則與 v8 一字相同，只差包裝：模板包進 `.basalt` pack） | v8 本體＋basalt 安裝章節（`INSTALL-basalt.md` 中英版，AI＋人類共讀） | `v8.1/` |
| v9-basalt | basalt 專用（未實測；規則與 v9 一字相同，包裝照 v8.1 方式） | 程序同 v8.1，模板換 v9（`INSTALL-basalt.md` 中英版） | `v9/` |
| v9 | v8＋工具流程紀律＋保真規則（Strata 現行預設；UD-Q4_K_XL 在 5090／5094／5060 驗證） | v8＋tool-flow discipline／fidelity rules／參數保真＋首需優先／verbatim 觸發／骨架佔位符 | `v9/` |

## 實測範圍

本專案對齊目標為 Qwen3.8-Next-Flash；另以 Qwen3.6-35B 作大參數對照。

| 硬體 | 模型 | 量化 | 推理引擎 |
|---|---|---|---|
| RTX PRO 6000 | Qwen3.8-Next-Flash uncensored-modelopt | NVFP4（去審查版，uncensored） | SGLang v3.0.1 |
| RTX 5090（5090） | Qwen3.8-Next-Flash | IQ3_S（Strata 驗證，114 85／89） | Strata |
| RTX 5090（5094） | Qwen3.8-Next-Flash | UD-IQ4_XS-v31（Strata 驗證，114 88／89，house 94／110） | Strata |
| RTX 5060 Ti 16G | Qwen3.8-Next-Flash | IQ2_XS | Strata |
| Mac Studio（oMLX） | Jundot OQ4-mtp | OQ4 | oMLX |
| Mac Studio（LM Studio） | Qwen3.8-27B（含 JonathanColetti 去審查版，uncensored） | Q6_K／IQ4_XS | LM Studio |
| Mac Studio（LM Studio，對照組） | Qwen3.6-35B | Q6_K | LM Studio |

JSON 紀律複驗（114 子集 7 題）：v7 格式類錯誤歸零（6/7）；v8 補上觸發死角後 7/7 全過（EXT-036、EXT-044 由 FAIL 轉 PASS，5094 UD-IQ4_XS-v31 實測）。

v9 實測（UD-Q4_K_XL，Strata，100 v1.2 全量）：5094 v9 **88/100**（ability 74＋code 9＋speed 5）；裸奔對照（5060，同卷）64/100。v9 子集（tools 失敗 12 題）：8/12；v9.1 同子集 10/12（R2T-04、HTOL-010 翻紅，手工重放軌跡全對）；v9.2 佔位符規則使 HTOL-005 單題 3/3 全過。殘留多為語義錯（看圖／純算）與同 seed 跨跑抖動（pass@1 僅供快照，發布用 pass@3）。
速度（5060 單 16G）：prefill 穩定 ~1200 tok/s（32K 29 秒→192K 163 秒，線性）；解碼 39–46 tok/s（思考與正文同速）；TTFT 短問 0.9 秒（basalt 時代同卡 14 秒）。詳見 [v9 版自述](./v9/RELEASE.md)。

basalt 實測（5060 Ti 16G，NVFP4-DQ6_K，89 題 ability）：裸考 59／89 → pack 內模板 85／89 → 模板＋伺服器自動 JSON 87／89（追平 Strata）。59 分是協議稅不是智力分；四輪跑下來無任何一題穩定失敗（至少過一次：89／89）。詳見 [v8.1 版自述](./v8.1/RELEASE.md)。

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
# Strata（主力之一）：覆寫對應 pack 的 tokenizer 模板後重啟服務（已驗：5090／5094／5060，Strata ≥0.2.13.1），用 v9
cp ./v9/chat_template.jinja Strata-data/packs/unsloth-ud-q4_k_xl/tokenizer/chat_template.jinja
# 先備份原檔，並核對第一行浮水印是 strict-v9（舊版 strict-v8／v9.1／v9.2 見該檔 .bak）
systemctl --user restart strata-qwen38-udq4
# 四引擎完整手順見 v9/INSTALL.md（含 basalt 推測版、LM Studio、oMLX 内嵌模板坑）
# UD-IQ4_XS-v31 同理（pack 名換成 unsloth-ud-iq4_xs-v31；另需 STRATA_PF_FUSED_Q50=1＋STRATA_PF_F16=1，不開 prefill 慢一半）
# 不同 pack 各放各的：iq3_s、unsloth-ud-iq4_xs-v31 的 tokenizer 目錄是獨立的，換一台不會動到另一台
# basalt（主力之一）：模板包進 pack，不能直接覆寫檔案，用 v8.1，見 v8.1/INSTALL-basalt.md
# vLLM
vllm serve <model> --chat-template ./v8/chat_template.jinja --tool-call-parser qwen3_xml --reasoning-parser qwen3
# SGLang（注意：0.5.x 版會忽略模型目錄內模板，須顯式指定）
python -m sglang.launch_server --model-path <model> --chat-template ./v8/chat_template.jinja
# llama.cpp
llama-server -m <model.gguf> --jinja --chat-template-file ./v8/chat_template.jinja
```

### LM Studio（兩種裝法，2026-11-17 已驗）

1. 模型目錄法（GGUF 目錄，如 `bartowski/*`、`unsloth/*`）：備份後覆寫目錄內 `chat_template.jinja`，下次載入生效（已驗 v6.2→v8）。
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

### oMLX（2026-11-17 已驗，不用重啟）

覆寫模型目錄 `chat_template.jinja` 即生效（per-request 讀模板，server PID 不變也吃到；v7 備份留著）。例：`~/.omlx/models/Jundot/Qwen3.8-Flash-Next-oQ4e-mtp/chat_template.jinja`。

舊版對照：格式遵循良好的模型請使用 `./v6/chat_template.jinja`。

## 檔案結構

* `v6/`：v6 成品＋與上游的差異比對
* `v6.2/`：v6.2 成品＋與 v6 的差異比對（`v62_vs_v6.diff`）
* `v6.2-alt/`：實驗參考版成品
* `v7/`：v7 成品＋與 v6.2 的差異比對（`v7_vs_v62.diff`）＋版自述（`RELEASE.md`）
* `v8/`：v8 成品（Strata 現行預設）＋與 v7 的差異比對（`v8_vs_v7.diff`）＋版自述（`RELEASE.md`，含適用版本釘死）
* `v8.1/`：v8.1 成品（basalt 專用，現行預設；規則與 v8 相同）＋版自述（`RELEASE.md`）＋basalt 安裝章節（`INSTALL-basalt.md`，中英版）
* `lab/strict-v6.1.jinja`：已退役的 v6.1 實驗草稿

## 實測速度

5060 Ti 16G（IQ2_XS，Strata），110 題完整跑（Ability 100 + Think-off 10，2026-10-19）：

| 實測項 | 數值 |
|---|---|
| 110 題生成速度（中位數） | 51.0 tok/s |
| 110 題生成速度（平均） | 47.2 tok/s |
| 區間 | 7.8 – 72.3 tok/s |
| JSON 紀律複驗（7 題）延遲 | 4–8s |

5094 RTX 5090（UD-IQ4_XS-v31＋v8，Strata 0.2.13.1／engine 0.1.59.1，2026-11-17）：

| 實測項 | 數值 |
|---|---|
| 114（ability 89） | 88／89（唯一真錯 EXT-030，跨模型硬題） |
| house 100＋10 | 94／110（Ability 85＋Agent 9／10；A07 部分完成 5／10） |
| 128K 冷讀 prefill | 約 5500 tok/s（Q5_0 需 `STRATA_PF_FUSED_Q50=1`，否則慢一半） |
| 暖 decode（短回） | 約 150～270 tok/s |

歡迎提出改進建議（Pull Request）。

## 授權

Apache-2.0，見 [LICENSE](./LICENSE) 與 [NOTICE](./NOTICE)。

同系列「不踩坑」repo：[no-pit-glm](https://github.com/arthurlin1979/no-pit-glm)（GLM-5.3-Flash 三層防護）、[no-pit-google-workspace](https://github.com/arthurlin1979/no-pit-google-workspace)（Google Workspace 整合）、[no-pit-deepseek](https://github.com/arthurlin1979/no-pit-deepseek)（DeepSeek Maya-DS）。

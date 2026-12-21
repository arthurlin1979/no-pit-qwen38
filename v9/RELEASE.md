# v9 版自述

Qwen3.8 Jinja 第九版（v9）。

## 適用範圍（與 v8 相同）
- 推理引擎：Strata v0.2.13.1（含）以上／engine 0.1.59.1（含）以上；Basalt v0.10.0（模板包進 `.basalt` pack，完整手順見 `INSTALL-basalt.md`）。
- 模型：Unsloth `Qwen3.8-Flash-Next-GGUF`（UD-Q4_K_XL 在 5090／5094／5060 驗證；UD-IQ4_XS／IQ3_S 應直接相容，待測）；Basalt pack `Qwen3.8-FN-NVFP4-DQ8`／`NVFP4-DQ6_K`（5094／5096 驗證）。
- v8 的全部規則原封不動；本版只加東西，不改舊觸發。

## 新增（相對 v8，來源：no-pit-deepseek v1.6 的可移植子集）
1. **Tool-flow discipline**（有工具即上，不另設觸發）：開工前列清單、先查後動、
   不重打完工 call、每輪新 call 或收尾、卡住停報、收齊 N 件才交卷。
   對應 v1.6：Call checklist／Check-before-act／Plan-first／No premature final。
2. **Fidelity rules**（跟 JSON／工具契約走）：識別字一字不差、工具數值逐字引、
   用 request 原話、success 訊號要翻譯成任務值、算術雙算、逐字複製含空白。
   對應 v1.6：Verbatim-identifiers／Tool-result fidelity／Answer-from-spec／
   Request-words-win／Recompute once／Whitespace-exact。
3. **工具參數保真＋首需優先**（工具格式塊內，與 SERIAL 同級）：
   參數名值照 schema 一字不差（單複數、數字型別）；第一個 call 對第一個需求。
4. **Verbatim 觸發**：exactly as written／一字不差／逐字／verbatim 也點燃 fidelity
  （治非 JSON 抄寫題，如 HDF-002 類重排）。
5. **骨架佔位符**：裸 B／N／S 是型別不是值（boolean／number／string），
   填正確型別，禁原樣照抄（照抄即非法 JSON，如 HTOL-005）。
6. **不拿的**：Pending-list／Nth-reading／Enumerate（deepseek mock 專用語義）。

## 研發過程（保留紀錄）
- v9 初版：1＋2 上機（5094），tools 失敗 12 題中 8 題翻紅。
- v9.1：加 3＋4，R2T-04、HTOL-010 翻紅（手工重放軌跡全對）。
- v9.2：加 5，HTOL-005 單題翻紅（`{"answer": true}`）。
- 定版：三段合併為 v9，模板水印即 `strict-v9`（中間版號不保留）。

## 驗證
- 5090 v8 子集（Q033–Q042＋SPD64）：10/10＋5/5（v8 基線）。
- 5094 v9 子集（tools 失敗 12 題）：8/12；殘留 R2T-04／HTOL-010（換錯法）、HIMG／HMATH（語義）。
- 100 v1.2 全量（5094 v9）：**88/100**（ability 74＋code 9＋speed 5）。
- 5094 v9.1 子集（同 12 題）：10/12，僅剩 HIMG-009／HMATH-010（語義，範圍外）。
- Basalt v0.10.0（5096，NVFP4-DQ6_K 官方原版 pack＋strict-v9＋ESP，2026-12-20）：簡單 v0.1 **102/105**（ability 87／code 10／speed 5）；困難 v1.3 **90/100**（ability 74／code 11／speed 5；工具 37/39、視覺 3/6）。
- Basalt v0.10.0（5096，NVFP4-DQ8 官方原版 pack＋strict-v9＋ESP，2026-12-20）：最佳合併（原始單次＋失敗題重測）簡單 v0.1 **104/105**（ability 89／code 10／speed 5）；困難 v1.3 **94/100**（ability 78／code 11／speed 5；工具 39/39、視覺 5/6）；原始單次 99/105、88/100。2026-12-20 晚起 5094／5096 現行皆為 DQ8＋v9-basalt＋ESP。
- Basalt v0.10.0 Q5 vs DQ8 同機對照（5096，1 槽，同 runner）：原始單次 v0.1 102 vs 99、v1.3 90 vs 88；最佳合併兩者同為 **104／94**；完整單次平均 decode Q5 50.2／47.7 tok/s vs DQ8 91.6／83.0 tok/s（Q5 慢 42～45%）；Q5 載入 115–116GiB／RAM 約 89GiB，DQ8 85.5GiB／RAM 約 59GiB。
- Basalt v0.10.0 並發（5096 DQ8，`max-running=8` 測試機，3 輪中位數，文章題）：總吞吐 1／2／4／6／8 併發 = 90.9／106.0（1.17×）／121.0（1.33×）／136.0（1.50×）／142.8（1.57×）tok/s；每請求 decode 125.7／74.5／42.7／31.3／25.3 tok/s；4 併發可用，每槽維持 524K context。
- Basalt v0.10.0 CPU 限制：`engine.pool-workers: 8`＋systemd `CPUQuota=800%`／`CPUWeight=50`（8 worker 配 600% 會被節流）；完整安裝／調校見 `INSTALL-basalt.md`。
- 5060 v9.2 子集（14 題，含佔位符／verbatim 目標）：R2T-04／HTOL-010／HDF-002／HOPS-004 過；
  HTOL-005 單題 3/3 過、子集內 0/2（抖動，見下）。
- 已知限制：同 seed 同參數跨跑會翻轉（R2T-04／HDF-002／HTOL-005／IMG-006／SPD-64000
  在重跑中互有翻轉；單獨連打 HTOL-005 3/3 全對）。seed 壓不住引擎內部非確定性
  （MTP 推測解碼），pass@1 僅供快照，發布口徑用 pass@3。
- fleet 狀態：5090／5060 Strata v9＋ESP＋undeclared=call＋PF_FUSED_Q50/F16（5060 限 GPU0＋parallel 1）；5094／5096 Basalt v0.10.0＋DQ8＋v9-basalt＋ESP；5092 Pennyroyal v3.3.1＋v9。

## 速度（Strata＋UD-Q4_K_XL，server 端實測）
- 5060 單 16G（RAM spill，prefill 全走）：32K 29 秒→64K 54 秒→128K 106 秒→
  160K 134 秒→192K 163 秒，prefill 穩定 ~1200 tok/s（線性，無衰減）。
- 解碼：39–46 tok/s（server `predicted_per_second`；思考與正文同一條自迴歸流、
  同速——思考不拖慢每 token 速度，只先佔 token 預算；`enable_thinking: false`
  本模型不認，照想）。
- TTFT 短問約 0.9 秒。對照 basalt 時代同卡：TTFT 14 秒（KV 被壓爆，非卡慢）。
- 5090 單 32G（與 lane 流量共用，供參考，下同）：解碼 26–66 tok/s（波動大，看併發）；
  prefill 1437 tok/s（3.5K 小 prompt）；TTFT server 端約 1–2 秒，
  但併發打滿時 client 端會排隊（實測排過 60 秒才輪到）。
- 單卡反而比雙卡 split 快（smoke：單卡 1.6 秒 vs 雙卡 2.8 秒；跨卡同步開銷）。

## v9 效益（分數面，100 v1.2／v0.1，harness 參數固定 seed 42）
| 卷 | 裸奔（5060，今早） | v9（5060，今晚） | 差值 |
|---|---|---|---|
| v0.1（105） | 74（60+10+4） | **101**（86+10+5） | +27（ability 60→86） |
| v1.2（100） | 64（51+9+4） | **88**（74+9+5） | +24（ability 51→74） |
- 搬回的是格式分（28 題 JSON 圍欄）＋工具打轉（20 個 turn-limit／miscall）。
- 5094 v9 全量同為 88/100（74+9+5）：跨機一致。
- 殘留：語義錯 8、code 功能錯 2（模型智力，模板外）；零星翻轉屬引擎骰子。

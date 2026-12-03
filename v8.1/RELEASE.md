# v8.1 版自述：為 basalt 而生

Qwen3.8 Jinja 第 8.1 版（v8.1）。

## 跟 v8 的關係（一句話）

模板規則一字未動（diff 只有版號一行），差別全在**安裝方式**：v8 是給
Strata 用的（外部檔覆寫），v8.1 是給 basalt 用的（pack 內嵌模板）。
規則相同，包裝不同，所以編 8.1 而不是 9。

## 為什麼 basalt 需要專屬版本

basalt 的設計是「pack 自帶一切」：權重、tokenizer、輸出模板（chat template）
全包在同一個 `.basalt` 檔裡面。它的 `--tokenizer` 參數只給 mock engine 用，
真實模型一律讀 pack 內的 `tokenizer/chat_template.jinja` 區段。

所以 Strata 那套「覆寫 tokenizer 目錄的檔案 → 重啟」在 basalt 上**完全無效**，
照做會靜默吃到舊模板（已踩過：`/props` 回傳字數對不上才發現）。

## basalt 實測成績（5060 Ti 16G，NVFP4-DQ6_K）

考卷：艦隊標準 89 題（ability），temp 1.0／seed 42／reasoning low。

| 跑法 | 分數 | 說明 |
|---|---|---|
| 裸考（無模板、無契約） | 59／89 | 30 題掛，26 題是 JSON 被包進圍欄導致評分器 parse 失敗；另有併發 tool call 被判 turn-limit |
| pack 內 v8 模板（runner 不動） | 85／89 | 客戶端零改動，任何工具打進來都自帶契約 |
| pack 模板＋伺服器自動 JSON | 87／89 | 分數追平 Strata；殘留名單每輪不同，屬抽樣雜訊 |

關鍵結論：**四輪跑下來，沒有任何一題是穩定不會的**（至少過一次：89／89）。
59 分不是智力分，是「裸考、沒對齊協議」的紀錄——qwen3.8 這個模型很聰明，
笨的是輸出格式；模板修好，agent 就不笨了。

## basalt 的額外好處：省記憶體、可上更大徑位

basalt 跑 NVFP4-DQ6_K（123G pack）在 5060 Ti 16G 上穩跑，速度不是重點
（單發延遲跟 Strata 同級，併發要讓給 5092 pennyroyal），重點是記憶體效率：
同樣的卡，basalt 塞得下比 Strata 更大的徑位，實際跑起來順暢非常多。
（具體 VRAM 佔用數字待補，先寫定性結論。）

## 已知限制（跟 v8 相同）

* 契約靠「看得出你要 JSON」觸發；完全不提格式又要 JSON 的題面，模板看不出來。
* 簡體字滲漏、思考預算耗盡屬模型限制，模板治不了（見主 README 已知限制）。

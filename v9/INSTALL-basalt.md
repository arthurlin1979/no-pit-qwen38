# basalt 安裝 v9 版（AI 跟人類共讀版）

> 適用：v9 模板裝進 basalt `.basalt` pack。
> 狀態：**已實測（2026-12-20，5096，Basalt v0.10.0＋Qwen3.8-FN-NVFP4-DQ6_K）**——
> 官方原版 pack patch v9 成功；`/props` 回 31,868 字元（模板檔 31,996 bytes）、`froggeric True`、`arthur-strict-v9 True`；
> 實測 v0.1 簡單 **102/105**、v1.3 困難 **90/100**（code 11/11、speed 5/5、工具 37/39、視覺 3/6）。
> 程序與 v8.1 相同，僅模板換成 v9；Strata／LM Studio／oMLX 去 `v9/` 主安裝文件（`INSTALL.md`）。

## 0. 先搞懂（同 v8.1，複述一次免得跳轉）

basalt 沒有外掛模板入口：模板包在 `.basalt` 檔裡（`tokenizer/chat_template.jinja` 區段）。
換模板＝檔尾下一個 2 MiB 邊界附加新模板（約 30KB）＋表頭追加一筆同名紀錄
（同名區段後者勝）＋`n_sections + 1`＋更新 `file_bytes`。
成本：改 64 KiB 表頭＋附加 30KB，秒級；123G 權重一個 bit 都不動。
拿 Strata 那套（覆寫外部檔）在這裡靜默失效，退回內建模板不報錯——只信 `/props`。

## 1. 前置檢查

```bash
# 1a. 確認 pack 路徑跟大小（NVFP4-DQ6_K 約 123G）
ls -l /path/to/Qwen3.8-FN-NVFP4-DQ6_K.basalt
# 1b. 先停 serve，否則 patch 會打架
ss -ltn | grep :8080   # 有東西＝還在跑，先停
# 1c.  patch 腳本＋v9 模板（腳本見 arhtur-opencode/_data/staging/basalt-5060/patch-basalt-template.py）
ls patch-basalt-template.py /path/to/no-pit-qwen38/v9/chat_template.jinja
head -1 /path/to/no-pit-qwen38/v9/chat_template.jinja   # 必須是 strict-v9
```

## 2. 執行

```bash
# 2a. 改腳本內的 PACK / TEMPLATE 兩個路徑：PACK 指到你的 pack，TEMPLATE 指到 v9 模板
python3 patch-basalt-template.py
# 期望輸出：PATCH_OK old=(off,size) new_off=... bytes=... total=...
# 腳本會自動備份表頭：<pack>.hdr-bak 與 <pack>.size-bak
```

## 3. 驗證（三缺一即沒裝上）

```bash
# 3a. 檔案變大 30KB 左右
ls -l <pack>
# 3b. 重啟 serve（模板啟動時才讀）
# 3c. 服務起來後驗模板：
curl -s http://127.0.0.1:8080/props | python3 -c "
import json,sys
t=json.load(sys.stdin)['chat_template']
print(len(t), 'froggeric' in t, 'arthur-strict-v9' in t)"
# 期望：長度 31xxx＋（5096 v0.10.0 實測 31,868 字元；模板檔 31,996 bytes）、froggeric True、版本字串 True
```

版本字串 False＝還在吃舊模板：檢查 patch 指錯 pack、serve 沒重啟，或模板被退回內建。

## 4. 回滾（出事才用，跟 v8.1 同）

```bash
python3 - <<'PY'
import shutil
P='<pack>'   # 改成你的 pack 路徑
hdr=open(P+'.hdr-bak','rb').read()
size=int(open(P+'.size-bak').read())
with open(P,'r+b') as f:
    f.seek(0); f.write(hdr); f.truncate(size)
print('REVERTED', size)
PY
```

## 5. 舊版 server 端補丁（v0.6 時代；v0.10.0 實測不需要）

> 2026-12-20 5096 在 Basalt **v0.10.0** 實測時**未貼**這兩個舊補丁：config 以 `alias` 對齊客戶端送出的模型名即可，`response_format`／grammar 與工具呼叫由 v0.10.0 內建支援。以下僅供舊版 0.6.x 參考。

| 補丁 | 貼到哪 | 作用 |
|---|---|---|
| 自動 JSON | `serve/handler.py` | 沒工具、沒帶格式、題面要 JSON → 自動塞 `json_object` 語法約束；開關 `BASALT_AUTO_JSON=1` |
| 額外模型名 | `serve/service.py` | alias 與 `BASALT_EXTRA_NAMES` 對上客戶端送的名字，否則 404 |

## 6. 常見坑（v8.1 原版照抄）
1. `pkill` 後 8080 可能還沒放掉 → `ss -ltn | grep :8080` 等到空了再起。
2. `~/basalt/*.json` 會混到 `*.totals.json`，glob 要排除。
3. 換 pack 後 alias 要對上客戶端送的名字，否則 404。
4. v9 相對 v8.1 唯一新增風險：模板變長（flow＋fidelity 約多 2KB），附加區段照樣秒級，無影響。

## 7. 5096 實測紀錄（2026-12-20：DQ6_K／DQ8）

- Pack：`Qwen3.8-FN-NVFP4-DQ6_K.basalt`（官方 NVFP4-DQ6_K；patch v9 後 131,684,400,380 bytes）。
- 引擎／設定：Basalt v0.10.0（commit `a4cfc94f79`）＋ESP cvec（layers 4–44，project，per-layer）；ctx 524288、kv int8、kv-resident 32768、vision dynamic、max-running 1、spec 8。
- 成績（DQ6_K）：v0.1 **102/105**（ability 87／code 10／speed 5）；v1.3 **90/100**（ability 74／code 11／speed 5）；完整報告在 no-pit-llm-test-100 repo `reports/2026-12-20-5096-basalt-dq6k-100test.md`。
- DQ8：`Qwen3.8-FN-NVFP4-DQ8.basalt`（官方 NVFP4-DQ8；patch v9 後 132,368,071,932 bytes；載入 85.5GiB／40.8s）；最佳合併（原始單次＋失敗題重測）v0.1 **104/105**（ability 89／code 10／speed 5）；v1.3 **94/100**（ability 78／code 11／speed 5；工具 39/39、視覺 5/6）；原始單次 99/105、88/100；報告在 `reports/2026-12-20-5096-basalt-dq8-100test.md`。

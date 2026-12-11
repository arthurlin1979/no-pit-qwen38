# basalt 安裝 v9 版（AI 跟人類共讀版）

> 適用：v9 模板裝進 basalt `.basalt` pack。
> 狀態：**未實測**——fleet 已無 basalt（5094／5060 的 pack 與主體均已永久清除），
> 程序與已驗證的 v8.1 一字相同，僅模板換成 v9；有 basalt 的人照著跑，出問題看 §6。
> Strata／LM Studio／oMLX 去 `v9/` 主安裝文件（`INSTALL.md`）。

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
# 期望：長度 31xxx＋、froggeric True、版本字串 True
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

## 5. 升級 basalt 後別忘了 server 端補丁（同 v8.1 §5，照抄）

| 補丁 | 貼到哪 | 作用 |
|---|---|---|
| 自動 JSON | `serve/handler.py` | 沒工具、沒帶格式、題面要 JSON → 自動塞 `json_object` 語法約束；開關 `BASALT_AUTO_JSON=1` |
| 額外模型名 | `serve/service.py` | alias 與 `BASALT_EXTRA_NAMES` 對上客戶端送的名字，否則 404 |

## 6. 常見坑（v8.1 原版照抄）
1. `pkill` 後 8080 可能還沒放掉 → `ss -ltn | grep :8080` 等到空了再起。
2. `~/basalt/*.json` 會混到 `*.totals.json`，glob 要排除。
3. 換 pack 後 alias 要對上客戶端送的名字，否則 404。
4. v9 相对 v8.1 唯一新增風險：模板變長（flow＋fidelity 約多 2KB），附加區段照樣秒級，无影响。

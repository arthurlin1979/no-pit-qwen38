# basalt 安裝（AI 跟人類共讀版）

> 適用：v8.1 模板裝進 basalt `.basalt` pack。
> 不適用：Strata（去主 README 用法章節）、SGLang／Pennyroyal（同上）。

## 0. 先搞懂：basalt 格式特別在哪

> ⚠️ 先講最重要的：basalt 的安裝方式跟其他引擎完全不一樣。
> Strata／SGLang／oMLX 都是「覆寫外部模板檔 → 重啟」；basalt 是
> 「模板包在 123G pack 裡面，要動手術改 pack 本體」。
> 拿 Strata 那套來裝 basalt，靜默失效、不會報錯（詳見下）。
> 推薦設定見 [CONFIGS.md](./CONFIGS.md)（5094＋5060 實機設定，去識別化）。

`.basalt` 是一個自帶一切的單一封包檔：權重、tokenizer、輸出模板
（chat template）、drafter 全包在同一個 123G 檔案裡。格式長這樣：

```
64 KiB 表頭：magic BASALTMF、version、n_sections、file_bytes
之後是 SectionEntry[128]：name[64]、offset、bytes、sha256[32]、reserved[16]
資料以 2 MiB 對齊存放
```

關鍵機制：建表程式用 dict 逐筆覆寫（`sections[name] = ...`），
所以**同名區段後者勝**。換模板＝在檔尾下一個 2 MiB 邊界附加新模板
（約 30KB）＋表頭追加一筆同名紀錄＋`n_sections + 1`＋更新 `file_bytes`。
成本：改 64 KiB 表頭＋附加 30KB，秒級；123G 權重一個 bit 都不動。

| | Strata（舊） | basalt（現在） |
|---|---|---|
| 模板住哪 | tokenizer 目錄的 `chat_template.jinja`（外部檔） | **包在 `.basalt` 檔裡面**（`tokenizer/chat_template.jinja` 區段） |
| 怎麼換模板 | 覆寫檔案 → 重啟 | **改 pack 本體**（檔尾附加同名區段＋改表頭）→ 重啟 |
| 換模型時 | 模板檔可留 | **模板跟著 pack 走**，換 pack 就要重貼 |
| `--tokenizer` 參數 | 就是模板入口 | **只給 mock engine 用**，真模型不吃（`--help` 明寫） |
| 真模型讀哪 | tokenizer 目錄 | pack 內 `tokenizer/chat_template.jinja`（原始碼 `serve/server.py:299`；沒有就退回內建模板） |

一句話：basalt 沒有「外掛模板」的入口。Strata 那套做法在這裡會靜默失效，
而且因為退回內建模板時不會報錯，你不會知道自己在跑舊模板——只能靠
`/props` 驗（見 §3）。

## 1. 前置檢查（AI：照著跑，人類：看懂在幹嘛）

```bash
# 1a. 確認 pack 路徑跟大小（NVFP4-DQ6_K 約 123G）
ls -l /storage/llm/basalt-packs/packs/Qwen3.8-FN-NVFP4-DQ6_K.basalt
# 1b. 確認服務沒在寫入該 pack（先停 serve，否則 patch 會打架）
ss -ltn | grep :8080   # 有東西＝還在跑，先停
# 1c. 確認手上有 patch 腳本＋新模板
ls patch-basalt-template.py v8.1/chat_template.jinja
```

人類版：先停服務、再動手，就這麼簡單。

## 2. 執行（秒級，權重一個 bit 都不動）

```bash
# 2a. 改腳本內的 PACK / TEMPLATE 兩個路徑，指到你的 pack 跟 v8.1 模板
python3 patch-basalt-template.py
# 期望輸出：PATCH_OK old=(off,size) new_off=... bytes=... total=...
# 腳本會自動備份表頭：<pack>.hdr-bak 與 <pack>.size-bak
# 原理：在檔尾下一個 2 MiB 邊界附加模板（約 30KB），表頭追加一筆同名區段；
# 同名 section 後者勝，下次啟動自動吃到新模板。舊區段留在檔裡，不影響正確性。
```

人類版：這個動作只加 30KB，123G 的權重完全沒碰，失敗也能還原。

## 3. 驗證（AI：三個檢查點，人類：看最後一行）

```bash
# 3a. 檔案變大 30KB 左右
ls -l <pack>
# 3b. 重啟 serve（模板啟動時才讀，不重啟＝沒換）
# 3c. 服務起來後驗模板：
curl -s http://127.0.0.1:8080/props | python3 -c "
import json,sys
t=json.load(sys.stdin)['chat_template']
print(len(t), 'froggeric' in t, 'arthur-strict-v8.1' in t)"
# 期望：長度約 29591＋、froggeric True、版本字串 True
```

如果版本字串是 False，表示還在吃舊模板：檢查是不是 patch 指錯 pack、
或 serve 沒重啟。注意 basalt 退回內建模板時不報錯，`/props` 是唯一真相。

### A/B 驗證法（mock engine，不動正式服務）

想確認「到底原本有沒有生效」，可以用 mock engine 另開臨時 port
做對照（正式服務不用停）：mock engine 才吃 `--tokenizer` 外部檔，
真模型吃 pack 內模板，兩邊 `/props` 長度不同即證明入口不同。

## 4. 回滾（出事才用）

```bash
# 還原 64KiB 表頭並截斷回原長度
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

## 5. 換引擎版本時別忘了另外兩個補丁

basalt 升級後，以下兩個 server 端補丁要重貼（貼完必須重啟，否則等於沒改）：

| 補丁 | 貼到哪 | 作用 |
|---|---|---|
| 自動 JSON（`basalt-auto-json-v3.py`） | `serve/handler.py` | 沒工具、沒帶格式、題面要 JSON → 自動塞 `json_object` 語法約束；開關 `BASALT_AUTO_JSON=1` |
| 額外模型名（`basalt-extra-names-patch.py`） | `serve/service.py` | alias 與 `BASALT_EXTRA_NAMES` 對上客戶端送的名字，否則 404 |

## 6. 常見坑（踩過才寫得出來）

1. `pkill` 後 8080 可能還沒放掉 → `ss -ltn | grep :8080` 等到空了再起，否則直接退出。
2. `~/basalt/*.json` 會混到 `*.totals.json`（server 寫的統計檔），glob 要排除。
3. 換 pack 後 alias 要對上客戶端送的名字，否則 404。
4. **不要**把 Strata 的模板覆寫做法用在 basalt 上——不讀就是不讀。

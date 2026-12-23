# 宿舍規定助理（期末專題範例：Agent＋RAG）

期末專題範例（虛構範例組）。使用者用一般說法問虛構「青嵐宿舍」的規定，App查規定後回答，並附上引用段落讓人回原文核對；需要報修時，可以幫忙整理報修單草稿。

- 雲端網址：（部署後填入）
- 規格：[SPEC.md](SPEC.md)｜驗收：[期末驗收表.md](期末驗收表.md)｜AI使用說明：[AI使用紀錄.md](AI使用紀錄.md)
- 起點：[第11週修訂版App](../../week11/week11_rag_revised/README.md)的檢索函式＋[第14週精簡版App](../../week14/week14_agent_lite/README.md)的Agent迴圈

## 1 功能說明

### 1-1 使用者可以做什麼

| 功能 | 例子 | App會怎麼做 |
|---|---|---|
| 查規定問答 | 宿舍大門幾點關？ | 查1次規定，回答並附上引用段落 |
| 多步驟問題 | 我朋友不住宿舍，晚上十點半還在交誼廳，我會被記幾點？ | 先查訪客規定，再查記點規定，綜合兩份檔案回答 |
| 報修單草稿 | 我房間冷氣在滴水，幫我準備報修。 | 先查報修規定，再整理位置、狀況、是否緊急；**只產生草稿，不會送出** |
| 緊急狀況 | 寢室天花板在漏水怎麼辦？ | 查到緊急報修規定，提醒立即打分機100 |
| 資料沒有答案 | 一學期住宿費多少錢？ | 查過後回答資訊不足，不編答案 |
| 與宿舍無關 | 明天台北會下雨嗎？ | 不查資料，直接說無法回答 |

畫面上還有：每一步的表格（用了哪個工具、查了什麼字句、查到哪些段落）、這個session已用的請求數、下載完整紀錄。

### 1-2 哪一部分是RAG，哪一部分是Agent

| | RAG（檢索＋有依據的回答） | Agent（決定下一步） |
|---|---|---|
| 負責什麼 | 從文件找出和查詢最相近的段落，讓回答有依據 | 決定要不要查、用什麼字句查、查幾次、要不要填報修單 |
| 程式在哪 | `app.py`第1節的函式（和第11週相同）＋第2節的`search_rules` | 第2節的`draft_repair_form`、第3節的`LIMITS`、`stop_reason`、`run_agent` |
| 做法 | 3份規定切成18段 → Embedding → 和查詢比cosine → 取前3段（門檻0.2）→ 登記成r1、r2… | 模型提出工具呼叫 → 程式檢查與擋下 → 執行工具 → 結果交回模型，最多5輪 |
| 檢查 | 答案只能引用這題真的查到的代號（`check_answer`） | 查詢最多3次、報修單最多1次、重複相同動作就擋下 |

簡單說：**RAG是Agent手上的一個工具**。只做RAG的組，每題固定檢索1次再回答，可以只參考第1節的函式和[第11週App](../../week11/week11_rag_revised/README.md)；做Agent的組再加上第2、3節。

### 1-3 架構

```text
問題 ─► ① Responses（附兩個工具的說明書）
          │  模型提出工具？
          ├─ 是 ─► ② check_call（參數）＋ stop_reason（次數上限、重複）
          │          ├─ 擋下 ─► 交回「已擋下」，之後只能回答
          │          └─ 放行 ─► ③ search_rules：embed_texts → rank_chunks → 登記r1、r2…
          │                       或 draft_repair_form：產生草稿
          │        ④ 工具結果（同一個call_id）交回 ─► 回到①
          └─ 否 ─► check_answer（格式、只引用查到的代號）─► 畫面
```

| `app.py`的節 | 內容 |
|---|---|
| 1 | RAG函式：和第11週相同，沒有修改；另加`load_chunks`讀`data/`的`.txt` |
| 2 | 兩個工具的說明書`TOOLS`與執行函式 |
| 3 | 上限`LIMITS`、擋下規則`stop_reason`、給模型的規則、答案格式、`check_call`、`check_answer`、`run_agent` |
| 4、5 | 畫面：送出前檢查、執行、顯示與下載 |

## 2 使用方式

### 2-1 本機執行

```powershell
cd final_project/example_dorm
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
.\.venv\Scripts\python.exe -m streamlit run app.py
```

在`.env`填入自己的`OPENAI_API_KEY`。`.env`已被`.gitignore`排除，不會上傳到GitHub。沒有金鑰時App可以開啟，但送出會顯示「缺少OPENAI_API_KEY」，不送出請求。

### 2-2 操作畫面

1. 展開「目前收錄的文件」，確認3份規定共18段。
2. 在「你的問題」輸入問題，按「送出」。**按送出才呼叫API**；空白問題不送出。
3. 看「回答」：有答案時，下面會列出引用段落，展開就能看原文；資訊不足時不列段落。
4. 要求報修時，會出現「報修單草稿（尚未送出）」表格，使用者要自己到宿舍服務系統送出。
5. 看「Agent的每一步」：每一輪用了哪個工具、參數是什麼、查到哪些段落、有沒有被擋下。
6. 按「下載問答紀錄」可存下這題的完整紀錄（不含金鑰）。
7. 頁面會顯示這個session已用的請求數；上限40次，再一題可能超過上限時就不再送出。

### 2-3 部署到Streamlit Community Cloud

步驟見[第8週3-1節](../../week08/生成式AI應用開發_第08週_期中個人小專題_課堂簡化版_專題說明書.md)：Main file path填`app.py`所在路徑，Secrets依`.streamlit/secrets.example.toml`填寫。部署後用**沒登入組員帳號的瀏覽器視窗**打開網址，問一題確認可用，再把網址填到本頁最上方。

### 2-4 驗收

1. 依序問`questions.json`的6題，對照「預期行為」。
2. 每題看「Agent的每一步」表格，確認工具用得對、查詢字句合理。
3. 展開引用的段落，確認回答內容在原文裡找得到。
4. 結果填進[期末驗收表.md](期末驗收表.md)。**每題最好跑兩次以上**：本範例實測時，同一題第二次才出現問題。

本範例已在本機用真實API驗收過，6題全部通過；實測發現的3個問題與修正寫在驗收表第6節。

### 2-5 改成自己組的題目

1. **先改SPEC.md**：一句話說明、核心流程、驗收情境，再請AI照SPEC改程式。
2. 換資料：把`data/`換成自己的`.txt`（空白行分段），確認可以公開。
3. 改工具：修改`TOOLS`的說明與參數，以及對應的執行函式；工具說明要寫清楚何時用、每個參數怎麼填。
4. 改規則：修改`INSTRUCTIONS`，以及`LIMITS`的次數上限。
5. 改`questions.json`的驗收題，跑過後填驗收表。

## 3 成本估算

| 情況 | 請求次數 |
|---|---:|
| 範圍外（不用工具） | 1次Responses |
| 查1次就回答 | 1次Embedding＋2次Responses（第一次查詢的Embedding會連18段一起算） |
| 查2次再回答（多步驟） | 2次Embedding＋3次Responses |
| 查1次＋報修單＋回答 | 1次Embedding＋3次Responses |
| 最多 | 3次Embedding＋5次Responses |

Agent每一輪都把前面的對話與工具結果整份送回模型，所以**輪數越多，每次Responses的輸入越長**。費用＝token數×官方單價；單價到OpenAI官方價格頁查詢並寫下日期，以API回傳的usage為準。

## 4 限制

- 多步驟要靠資料裡寫清楚的對照（例如訪客規定寫「依生活公約記點」），模型才會想到再查一次；只在規則裡叫它多查，效果有限。
- 報修單只是草稿，使用者要自己到宿舍服務系統送出。
- 請求上限以session計算，重新整理就重算；真正的費用保護要靠OpenAI後台的用量上限。
- 相似度門檻0.2擋不掉不相關的段落（實測時不相關問題最高仍有0.28～0.49），靠模型規則回答insufficient。
- 資料是虛構的，不代表任何真實學校的規定。

## 5 驗證（給老師）

在課程Repo根目錄執行離線驗證（真實SDK＋MockTransport，不送出網路請求）：

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts/verify_final_project_example.py
```

真實API實測（會產生費用，6題最多48次請求）：

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts/live_final_project_example.py --yes
```

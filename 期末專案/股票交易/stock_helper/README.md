# 台股交易規則小幫手（期末專題：Agent＋RAG）

給第一次買台股的學生：用白話問交易規則、試算買賣成本，回答附上可以核對的來源。**不提供投資建議、不預測股價、不會下單。**

- 雲端網址：（部署後填入）
- 規格：[SPEC.md](SPEC.md)｜驗收：[期末驗收表.md](期末驗收表.md)｜AI使用說明：[AI使用紀錄.md](AI使用紀錄.md)
- 起點：老師的範例「宿舍規定助理」

## 1 功能

| 功能 | 例子 | App預期怎麼做 |
|---|---|---|
| 查規則 | 盤中零股早上幾點開始撮合？ | 查規則後回答，附引用段落 |
| 多步驟問題 | 星期四買股票，最晚何時存錢？忘了會怎樣？ | 先查交割時間，再查違約交割 |
| 費用試算 | 100元買1張、110元賣掉，賺多少？ | 查費用規定，再用程式試算 |
| 資料沒有、投資建議、範圍外 | 台積電明天會漲嗎？ | 說明無法回答，不編答案 |

**為什麼需要RAG**：台股規定剛改過，例如盤中零股第一次撮合在2026年12月7日從9點10分提前到9點。模型自己的知識可能還是舊的；把規則放進資料，回答就有依據，規定改了也只要改文字檔。

## 2 架構

```text
問題 ─► ① Responses（附兩個工具的說明書）
          │  模型提出工具？
          ├─ 是 ─► ② check_call（參數）＋ stop_reason（次數上限、重複）
          │          ├─ 擋下 ─► 交回「已擋下」，之後只能回答
          │          └─ 放行 ─► ③ search_rules：embed_texts → rank_chunks → 登記r1、r2…
          │                       或 calc_trade：trade_cost純計算 → 登記c1、c2
          │        ④ 工具結果交回 ─► 回到①
          └─ 否 ─► check_answer（格式、只引用真的有的代號）─► 畫面
```

| | RAG | Agent |
|---|---|---|
| 負責 | 從文件找最相近的段落，讓回答有依據 | 決定查不查、查什麼、要不要試算 |
| 程式 | `app.py`第1節＋`search_rules` | `calc_trade`、`LIMITS`、`stop_reason`、`run_agent` |

## 3 使用方式

### 3-1 本機執行（Windows PowerShell）

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
.\.venv\Scripts\python.exe -m streamlit run app.py
```

在`.env`填入自己的`OPENAI_API_KEY`。`.env`已被`.gitignore`排除。

離線檢查（用假的API回應，不花錢）：

```powershell
.\.venv\Scripts\python.exe tests/offline_check.py
```

### 3-2 部署到Streamlit Community Cloud

Main file path填`app.py`，Secrets照`.streamlit/secrets.example.toml`填寫。部署後用沒登入的瀏覽器視窗打開網址，問一題確認可用。

## 4 限制

- 規則整理於2026-12-25，不會自動更新；規定變動時要手動改`data/`。
- 試算用未打折的手續費0.1425%、每筆最低20元。券商有折扣或零股最低手續費較低時，實際費用會比較少。費用捨去到元是本App的假設。
- 試算只支援股票與股票型ETF，不含債券ETF、權證、融資融券，也不檢查價格是否符合升降單位或漲跌停。
- 請求上限以session計算，重新整理就重算；真正的費用保護要靠OpenAI後台的用量上限。
- 相似度門檻0.2不一定擋得掉不相關的段落，要靠模型規則回答insufficient。

## 5 成本估算

| 情況 | 請求次數 |
|---|---:|
| 範圍外（不用工具） | 1次Responses |
| 查1次就回答 | 1次Embedding＋2次Responses |
| 查1次＋試算＋回答 | 1次Embedding＋3次Responses |
| 查2次再回答 | 2次Embedding＋3次Responses |
| 最多 | 3次Embedding＋5次Responses |

gpt-5.4-mini的單價是每100萬token輸入0.75美元、輸出4.50美元（[OpenAI模型頁](https://developers.openai.com/api/docs/models/gpt-5.4-mini)，2026-12-25查詢）。假設一題3次Responses共輸入6,000、輸出900 token，約0.0045＋0.0041＝**0.009美元**。這是估算，不是實測；實測後請用OpenAI後台的用量改寫。Embedding單價請到OpenAI價格頁查，26段文字很短，占比很小。

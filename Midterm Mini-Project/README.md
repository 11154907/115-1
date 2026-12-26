# AI 學習筆記整理助手

- 雲端 App：https://amrwu5v5vrbictbrdhrdlw.streamlit.app
- 雲端驗收：2026-12-27，正常與資訊不足兩筆真實 API 測試皆成功（見第 6 節）

## 1. 專題目的

本專題將課堂筆記整理流程交給生成式 AI 協助。使用者貼上課堂筆記後，系統透過 OpenAI Responses API 的 Structured Outputs（JSON Schema、`strict: true`）產生固定欄位，方便複習與檢查。

本專題不是一般聊天機器人，也不是只要求模型「用 JSON 回答」；程式會把 JSON Schema 實際傳入 API，並在收到回應後再次檢查欄位與型別。

## 2. 使用者、問題與輸入輸出

- **目標使用者：** 想將課堂筆記整理成複習資料的學生。
- **使用情境：** 課後將上課筆記或教材文字貼入系統，快速取得摘要、重點與自我測驗問題。
- **輸入：** 一段最多 6000 字元的課堂筆記文字。
- **輸出：**
  - `title`：筆記主題
  - `summary`：課堂摘要
  - `key_points`：重要知識點清單
  - `study_questions`：複習問題清單
  - `missing_information`：資訊不足或待補充項目

模型只能依照輸入原文整理，不得自行補造未提供的事實。原文不足時，應在 `missing_information` 說明，並允許清單為空。

## 3. 為何採用 JSON Schema

輸出只有固定五個欄位，型別是文字或文字清單，用 JSON Schema 就能直接寫清楚，不必另外安裝 Pydantic。`strict: true` 讓 API 依規格回傳；程式的 `check_result()` 會再檢查一次欄位與型別，不合格就不保存。

## 4. 安裝與本機啟動

建議依課程環境使用 Python 3.14；若你的電腦或部署平台使用其他版本，請先確認套件相容性。

Windows PowerShell：

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r ..\requirements.txt
Copy-Item .env.example .env
```

macOS / Linux：

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r ../requirements.txt
cp .env.example .env
```

在 `.env` 填入自己的 API 金鑰：

```text
OPENAI_API_KEY=你的金鑰
OPENAI_MODEL=gpt-5.4-mini
```

啟動：

```bash
python -m streamlit run app.py
```

程式會透過 `python-dotenv` 讀取本專案資料夾內的 `.env`。不要將真實金鑰提交到 GitHub。

## 5. 操作方式與 API 安全

1. 開啟 App，API 開關預設關閉。
2. 貼上課堂筆記，按「整理學習筆記」。
3. API 關閉時只會檢查輸入與設計，不會產生 AI 結果，也不會呼叫 API。
4. 確認已設定 API 金鑰與模型後，才勾選「啟用真實 API（可能產生費用）」。
5. 有效提交最多送出一次 API 請求；SDK 設定 `max_retries=0`，不自動重試。
6. 空白輸入、超過 6000 字元、未完成設計或缺少金鑰時，不會進入 API 呼叫。
7. 只有回應完成、非空、JSON 可解析且欄位檢查通過後，才會保存並顯示成功結果。
8. 失敗時顯示錯誤，不會把部分或未驗證內容當成成功結果。

注意：API 開關開啟並成功提交可能產生費用；`store=False` 不代表資料不會傳送到 API，也不代表免計費。請勿輸入個資、機密或未授權內容。

## 6. 測試紀錄

以下兩筆都在 Streamlit Community Cloud 上以真實 API 完成，輸入是虛構筆記。

### 測試 A：正常筆記

- 測試日期：2026-12-27（雲端）
- 使用模型：gpt-5.4-mini
- API 模式：開啟
- 輸入原文：

```text
資料庫是有組織的資料集合，目的是讓資料能被有效儲存、管理、查詢與更新。
資料庫管理系統（DBMS）是使用者與資料庫之間的軟體，負責資料定義、資料操作、安全性管理、完整性控制與備份復原。
DDL 用來建立或修改資料表結構，DML 用來新增、修改、刪除與查詢資料。
```

- 實際輸出 JSON：

```json
{
  "title": "資料庫與 DBMS 基礎",
  "summary": "資料庫是有組織的資料集合，目的在於讓資料能被有效儲存、管理、查詢與更新。資料庫管理系統（DBMS）是使用者與資料庫之間的軟體，負責資料定義、資料操作、安全性管理、完整性控制與備份復原。DDL 用來建立或修改資料表結構，DML 用來新增、修改、刪除與查詢資料。",
  "key_points": [
    "資料庫是有組織的資料集合。",
    "資料庫的目的在於有效儲存、管理、查詢與更新資料。",
    "DBMS 是使用者與資料庫之間的軟體。",
    "DBMS 負責資料定義、資料操作、安全性管理、完整性控制與備份復原。",
    "DDL 用來建立或修改資料表結構。",
    "DML 用來新增、修改、刪除與查詢資料。"
  ],
  "study_questions": [
    "資料庫的定義與目的各是什麼？",
    "DBMS 在使用者與資料庫之間扮演什麼角色？",
    "DBMS 主要負責哪些功能？",
    "DDL 的用途是什麼？",
    "DML 的用途是什麼？"
  ],
  "missing_information": []
}
```

- 請求次數：1
- 人工核對：
  - [ ] title 是否符合原文
  - [ ] summary 是否忠於原文
  - [ ] key_points 是否有根據
  - [ ] study_questions 是否能由原文複習
  - [ ] missing_information 是否合理
- 測試結果：成功。五個欄位齊全，重點與問題都能在原文找到依據；原文沒有明顯缺漏，missing_information 為空清單。

### 測試 B：資訊不足筆記

- 測試日期：2026-12-27（雲端）
- 使用模型：gpt-5.4-mini
- API 模式：開啟
- 輸入原文：

```text
今天講了正規化，老師說很重要，考試會考。第三個例子沒抄到。
```

- 實際輸出 JSON：

```json
{
  "title": "正規化課堂筆記",
  "summary": "今天課堂內容提到正規化，老師強調這個主題很重要，並表示考試會考。筆記中也提到第三個例子沒有抄到，因此該部分內容不完整。",
  "key_points": [
    "課堂主題是正規化。",
    "老師強調正規化很重要。",
    "老師提到考試會考正規化。",
    "第三個例子沒有抄到，內容不完整。"
  ],
  "study_questions": [
    "正規化在這堂課中被如何強調？",
    "老師對正規化的考試提示是什麼？",
    "筆記中缺少哪一部分內容？"
  ],
  "missing_information": [
    "正規化的具體內容未記錄。",
    "第三個例子的完整內容缺失。"
  ]
}
```

- 請求次數：1
- 人工核對：
  - [ ] 是否避免猜測或補造資料
  - [ ] 是否清楚指出資訊不足
  - [ ] 是否沒有產生無根據的複習問題
- 測試結果：成功。沒有自行補上正規化的定義，並在 missing_information 指出具體內容與第三個例子缺漏。複習問題只問到筆記提到的事，複習價值有限。

### 本機／雲端驗證

- 本機 Python 版本：
- 本機測試結果：未記錄（真實測試直接在雲端完成）
- Streamlit Community Cloud App URL：https://amrwu5v5vrbictbrdhrdlw.streamlit.app
- Cloud Python 版本：3.14
- 雲端真實 API 成功測試日期：2026-12-27
- 教師是否可開啟：已用未登入的無痕視窗確認可開啟
- 尚未完成或失敗項目：首次部署時套件安裝失敗，原因是資料夾名稱有空格；改用 repository 根目錄的 requirements.txt 後成功

## 7. Streamlit Community Cloud 部署

1. 將本專案資料夾內容推送到自己的 GitHub repository。
2. 在 Streamlit Community Cloud 建立 App，選擇 repository、branch。
3. Main file path 設為 `Midterm Mini-Project/app.py`（保留資料夾名稱中的空格），Advanced settings 的 Python version 選 3.14。
4. 在 App 的 Secrets 設定加入：

```toml
OPENAI_API_KEY = "你的金鑰"
OPENAI_MODEL = "gpt-5.4-mini"
```

5. 部署後先用 API 關閉模式確認頁面能開啟，再設定 Secrets。
6. 在雲端完成至少一筆真實 API 成功測試，並把 App URL 與測試紀錄補到本 README。
7. 不要把 `.env` 或 `secrets.toml` 推送到 GitHub。

## 8. 專案檔案

- `app.py`：Streamlit 主程式與 JSON Schema。
- `../requirements.txt`（repository 根目錄）：Python 套件版本。不放在本資料夾，因為資料夾名稱有空格，Streamlit Community Cloud 會讀錯路徑而安裝失敗。
- `.env.example`：本機金鑰設定範例，不含真實金鑰。
- `.streamlit/secrets.example.toml`：雲端 Secrets 格式範例。
- `sample_data/sample_notes.txt`：可用於測試的虛構課堂筆記。
- `第08週_專題設計與驗收紀錄.md`：專題設計、測試與驗收待填紀錄。

## 9. 限制與後續改進

- 目前只接受純文字輸入，最多 6000 字元。
- 目前只支援 Schema 中的 `string` 與 `array of string`。
- JSON Schema 與型別檢查只能確保輸出結構符合規格，不能保證摘要內容完全正確；仍需對照原文人工覆核。
- 模型可能漏掉重點、誤解上下文或提出不理想的複習問題。
- 可再加入筆記分類、匯出檔案或不同科目模板，但不應取代本次 Structured Outputs 核心要求。

## 10. AI 協助說明

使用 Claude 協助整理繳交資料夾、撰寫部分 README、排除部署錯誤，並提供兩筆虛構測試筆記與整理測試紀錄。金鑰設定、部署與雲端測試由本人操作。

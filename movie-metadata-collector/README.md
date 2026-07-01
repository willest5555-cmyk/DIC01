# Movie Metadata Collector

一個可在 Windows 11、VS Code 與 Python 3.12+ 執行的電影資料工程作品集專案。它只使用 TMDb 官方 API 蒐集資料，將電影、類型、人物與演職員資料正規化後 upsert 至 SQLite，再透過 FastAPI、CLI、CSV 與統計端點提供資料。

> 本產品使用 TMDB API，但未經 TMDB 認可或認證。This product uses the TMDB API but is not endorsed or certified by TMDB.

## 功能

- 蒐集熱門電影、片名搜尋結果或指定 TMDb ID
- 自動取得電影詳情、導演、演員與類型
- 同步 TMDb 電影圖片中繼資料，提供唯讀 Gallery API 與原始圖片 URL
- 可重複執行的 idempotent upsert，不重複建立電影
- `sync_runs` 與 `sync_errors` 保存每次同步狀態、計數、參數及失敗明細
- timeout、指數退避重試、HTTP 錯誤與 rate limit 處理
- 電影篩選、排序、分頁、詳情與類型 REST API
- Vue 3 + TypeScript 電影首頁，支援搜尋、篩選、排序、分頁與圖片詳情
- 類型、年份、評分、冷門佳片與缺漏值統計
- UTF-8 BOM CSV 匯出，Excel 可直接開啟中文
- pytest mock 測試；測試不會呼叫真實 TMDb API

## 系統架構

```mermaid
flowchart LR
    TMDb[TMDb API] --> Client[TMDb Client]
    Client --> Sync[ETL / Sync Service]
    Sync --> Repo[Repositories]
    Repo --> DB[(SQLite)]
    DB --> API[FastAPI]
    DB --> CLI[CLI]
    DB --> Analytics[Analytics]
    Analytics --> CSV[CSV Export]
```

## ETL 資料流

```mermaid
flowchart TD
    A[TMDb JSON] --> B[HTTP 狀態與 JSON 驗證]
    B --> C[欄位正規化]
    C --> D[日期安全解析與 NULL 保留]
    D --> E[Movie / Genre / Person / Credit Upsert]
    E --> F{單片交易}
    F -->|成功| G[(SQLite Commit)]
    F -->|失敗| H[Rollback + Log + 繼續批次]
```

## 資料庫 ERD

```mermaid
erDiagram
    MOVIES ||--o{ MOVIE_GENRES : has
    GENRES ||--o{ MOVIE_GENRES : classifies
    MOVIES ||--o{ MOVIE_CREDITS : has
    PEOPLE ||--o{ MOVIE_CREDITS : receives
    MOVIES {
        int id PK
        int tmdb_id UK
        string title
        date release_date
        float vote_average
        datetime collected_at
        datetime updated_at
    }
    GENRES {
        int id PK
        int tmdb_id UK
        string name
    }
    PEOPLE {
        int id PK
        int tmdb_id UK
        string name
    }
    MOVIE_CREDITS {
        int id PK
        int movie_id FK
        int person_id FK
        string credit_type
        string character_name
        string job
    }
```

完整欄位見 [docs/database_schema.md](docs/database_schema.md)。

## 快速開始（Windows PowerShell）

### 1. 建立虛擬環境

```powershell
cd movie-metadata-collector
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

若 PowerShell 阻擋啟用腳本，可只在目前視窗執行：

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

### 2. 設定 `.env`

```powershell
Copy-Item .env.example .env
```

到 [TMDb API settings](https://www.themoviedb.org/settings/api) 取得 **API Read Access Token**，再編輯 `.env`：

```env
TMDB_READ_ACCESS_TOKEN=貼上你的_read_access_token
TMDB_BASE_URL=https://api.themoviedb.org/3
TMDB_IMAGE_BASE_URL=https://image.tmdb.org/t/p
DATABASE_URL=sqlite:///./data/movie_metadata.db
```

`.env` 已被 Git 忽略。不要把 Token 寫入原始碼、README、測試或 commit。

### 3. 初始化與蒐集資料

```powershell
python -m app.cli init-db
python -m app.cli sync-genres
python -m app.cli sync-popular --pages 3
python -m app.cli sync-search --query "Inception" --pages 1
python -m app.cli sync-movie --tmdb-id 27205
python -m app.cli sync-images --tmdb-id 27205 --include-image-language "zh,en,null"
```

缺少 Token 時，只有同步指令會清楚失敗；查詢本機資料、API、匯出和分析仍可使用。

## 啟動 FastAPI

```powershell
python -m uvicorn app.main:app --reload
```

- API 根網址：<http://127.0.0.1:8000>
- Swagger UI：<http://127.0.0.1:8000/docs>
- ReDoc：<http://127.0.0.1:8000/redoc>
- 健康檢查：<http://127.0.0.1:8000/health>

## 啟動 Vue 電影首頁

先保留 FastAPI 在 `8000` 埠執行，再開啟另一個 PowerShell：

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

開啟 <http://127.0.0.1:5173>。首頁提供關鍵字搜尋、類型／年份／最低評分篩選、排序、分頁，以及電影詳情與圖片燈箱。開發伺服器預設連線 `http://127.0.0.1:8000`；若後端位址不同，將 `frontend/.env.example` 複製為 `frontend/.env` 並調整 `VITE_API_BASE_URL`。

正式建置與型別檢查：

```powershell
cd frontend
npm.cmd run type-check
npm.cmd run build
```

## CLI 指令

```text
python -m app.cli init-db
python -m app.cli sync-genres [--language zh-TW]
python -m app.cli sync-popular [--pages 3] [--language zh-TW]
python -m app.cli sync-search --query "Inception" [--pages 1]
python -m app.cli sync-movie --tmdb-id 27205
python -m app.cli sync-images --tmdb-id 27205 [--include-image-language "zh,en,null"]
python -m app.cli export-movies --output exports/movies.csv
python -m app.cli analyze
```

每個指令可加 `--help`。同步完成會輸出 `sync_run_id`、requested、created、updated、failed 與 skipped；可用 `sync_run_id` 對照資料庫中的同步紀錄。有單片失敗時 exit code 為 `2`，缺 Token 為 `3`，TMDb 請求失敗為 `4`。

## API 範例

```http
GET /api/v1/movies?keyword=Batman&page=1&page_size=20
GET /api/v1/movies?genre=Action&min_vote_average=7.5
GET /api/v1/movies?year=2025&sort_by=popularity&sort_order=desc
GET /api/v1/movies/27205
GET /api/v1/movies/27205/images
GET /api/v1/movies/27205/images?image_type=poster&language=zh
GET /api/v1/genres
GET /api/v1/stats/overview
GET /api/v1/stats/genres
GET /api/v1/stats/years
GET /api/v1/stats/top-rated?min_vote_count=100
GET /api/v1/stats/hidden-gems?max_vote_count=1000
GET /api/v1/export/movies.csv
```

成功回應使用 `{ "success": true, "data": ..., "meta": ... }`；預期錯誤使用 `{ "success": false, "error": { "code": ..., "message": ... } }`。更多範例見 [docs/api_examples.md](docs/api_examples.md)。

## TMDb Movie Image Gallery

先同步已存在於本機資料庫的電影圖片中繼資料：

```powershell
python -m app.cli sync-images --tmdb-id 27205
python -m app.cli sync-images --tmdb-id 27205 --include-image-language "zh,en,null"
```

再透過 API 取得 gallery：

```http
GET /api/v1/movies/27205/images
GET /api/v1/movies/27205/images?image_type=backdrop
GET /api/v1/movies/27205/images?language=null
```

資料庫只保存 `file_path`、類型、尺寸、語言、評分與稽核時間。`original_url` 於 API 回應時依 `TMDB_IMAGE_BASE_URL` 動態組合；本專案不下載、不代理、不快取、不以 BLOB 保存 TMDb 圖片。圖片 endpoint 與 URL 組合方式依 [TMDb Movie Images API](https://developer.themoviedb.org/reference/movie-images) 及 [TMDb Image Basics](https://developer.themoviedb.org/docs/image-basics) 實作。

## CSV 匯出

CLI 寫入指定檔案：

```powershell
python -m app.cli export-movies --output exports/movies.csv
```

API 則下載目前資料庫中的所有電影：

```powershell
Invoke-WebRequest http://127.0.0.1:8000/api/v1/export/movies.csv -OutFile exports/movies.csv
```

## 資料分析

`python -m app.cli analyze` 以 JSON 顯示電影總數、平均評分、平均片長、年份範圍、類型與年份分布、Top 10、冷門佳片及缺漏欄位。冷門佳片預設條件是評分至少 7.5、票數 50 至 1000；API query parameters 可調整門檻。

## 測試與程式品質

```powershell
python -m ruff check .
python -m pytest
```

測試使用 `httpx.MockTransport` 與 in-memory SQLite，完全不需要 `.env` 或真實 Token，也不呼叫外部網路。

## 專案結構

```text
app/
├── api/routes/       # 薄 FastAPI routes
├── db/               # Engine、session 與 ORM models
├── repositories/     # SQL 查詢與 upsert
├── schemas/          # Pydantic response models
├── services/         # TMDb、ETL、分析、CSV
├── utils/            # retry、logging、日期工具
├── cli.py
├── config.py
└── main.py
frontend/              # Vue 3、Vite、TypeScript 單頁應用
├── src/api/           # FastAPI typed client
├── src/components/    # 搜尋、卡片、分頁、詳情元件
└── src/types/         # 前後端資料型別
tests/                 # mock 與整合測試
docs/                  # 架構、schema、API 範例
data/                  # SQLite runtime data（不進 Git）
exports/               # 產出 CSV（不進 Git）
```

## 設計原則與資料品質

- API route 不直接撰寫 SQL；query 置於 repository，流程置於 service。
- TMDb `tmdb_id` 有 unique constraint，重跑採更新而非重複插入。
- 每次同步先建立 `sync_runs`，完成後寫入狀態與計數；單片及頁面錯誤另存於 `sync_errors`。
- 圖片以 `(movie_id, image_type, file_path)` 唯一鍵 upsert，重跑不產生重複中繼資料。
- 上游缺少 overview、poster、runtime 等值時保留 `NULL`，不製造假值。
- 無效日期安全轉為 `NULL`；保留原始語言與原始片名以利追溯。
- 每部電影個別 commit；批次中的壞資料 rollback 後記錄 log，其他電影繼續。
- Token 只存在環境設定，錯誤與 log 不輸出 Token。

更完整的分層責任與取捨見 [docs/architecture.md](docs/architecture.md)。

## TMDb 使用與限制

本專案不爬取 TMDb HTML，不使用 Selenium 或 Playwright；所有遠端資料皆經官方 API。圖片功能只提供 TMDb CDN URL，不重新散布圖片檔案。請遵循 TMDb attribution 與 API 使用條款。大量同步時應降低 pages、尊重 rate limit，遇 `429` 或暫時性 `5xx` 時程式會指數退避重試。

## 後續方向

- PostgreSQL 與 Alembic migration
- 排程增量更新與同步工作紀錄
- 進階統計圖表與收藏清單
- Docker Compose 開發環境
- GitHub Actions lint 與測試
- 欄位級資料品質規則與觀測指標
- 多語言資料表與原始 API payload 歸檔

## License

原始碼採 [MIT License](LICENSE)；TMDb 資料與圖片仍受 TMDb 各自條款約束。

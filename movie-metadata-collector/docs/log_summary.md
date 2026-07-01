# Movie Metadata Collector — 執行紀錄

執行日期：2026-06-30  
執行環境：Windows 11、PowerShell、Python 3.14.5  
專案目錄：`movie-metadata-collector/`

> 安全說明：本紀錄不包含 `.env` 內容、TMDb access token 或其他秘密。個人化絕對路徑以 `<workspace>`、`<attachment-path>` 代替；重複且過長的 HTTP log／traceback 已摘要。

## 1. 讀取需求與檢查環境

### 1.1 讀取附件需求

```powershell
Get-Content -Raw -LiteralPath '<attachment-path>\pasted-text.txt'
```

結果：第一次輸出發生 UTF-8 顯示錯置，改以 Python 檢查原始 bytes 與編碼。

```powershell
@'
from pathlib import Path
p = Path(r'<attachment-path>\pasted-text.txt')
b = p.read_bytes()
print(b[:80])
for enc in ['utf-8', 'utf-8-sig', 'cp950', 'big5']:
    try:
        s = b.decode(enc)
        print(enc, s[:100].encode('unicode_escape').decode())
    except Exception as e:
        print(enc, type(e).__name__)
'@ | python -
```

結果：確認附件為 UTF-8，需求內容成功還原。

### 1.2 檢查工作區與 Python

```powershell
Get-ChildItem -Force
rg --files -g '!*.pyc' -g '!__pycache__'
python --version
python -m pip --version
git status --short --branch
```

結果：

- 工作區起初為空。
- Python：`3.14.5`
- pip：`26.1.1`
- 當時目錄尚未初始化為 Git repository。

## 2. 建立專案

### 2.1 建立資料夾

```powershell
$dirs = @(
  'movie-metadata-collector',
  'movie-metadata-collector\app',
  'movie-metadata-collector\app\api\routes',
  'movie-metadata-collector\app\db',
  'movie-metadata-collector\app\schemas',
  'movie-metadata-collector\app\services',
  'movie-metadata-collector\app\repositories',
  'movie-metadata-collector\app\utils',
  'movie-metadata-collector\data',
  'movie-metadata-collector\exports',
  'movie-metadata-collector\tests',
  'movie-metadata-collector\docs'
)
foreach ($dir in $dirs) {
  New-Item -ItemType Directory -Force -Path $dir | Out-Null
}
```

結果：成功建立專案骨架。

### 2.2 建立與修改檔案

使用 patch 操作建立下列主要模組：

```text
app/
├── api/routes/health.py
├── api/routes/movies.py
├── api/routes/genres.py
├── api/routes/stats.py
├── api/routes/export.py
├── db/database.py
├── db/models.py
├── repositories/movie_repository.py
├── repositories/genre_repository.py
├── schemas/movie.py
├── schemas/genre.py
├── schemas/stats.py
├── services/tmdb_client.py
├── services/movie_sync_service.py
├── services/analytics_service.py
├── services/export_service.py
├── utils/retry.py
├── utils/logging.py
├── utils/datetime_utils.py
├── cli.py
├── config.py
├── main.py
└── main_errors.py
```

同時建立：

```text
.env.example
.gitignore
pyproject.toml
requirements.txt
README.md
LICENSE
docs/architecture.md
docs/database_schema.md
docs/api_examples.md
tests/conftest.py
tests/test_tmdb_client.py
tests/test_movie_sync_service.py
tests/test_movie_api.py
tests/test_analytics_service.py
tests/test_export_service.py
```

結果：完成 TMDb ETL、SQLite／SQLAlchemy、FastAPI、CLI、CSV、分析、測試及文件。

## 3. 安裝相依套件

### 3.1 檢查既有套件

```powershell
python -c "import fastapi,httpx,sqlalchemy,pydantic_settings,pandas,pytest,ruff; print('dependencies: ok')"
```

結果：失敗，最初缺少 `httpx` 等套件。

### 3.2 第一次安裝

```powershell
python -m pip install -e ".[dev]"
```

結果：沙箱網路被拒絕，無法連線 PyPI。

允許網路後再次執行：

```powershell
python -m pip install -e ".[dev]"
```

結果：部分安裝完成，但長時間未結束，因此停止該程序並改為個別安裝。

### 3.3 個別安裝

```powershell
python -m pip install --user httpx
python -m pip install --user SQLAlchemy pydantic-settings pytest ruff
```

結果：成功安裝：

- `httpx 0.28.1`
- `SQLAlchemy 2.0.51`
- `pydantic-settings 2.14.2`
- `pytest 9.1.1`
- `ruff 0.15.20`
- 以及必要的間接相依套件

`fastapi 0.136.3`、`pandas 3.0.3`、`uvicorn 0.49.0` 亦已可用。

### 3.4 Editable install 嘗試

```powershell
python -m pip install --user --no-build-isolation -e .
```

結果：目前 Python 安裝缺少 `setuptools.build_meta`，editable install 未完成。專案仍可在專案目錄中以 `python -m ...` 正常執行；全新虛擬環境會依 `pyproject.toml` 安裝 build dependency。

## 4. 初次測試與修正

### 4.1 Ruff

```powershell
python -m ruff check .
```

結果：Windows Application Control 封鎖 Ruff 執行檔，錯誤為：

```text
OSError: [WinError 4551] 應用程式控制原則已封鎖此檔案。
```

曾嘗試在沙箱外執行及將 Ruff 暫存至 `C:\tmp`，仍受本機政策限制。`pyproject.toml` 中的 Ruff 規則已設定完成。

### 4.2 第一次 pytest

```powershell
python -m pytest
```

結果：測試載入失敗，原因為 SQLAlchemy 多對多關聯表誤用 ORM `mapped_column`：

```text
sqlalchemy.exc.ArgumentError: 'SchemaItem' object expected,
got MappedColumn
```

修正：`movie_genres` association table 改用 SQLAlchemy Core `Column`。

### 4.3 第二次 pytest

```powershell
python -m pytest
```

結果：

```text
.......... [100%]
10 passed, 1 warning
```

之後補上 timeout、HTTP 429、HTTP 500 測試，再次執行：

```powershell
python -m pytest
```

結果：

```text
............ [100%]
12 passed, 1 warning
```

警告來自目前 FastAPI／Starlette TestClient 的上游 deprecation，不影響執行結果。

## 5. CLI、CSV、編譯與 API Smoke Test

### 5.1 初始化資料庫

```powershell
python -m app.cli init-db
```

結果：

```text
Database initialized: sqlite:///./data/movie_metadata.db
```

### 5.2 分析空資料庫

```powershell
python -m app.cli analyze
```

結果：成功輸出 JSON；當時電影總數為 0，其餘統計為空陣列或 `null`。

### 5.3 CSV 匯出

```powershell
python -m app.cli export-movies --output exports/smoke-test.csv
```

結果：成功產生 `exports/smoke-test.csv`。

### 5.4 Python 編譯檢查

```powershell
python -m compileall -q app tests
```

結果：通過，無語法錯誤。

### 5.5 FastAPI health 與 OpenAPI

```powershell
@'
from fastapi.testclient import TestClient
from app.main import app
with TestClient(app) as client:
    response = client.get('/health')
    print(response.status_code, response.json())
    print('openapi paths:', len(client.get('/openapi.json').json()['paths']))
'@ | python -
```

結果：

```text
200 {'status': 'ok', 'database': 'connected'}
openapi paths: 10
```

## 6. TMDb Access Token 驗證與同步

### 6.1 第一次同步類型

```powershell
python -m app.cli sync-genres
```

第一次結果：沙箱網路被拒絕。

允許連線後再次執行，TMDb 回傳：

```text
HTTP/1.1 401 Unauthorized
TMDb error 401: Invalid API key
```

### 6.2 安全格式檢查

執行不顯示 token 內容的檢查，只輸出存在與否、長度、空白、引號和格式判斷。

結果：當時值長度為 32，判斷為 TMDb API Key，而非 API Read Access Token。未輸出實際值。

### 6.3 更新 access token 後同步類型

```powershell
python -m app.cli sync-genres
```

結果：

```text
HTTP/1.1 200 OK
Sync result: {
  'requested': 19,
  'created': 19,
  'updated': 0,
  'failed': 0,
  'skipped': 0
}
```

### 6.4 第一次同步三頁熱門電影

```powershell
python -m app.cli sync-popular --pages 3
```

結果：TMDb detail 與 credits 請求皆成功，但真實資料揭露同一人物同時存在於 cast／crew 時的 pending ORM 重複建立問題：

```text
sqlite3.IntegrityError: UNIQUE constraint failed: people.tmdb_id
```

批次結果：

```text
requested: 60
created: 48
updated: 0
failed: 12
skipped: 0
```

每部電影使用獨立 transaction，因此失敗的 12 部 rollback，其餘 48 部安全寫入。

### 6.5 修正人物重複建立

修改 `MovieRepository.upsert()`：在單部電影的 upsert transaction 中，以 `tmdb_id` 建立 `people_cache`，確保同一人物即使同時是演員與導演，也重用同一個 ORM instance。

回歸測試加入同一人物同時為 cast／director 的案例：

```powershell
python -m pytest
```

結果：

```text
12 passed, 1 warning
```

### 6.6 第二次同步三頁熱門電影

```powershell
python -m app.cli sync-popular --pages 3
```

結果：

```text
requested: 60
created: 12
updated: 48
failed: 0
skipped: 0
```

先前 rollback 的 12 部成功補齊；已存在的 48 部正確更新，證明同步具 idempotency。

### 6.7 最終資料筆數

```powershell
@'
from sqlalchemy import func, select
from app.db.database import SessionLocal
from app.db.models import Genre, Movie, MovieCredit, Person
with SessionLocal() as db:
    print({
        'movies': db.scalar(select(func.count(Movie.id))),
        'genres': db.scalar(select(func.count(Genre.id))),
        'people': db.scalar(select(func.count(Person.id))),
        'credits': db.scalar(select(func.count(MovieCredit.id))),
    })
'@ | python -
```

結果：

```text
movies: 60
genres: 19
people: 1797
credits: 1881
```

## 7. 啟動 Web 專案

### 7.1 檢查連接埠

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen
```

結果：初次檢查時 port 8000 可用。

### 7.2 第一次背景啟動

```powershell
Start-Process -FilePath 'python' `
  -ArgumentList @('-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8000') `
  -WorkingDirectory '<workspace>\movie-metadata-collector' `
  -WindowStyle Hidden `
  -PassThru `
  -RedirectStandardOutput '<workspace>\movie-metadata-collector\data\uvicorn.stdout.log' `
  -RedirectStandardError '<workspace>\movie-metadata-collector\data\uvicorn.stderr.log'
```

結果：沙箱結束後背景 process 未持續存在。

### 7.3 沙箱外背景啟動

以相同參數在允許的背景環境再次執行 `Start-Process`。

結果：Uvicorn 成功持續執行。

### 7.4 Web 驗證

```powershell
Invoke-WebRequest -Uri 'http://127.0.0.1:8000/health' -UseBasicParsing
Invoke-WebRequest -Uri 'http://127.0.0.1:8000/docs' -UseBasicParsing
Invoke-WebRequest -Uri 'http://127.0.0.1:8000/api/v1/movies?page=1&page_size=1' -UseBasicParsing
```

結果：

```text
/health                  200 OK
/docs                    200 OK
/api/v1/movies           200 OK
```

內建瀏覽器當時沒有可用的 in-app browser instance，因此未自動開啟頁面；HTTP 驗證均通過。

## 8. 最終狀態

```text
TMDb authentication     OK
Genre sync              19 records
Movie sync              60 records
People                  1,797 records
Credits                 1,881 records
Failed sync             0
pytest                  12 passed
Python compile          passed
FastAPI health          200 OK
Swagger UI              http://127.0.0.1:8000/docs
Movie API               http://127.0.0.1:8000/api/v1/movies
```

Ruff 是唯一未能在本機執行完成的檢查，原因為 Windows Application Control 政策，而非 lint 指令或專案載入失敗。

## 9. TMDb Movie Image Gallery（2026-07-01）

### 9.1 修改前基線

依序完成專案結構、ORM、database、TMDb client、同步 service、repositories、routes、schemas、CLI、config、tests、README 與 migration 狀態盤點。專案沒有 Alembic；既有 SQLite 使用 `Base.metadata.create_all()`，因此本次只新增資料表，不刪除或重建資料庫。

```powershell
python -m pytest -q
python -m ruff check .
```

基線結果：`20 passed`，Ruff `All checks passed`。

### 9.2 實作內容

- 新增 `movie_images` ORM model，只保存 image type、file path、尺寸、語言、評分及時間戳。
- 唯一鍵為 `(movie_id, image_type, file_path)`。
- TMDb client 新增 `GET /movie/{movie_id}/images` metadata 請求。
- MovieImageRepository 負責 snapshot upsert、去重與 stale metadata 清理。
- `MovieSyncService.sync_images()` 沿用 `sync_runs`／`sync_errors`。
- CLI 新增 `sync-images --tmdb-id ...`。
- FastAPI 新增 `GET /api/v1/movies/{tmdb_id}/images`。
- API 可用 `image_type` 與 `language` 篩選，並回傳動態組合的 original URL。
- `.env.example` 新增非機密的 `TMDB_IMAGE_BASE_URL`；既有 `.env` 未覆寫。

### 9.3 安全邊界

本功能不下載、代理、快取或重新散布圖片，不建立 BLOB 欄位，不使用瀏覽器自動化或 HTML 爬蟲。測試明確檢查 image table 不含 `blob`、`binary`、`content`、`data` 欄位；所有測試使用 mock，不讀取或輸出真實 Token。

### 9.4 自動化驗證

```powershell
python -m pytest -q
python -m ruff check .
```

實作後結果：`26 passed`，Ruff `All checks passed`。

### 9.5 Schema、OpenAPI 與 live 驗證

```powershell
python -m app.cli init-db
python -m app.cli sync-images --help
python -m compileall -q app tests
```

結果：既有 SQLite 未刪除或重建，`create_all` 新增 `movie_images`。實際欄位為 `id`、`movie_id`、`image_type`、`file_path`、`aspect_ratio`、`width`、`height`、`iso_639_1`、`vote_average`、`vote_count`、`collected_at`、`updated_at`。

OpenAPI 已包含 `/api/v1/movies/{tmdb_id}/images` 與 `MovieImageGalleryResponse`；對本機已有但尚未同步圖片的電影呼叫 gallery，回傳 HTTP 200 與空集合。

第一次 live command 使用 TMDb 27205，但該電影不存在目前正式 SQLite（只存在測試 fixture），因此依資料完整性規則拒絕建立孤兒 image rows，並正確留下 failed `sync_run #4`。改用正式資料庫既有的 TMDb 1169516 時，外部網路核准停在命令啟動層，沒有建立 Python 程序、沒有新增 sync run，也沒有下載圖片。所有功能行為已由 mock integration tests 完整驗證。

## 10. Vue 3 電影展示首頁（2026-07-01）

### 10.1 實作內容

- 建立獨立 `frontend/`，使用 Vue 3、Vite、TypeScript 與原生 CSS。
- 首頁支援關鍵字搜尋、類型／年份／最低評分篩選、排序、分頁及重新載入。
- 電影卡片提供 poster fallback、評分、年份與類型；詳情視窗整合電影 detail 與 image gallery API。
- 建立 typed API client、loading／empty／error 狀態、搜尋 debounce、響應式版面與 reduced-motion 支援。
- 電影列表與詳情補上安全組合的 `poster_url`、`backdrop_url`；既有欄位與 response envelope 保持相容。
- FastAPI 加入可設定的本機 Vite CORS origins，未新增平行 app、資料庫或同步流程。

### 10.2 驗證結果

```powershell
python -m pytest -q
python -m ruff check .
cd frontend
npm.cmd run type-check
npm.cmd run build
```

後端結果為 `29 passed`、Ruff `All checks passed`；前端 TypeScript 檢查與 Vite production build 均成功。背景啟動後，`/health`、電影列表 API 與 Vue 首頁皆回應 HTTP 200，API 對 `http://127.0.0.1:5173` 正確回傳 CORS header。內建 in-app browser 當下不可用，因此沒有宣稱完成瀏覽器自動點擊測試。

詳情 API live 驗證曾發現 `MovieDetail` 重複傳入 `backdrop_path` 而回傳 HTTP 500；移除重複參數並加入既有電影詳情回歸測試後，`GET /api/v1/movies/1169516` 已回傳 HTTP 200，且包含正確的 `poster_url` 與 `backdrop_url`。

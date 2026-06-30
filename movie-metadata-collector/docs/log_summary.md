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

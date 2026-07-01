# Movie Metadata Collector 專案架構圖

本文件以 Mermaid 描述 Movie Metadata Collector 的系統元件、分層、ETL 流程、API 時序與資料庫關聯。

> 預覽提示：Mermaid 圖需要支援 Mermaid 的 Markdown renderer。GitHub 可直接顯示；若 VS Code 只顯示程式碼區塊，請啟用支援 Mermaid 的 Markdown 預覽功能。

## 1. 系統整體架構

```mermaid
graph TD
    subgraph external["External"]
        TMDb["TMDb API"]
        Browser["Browser"]
    end

    subgraph application["Movie Metadata Collector"]
        CLI["Command Line Interface"]
        Vue["Vue 3 + TypeScript SPA"]
        API["FastAPI Routes"]
        Client["TMDb Client"]
        Sync["Movie Sync Service"]
        Analytics["Analytics Service"]
        Export["Export Service"]
        ImageService["Movie Image Service"]
        Schemas["Pydantic Schemas"]

        subgraph data_access["Data Access"]
            MovieRepo["Movie Repository"]
            GenreRepo["Genre Repository"]
            ImageRepo["Movie Image Repository"]
            Session["SQLAlchemy Session"]
            Models["ORM Models"]
        end
    end

    subgraph storage["Storage"]
        DB[("SQLite Database")]
        CSV["CSV Exports"]
    end

    TMDb <-->|"HTTPS JSON"| Client
    Browser --> Vue
    Vue -->|"REST JSON"| API
    Vue -->|"Image URL"| TMDb
    CLI --> Sync
    CLI --> Analytics
    CLI --> Export
    Sync --> Client
    Sync --> MovieRepo
    Sync --> GenreRepo
    Sync --> ImageRepo
    API --> MovieRepo
    API --> GenreRepo
    API --> Analytics
    API --> Export
    API --> ImageService
    API --> Schemas
    MovieRepo --> Session
    GenreRepo --> Session
    ImageRepo --> Session
    ImageService --> ImageRepo
    Analytics --> Session
    Export --> Session
    Session --> Models
    Models --> DB
    Export --> CSV
```

## 2. 元件分層架構

目前專案採輕量分層設計。同步流程由 service 協調 repository；電影與類型查詢 route 直接呼叫 repository；統計及匯出 route 則呼叫對應 service。

```mermaid
graph LR
    subgraph entry["Entry Layer"]
        Routes["FastAPI Routes"]
        CLIEntry["CLI"]
    end

    subgraph service_layer["Service Layer"]
        TMDbClient["TMDb Client"]
        SyncService["Movie Sync Service"]
        AnalyticsService["Analytics Service"]
        ExportService["Export Service"]
        ImageService["Movie Image Service"]
    end

    subgraph repository_layer["Repository Layer"]
        MovieRepository["Movie Repository"]
        GenreRepository["Genre Repository"]
        ImageRepository["Movie Image Repository"]
    end

    subgraph persistence["Persistence Layer"]
        DBSession["SQLAlchemy Session"]
        ORM["ORM Models"]
        SQLite[("SQLite")]
    end

    subgraph support["Contracts and Utilities"]
        Pydantic["Pydantic Schemas"]
        Utils["Retry, Logging, Date Utilities"]
    end

    Routes --> MovieRepository
    Routes --> GenreRepository
    Routes --> AnalyticsService
    Routes --> ExportService
    Routes --> ImageService
    Routes --> Pydantic
    CLIEntry --> SyncService
    CLIEntry --> AnalyticsService
    CLIEntry --> ExportService
    SyncService --> TMDbClient
    SyncService --> MovieRepository
    SyncService --> GenreRepository
    SyncService --> ImageRepository
    MovieRepository --> DBSession
    GenreRepository --> DBSession
    ImageRepository --> DBSession
    ImageService --> ImageRepository
    AnalyticsService --> DBSession
    ExportService --> DBSession
    DBSession --> ORM
    ORM --> SQLite
    TMDbClient -.-> Utils
    SyncService -.-> Utils
```

| 層級 | 對應程式 | 主要職責 |
|---|---|---|
| Entry | `app/api/routes/`, `app/cli.py` | 解析輸入、HTTP 回應、CLI 輸出 |
| Service | `app/services/` | TMDb 整合、ETL、分析、CSV 匯出 |
| Repository | `app/repositories/` | SQLAlchemy 查詢與 upsert |
| Persistence | `app/db/` | Engine、Session、ORM mapping |
| Contract | `app/schemas/` | Pydantic 回應模型與序列化 |
| Utility | `app/utils/` | retry、logging、日期處理 |

## 3. ETL 電影同步流程

適用於 `sync-popular`、`sync-search` 與 `sync-movie`。

```mermaid
graph TD
    Start(["啟動同步任務"]) --> FetchPage["取得電影清單"]
    FetchPage --> HTTPStatus{"HTTP 狀態"}
    HTTPStatus -->|"429 或 5xx"| Retry["指數退避後重試"]
    Retry --> FetchPage
    HTTPStatus -->|"非暫時性錯誤"| APIError["回報 TMDb API 錯誤"]
    HTTPStatus -->|"200 OK"| SelectMovie["逐一處理電影"]

    SelectMovie --> Detail["取得電影詳情"]
    Detail --> Credits["取得演員與導演"]
    Credits --> Normalize["正規化欄位並保留缺漏值"]
    Normalize --> ParseDate["安全解析日期"]
    ParseDate --> UpsertMovie["Upsert Movie"]
    UpsertMovie --> UpsertGenres["Upsert Genres and Relations"]
    UpsertGenres --> UpsertPeople["Upsert People and Credits"]

    UpsertPeople --> Success{"單片處理成功"}
    Success -->|"Yes"| Commit[("Commit Transaction")]
    Success -->|"No"| Rollback["Rollback and Log Error"]
    Commit --> NextMovie{"還有下一部電影"}
    Rollback --> NextMovie
    NextMovie -->|"Yes"| SelectMovie
    NextMovie -->|"No"| NextPage{"還有下一頁"}
    NextPage -->|"Yes"| FetchPage
    NextPage -->|"No"| End(["結束同步任務"])
    APIError --> End
```

### 交易策略

- 每部電影各自使用一個 transaction。
- detail、genres、people 與 credits 全部成功才 commit。
- 單片失敗會 rollback 並留下 log，不污染其他電影。
- `tmdb_id` 使用 unique constraint，重跑同步時採更新而非重複新增。

### 圖片中繼資料流程

```mermaid
graph LR
    ImageCLI["sync-images CLI"] --> SyncService["Movie Sync Service"]
    SyncService --> TMDbImages["TMDb Movie Images API"]
    TMDbImages --> Metadata["backdrops, logos, posters JSON"]
    Metadata --> ImageRepo["Movie Image Repository"]
    ImageRepo --> ImageTable[("movie_images metadata only")]
    ImageTable --> GalleryService["Movie Image Service"]
    GalleryService --> GalleryAPI["GET /movies/{tmdb_id}/images"]
    GalleryAPI --> URL["Computed TMDb CDN URL"]
```

此流程不包含圖片下載、代理、快取或 BLOB 儲存。

## 4. 電影列表 API 時序

以 `GET /api/v1/movies?genre=Action` 為例。

```mermaid
sequenceDiagram
    autonumber
    participant Client
    participant Router as Movies Route
    participant Repo as Movie Repository
    participant DB as SQLite
    participant Schema as Movie Summary Schema

    Client->>Router: GET /api/v1/movies?genre=Action
    Router->>Router: 驗證 query parameters
    Router->>Repo: list_movies(filters)
    Repo->>DB: SELECT with filters and pagination
    DB-->>Repo: ORM movie rows
    Repo-->>Router: movies and total
    Router->>Schema: model_validate and model_dump
    Schema-->>Router: JSON-ready data
    Router-->>Client: 200 success, data, meta
```

## 5. 資料庫 ERD

```mermaid
erDiagram
    MOVIES ||--o{ MOVIE_GENRES : has
    GENRES ||--o{ MOVIE_GENRES : classifies
    MOVIES ||--o{ MOVIE_CREDITS : has
    MOVIES ||--o{ MOVIE_IMAGES : has
    PEOPLE ||--o{ MOVIE_CREDITS : receives
    SYNC_RUNS ||--o{ SYNC_ERRORS : records

    MOVIES {
        int id PK
        int tmdb_id UK
        string title
        string original_title
        text overview
        date release_date
        int runtime
        string original_language
        float popularity
        float vote_average
        int vote_count
        datetime collected_at
        datetime updated_at
    }

    GENRES {
        int id PK
        int tmdb_id UK
        string name
    }

    MOVIE_GENRES {
        int movie_id PK, FK
        int genre_id PK, FK
    }

    PEOPLE {
        int id PK
        int tmdb_id UK
        string name
        string known_for_department
        string profile_path
    }

    MOVIE_CREDITS {
        int id PK
        int movie_id FK
        int person_id FK
        string credit_type
        string character_name
        string job
        string department
        int display_order
    }

    MOVIE_IMAGES {
        int id PK
        int movie_id FK
        string image_type
        string file_path
        float aspect_ratio
        int width
        int height
        string iso_639_1
        float vote_average
        int vote_count
        datetime collected_at
        datetime updated_at
    }

    SYNC_RUNS {
        int id PK
        string sync_type
        string status
        json parameters
        int requested
        int created
        int updated
        int failed
        int skipped
        datetime started_at
        datetime completed_at
    }

    SYNC_ERRORS {
        int id PK
        int sync_run_id FK
        int tmdb_id
        int page
        string stage
        string error_type
        text message
        datetime occurred_at
    }
```

完整欄位說明請參考 [database_schema.md](database_schema.md)。API 使用範例請參考 [api_examples.md](api_examples.md)。

## 6. 主要執行入口

```text
Vue 3
└── frontend/src/main.ts
    └── App.vue
        ├── SearchFilters
        ├── MovieCard
        ├── PaginationControls
        └── MovieDetailModal

FastAPI
└── app/main.py
    └── app/api/routes/*

CLI
└── app/cli.py
    ├── init-db
    ├── sync-genres
    ├── sync-popular
    ├── sync-search
    ├── sync-movie
    ├── sync-images
    ├── export-movies
    └── analyze
```

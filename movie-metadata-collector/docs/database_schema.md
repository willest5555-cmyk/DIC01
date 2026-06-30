# Database Schema

## `movies`

以內部 `id` 作關聯鍵、`tmdb_id` 作穩定外部唯一鍵。包含標題、簡介、上映日、片長、語言、熱度、評分票數、圖片路徑、狀態、官網、IMDb ID，以及 `collected_at` / `updated_at` 稽核欄位。

## `genres`

`tmdb_id` 唯一，名稱可於後續同步更新。電影與類型是多對多，由 `movie_genres` 的複合主鍵防止重複關聯。

## `people`

人物以 `tmdb_id` 唯一辨識，保留姓名、known-for department 與 profile path。演員與工作人員共用同一人物表，避免重複。

## `movie_credits`

連接電影與人物。`credit_type` 是 `cast` 或 `crew`；演員保留 `character_name` 與 `display_order`，本版 crew 只收藏 `job = Director` 的資料。

## `sync_runs`

每次 `sync-genres`、`sync-popular`、`sync-search` 或 `sync-movie` 都會先建立一筆任務紀錄。

| 欄位 | 說明 |
|---|---|
| `id` | 同步任務主鍵，也是 CLI 回傳的 `sync_run_id` |
| `sync_type` | `genres`、`popular`、`search` 或 `movie` |
| `status` | `running`、`succeeded`、`completed_with_errors` 或 `failed` |
| `parameters` | JSON 格式的 pages、language、query 或 tmdb_id |
| `requested` | 嘗試處理的電影／類型筆數 |
| `created` | 新增筆數 |
| `updated` | 更新筆數 |
| `failed` | 失敗筆數 |
| `skipped` | 批次內無效或重複的摘要筆數 |
| `started_at` | 任務開始時間（UTC） |
| `completed_at` | 任務完成時間（UTC）；執行中為 NULL |

## `sync_errors`

保存可追溯至 `sync_runs` 的失敗明細。包含 `tmdb_id`、page、stage、exception type、message 與 occurred_at。Token 與 Authorization header 不會寫入錯誤內容。

`sync_runs` 與 `sync_errors` 是一對多關係；刪除 run 時，其 errors 會一併刪除。

SQLite 資料庫預設位於 `data/movie_metadata.db`，已被 `.gitignore` 排除。

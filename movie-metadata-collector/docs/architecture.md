# Architecture

## 分層責任

| Layer | Responsibility |
|---|---|
| `frontend` | Vue 3 UI、互動狀態、typed API client |
| `api/routes` | HTTP 參數、status code、response envelope |
| `services` | TMDb 整合、ETL 流程、分析與匯出規則 |
| `repositories` | SQLAlchemy 查詢、filter、upsert |
| `db` | Engine、session lifecycle、ORM mapping |
| `schemas` | 對外 Pydantic contract |

依賴方向由 HTTP/CLI 向 service、repository、database 單向前進。FastAPI route 不知道 TMDb 的傳輸細節，TMDb client 也不知道資料庫，因此可分別測試和替換。

## 前端整合邊界

`frontend/` 是獨立的 Vue 3 + TypeScript SPA，以 `VITE_API_BASE_URL` 呼叫既有 FastAPI，不直接讀取 SQLite 或 TMDb。電影列表回應額外提供 `poster_url` 與 `backdrop_url`，URL 由後端依安全白名單組合；圖片二進位仍由瀏覽器直接向 TMDb CDN 載入。FastAPI CORS 僅開放設定中的前端 origin，預設為本機 Vite 的 `localhost:5173` 與 `127.0.0.1:5173`。

## 交易策略

任務開始時先 commit 一筆狀態為 `running` 的 `sync_runs`。類型同步是一筆短交易；電影批次則以單部電影為交易界線：detail 與 credits 都成功且完成正規化後才 commit。若單片失敗，先 rollback 電影變更，再用新 transaction 寫入 `sync_errors` 並繼續下一片。最後更新 run 狀態與總計數。這個策略讓失敗稽核紀錄不會被資料 rollback 一併清除。

## 圖片中繼資料邊界

`sync-images` 使用既有 TMDb client、MovieSyncService 與 sync audit，將 API 回傳的 backdrops、logos、posters 交給 MovieImageRepository upsert。MovieImageService 只負責 gallery 查詢與 URL 組合。SQLite 不保存圖片 binary，FastAPI 也不代理或快取 CDN 回應。

## Retry 邊界

只重試 transport error、HTTP 429 與 5xx；401、404 等非暫時錯誤立即回報。預設最多三次並採 `base_delay * 2^attempt`。API Token 永不進入 log。

## 可維護性取捨

目前用 `create_all` 讓教學與本機啟動保持直接。進入多人或正式部署後，應加入 Alembic migration；切換 PostgreSQL 時 repository 與 service 不需重寫。

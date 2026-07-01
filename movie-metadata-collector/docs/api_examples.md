# API Examples

## Health

```http
GET /health
```

```json
{"status":"ok","database":"connected"}
```

## Movie collection

```http
GET /api/v1/movies?keyword=Batman&page=1&page_size=20
```

`sort_by` 支援 `title`、`release_date`、`popularity`、`vote_average`、`vote_count`；`sort_order` 支援 `asc` 與 `desc`。`page_size` 最大為 100。

可用 query parameters：

| 參數 | 規則 |
|---|---|
| `page` | 從 1 開始 |
| `page_size` | 1 至 100 |
| `keyword` | 搜尋 title 與 original_title |
| `genre` | 不分大小寫的完整類型名稱 |
| `year` | 上映年份，1870 至 2100 |
| `min_vote_average` | 0 至 10 |
| `sort_by` | Swagger 列出的欄位 allowlist |
| `sort_order` | `asc` 或 `desc` |

```json
{
  "success": true,
  "data": [],
  "meta": {
    "page": 1,
    "page_size": 20,
    "total": 0,
    "total_pages": 0
  }
}
```

## Standard error

```json
{
  "success": false,
  "error": {
    "code": "MOVIE_NOT_FOUND",
    "message": "找不到指定的電影資料"
  }
}
```

## Movie image gallery

圖片同步只取得 TMDb JSON 中繼資料：

```powershell
python -m app.cli sync-images --tmdb-id 27205 --include-image-language "zh,en,null"
```

```http
GET /api/v1/movies/27205/images
GET /api/v1/movies/27205/images?image_type=poster
GET /api/v1/movies/27205/images?language=null
```

```json
{
  "success": true,
  "data": {
    "tmdb_id": 27205,
    "title": "Inception",
    "images": [
      {
        "image_type": "poster",
        "file_path": "/example.jpg",
        "original_url": "https://image.tmdb.org/t/p/original/example.jpg",
        "aspect_ratio": 0.667,
        "width": 1000,
        "height": 1500,
        "iso_639_1": "en",
        "vote_average": 5.2,
        "vote_count": 8
      }
    ]
  },
  "meta": {
    "total": 1,
    "backdrops": 0,
    "logos": 0,
    "posters": 1
  }
}
```

API 不下載或代理 `original_url` 指向的圖片。

## Hidden gems

```http
GET /api/v1/stats/hidden-gems?min_vote_average=7.5&min_vote_count=50&max_vote_count=1000&limit=10
```

## Export

```http
GET /api/v1/export/movies.csv
```

回應使用 UTF-8 BOM，並帶 `Content-Disposition: attachment; filename="movies.csv"`。

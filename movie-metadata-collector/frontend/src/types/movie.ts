export interface Genre {
  tmdb_id: number
  name: string
}

export interface Credit {
  name: string
  tmdb_id: number
  credit_type: 'cast' | 'crew'
  character_name: string | null
  job: string | null
  department: string | null
  display_order: number | null
}

export interface MovieSummary {
  tmdb_id: number
  title: string
  original_title: string | null
  release_date: string | null
  original_language: string | null
  popularity: number | null
  vote_average: number | null
  vote_count: number | null
  poster_path: string | null
  backdrop_path: string | null
  poster_url: string | null
  backdrop_url: string | null
  genres: Genre[]
}

export interface MovieDetail extends MovieSummary {
  overview: string | null
  runtime: number | null
  status: string | null
  homepage: string | null
  imdb_id: string | null
  directors: Credit[]
  top_cast: Credit[]
  collected_at: string
  updated_at: string
}

export type ImageType = 'backdrop' | 'logo' | 'poster'

export interface MovieImage {
  image_type: ImageType
  file_path: string
  original_url: string
  aspect_ratio: number | null
  width: number | null
  height: number | null
  iso_639_1: string | null
  vote_average: number | null
  vote_count: number | null
}

export interface MovieListMeta {
  page: number
  page_size: number
  total: number
  total_pages: number
}

export interface MovieFilters {
  page: number
  pageSize: number
  keyword: string
  genre: string
  year: string
  minVoteAverage: string
  sortBy: 'title' | 'release_date' | 'popularity' | 'vote_average' | 'vote_count'
  sortOrder: 'asc' | 'desc'
}

export interface ApiEnvelope<T, M = Record<string, never>> {
  success: true
  data: T
  meta: M
}

export interface ApiErrorEnvelope {
  success: false
  error: {
    code: string
    message: string
  }
}

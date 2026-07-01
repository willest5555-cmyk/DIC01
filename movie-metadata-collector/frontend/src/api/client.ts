import type {
  ApiEnvelope,
  ApiErrorEnvelope,
  Genre,
  MovieDetail,
  MovieFilters,
  MovieImage,
  MovieListMeta,
  MovieSummary,
} from '../types/movie'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000').replace(
  /\/$/,
  '',
)

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly code = 'API_ERROR',
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

async function request<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { Accept: 'application/json' },
    signal,
  })
  const payload = (await response.json()) as T | ApiErrorEnvelope
  if (!response.ok) {
    const apiError = payload as ApiErrorEnvelope
    throw new ApiError(
      apiError.error?.message ?? `API request failed (${response.status})`,
      response.status,
      apiError.error?.code,
    )
  }
  return payload as T
}

export async function getMovies(
  filters: MovieFilters,
  signal?: AbortSignal,
): Promise<ApiEnvelope<MovieSummary[], MovieListMeta>> {
  const params = new URLSearchParams({
    page: String(filters.page),
    page_size: String(filters.pageSize),
    sort_by: filters.sortBy,
    sort_order: filters.sortOrder,
  })
  if (filters.keyword.trim()) params.set('keyword', filters.keyword.trim())
  if (filters.genre) params.set('genre', filters.genre)
  if (filters.year) params.set('year', filters.year)
  if (filters.minVoteAverage) params.set('min_vote_average', filters.minVoteAverage)
  return request(`/api/v1/movies?${params.toString()}`, signal)
}

export async function getGenres(signal?: AbortSignal): Promise<ApiEnvelope<Genre[], { total: number }>> {
  return request('/api/v1/genres', signal)
}

export async function getMovieDetail(
  tmdbId: number,
  signal?: AbortSignal,
): Promise<ApiEnvelope<MovieDetail>> {
  return request(`/api/v1/movies/${tmdbId}`, signal)
}

interface ImageGalleryData {
  tmdb_id: number
  title: string
  images: MovieImage[]
}

interface ImageGalleryMeta {
  total: number
  backdrops: number
  logos: number
  posters: number
}

export async function getMovieImages(
  tmdbId: number,
  signal?: AbortSignal,
): Promise<ApiEnvelope<ImageGalleryData, ImageGalleryMeta>> {
  return request(`/api/v1/movies/${tmdbId}/images`, signal)
}

export async function getHealth(signal?: AbortSignal): Promise<{ status: string; database: string }> {
  return request('/health', signal)
}

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'

import { getGenres, getHealth, getMovieDetail, getMovieImages, getMovies } from './api/client'
import MovieCard from './components/MovieCard.vue'
import MovieDetailModal from './components/MovieDetailModal.vue'
import PaginationControls from './components/PaginationControls.vue'
import SearchFilters from './components/SearchFilters.vue'
import type { Genre, MovieDetail, MovieFilters, MovieImage, MovieListMeta, MovieSummary } from './types/movie'

const movies = ref<MovieSummary[]>([])
const genres = ref<Genre[]>([])
const meta = ref<MovieListMeta>({ page: 1, page_size: 12, total: 0, total_pages: 0 })
const loading = ref(true)
const error = ref('')
const apiOnline = ref(false)
const detailOpen = ref(false)
const detailLoading = ref(false)
const detailError = ref('')
const selectedMovie = ref<MovieDetail | null>(null)
const selectedImages = ref<MovieImage[]>([])

const filters = reactive<MovieFilters>({
  page: 1,
  pageSize: 12,
  keyword: '',
  genre: '',
  year: '',
  minVoteAverage: '',
  sortBy: 'popularity',
  sortOrder: 'desc',
})

let movieController: AbortController | null = null
let detailController: AbortController | null = null
let searchTimer: ReturnType<typeof setTimeout> | null = null

const featured = computed(() => movies.value[0] ?? null)
const resultLabel = computed(() => {
  if (loading.value) return '正在讀取電影資料…'
  if (meta.value.total === 0) return '沒有符合條件的電影'
  return `共 ${meta.value.total.toLocaleString()} 部電影 · 第 ${meta.value.page} / ${meta.value.total_pages} 頁`
})

async function loadMovies(options: { scroll?: boolean } = {}) {
  movieController?.abort()
  movieController = new AbortController()
  loading.value = true
  error.value = ''
  try {
    const response = await getMovies({ ...filters }, movieController.signal)
    movies.value = response.data
    meta.value = response.meta
    if (options.scroll) {
      document.querySelector('#catalog')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  } catch (reason) {
    if (reason instanceof DOMException && reason.name === 'AbortError') return
    error.value = reason instanceof Error ? reason.message : '無法取得電影列表'
  } finally {
    loading.value = false
  }
}

async function loadGenres() {
  try {
    genres.value = (await getGenres()).data
  } catch {
    genres.value = []
  }
}

async function checkHealth() {
  try {
    const health = await getHealth()
    apiOnline.value = health.status === 'ok' && health.database === 'connected'
  } catch {
    apiOnline.value = false
  }
}

function updateFilters(next: MovieFilters) {
  const keywordChanged = next.keyword !== filters.keyword
  Object.assign(filters, next, { page: 1 })
  if (searchTimer) clearTimeout(searchTimer)
  if (keywordChanged) {
    searchTimer = setTimeout(() => loadMovies(), 360)
  } else {
    void loadMovies()
  }
}

function changePage(page: number) {
  filters.page = page
  void loadMovies({ scroll: true })
}

async function openMovie(movie: MovieSummary) {
  detailController?.abort()
  detailController = new AbortController()
  detailOpen.value = true
  detailLoading.value = true
  detailError.value = ''
  selectedMovie.value = null
  selectedImages.value = []
  try {
    const [detailResult, imagesResult] = await Promise.allSettled([
      getMovieDetail(movie.tmdb_id, detailController.signal),
      getMovieImages(movie.tmdb_id, detailController.signal),
    ])
    if (detailResult.status === 'rejected') throw detailResult.reason
    selectedMovie.value = detailResult.value.data
    if (imagesResult.status === 'fulfilled') selectedImages.value = imagesResult.value.data.images
  } catch (reason) {
    if (reason instanceof DOMException && reason.name === 'AbortError') return
    detailError.value = reason instanceof Error ? reason.message : '無法取得電影詳情'
  } finally {
    detailLoading.value = false
  }
}

function closeMovie() {
  detailController?.abort()
  detailOpen.value = false
  selectedMovie.value = null
  selectedImages.value = []
}

onMounted(() => {
  void Promise.all([loadMovies(), loadGenres(), checkHealth()])
})

onBeforeUnmount(() => {
  movieController?.abort()
  detailController?.abort()
  if (searchTimer) clearTimeout(searchTimer)
})
</script>

<template>
  <div class="site-shell">
    <header class="site-header">
      <a class="brand" href="#top" aria-label="CineIndex 首頁">
        <span class="brand-mark" aria-hidden="true"><i></i><i></i><i></i></span>
        <span>CINE<strong>INDEX</strong></span>
      </a>
      <nav class="header-nav" aria-label="主要導覽">
        <a href="#catalog">電影片單</a>
        <a href="http://127.0.0.1:8000/docs" target="_blank" rel="noopener noreferrer">API 文件</a>
      </nav>
      <div class="api-status" :class="{ online: apiOnline }">
        <span></span>{{ apiOnline ? '資料庫連線中' : 'API 未連線' }}
      </div>
    </header>

    <main id="top">
      <section class="hero" :class="{ 'has-backdrop': featured?.backdrop_url }">
        <div
          class="hero-backdrop"
          :style="featured?.backdrop_url ? { backgroundImage: `url(${featured.backdrop_url})` } : undefined"
        ></div>
        <div class="hero-grain" aria-hidden="true"></div>
        <div class="hero-content">
          <div class="hero-index" aria-hidden="true">VOL. 01 / LOCAL ARCHIVE</div>
          <div class="hero-copy">
            <p class="eyebrow light">YOUR PERSONAL MOVIE ARCHIVE</p>
            <h1>探索電影，<br /><em>找到下一部。</em></h1>
            <p class="hero-intro">
              從本機 TMDb 收藏中搜尋、篩選與整理你的觀看片單。資料清楚，選片簡單。
            </p>
            <button v-if="featured" class="hero-cta" type="button" @click="openMovie(featured)">
              <span>本期焦點</span>
              <strong>{{ featured.title }}</strong>
              <i aria-hidden="true">→</i>
            </button>
          </div>
          <div v-if="featured" class="hero-meta">
            <span>FEATURED / {{ featured.release_date?.slice(0, 4) || 'N/A' }}</span>
            <strong>{{ featured.vote_average?.toFixed(1) || '—' }}</strong>
            <small>TMDb SCORE</small>
          </div>
        </div>
      </section>

      <section id="catalog" class="catalog-section">
        <SearchFilters :model-value="filters" :genres="genres" @update:model-value="updateFilters" />

        <div class="catalog-toolbar">
          <div>
            <p class="eyebrow">BROWSE THE ARCHIVE</p>
            <h2>電影片單</h2>
          </div>
          <p>{{ resultLabel }}</p>
        </div>

        <div v-if="error" class="state-panel error-state">
          <span aria-hidden="true">!</span>
          <div><h3>無法連線電影資料庫</h3><p>{{ error }}</p></div>
          <button type="button" @click="loadMovies()">重新嘗試</button>
        </div>

        <div v-else-if="loading" class="movie-grid" aria-label="正在載入電影">
          <div v-for="item in 8" :key="item" class="movie-skeleton">
            <div></div><span></span><span></span>
          </div>
        </div>

        <div v-else-if="movies.length" class="movie-grid">
          <MovieCard
            v-for="(movie, index) in movies"
            :key="movie.tmdb_id"
            :movie="movie"
            :index="index"
            @select="openMovie"
          />
        </div>

        <div v-else class="state-panel empty-state">
          <div class="empty-orbit" aria-hidden="true"><span></span></div>
          <h3>片庫裡暫時沒有這部電影</h3>
          <p>換個關鍵字，或清除部分篩選條件再試一次。</p>
        </div>

        <PaginationControls
          :page="meta.page"
          :total-pages="meta.total_pages"
          @change="changePage"
        />
      </section>
    </main>

    <footer class="site-footer">
      <div class="brand footer-brand"><span class="brand-mark"><i></i><i></i><i></i></span><span>CINE<strong>INDEX</strong></span></div>
      <p>Movie Metadata Collector · FastAPI × Vue 3</p>
      <p>資料與圖片來源：TMDb API</p>
    </footer>

    <MovieDetailModal
      v-if="detailOpen"
      :movie="selectedMovie"
      :images="selectedImages"
      :loading="detailLoading"
      :error="detailError"
      @close="closeMovie"
    />
  </div>
</template>

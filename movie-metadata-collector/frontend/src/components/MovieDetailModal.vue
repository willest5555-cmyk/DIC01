<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted } from 'vue'

import type { MovieDetail, MovieImage } from '../types/movie'

const props = defineProps<{
  movie: MovieDetail | null
  images: MovieImage[]
  loading: boolean
  error: string
}>()
const emit = defineEmits<{ close: [] }>()

const gallery = computed(() =>
  props.images
    .filter((image) => image.image_type !== 'logo')
    .sort((left, right) => (right.vote_count ?? 0) - (left.vote_count ?? 0))
    .slice(0, 6),
)

function displayImageUrl(url: string, imageType: MovieImage['image_type']) {
  return url.replace('/original/', imageType === 'backdrop' ? '/w780/' : '/w500/')
}

function formatRuntime(minutes: number | null) {
  if (!minutes) return '片長未提供'
  const hours = Math.floor(minutes / 60)
  const remainder = minutes % 60
  return hours ? `${hours} 小時 ${remainder} 分` : `${remainder} 分`
}

function handleKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape') emit('close')
}

onMounted(() => {
  document.body.classList.add('modal-open')
  window.addEventListener('keydown', handleKeydown)
})

onBeforeUnmount(() => {
  document.body.classList.remove('modal-open')
  window.removeEventListener('keydown', handleKeydown)
})
</script>

<template>
  <div class="modal-layer" role="presentation" @mousedown.self="emit('close')">
    <section class="detail-modal" role="dialog" aria-modal="true" aria-labelledby="detail-title">
      <button class="modal-close" type="button" aria-label="關閉電影詳情" @click="emit('close')">
        <span aria-hidden="true">×</span>
      </button>

      <div v-if="loading" class="modal-loading">
        <span class="loader-ring" aria-hidden="true"></span>
        <p>正在整理電影檔案…</p>
      </div>

      <div v-else-if="error" class="modal-error">
        <p class="eyebrow">COULDN'T LOAD</p>
        <h2>電影資料暫時無法取得</h2>
        <p>{{ error }}</p>
        <button class="primary-button" type="button" @click="emit('close')">返回片單</button>
      </div>

      <template v-else-if="movie">
        <div
          class="modal-hero"
          :style="movie.backdrop_url ? { backgroundImage: `url(${movie.backdrop_url})` } : undefined"
        >
          <div class="modal-hero-overlay"></div>
          <div class="modal-title-block">
            <div class="detail-kicker">
              <span>{{ movie.release_date?.slice(0, 4) || '年份未定' }}</span>
              <span>{{ formatRuntime(movie.runtime) }}</span>
              <span>{{ movie.original_language?.toUpperCase() || 'N/A' }}</span>
            </div>
            <h2 id="detail-title">{{ movie.title }}</h2>
            <p v-if="movie.original_title && movie.original_title !== movie.title">
              {{ movie.original_title }}
            </p>
          </div>
        </div>

        <div class="modal-content">
          <aside class="detail-poster-column">
            <img
              v-if="movie.poster_url"
              :src="movie.poster_url"
              :alt="`${movie.title} 海報`"
              class="detail-poster"
            />
            <div v-else class="detail-poster poster-fallback"><span>{{ movie.title[0] }}</span></div>
            <div class="detail-rating">
              <strong>{{ movie.vote_average?.toFixed(1) ?? '—' }}</strong>
              <span>觀眾評分</span>
              <small>{{ (movie.vote_count ?? 0).toLocaleString() }} 票</small>
            </div>
          </aside>

          <div class="detail-body">
            <div class="genre-row detail-genres">
              <span v-for="genre in movie.genres" :key="genre.tmdb_id">{{ genre.name }}</span>
            </div>

            <section class="detail-section">
              <p class="eyebrow">SYNOPSIS</p>
              <p class="overview-copy">{{ movie.overview || '目前尚無劇情簡介。' }}</p>
            </section>

            <div class="people-grid">
              <section class="detail-section">
                <p class="eyebrow">DIRECTED BY</p>
                <p class="people-list">
                  {{ movie.directors.map((person) => person.name).join('、') || '資料未提供' }}
                </p>
              </section>
              <section class="detail-section">
                <p class="eyebrow">TOP CAST</p>
                <p class="people-list">
                  {{ movie.top_cast.slice(0, 5).map((person) => person.name).join('、') || '資料未提供' }}
                </p>
              </section>
            </div>

            <section v-if="gallery.length" class="detail-section gallery-section">
              <div class="gallery-heading">
                <div>
                  <p class="eyebrow">IMAGE ARCHIVE</p>
                  <h3>劇照與海報</h3>
                </div>
                <span>{{ images.length }} 張中繼資料</span>
              </div>
              <div class="gallery-strip">
                <a
                  v-for="image in gallery"
                  :key="`${image.image_type}-${image.file_path}`"
                  :href="image.original_url"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  <img
                    :src="displayImageUrl(image.original_url, image.image_type)"
                    :alt="`${movie.title} ${image.image_type}`"
                    loading="lazy"
                  />
                </a>
              </div>
            </section>
          </div>
        </div>
      </template>
    </section>
  </div>
</template>

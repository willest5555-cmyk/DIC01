<script setup lang="ts">
import { computed } from 'vue'

import type { MovieSummary } from '../types/movie'

const props = defineProps<{ movie: MovieSummary; index: number }>()
const emit = defineEmits<{ select: [movie: MovieSummary] }>()

const releaseYear = computed(() => props.movie.release_date?.slice(0, 4) ?? '待定')
const rating = computed(() =>
  props.movie.vote_average === null ? '—' : props.movie.vote_average.toFixed(1),
)
</script>

<template>
  <article
    class="movie-card"
    :style="{ '--card-delay': `${Math.min(index, 9) * 45}ms` }"
    tabindex="0"
    role="button"
    :aria-label="`查看 ${movie.title} 詳情`"
    @click="emit('select', movie)"
    @keydown.enter="emit('select', movie)"
    @keydown.space.prevent="emit('select', movie)"
  >
    <div class="poster-frame">
      <img
        v-if="movie.poster_url"
        class="poster-image"
        :src="movie.poster_url"
        :alt="`${movie.title} 電影海報`"
        loading="lazy"
      />
      <div v-else class="poster-fallback" aria-hidden="true">
        <span>{{ movie.title.slice(0, 1) }}</span>
        <small>NO POSTER</small>
      </div>
      <div class="rating-badge" :aria-label="`評分 ${rating}`">
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <path d="m10 1.8 2.35 4.76 5.25.76-3.8 3.7.9 5.23L10 13.78l-4.7 2.47.9-5.23-3.8-3.7 5.25-.76L10 1.8Z" />
        </svg>
        {{ rating }}
      </div>
      <div class="card-reveal"><span>查看詳情</span><span aria-hidden="true">↗</span></div>
    </div>

    <div class="card-copy">
      <div class="card-kicker">
        <span>{{ releaseYear }}</span>
        <span class="dot">•</span>
        <span>{{ movie.original_language?.toUpperCase() || 'N/A' }}</span>
      </div>
      <h3>{{ movie.title }}</h3>
      <p v-if="movie.original_title && movie.original_title !== movie.title" class="original-title">
        {{ movie.original_title }}
      </p>
      <div class="genre-row">
        <span v-for="genre in movie.genres.slice(0, 2)" :key="genre.tmdb_id">{{ genre.name }}</span>
        <span v-if="movie.genres.length === 0">未分類</span>
      </div>
    </div>
  </article>
</template>

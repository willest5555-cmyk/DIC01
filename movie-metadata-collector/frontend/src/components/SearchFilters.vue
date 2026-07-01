<script setup lang="ts">
import { computed } from 'vue'

import type { Genre, MovieFilters } from '../types/movie'

const props = defineProps<{ modelValue: MovieFilters; genres: Genre[] }>()
const emit = defineEmits<{
  'update:modelValue': [filters: MovieFilters]
}>()

const hasActiveFilters = computed(
  () =>
    Boolean(props.modelValue.keyword) ||
    Boolean(props.modelValue.genre) ||
    Boolean(props.modelValue.year) ||
    Boolean(props.modelValue.minVoteAverage) ||
    props.modelValue.sortBy !== 'popularity' ||
    props.modelValue.sortOrder !== 'desc',
)

function update<K extends keyof MovieFilters>(key: K, value: MovieFilters[K]) {
  emit('update:modelValue', { ...props.modelValue, [key]: value })
}

function reset() {
  emit('update:modelValue', {
    ...props.modelValue,
    page: 1,
    keyword: '',
    genre: '',
    year: '',
    minVoteAverage: '',
    sortBy: 'popularity',
    sortOrder: 'desc',
  })
}
</script>

<template>
  <section class="filter-panel" aria-labelledby="filter-title">
    <div class="filter-heading">
      <div>
        <p class="eyebrow">CURATE YOUR FEED</p>
        <h2 id="filter-title">找到今晚的電影</h2>
      </div>
      <button v-if="hasActiveFilters" class="reset-button" type="button" @click="reset">
        清除條件
      </button>
    </div>

    <div class="filter-grid">
      <label class="field search-field">
        <span>搜尋片名</span>
        <div class="input-shell">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <circle cx="11" cy="11" r="6.5" />
            <path d="m16 16 4.2 4.2" />
          </svg>
          <input
            :value="modelValue.keyword"
            type="search"
            placeholder="例如：Batman、Inception…"
            autocomplete="off"
            @input="update('keyword', ($event.target as HTMLInputElement).value)"
          />
        </div>
      </label>

      <label class="field">
        <span>電影類型</span>
        <select
          :value="modelValue.genre"
          @change="update('genre', ($event.target as HTMLSelectElement).value)"
        >
          <option value="">全部類型</option>
          <option v-for="genre in genres" :key="genre.tmdb_id" :value="genre.name">
            {{ genre.name }}
          </option>
        </select>
      </label>

      <label class="field compact-field">
        <span>上映年份</span>
        <input
          :value="modelValue.year"
          type="number"
          inputmode="numeric"
          min="1870"
          max="2100"
          placeholder="全部"
          @change="update('year', ($event.target as HTMLInputElement).value)"
        />
      </label>

      <label class="field compact-field">
        <span>最低評分</span>
        <select
          :value="modelValue.minVoteAverage"
          @change="update('minVoteAverage', ($event.target as HTMLSelectElement).value)"
        >
          <option value="">不限</option>
          <option value="6">6.0+</option>
          <option value="7">7.0+</option>
          <option value="7.5">7.5+</option>
          <option value="8">8.0+</option>
        </select>
      </label>

      <label class="field sort-field">
        <span>排序方式</span>
        <div class="sort-controls">
          <select
            :value="modelValue.sortBy"
            @change="update('sortBy', ($event.target as HTMLSelectElement).value as MovieFilters['sortBy'])"
          >
            <option value="popularity">熱門程度</option>
            <option value="vote_average">觀眾評分</option>
            <option value="vote_count">評分人數</option>
            <option value="release_date">上映日期</option>
            <option value="title">電影名稱</option>
          </select>
          <button
            type="button"
            class="order-button"
            :title="modelValue.sortOrder === 'desc' ? '目前為降冪' : '目前為升冪'"
            @click="update('sortOrder', modelValue.sortOrder === 'desc' ? 'asc' : 'desc')"
          >
            <span aria-hidden="true">{{ modelValue.sortOrder === 'desc' ? '↓' : '↑' }}</span>
            {{ modelValue.sortOrder === 'desc' ? '高至低' : '低至高' }}
          </button>
        </div>
      </label>
    </div>
  </section>
</template>

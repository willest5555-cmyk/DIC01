<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{ page: number; totalPages: number }>()
const emit = defineEmits<{ change: [page: number] }>()

const pages = computed(() => {
  if (props.totalPages <= 1) return []
  const start = Math.max(1, Math.min(props.page - 2, props.totalPages - 4))
  const end = Math.min(props.totalPages, start + 4)
  return Array.from({ length: end - start + 1 }, (_, index) => start + index)
})
</script>

<template>
  <nav v-if="totalPages > 1" class="pagination" aria-label="電影分頁">
    <button
      type="button"
      class="page-arrow"
      :disabled="page <= 1"
      aria-label="上一頁"
      @click="emit('change', page - 1)"
    >
      ←
    </button>
    <button
      v-for="item in pages"
      :key="item"
      type="button"
      class="page-number"
      :class="{ active: item === page }"
      :aria-current="item === page ? 'page' : undefined"
      @click="emit('change', item)"
    >
      {{ String(item).padStart(2, '0') }}
    </button>
    <button
      type="button"
      class="page-arrow"
      :disabled="page >= totalPages"
      aria-label="下一頁"
      @click="emit('change', page + 1)"
    >
      →
    </button>
  </nav>
</template>

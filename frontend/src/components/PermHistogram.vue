<script setup>
import { computed } from 'vue'

const props = defineProps({
  nullScores: { type: Array, default: () => [] },
  observed: { type: Number, default: null },
  bins: { type: Number, default: 16 },
})

const hist = computed(() => {
  const scores = props.nullScores.filter((x) => typeof x === 'number')
  if (!scores.length) return null

  const lo = Math.min(...scores, props.observed ?? Infinity)
  const hi = Math.max(...scores, props.observed ?? -Infinity)
  const pad = (hi - lo) * 0.04 || 0.01
  const min = lo - pad
  const max = hi + pad
  const n = props.bins
  const width = (max - min) / n
  const counts = Array.from({ length: n }, () => 0)
  for (const s of scores) {
    let i = Math.floor((s - min) / width)
    if (i >= n) i = n - 1
    if (i < 0) i = 0
    counts[i] += 1
  }
  const maxCount = Math.max(...counts, 1)
  const bars = counts.map((c, i) => ({
    i,
    count: c,
    x0: min + i * width,
    x1: min + (i + 1) * width,
    mid: min + (i + 0.5) * width,
    h: c / maxCount,
  }))

  return { min, max, maxCount, bars, n: scores.length }
})

const W = 560
const H = 180
const pad = { t: 16, r: 16, b: 36, l: 36 }
const innerW = W - pad.l - pad.r
const innerH = H - pad.t - pad.b

function xScale(v) {
  if (!hist.value) return pad.l
  return pad.l + ((v - hist.value.min) / (hist.value.max - hist.value.min)) * innerW
}

function barY(h) {
  return pad.t + innerH * (1 - h)
}
</script>

<template>
  <div v-if="hist" class="w-full overflow-x-auto">
    <svg :viewBox="`0 0 ${W} ${H}`" class="w-full max-w-xl" role="img" aria-label="Histograma de permutaciones">
      <!-- axis -->
      <line
        :x1="pad.l"
        :y1="pad.t + innerH"
        :x2="pad.l + innerW"
        :y2="pad.t + innerH"
        class="stroke-border"
        stroke-width="1"
      />

      <g v-for="b in hist.bars" :key="b.i">
        <rect
          :x="xScale(b.x0) + 1"
          :y="barY(b.h)"
          :width="Math.max(xScale(b.x1) - xScale(b.x0) - 2, 1)"
          :height="innerH * b.h"
          class="fill-muted-foreground/35"
          rx="1"
        />
      </g>

      <!-- observed marker -->
      <g v-if="observed != null">
        <line
          :x1="xScale(observed)"
          :y1="pad.t"
          :x2="xScale(observed)"
          :y2="pad.t + innerH"
          class="stroke-primary"
          stroke-width="2"
          stroke-dasharray="4 3"
        />
        <text
          :x="Math.min(xScale(observed) + 6, pad.l + innerW - 70)"
          :y="pad.t + 12"
          class="fill-foreground"
          font-size="11"
          font-family="ui-monospace, monospace"
        >
          obs {{ observed }}
        </text>
      </g>

      <text :x="pad.l" :y="H - 10" class="fill-muted-foreground" font-size="10" font-family="ui-monospace, monospace">
        {{ hist.min.toFixed(2) }}
      </text>
      <text
        :x="pad.l + innerW"
        :y="H - 10"
        text-anchor="end"
        class="fill-muted-foreground"
        font-size="10"
        font-family="ui-monospace, monospace"
      >
        {{ hist.max.toFixed(2) }}
      </text>
      <text
        :x="pad.l - 8"
        :y="pad.t + 10"
        text-anchor="end"
        class="fill-muted-foreground"
        font-size="9"
        font-family="ui-monospace, monospace"
      >
        {{ hist.maxCount }}
      </text>
    </svg>
    <p class="mt-1 text-xs text-muted-foreground">
      {{ hist.n }} permutaciones · línea = score del orden registrado
    </p>
  </div>
</template>

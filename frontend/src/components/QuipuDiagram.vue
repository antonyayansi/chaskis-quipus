<script setup>
import { computed, ref } from 'vue'
import { colorPaint, formatValue } from '@/lib/colors.js'

const props = defineProps({
  cords: { type: Array, default: () => [] },
  title: { type: String, default: '' },
  partition: { type: Object, default: null },
  highlightOrders: { type: Array, default: () => [] },
  /** optional: { [recorded_order]: 'Oficio' } */
  cordLabels: { type: Object, default: () => ({}) },
  selectedCordId: { type: String, default: null },
})

const emit = defineEmits(['select'])

const hoveredId = ref(null)
const tip = ref({ show: false, x: 0, y: 0, item: null })
const stage = ref(null)

const l1 = computed(() =>
  props.cords
    .filter((c) => c.okr_level === 1)
    .slice()
    .sort((a, b) => (a.recorded_order ?? 0) - (b.recorded_order ?? 0)),
)

const subsidiaries = computed(() => {
  const byParent = {}
  for (const c of props.cords.filter((x) => x.okr_level === 2 && x.parent_cord_id)) {
    ;(byParent[c.parent_cord_id] ||= []).push(c)
  }
  return byParent
})

const cutOrder = computed(() => props.partition?.cut_after_order ?? null)

/** Decimal digits → knot clusters (thousands → units, top → bottom) */
function digitPlaces(value) {
  if (value == null || Number.isNaN(Number(value))) return []
  const n = Math.max(0, Math.floor(Number(value)))
  const places = [
    { place: 1000, digit: Math.floor(n / 1000) % 10 },
    { place: 100, digit: Math.floor(n / 100) % 10 },
    { place: 10, digit: Math.floor(n / 10) % 10 },
    { place: 1, digit: n % 10 },
  ]
  return places.filter((p) => p.digit > 0)
}

function cordLabel(cord) {
  const custom = props.cordLabels?.[cord.recorded_order]
  if (custom) return custom
  return `#${cord.recorded_order}`
}

const layout = computed(() => {
  const baseGap = 42
  const left = 48
  const top = 56
  const cordH = 220
  const knotTop = top + 28
  const knotBottom = top + cordH - 36

  let x = left
  const items = []
  let prevGroup = null

  for (let i = 0; i < l1.value.length; i++) {
    const c = l1.value[i]
    const g = c.okr_group_id ?? c.group_spacing_cm ?? null
    if (i > 0 && g != null && prevGroup != null && g !== prevGroup) {
      x += 18
    } else if (i > 0 && (c.group_spacing_cm ?? 0) >= 3) {
      x += 14
    }
    prevGroup = g

    const paint = colorPaint(c.color_pattern)
    const block =
      cutOrder.value != null && c.recorded_order != null
        ? c.recorded_order <= cutOrder.value
          ? 'A'
          : 'B'
        : null

    const places = digitPlaces(c.value_status === 'available' ? c.total_value : null)
    const span = knotBottom - knotTop
    const knots = places.map((p, pi) => {
      const t = places.length === 1 ? 0.35 : pi / Math.max(places.length - 1, 1)
      const y = knotTop + t * span * 0.85
      return { ...p, y }
    })

    items.push({
      cord: c,
      x,
      paint,
      block,
      knots,
      label: cordLabel(c),
      valueText: formatValue(c),
      subs: subsidiaries.value[c.cord_id] || [],
      highlighted: props.highlightOrders.includes(c.recorded_order),
    })
    x += baseGap
  }

  const width = Math.max(x + left, 360)
  return {
    items,
    width,
    height: top + cordH + 110,
    top,
    cordH,
    left,
    primaryY: top,
  }
})

function onCordClick(item) {
  emit('select', item.cord)
}

function isActive(item) {
  return (
    props.selectedCordId === item.cord.cord_id ||
    hoveredId.value === item.cord.cord_id
  )
}

function showTip(item, event) {
  hoveredId.value = item.cord.cord_id
  const root = stage.value
  if (!root) return
  const rect = root.getBoundingClientRect()
  tip.value = {
    show: true,
    x: event.clientX - rect.left + root.scrollLeft + 14,
    y: event.clientY - rect.top + root.scrollTop + 14,
    item,
  }
}

function moveTip(item, event) {
  if (hoveredId.value !== item.cord.cord_id) return
  const root = stage.value
  if (!root) return
  const rect = root.getBoundingClientRect()
  tip.value = {
    ...tip.value,
    show: true,
    x: event.clientX - rect.left + root.scrollLeft + 14,
    y: event.clientY - rect.top + root.scrollTop + 14,
    item,
  }
}

function hideTip() {
  hoveredId.value = null
  tip.value = { show: false, x: 0, y: 0, item: null }
}

const tipPaint = computed(() => {
  const item = tip.value.item
  if (!item) return null
  return item.paint
})
</script>

<template>
  <figure class="m-0 w-full">
    <figcaption v-if="title" class="mb-2 text-sm font-medium text-foreground">
      {{ title }}
    </figcaption>
    <div ref="stage" class="relative overflow-x-auto rounded-xl border bg-background">
      <svg
        :viewBox="`0 0 ${layout.width} ${layout.height}`"
        :width="layout.width"
        class="max-w-none select-none"
        role="img"
        :aria-label="title || 'Quipu'"
      >
        <defs>
          <pattern id="cord-hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">
            <line x1="0" y1="0" x2="0" y2="6" stroke="#3f2a1d" stroke-width="2" />
            <line x1="3" y1="0" x2="3" y2="6" stroke="#8b6914" stroke-width="1.2" opacity="0.55" />
          </pattern>
          <pattern id="rope-twist" width="5" height="8" patternUnits="userSpaceOnUse">
            <path d="M0 0 L5 4 L0 8" fill="none" stroke="currentColor" stroke-width="1.1" opacity="0.35" />
          </pattern>
          <filter id="soft" x="-20%" y="-20%" width="140%" height="140%">
            <feDropShadow dx="0" dy="0.6" stdDeviation="0.5" flood-opacity="0.25" />
          </filter>
        </defs>

        <!-- Primary cord -->
        <rect
          :x="layout.left - 20"
          :y="layout.primaryY - 7"
          :width="layout.width - layout.left * 2 + 40"
          height="14"
          rx="4"
          fill="#6b4423"
        />
        <rect
          :x="layout.left - 20"
          :y="layout.primaryY - 7"
          :width="layout.width - layout.left * 2 + 40"
          height="14"
          rx="4"
          fill="url(#cord-hatch)"
          opacity="0.85"
        />

        <g v-for="item in layout.items" :key="item.cord.cord_id">
          <!-- hit area -->
          <rect
            :x="item.x - 16"
            :y="layout.primaryY - 28"
            width="32"
            :height="layout.cordH + 90"
            fill="transparent"
            class="cursor-pointer"
            @mouseenter="showTip(item, $event)"
            @mousemove="moveTip(item, $event)"
            @mouseleave="hideTip"
            @click="onCordClick(item)"
          />

          <!-- value above -->
          <text
            :x="item.x"
            :y="layout.primaryY - 16"
            text-anchor="middle"
            font-size="11"
            font-weight="700"
            :fill="isActive(item) ? '#0a0a0a' : '#3f3f46'"
            font-family="ui-sans-serif, system-ui, sans-serif"
            class="pointer-events-none"
          >
            {{ item.valueText }}
          </text>

          <!-- pendant cord body -->
          <line
            :x1="item.x"
            :y1="layout.primaryY + 6"
            :x2="item.x"
            :y2="layout.primaryY + layout.cordH"
            :stroke="item.paint.type === 'solid' ? item.paint.color : item.paint.colors[0]"
            :stroke-width="isActive(item) || item.highlighted ? 7 : 5.5"
            stroke-linecap="round"
            class="pointer-events-none"
            filter="url(#soft)"
          />
          <!-- twist overlay -->
          <line
            :x1="item.x"
            :y1="layout.primaryY + 6"
            :x2="item.x"
            :y2="layout.primaryY + layout.cordH"
            stroke="#1c1917"
            stroke-width="1.2"
            stroke-dasharray="2 3"
            opacity="0.35"
            class="pointer-events-none"
          />
          <!-- barber / stripe second color -->
          <line
            v-if="item.paint.type === 'stripe' && item.paint.colors[1]"
            :x1="item.x + 2.2"
            :y1="layout.primaryY + 6"
            :x2="item.x + 2.2"
            :y2="layout.primaryY + layout.cordH"
            :stroke="item.paint.colors[1]"
            stroke-width="2.2"
            stroke-linecap="round"
            opacity="0.9"
            class="pointer-events-none"
          />

          <!-- selection ring -->
          <circle
            v-if="isActive(item)"
            :cx="item.x"
            :cy="layout.primaryY"
            r="6"
            fill="none"
            stroke="currentColor"
            stroke-width="1.5"
          />

          <!-- knots -->
          <g v-for="(k, ki) in item.knots" :key="ki" class="pointer-events-none">
            <g v-for="n in k.digit" :key="n">
              <!-- long-knot style wraps -->
              <ellipse
                :cx="item.x"
                :cy="k.y + (n - 1) * 4.2"
                rx="7"
                ry="2.4"
                :fill="item.paint.type === 'solid' ? item.paint.color : item.paint.colors[0]"
                stroke="#1c1917"
                stroke-width="0.7"
              />
              <path
                :d="`M ${item.x - 6} ${k.y + (n - 1) * 4.2} Q ${item.x} ${k.y + (n - 1) * 4.2 - 3.5} ${item.x + 6} ${k.y + (n - 1) * 4.2}`"
                fill="none"
                stroke="#1c1917"
                stroke-width="0.85"
                opacity="0.55"
              />
            </g>
            <text
              :x="item.x + 12"
              :y="k.y + 3"
              font-size="9"
              fill="#52525b"
              font-family="ui-sans-serif, system-ui, sans-serif"
            >
              {{ k.digit * k.place }}
            </text>
          </g>

          <!-- subsidiaries as short side cords -->
          <g
            v-for="(sub, si) in item.subs"
            :key="sub.cord_id"
            class="pointer-events-none"
          >
            <line
              :x1="item.x"
              :y1="layout.primaryY + 72 + si * 18"
              :x2="item.x + 16"
              :y2="layout.primaryY + 88 + si * 18"
              stroke="#78716c"
              stroke-width="2"
              stroke-linecap="round"
            />
            <text
              :x="item.x + 20"
              :y="layout.primaryY + 91 + si * 18"
              font-size="9"
              fill="#57534e"
              font-family="ui-sans-serif, system-ui, sans-serif"
            >
              {{ formatValue(sub) }}
            </text>
          </g>

          <!-- vertical label -->
          <text
            :x="item.x + 11"
            :y="layout.primaryY + layout.cordH + 8"
            font-size="9"
            fill="#71717a"
            font-family="ui-sans-serif, system-ui, sans-serif"
            class="pointer-events-none"
            :transform="`rotate(90 ${item.x + 11} ${layout.primaryY + layout.cordH + 8})`"
          >
            {{ item.label }}
          </text>
        </g>

        <!-- partition cut -->
        <g v-if="partition && cutOrder != null" class="pointer-events-none">
          <template v-for="item in layout.items" :key="'cut-' + item.cord.cord_id">
            <line
              v-if="item.cord.recorded_order === cutOrder"
              :x1="item.x + 21"
              :y1="layout.primaryY - 24"
              :x2="item.x + 21"
              :y2="layout.primaryY + layout.cordH + 8"
              stroke="#a1a1aa"
              stroke-width="1.25"
              stroke-dasharray="5 4"
            />
          </template>
        </g>
      </svg>

      <!-- hover tooltip -->
      <div
        v-if="tip.show && tip.item"
        class="pointer-events-none absolute z-20 w-52 rounded-lg border bg-background px-3 py-2 shadow-lg"
        :style="{ left: `${tip.x}px`, top: `${tip.y}px` }"
      >
        <div class="truncate text-sm font-semibold">
          {{ tip.item.label }}
        </div>
        <div class="mt-1.5 flex items-center gap-2">
          <div
            class="size-6 shrink-0 overflow-hidden rounded border"
            aria-hidden="true"
          >
            <div
              v-if="tipPaint?.type === 'solid'"
              class="size-full"
              :style="{ background: tipPaint.color }"
            />
            <div v-else class="flex size-full flex-col">
              <div
                v-for="(col, i) in tipPaint?.colors || []"
                :key="i"
                class="flex-1"
                :style="{ background: col }"
              />
            </div>
          </div>
          <div class="min-w-0 text-[11px] leading-snug text-muted-foreground">
            <div>
              <span class="text-foreground font-mono font-medium">{{ tip.item.valueText }}</span>
              <span> · #{{ tip.item.cord.recorded_order }}</span>
            </div>
            <div class="font-mono truncate">
              {{ tip.item.cord.color_pattern || '—' }}
              <span v-if="tip.item.subs.length"> · {{ tip.item.subs.length }} sub</span>
            </div>
          </div>
        </div>
      </div>
    </div>
    <p class="mt-2 text-xs text-muted-foreground">
      Pasa el cursor para un resumen; clic para el detalle completo.
    </p>
  </figure>
</template>

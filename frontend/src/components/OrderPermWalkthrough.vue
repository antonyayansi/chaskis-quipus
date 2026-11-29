<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import {
  PlayIcon,
  RotateCcwIcon,
  ListOrderedIcon,
  ShuffleIcon,
  ChartColumnIcon,
  MinusIcon,
  BookOpenIcon,
} from '@lucide/vue'
import { Button } from '@/components/ui/button'

const props = defineProps({
  perm: { type: Object, default: null },
  quipuId: { type: String, default: '' },
  cordCount: { type: Number, default: 12 },
})

const open = ref(false)
const playing = ref(false)
const phase = ref('idle')
const shuffleN = ref(0)
const usedScores = ref(0)
const showObs = ref(false)
const order = ref([])

const N_CORDS = computed(() => Math.min(14, Math.max(8, Number(props.cordCount) || 12)))
const lengths = computed(() =>
  Array.from({ length: N_CORDS.value }, (_, i) => 28 + ((i * 17) % 42)),
)

const scores = computed(() => (props.perm?.null_scores || []).filter((x) => typeof x === 'number'))
const observed = computed(() => props.perm?.observed_score ?? null)
const pValue = computed(() => props.perm?.p_value ?? null)
const nPerm = computed(() => props.perm?.n_perm || scores.value.length)
const interpretation = computed(
  () =>
    props.perm?.interpretation ||
    'El score no supera claramente el azar de reordenar las mismas cuerdas.',
)
const significant = computed(() => Boolean(props.perm?.significant_0_05))

let timers = []
function later(fn, ms) {
  const id = setTimeout(fn, ms)
  timers.push(id)
  return id
}
function clearTimers() {
  for (const id of timers) clearTimeout(id)
  timers = []
}

function resetVisual() {
  order.value = Array.from({ length: N_CORDS.value }, (_, i) => i)
  shuffleN.value = 0
  usedScores.value = 0
  showObs.value = false
  phase.value = 'idle'
}

watch(
  () => [props.quipuId, N_CORDS.value],
  () => {
    clearTimers()
    playing.value = false
    resetVisual()
  },
  { immediate: true },
)

onBeforeUnmount(clearTimers)

function shuffleOnce() {
  const a = [...order.value]
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[a[i], a[j]] = [a[j], a[i]]
  }
  order.value = a
  shuffleN.value += 1
}

const hist = computed(() => {
  const slice = scores.value.slice(0, usedScores.value)
  const obs = observed.value
  if (!scores.value.length) return null
  const lo = Math.min(...scores.value, obs ?? Infinity)
  const hi = Math.max(...scores.value, obs ?? -Infinity)
  const pad = (hi - lo) * 0.04 || 0.01
  const min = lo - pad
  const max = hi + pad
  const n = 16
  const width = (max - min) / n
  const counts = Array.from({ length: n }, () => 0)
  for (const s of slice) {
    let i = Math.floor((s - min) / width)
    if (i >= n) i = n - 1
    if (i < 0) i = 0
    counts[i] += 1
  }
  const maxCount = Math.max(...counts, 8)
  return {
    min,
    max,
    maxCount,
    bars: counts.map((c, i) => ({
      i,
      count: c,
      h: c / maxCount,
      x0: min + i * width,
      x1: min + (i + 1) * width,
    })),
  }
})

const W = 520
const H = 168
const pad = { t: 18, r: 12, b: 28, l: 28 }
const innerW = W - pad.l - pad.r
const innerH = H - pad.t - pad.b

function xScale(v) {
  if (!hist.value) return pad.l
  return pad.l + ((v - hist.value.min) / (hist.value.max - hist.value.min)) * innerW
}

const geObs = computed(() => {
  if (observed.value == null) return 0
  return scores.value.filter((s) => s >= observed.value).length
})

const steps = computed(() => [
  {
    id: 'order',
    n: '01',
    title: 'Orden registrado',
    icon: ListOrderedIcon,
    tone: 'clay',
    body: `Tomamos las cuerdas de ${props.quipuId || 'este quipu'} en el orden del inventario. La firma de género (partición, pares, color, escala) se puntúa sobre ese orden.`,
  },
  {
    id: 'shuffle',
    n: '02',
    title: 'Mezclar el orden',
    icon: ShuffleIcon,
    tone: 'ochre',
    body: `Nivel 3: si el patrón dependiera del orden, mezclar las mismas cuerdas debería bajar el score. Hacemos ${nPerm.value} permutaciones (mismos valores, otro orden).`,
  },
  {
    id: 'hist',
    n: '03',
    title: 'Nube de azar',
    icon: ChartColumnIcon,
    tone: 'blue',
    body: 'Cada mezcla deja un puntaje. El histograma es esa nube: qué tan buena es la firma si el orden fuera casual.',
  },
  {
    id: 'obs',
    n: '04',
    title: 'Línea del original',
    icon: MinusIcon,
    tone: 'green',
    body:
      observed.value != null
        ? `La línea es el score del orden real (${Number(observed.value).toFixed(3)}). El p es la fracción de mezclas ≥ esa línea (más 1), para no coronar por suerte.`
        : 'La línea es el score del orden real.',
  },
  {
    id: 'mean',
    n: '05',
    title: 'Qué significa',
    icon: BookOpenIcon,
    tone: 'clay',
    body: significant.value
      ? `${interpretation.value} p = ${pValue.value}. El orden registrado es raro bajo el nulo: hay regularidad de género, no solo números.`
      : `${interpretation.value} p = ${pValue.value} (${geObs.value}/${nPerm.value} mezclas ≥ el original). El orden no gana al azar: priorizamos con bloques y señuelos, no con esta prueba.`,
  },
])

const activeStep = computed(() => {
  if (phase.value === 'order') return 0
  if (phase.value === 'shuffle') return 1
  if (phase.value === 'hist') return 2
  if (phase.value === 'obs') return 3
  if (phase.value === 'mean') return 4
  return -1
})

function play() {
  if (!scores.value.length) return
  clearTimers()
  open.value = true
  playing.value = true
  resetVisual()
  phase.value = 'order'

  later(() => {
    phase.value = 'shuffle'
    let k = 0
    const tick = () => {
      shuffleOnce()
      k += 1
      if (k < 10) later(tick, 160)
      else {
        phase.value = 'hist'
        let n = 0
        const fill = () => {
          n = Math.min(scores.value.length, n + Math.max(4, Math.ceil(scores.value.length / 28)))
          usedScores.value = n
          if (n < scores.value.length) later(fill, 55)
          else {
            phase.value = 'obs'
            later(() => {
              showObs.value = true
              later(() => {
                phase.value = 'mean'
                playing.value = false
              }, 700)
            }, 280)
          }
        }
        fill()
      }
    }
    tick()
  }, 900)
}

function toggle() {
  open.value = !open.value
  if (open.value && phase.value === 'idle') play()
}

function replay() {
  play()
}
</script>

<template>
  <div class="space-y-3">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div class="text-sm font-medium">Permutación de orden · firma de género</div>
      <Button size="sm" variant="outline" :disabled="!perm?.null_scores?.length" @click="toggle">
        <PlayIcon class="size-3.5" />
        Ver cómo se construye
      </Button>
    </div>

    <div
      v-if="open && perm"
      class="overflow-hidden rounded-lg border bg-muted/20"
    >
      <div class="grid gap-0 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)]">
        <div class="space-y-3 border-b p-4 lg:border-b-0 lg:border-r">
          <p class="text-[11px] uppercase tracking-wide text-muted-foreground">
            {{ quipuId }} · las mismas cuerdas, otro orden
          </p>
          <div class="flex h-28 items-end justify-center gap-[7px] px-2">
            <div
              v-for="(idx, pos) in order"
              :key="idx"
              class="relative w-[7px] rounded-full transition-all duration-200"
              :style="{
                height: `${lengths[idx]}px`,
                background:
                  phase === 'order'
                    ? 'var(--color-amber-700, #b45309)'
                    : pos < order.length / 2
                      ? 'color-mix(in srgb, var(--foreground) 55%, transparent)'
                      : 'color-mix(in srgb, var(--foreground) 28%, transparent)',
              }"
            />
          </div>
          <p class="text-center font-mono text-xs text-muted-foreground">
            <span v-if="phase === 'order'">orden del inventario</span>
            <span v-else-if="phase === 'shuffle'">mezcla {{ shuffleN }}</span>
            <span v-else>200 mezclas · valores intactos</span>
          </p>
        </div>

        <div class="p-4">
          <svg
            v-if="hist"
            :viewBox="`0 0 ${W} ${H}`"
            class="w-full"
            role="img"
            aria-label="Histograma animado de permutaciones"
          >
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
                :y="pad.t + innerH * (1 - b.h)"
                :width="Math.max(xScale(b.x1) - xScale(b.x0) - 2, 1)"
                :height="innerH * b.h"
                class="fill-foreground/30"
                rx="1"
              />
            </g>
            <g v-if="showObs && observed != null">
              <line
                :x1="xScale(observed)"
                :y1="pad.t"
                :x2="xScale(observed)"
                :y2="pad.t + innerH"
                class="stroke-amber-700 dark:stroke-amber-400"
                stroke-width="2"
                stroke-dasharray="4 3"
              />
              <text
                :x="Math.min(xScale(observed) + 6, pad.l + innerW - 86)"
                :y="pad.t + 12"
                class="fill-foreground"
                font-size="11"
                font-family="ui-monospace, monospace"
              >
                orden real {{ Number(observed).toFixed(3) }}
              </text>
            </g>
            <text :x="pad.l" :y="H - 8" class="fill-muted-foreground" font-size="10" font-family="ui-monospace, monospace">
              {{ hist.min.toFixed(2) }}
            </text>
            <text
              :x="pad.l + innerW"
              :y="H - 8"
              text-anchor="end"
              class="fill-muted-foreground"
              font-size="10"
              font-family="ui-monospace, monospace"
            >
              {{ hist.max.toFixed(2) }}
            </text>
          </svg>
          <p class="mt-1 font-mono text-[11px] text-muted-foreground">
            {{ usedScores }} / {{ nPerm }} scores
            <span v-if="showObs && pValue != null"> · p = {{ pValue }}</span>
          </p>
        </div>
      </div>

      <ol class="space-y-2 border-t p-4">
        <li
          v-for="(s, i) in steps"
          :key="s.id"
          class="step-row rounded-md px-2 py-2 transition-all"
          :class="[`tone-${s.tone}`, activeStep === i ? 'is-on' : 'is-off']"
        >
          <div class="flex items-center gap-3">
            <span class="step-ico grid size-8 shrink-0 place-items-center rounded-md">
              <component :is="s.icon" class="size-4" />
            </span>
            <span class="step-n font-mono">{{ s.n }}</span>
            <div class="text-sm font-medium leading-none">{{ s.title }}</div>
          </div>
          <p v-if="activeStep === i" class="mt-2 pl-11 text-xs leading-relaxed text-muted-foreground">
            {{ s.body }}
          </p>
        </li>
      </ol>

      <div class="flex items-center justify-between gap-2 border-t px-4 py-2">
        <p class="text-[11px] text-muted-foreground">
          Firma = 20% del score adjusted. Esta prueba no usa IA.
        </p>
        <Button size="sm" variant="ghost" :disabled="playing" @click="replay">
          <RotateCcwIcon class="size-3.5" />
          Repetir
        </Button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.step-row {
  --clay: #aa4935;
  --ochre: #c9822b;
  --blue: #496f92;
  --green: #668764;
}

.step-n {
  width: 1.6rem;
  font-size: 0.7rem;
  letter-spacing: 0.04em;
  color: var(--muted-foreground, #71717a);
}

.step-row.is-off {
  opacity: 0.48;
}

.step-row.is-on {
  background: color-mix(in srgb, var(--tone) 9%, transparent);
  box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--tone) 35%, transparent);
}

.step-ico {
  background: color-mix(in srgb, var(--tone) 14%, transparent);
  color: var(--tone);
}

.tone-clay { --tone: var(--clay); }
.tone-ochre { --tone: var(--ochre); }
.tone-blue { --tone: var(--blue); }
.tone-green { --tone: var(--green); }
</style>

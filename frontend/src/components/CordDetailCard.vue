<script setup>
import { computed } from 'vue'
import { XIcon } from '@lucide/vue'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { colorPaint } from '@/lib/colors.js'
import { BLOCK_LABEL, HUANUCO_OFFICES } from '@/lib/huanucoOffices.js'

const props = defineProps({
  cord: { type: Object, required: true },
  /** all cords of the quipu — for subsidiaries */
  cords: { type: Array, default: () => [] },
  /** show oficios from Huánuco model when order matches */
  useOffices: { type: Boolean, default: false },
})

const emit = defineEmits(['close'])

const office = computed(() => {
  if (!props.useOffices) return null
  return HUANUCO_OFFICES.find((o) => o.order === props.cord?.recorded_order) || null
})

const paint = computed(() => colorPaint(props.cord?.color_pattern))

const title = computed(() => {
  if (office.value?.oficio) return office.value.oficio
  return `Cuerda #${props.cord?.recorded_order ?? '—'}`
})

const places = computed(() => {
  const v = props.cord?.value_status === 'available' ? Number(props.cord?.total_value) : null
  if (v == null || Number.isNaN(v)) return []
  const n = Math.max(0, Math.floor(v))
  return [
    { label: 'Millares', place: 1000, digit: Math.floor(n / 1000) % 10 },
    { label: 'Centenas', place: 100, digit: Math.floor(n / 100) % 10 },
    { label: 'Decenas', place: 10, digit: Math.floor(n / 10) % 10 },
    { label: 'Unidades', place: 1, digit: n % 10 },
  ].filter((p) => p.digit > 0)
})

const subs = computed(() =>
  props.cords.filter(
    (c) => c.okr_level === 2 && c.parent_cord_id === props.cord?.cord_id,
  ),
)

const valueLabel = computed(() => {
  if (props.cord?.value_status !== 'available' || props.cord?.total_value == null) return '—'
  return String(props.cord.total_value)
})

const statusNote = computed(() => {
  const parts = []
  if (props.cord?.value_status && props.cord.value_status !== 'available') {
    parts.push('Valor incompleto o no disponible')
  }
  if (props.cord?.color_status && props.cord.color_status !== 'complete') {
    parts.push('Color incompleto en el registro')
  }
  return parts.join(' · ')
})

const blockChip = computed(() => {
  const b = office.value?.bloque
  if (b === 'estatal') return 'border-transparent bg-amber-500/15 text-amber-800 dark:text-amber-300'
  if (b === 'local') return 'border-transparent bg-teal-500/15 text-teal-800 dark:text-teal-300'
  if (b === 'excluido') return 'border-transparent bg-zinc-500/15 text-zinc-700 dark:text-zinc-300'
  return ''
})
</script>

<template>
  <div class="rounded-xl border bg-background p-4 shadow-sm">
    <div class="flex items-start justify-between gap-3">
      <div class="min-w-0 space-y-1">
        <div class="flex flex-wrap items-center gap-2">
          <h3 class="text-base font-semibold tracking-tight">{{ title }}</h3>
          <Badge variant="outline" class="font-mono text-[10px]">
            #{{ cord.recorded_order }}
          </Badge>
          <Badge v-if="office?.bloque" :class="blockChip">
            {{ BLOCK_LABEL[office.bloque] }}
          </Badge>
          <Badge
            v-if="office?.categoria"
            class="border-transparent bg-teal-500/10 text-teal-800 dark:text-teal-300"
          >
            {{ office.categoria }}
          </Badge>
        </div>
        <p v-if="statusNote" class="text-xs text-muted-foreground">{{ statusNote }}</p>
      </div>
      <Button size="icon-sm" variant="ghost" title="Cerrar" @click="emit('close')">
        <XIcon class="size-4" />
      </Button>
    </div>

    <div class="mt-4 grid gap-3 sm:grid-cols-[auto_1fr]">
      <!-- color swatch -->
      <div class="flex items-center gap-3 rounded-lg border p-3">
        <div
          class="size-12 shrink-0 overflow-hidden rounded-md border shadow-sm"
          :title="paint.label"
        >
          <div
            v-if="paint.type === 'solid'"
            class="size-full"
            :style="{ background: paint.color }"
          />
          <div v-else class="flex size-full flex-col">
            <div
              v-for="(col, i) in paint.colors"
              :key="i"
              class="flex-1"
              :style="{ background: col }"
            />
          </div>
        </div>
        <div>
          <div class="text-[11px] text-muted-foreground">Color</div>
          <div class="font-mono text-sm font-medium">{{ cord.color_pattern || '—' }}</div>
          <div class="mt-0.5 text-[10px] text-muted-foreground">
            {{ paint.type === 'stripe' ? 'Combinado' : 'Sólido' }}
          </div>
        </div>
      </div>

      <!-- value -->
      <div class="grid grid-cols-2 gap-3 sm:grid-cols-3">
        <div class="rounded-lg border p-3">
          <div class="text-[11px] text-muted-foreground">Valor</div>
          <div class="mt-0.5 font-mono text-2xl font-semibold tracking-tight">
            {{ valueLabel }}
          </div>
        </div>
        <div class="rounded-lg border p-3">
          <div class="text-[11px] text-muted-foreground">Orden</div>
          <div class="mt-0.5 font-mono text-2xl font-semibold tracking-tight">
            #{{ cord.recorded_order ?? '—' }}
          </div>
        </div>
        <div class="rounded-lg border p-3 col-span-2 sm:col-span-1">
          <div class="text-[11px] text-muted-foreground">Grupo</div>
          <div class="mt-0.5 font-mono text-lg font-medium">
            {{ cord.okr_group_id ?? '—' }}
          </div>
          <div v-if="cord.group_spacing_cm != null" class="text-[10px] text-muted-foreground">
            espaciado {{ cord.group_spacing_cm }} cm
          </div>
        </div>
      </div>
    </div>

    <!-- knot places -->
    <div v-if="places.length" class="mt-4">
      <div class="mb-2 text-xs font-medium text-muted-foreground">Lectura decimal (nudos)</div>
      <div class="flex flex-wrap gap-2">
        <div
          v-for="p in places"
          :key="p.place"
          class="min-w-[4.5rem] rounded-lg border px-3 py-2 text-center"
        >
          <div class="text-[10px] text-muted-foreground">{{ p.label }}</div>
          <div class="font-mono text-lg font-semibold">{{ p.digit }}</div>
          <div class="font-mono text-[10px] text-muted-foreground">× {{ p.place }}</div>
        </div>
      </div>
    </div>

    <!-- subsidiaries -->
    <div v-if="subs.length || office?.subsidiaria" class="mt-4">
      <div class="mb-2 text-xs font-medium text-muted-foreground">Subsidiarias</div>
      <div class="space-y-1.5">
        <div
          v-for="s in subs"
          :key="s.cord_id"
          class="flex items-center justify-between rounded-lg border px-3 py-2 text-sm"
        >
          <span class="text-muted-foreground">Nivel 2</span>
          <span class="font-mono font-medium">{{ s.total_value ?? '—' }}</span>
          <span class="font-mono text-xs text-muted-foreground">{{ s.color_pattern || '—' }}</span>
        </div>
        <div
          v-if="office?.subsidiaria && !subs.length"
          class="flex items-center justify-between rounded-lg border px-3 py-2 text-sm"
        >
          <span>{{ office.subsidiaria.oficio }}</span>
          <span class="font-mono font-medium">{{ office.subsidiaria.valor }}</span>
          <span class="font-mono text-xs text-muted-foreground">{{ office.subsidiaria.color }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

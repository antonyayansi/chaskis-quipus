<script setup>
import { computed, defineAsyncComponent, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { MoonIcon, SunIcon } from '@lucide/vue'
import QuipuDiagram from '@/components/QuipuDiagram.vue'
import CordDetailCard from '@/components/CordDetailCard.vue'
import PermHistogram from '@/components/PermHistogram.vue'
import OrderPermWalkthrough from '@/components/OrderPermWalkthrough.vue'
import EvidenceAssistant from '@/components/EvidenceAssistant.vue'
import { useTheme } from '@/lib/useTheme'

const Quipu3D = defineAsyncComponent(() => import('@/components/Quipu3D.vue'))
import { HUANUCO_OFFICES, BLOCK_LABEL, COLOR_POLICY_NOTE, LOCAL_CATEGORIES } from '@/lib/huanucoOffices.js'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'

const { isDark, toggle: toggleTheme } = useTheme()
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { Separator } from '@/components/ui/separator'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { ScrollArea, ScrollBar } from '@/components/ui/scroll-area'

const route = useRoute()
const router = useRouter()

const ranking = ref(null)
const candidates = ref({})
const permutations = ref([])
const model = ref(null)
const selectedId = ref(null)
const tab = ref('ranking')
const viewMode = ref('2d')
const loading = ref(true)
const error = ref(null)
const permDetail = ref(null)
const decoyDetail = ref(null)
const detailLoading = ref(false)
const selectedCord = ref(null)

function syncUrl() {
  const query = {}
  if (selectedId.value) query.id = selectedId.value
  if (tab.value && tab.value !== 'ranking') query.tab = tab.value
  router.replace({ query })
}

function openLeader() {
  const id = ranking.value?.ranking?.[0]?.quipu_id || 'QU0386'
  selectedId.value = id
  selectedCord.value = null
  tab.value = 'evidencia'
  syncUrl()
}

const featureLabel = {
  dual_block: 'Bloques duales',
  paired_equals: 'Pares iguales',
  terminal_summaries: 'Terminales',
  color_contrast_series: 'Color*',
  hierarchical_subtotals: 'Subtotales',
  spacing_break: 'Espaciado',
  completeness: 'Completitud',
  admin_scale: 'Escala',
}

const blockVariant = {
  estatal: 'default',
  local: 'secondary',
  excluido: 'outline',
}

const blockChipClass = {
  estatal: 'border-transparent bg-amber-500/15 text-amber-800 dark:text-amber-300',
  local: 'border-transparent bg-teal-500/15 text-teal-800 dark:text-teal-300',
  excluido: '',
}

onMounted(async () => {
  try {
    const [r, c, p, m] = await Promise.all([
      fetch('/data/ranking.json').then((x) => x.json()),
      fetch('/data/candidates.json').then((x) => x.json()),
      fetch('/data/permutations.json').then((x) => x.json()),
      fetch('/data/model.json').then((x) => x.json()),
    ])
    ranking.value = r
    candidates.value = c
    permutations.value = p
    model.value = m
    const qId = typeof route.query.id === 'string' ? route.query.id : null
    const qTab = typeof route.query.tab === 'string' ? route.query.tab : null
    selectedId.value = qId || r.ranking[0]?.quipu_id || null
    if (qTab && ['ranking', 'modelo', 'evidencia'].includes(qTab)) tab.value = qTab
    else if (qId) tab.value = 'evidencia'
  } catch (e) {
    error.value = String(e)
  } finally {
    loading.value = false
  }
})

watch(tab, () => {
  if (!loading.value) syncUrl()
})

watch(
  selectedId,
  async (id) => {
    permDetail.value = null
    decoyDetail.value = null
    if (!id) return
    detailLoading.value = true
    try {
      const [perm, decoy] = await Promise.all([
        fetch(`/data/perm_${id}.json`).then((x) => (x.ok ? x.json() : null)),
        fetch(`/data/decoy_${id}.json`).then((x) => (x.ok ? x.json() : null)),
      ])
      permDetail.value = perm
      decoyDetail.value = decoy
    } catch {
      permDetail.value = null
      decoyDetail.value = null
    } finally {
      detailLoading.value = false
    }
  },
  { immediate: true },
)

const selected = computed(() => (selectedId.value ? candidates.value[selectedId.value] : null))
const selectedPerm = computed(() =>
  permutations.value.find((p) => p.quipu_id === selectedId.value),
)
const selectedRank = computed(() =>
  (ranking.value?.ranking || []).findIndex((x) => x.quipu_id === selectedId.value),
)

const officialBlocks = computed(() => model.value?.reference?.blocks || [])

const officeLabels = computed(() => {
  const map = {}
  for (const row of HUANUCO_OFFICES) {
    map[row.order] = row.oficio
  }
  return map
})

function selectCandidate(id) {
  selectedId.value = id
  selectedCord.value = null
  tab.value = 'evidencia'
  syncUrl()
}

const leader = computed(() => ranking.value?.ranking?.[0] || null)
const topIds = computed(() => (ranking.value?.ranking || []).map((x) => x.quipu_id))

function onCordSelect(cord) {
  selectedCord.value = cord
}

function pct(x) {
  return Math.round((x ?? 0) * 100)
}
</script>

<template>
  <div class="min-h-svh bg-background text-foreground">
    <div class="sticky top-0 z-40 border-b bg-background/90 backdrop-blur-md">
      <div class="mx-auto flex w-full max-w-6xl items-center justify-between gap-3 px-4 py-2.5 sm:px-6 lg:px-8">
        <div class="flex min-w-0 items-center gap-3">
          <a href="/" class="font-heading truncate text-sm font-semibold tracking-tight sm:text-base">
            Firma <span class="text-amber-700 dark:text-amber-400">Huánuco</span>
          </a>
          <nav class="hidden items-center gap-1 text-xs text-muted-foreground md:flex">
            <button type="button" class="rounded-md px-2 py-1 hover:bg-muted hover:text-foreground" @click="tab = 'ranking'">Top 5</button>
            <button type="button" class="rounded-md px-2 py-1 hover:bg-muted hover:text-foreground" @click="tab = 'modelo'">Modelo</button>
            <button type="button" class="rounded-md px-2 py-1 hover:bg-muted hover:text-foreground" @click="openLeader">Evidencia</button>
          </nav>
        </div>
        <div class="flex items-center gap-2">
          <Button size="sm" class="hidden sm:inline-flex" @click="openLeader">
            Abrir {{ leader?.quipu_id || 'QU0386' }}
          </Button>
          <RouterLink
            to="/agente"
            class="inline-flex h-8 items-center rounded-md border border-amber-600/40 bg-amber-600 px-2.5 text-xs text-white hover:bg-amber-700 dark:border-amber-400/40 dark:bg-amber-500 dark:text-black"
          >
            Agente
          </RouterLink>
          <Button size="icon" variant="outline" class="size-8" :title="isDark ? 'Modo claro' : 'Modo oscuro'" @click="toggleTheme">
            <MoonIcon v-if="!isDark" class="size-4" />
            <SunIcon v-else class="size-4" />
          </Button>
        </div>
      </div>
    </div>

    <header class="relative overflow-hidden border-b">
      <div class="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_10%_0%,rgba(180,83,9,0.12),transparent_45%),radial-gradient(ellipse_at_90%_100%,rgba(15,118,110,0.10),transparent_40%)]" />
      <div class="relative mx-auto flex w-full max-w-6xl flex-col gap-6 px-4 py-8 sm:px-6 lg:px-8 lg:py-10">
        <div class="flex flex-wrap items-center gap-2">
          <Badge class="border-transparent bg-amber-500/15 text-amber-800 dark:text-amber-300">Hackatón Quipu 2026</Badge>
          <Badge variant="outline">Nivel 2</Badge>
          <Badge class="border-transparent bg-teal-500/15 text-teal-800 dark:text-teal-300">Firma × Kryvanta</Badge>
        </div>
        <div class="grid gap-8 lg:grid-cols-[1.2fr_0.8fr] lg:items-end">
          <div class="max-w-2xl space-y-3">
            <p class="font-heading text-4xl font-semibold tracking-tight sm:text-5xl">
              Firma Huánuco
            </p>
            <p class="text-lg text-muted-foreground">
              Respuesta primero: de 560 quipus a un Top 5 con evidencia.
              Líder <span class="font-mono font-medium text-foreground">{{ leader?.quipu_id || 'QU0386' }}</span>
              · no es desciframiento, es priorización auditable.
            </p>
            <div class="flex flex-wrap gap-2 pt-1">
              <Button @click="openLeader">Ver evidencia {{ leader?.quipu_id || 'QU0386' }}</Button>
              <Button variant="outline" @click="tab = 'ranking'">Ver Top 5</Button>
            </div>
          </div>
          <div class="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-2">
            <div class="rounded-xl border bg-card/70 p-3 backdrop-blur">
              <p class="font-heading text-2xl font-semibold">{{ ranking?.full_ranking_size || 560 }}</p>
              <p class="text-xs text-muted-foreground">evaluados</p>
            </div>
            <div class="rounded-xl border bg-card/70 p-3 backdrop-blur">
              <p class="font-heading text-2xl font-semibold text-teal-700 dark:text-teal-300">5</p>
              <p class="text-xs text-muted-foreground">candidatos</p>
            </div>
            <div class="rounded-xl border bg-card/70 p-3 backdrop-blur">
              <p class="font-mono text-2xl font-semibold">{{ leader ? (leader.adjusted ?? 0).toFixed(3) : '0.498' }}</p>
              <p class="text-xs text-muted-foreground">adjusted #1</p>
            </div>
            <div class="rounded-xl border bg-card/70 p-3 backdrop-blur">
              <p class="font-mono text-2xl font-semibold text-emerald-700 dark:text-emerald-300">0.005</p>
              <p class="text-xs text-muted-foreground">p señuelo #1</p>
            </div>
          </div>
        </div>
        <p class="text-xs text-muted-foreground">
          Score = 50% bloques + 30% sumas + 20% firma · 200 señuelos · 200 permutaciones
        </p>
      </div>
    </header>

    <main class="relative mx-auto w-full max-w-6xl px-4 py-8 sm:px-6 lg:px-8">
      <p v-if="loading" class="text-sm text-muted-foreground">Cargando…</p>
      <p v-else-if="error" class="text-sm text-destructive">{{ error }}</p>

      <Tabs v-else v-model="tab" class="gap-6">
        <TabsList>
          <TabsTrigger value="ranking">Top 5</TabsTrigger>
          <TabsTrigger value="modelo">Modelo</TabsTrigger>
          <TabsTrigger value="evidencia">Evidencia</TabsTrigger>
        </TabsList>

        <TabsContent value="ranking" class="space-y-4">
          <Card v-if="ranking?.reading">
            <CardHeader class="pb-2">
              <CardTitle class="text-base">Respuesta primero</CardTitle>
            </CardHeader>
            <CardContent class="space-y-3 text-sm text-muted-foreground">
              <p class="text-foreground">
                Top 5 del género Huánuco:
                <span class="font-mono text-sm">
                  {{ topIds.join(' · ') || '—' }}
                </span>
              </p>
              <div class="flex flex-wrap gap-2">
                <Button size="sm" @click="openLeader">Abrir líder ahora</Button>
              </div>
              <p>{{ ranking.reading }}</p>
              <div
                v-if="ranking.corpus_controls"
                class="grid gap-2 rounded-lg border p-3 font-mono text-xs sm:grid-cols-3"
              >
                <div>p_max señuelos · {{ ranking.corpus_controls.max_statistic_p }}</div>
                <div>≥3 vals/bloque · {{ ranking.corpus_controls.records_with_ge3_block_values }}</div>
                <div>media señuelos · {{ ranking.corpus_controls.decoy_ge3_mean }}</div>
              </div>
              <p class="text-xs">
                Priorizamos con evidencia. No coronamos un único quipu.
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader class="pb-3">
              <CardTitle>Top 5</CardTitle>
              <CardDescription>
                {{ ranking?.full_ranking_size }} evaluados · adjusted = 0.5·bloques + 0.3·relaciones + 0.2·género
              </CardDescription>
            </CardHeader>
            <CardContent class="p-0">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead class="w-10">#</TableHead>
                    <TableHead>Quipu</TableHead>
                    <TableHead class="text-right">Adj</TableHead>
                    <TableHead class="text-right">Bloques</TableHead>
                    <TableHead class="text-right">Rel</TableHead>
                    <TableHead class="text-right">Género</TableHead>
                    <TableHead class="text-right">spec p</TableHead>
                    <TableHead class="w-20" />
                  </TableRow>
                </TableHeader>
                <TableBody>
                  <TableRow
                    v-for="(item, i) in ranking?.ranking || []"
                    :key="item.quipu_id"
                    class="cursor-pointer"
                    @click="selectCandidate(item.quipu_id)"
                  >
                    <TableCell class="font-medium">{{ i + 1 }}</TableCell>
                    <TableCell>
                      <div class="font-medium">{{ item.quipu_id }}</div>
                      <div class="text-xs text-muted-foreground">{{ item.alias || '—' }}</div>
                    </TableCell>
                    <TableCell class="text-right font-mono text-sm">
                      {{ (item.adjusted ?? item.total_score).toFixed(3) }}
                    </TableCell>
                    <TableCell class="text-right font-mono text-xs">
                      {{ item.block_share?.toFixed(2) ?? '—' }}
                    </TableCell>
                    <TableCell class="text-right font-mono text-xs">
                      {{ item.relation_score?.toFixed(2) ?? '—' }}
                    </TableCell>
                    <TableCell class="text-right font-mono text-xs">
                      {{ item.genre_score?.toFixed(2) ?? '—' }}
                    </TableCell>
                    <TableCell class="text-right">
                      <Badge
                        :variant="item.specificity_significant ? 'default' : 'secondary'"
                        :class="item.specificity_significant ? 'border-transparent bg-emerald-500/15 text-emerald-800 dark:text-emerald-300' : ''"
                      >
                        {{ item.specificity_p ?? '—' }}
                      </Badge>
                    </TableCell>
                    <TableCell class="text-right">
                      <Button size="sm" variant="ghost" @click.stop="selectCandidate(item.quipu_id)">
                        Ver
                      </Button>
                    </TableCell>
                  </TableRow>
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="modelo" class="space-y-4">
          <Card>
            <CardHeader>
              <div class="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <CardTitle>QU1001 · Huánuco</CardTitle>
                  <CardDescription>
                    Estatal {{ model?.state_sum }} · Local {{ model?.local_sum }}
                    <span v-if="model?.reference"> · modelo ref v{{ model.reference.version }}</span>
                  </CardDescription>
                </div>
                <Badge variant="outline">referencia</Badge>
              </div>
            </CardHeader>
            <CardContent class="space-y-4">
              <div v-if="officialBlocks.length" class="grid gap-3 sm:grid-cols-2">
                <div
                  v-for="b in officialBlocks"
                  :key="b.id"
                  class="rounded-lg border p-3 text-sm"
                >
                  <div class="font-medium">{{ b.label }}</div>
                  <div class="mt-1 space-y-1 font-mono text-xs text-muted-foreground">
                    <div v-for="(rel, i) in b.relations" :key="i">
                      {{ rel.operands.join(' + ') }} = {{ rel.result }}
                    </div>
                  </div>
                </div>
              </div>

              <div
                v-if="(model?.ethno_notes || []).length"
                class="rounded-lg border p-3 text-sm text-muted-foreground"
              >
                <div class="mb-2 font-medium text-foreground">Notas etnohistóricas</div>
                <ul class="list-disc space-y-1 pl-4">
                  <li v-for="(n, i) in model.ethno_notes" :key="i">{{ n }}</li>
                </ul>
                <div class="mt-3 flex flex-wrap gap-2">
                  <Badge
                    v-for="cat in (model.local_categories || LOCAL_CATEGORIES)"
                    :key="cat"
                    variant="secondary"
                  >
                    {{ cat }}
                  </Badge>
                </div>
              </div>

              <div class="mb-3 flex gap-2">
                <Button size="sm" :variant="viewMode === '2d' ? 'default' : 'outline'" @click="viewMode = '2d'">Quipu</Button>
                <Button size="sm" :variant="viewMode === '3d' ? 'default' : 'outline'" @click="viewMode = '3d'">3D</Button>
              </div>
              <div v-if="model && viewMode === '2d'" class="space-y-3">
                <QuipuDiagram
                  :cords="model.cords"
                  :highlight-orders="[1, 2, 3, 4, 5, 6, 25]"
                  :cord-labels="officeLabels"
                  :selected-cord-id="selectedCord?.cord_id"
                  @select="onCordSelect"
                />
                <CordDetailCard
                  v-if="selectedCord"
                  :cord="selectedCord"
                  :cords="model.cords"
                  use-offices
                  @close="selectedCord = null"
                />
              </div>
              <Quipu3D
                v-else-if="model"
                :cords="model.cords"
                :highlight-orders="[1, 2, 3, 4, 5, 6, 25]"
              />
            </CardContent>
          </Card>

          <Card>
            <CardHeader class="pb-3">
              <CardTitle>Oficios del protocolo</CardTitle>
              <CardDescription>
                Visita 1549 · Alejo Rojas · corte espacial esperado entre #6 y #7
              </CardDescription>
            </CardHeader>
            <CardContent class="space-y-3 p-0">
              <p class="px-4 pt-1 text-xs text-muted-foreground">
                {{ model?.color_policy?.note || COLOR_POLICY_NOTE }}
              </p>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead class="w-14">#</TableHead>
                    <TableHead>Oficio</TableHead>
                    <TableHead>Bloque</TableHead>
                    <TableHead class="text-right">Valor</TableHead>
                    <TableHead class="text-right">Color*</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  <template v-for="row in HUANUCO_OFFICES" :key="row.order">
                    <TableRow>
                      <TableCell class="font-mono text-xs">{{ row.order }}</TableCell>
                      <TableCell>
                        <div class="font-medium">{{ row.oficio }}</div>
                        <div v-if="row.categoria" class="text-xs text-muted-foreground">
                          {{ row.categoria }}
                        </div>
                      </TableCell>
                      <TableCell>
                        <Badge
                          :variant="blockVariant[row.bloque]"
                          :class="blockChipClass[row.bloque]"
                        >
                          {{ BLOCK_LABEL[row.bloque] }}
                        </Badge>
                      </TableCell>
                      <TableCell class="text-right font-mono">{{ row.valor }}</TableCell>
                      <TableCell class="text-right font-mono text-xs text-muted-foreground">
                        {{ row.color }}
                      </TableCell>
                    </TableRow>
                    <TableRow v-if="row.subsidiaria" class="bg-muted/30">
                      <TableCell class="font-mono text-xs text-muted-foreground">
                        {{ row.subsidiaria.order }}
                      </TableCell>
                      <TableCell class="text-muted-foreground">
                        {{ row.subsidiaria.oficio }}
                      </TableCell>
                      <TableCell><Badge variant="outline">sub</Badge></TableCell>
                      <TableCell class="text-right font-mono text-muted-foreground">
                        {{ row.subsidiaria.valor }}
                      </TableCell>
                      <TableCell class="text-right font-mono text-xs text-muted-foreground">
                        {{ row.subsidiaria.color }}
                      </TableCell>
                    </TableRow>
                  </template>
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="evidencia" class="space-y-4">
          <div class="flex flex-wrap gap-2">
            <Button
              v-for="(item, i) in ranking?.ranking || []"
              :key="item.quipu_id"
              size="sm"
              :variant="selectedId === item.quipu_id ? 'default' : 'outline'"
              @click="selectedId = item.quipu_id"
            >
              {{ i + 1 }}. {{ item.quipu_id }}
            </Button>
          </div>

          <template v-if="selected">
            <Card>
              <CardHeader>
                <div class="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <CardTitle>#{{ selectedRank + 1 }} · {{ selectedId }}</CardTitle>
                    <CardDescription>
                      {{ selected.meta?.alias || '—' }}
                      <span v-if="selected.meta?.museum"> · {{ selected.meta.museum }}</span>
                    </CardDescription>
                  </div>
                  <div class="flex flex-wrap gap-2">
                    <Badge class="border-transparent bg-amber-500/15 text-amber-800 dark:text-amber-300">
                      adj {{ (selected.assessment.adjusted ?? selected.assessment.total_score).toFixed(3) }}
                    </Badge>
                    <Badge
                      :variant="selected.assessment.specificity_significant ? 'default' : 'secondary'"
                      :class="selected.assessment.specificity_significant ? 'border-transparent bg-emerald-500/15 text-emerald-800 dark:text-emerald-300' : ''"
                    >
                      spec {{ selected.assessment.specificity_p }}
                    </Badge>
                  </div>
                </div>
              </CardHeader>
              <CardContent class="space-y-6">
                <div class="flex gap-2">
                  <Button size="sm" :variant="viewMode === '2d' ? 'default' : 'outline'" @click="viewMode = '2d'">Quipu</Button>
                  <Button size="sm" :variant="viewMode === '3d' ? 'default' : 'outline'" @click="viewMode = '3d'">3D</Button>
                </div>
                <div v-if="viewMode === '2d'" class="space-y-3">
                  <QuipuDiagram
                    :cords="selected.cords"
                    :partition="selected.assessment.top_partition"
                    :selected-cord-id="selectedCord?.cord_id"
                    @select="onCordSelect"
                  />
                  <CordDetailCard
                    v-if="selectedCord"
                    :cord="selectedCord"
                    :cords="selected.cords"
                    @close="selectedCord = null"
                  />
                </div>
                <Quipu3D
                  v-else
                  :cords="selected.cords"
                  :partition="selected.assessment.top_partition"
                />

                <!-- Block values detail -->
                <div
                  v-if="selected.assessment.block_detail"
                  class="grid gap-3 sm:grid-cols-2"
                >
                  <div
                    v-for="bd in selected.assessment.block_detail"
                    :key="bd.block"
                    class="rounded-lg border p-3 text-sm"
                  >
                    <div class="mb-2 flex items-center justify-between">
                      <span class="font-medium capitalize">{{ bd.block }}</span>
                      <span class="font-mono text-xs">{{ pct(bd.share) }}%</span>
                    </div>
                    <Progress :model-value="pct(bd.share)" class="mb-2" />
                    <div class="text-xs text-muted-foreground">
                      <span class="text-foreground">{{ bd.found.join(', ') || '—' }}</span>
                      <span v-if="bd.missing.length"> · falta {{ bd.missing.join(', ') }}</span>
                    </div>
                  </div>
                </div>

                <div class="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  <div
                    v-for="f in selected.assessment.features || []"
                    :key="f.name"
                    class="space-y-2 rounded-lg border p-3"
                  >
                    <div class="flex items-center justify-between text-sm">
                      <span>{{ featureLabel[f.name] || f.name }}</span>
                      <span class="font-mono text-xs text-muted-foreground">{{ pct(f.score) }}%</span>
                    </div>
                    <Progress :model-value="pct(f.score)" />
                    <p
                      v-if="f.name === 'spacing_break' && f.evidence?.max_spacing_cm != null"
                      class="text-[11px] text-muted-foreground"
                    >
                      max {{ f.evidence.max_spacing_cm }} cm
                      <span v-if="f.evidence.near_partition_cut"> · cerca del corte</span>
                    </p>
                    <p
                      v-else-if="f.name === 'color_contrast_series'"
                      class="text-[11px] text-muted-foreground"
                    >
                      *interpretación (no dato colonial del modelo)
                    </p>
                  </div>
                </div>

                <div class="space-y-4 rounded-lg border p-4">
                  <div class="grid gap-3 sm:grid-cols-4">
                    <div>
                      <div class="text-xs text-muted-foreground">Especificidad</div>
                      <div class="font-mono text-lg">{{ selected.assessment.specificity_p }}</div>
                    </div>
                    <div>
                      <div class="text-xs text-muted-foreground">Media señuelos</div>
                      <div class="font-mono text-lg">{{ selected.assessment.decoy_mean_share }}</div>
                    </div>
                    <div>
                      <div class="text-xs text-muted-foreground">Orden p</div>
                      <div class="font-mono text-lg">{{ selected.assessment.order_perm_p ?? selectedPerm?.p_value }}</div>
                    </div>
                    <div>
                      <div class="text-xs text-muted-foreground">Relaciones</div>
                      <div class="font-mono text-lg">
                        {{ selected.assessment.relations?.hit_count ?? 0 }}/{{ selected.assessment.relations?.hit_total ?? 4 }}
                      </div>
                    </div>
                  </div>

                  <Separator />

                  <div>
                    <div class="mb-2 text-sm font-medium">Señuelos · presencia de bloques</div>
                    <p v-if="detailLoading" class="text-xs text-muted-foreground">Cargando…</p>
                    <PermHistogram
                      v-else-if="decoyDetail?.null_scores"
                      :null-scores="decoyDetail.null_scores"
                      :observed="decoyDetail.observed_share"
                    />
                  </div>

                  <div class="space-y-3">
                    <OrderPermWalkthrough
                      :perm="permDetail"
                      :quipu-id="selectedId"
                      :cord-count="selected.cords?.length || 12"
                    />
                    <PermHistogram
                      v-if="permDetail?.null_scores"
                      :null-scores="permDetail.null_scores"
                      :observed="permDetail.observed_score"
                    />
                  </div>
                </div>
              </CardContent>
            </Card>
          </template>
        </TabsContent>
      </Tabs>
    </main>

    <footer class="border-t py-6">
      <div class="mx-auto flex w-full max-w-6xl px-4 text-xs text-muted-foreground sm:px-6 lg:px-8">
        Firma Huánuco · no es un desciframiento
      </div>
    </footer>

    <EvidenceAssistant />
  </div>
</template>

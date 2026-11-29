import { computed, nextTick, ref, watch } from 'vue'
import { createStore, del, get, set } from 'idb-keyval'

const db = createStore('firma-huanuco', 'agent-chat')
const STORAGE_KEY = 'session-v1'

const WELCOME = {
  id: 'welcome',
  role: 'assistant',
  parts: [
    {
      type: 'text',
      text: 'Soy el agente de evidencia de **Firma Huánuco**. Pregúntame por el ranking, un quipu, el modelo o los controles. Solo uso resultados ya calculados.',
    },
  ],
}

export const suggestions = [
  {
    label: 'Top 5',
    key: 'trophy',
    prompt: 'Explica el top 5 y muestra un flujograma del scoring',
  },
  { label: 'QU0386', key: 'finger', prompt: '¿Qué tiene QU0386? Resúmelo en puntos claros' },
  {
    label: 'Tabla top',
    key: 'sql',
    prompt: 'SQL: SELECT quipu_id, adjusted, rank FROM ranking ORDER BY rank LIMIT 5',
  },
  { label: 'p_max', key: 'shield', prompt: '¿Qué es p_max? Explícalo con un flujograma' },
  { label: 'Modelo', key: 'book', prompt: 'Notas etnohistóricas del modelo' },
]

const input = ref('')
const loading = ref(false)
const mode = ref('')
const status = ref('ready')
const openState = ref({})
const sqlLab = ref(false)
const localSql = ref(
  'SELECT quipu_id, adjusted, block_share, genre_score, rank FROM ranking ORDER BY rank LIMIT 10',
)
const localBusy = ref(false)
const localTables = ref([])
const localResult = ref(null)
const scroller = ref(null)
const messages = ref([{ ...WELCOME, parts: [...WELCOME.parts] }])
const hydrated = ref(false)
const persistError = ref('')

let msgSeq = 0
let saveTimer = null
let watchersBound = false

const busy = computed(() => status.value !== 'ready')

function snapshot() {
  return {
    version: 1,
    msgSeq,
    mode: mode.value,
    openState: openState.value,
    sqlLab: sqlLab.value,
    localSql: localSql.value,
    messages: messages.value.map((m) => ({
      id: m.id,
      role: m.role,
      parts: m.parts,
      tables: m.tables || [],
    })),
    savedAt: Date.now(),
  }
}

function applySnapshot(data) {
  if (!data || !Array.isArray(data.messages) || !data.messages.length) return
  messages.value = data.messages
  msgSeq = Number(data.msgSeq) || data.messages.length
  mode.value = data.mode || ''
  openState.value = data.openState || {}
  sqlLab.value = !!data.sqlLab
  if (typeof data.localSql === 'string' && data.localSql.trim()) {
    localSql.value = data.localSql
  }
}

async function persistNow() {
  if (!hydrated.value || loading.value) return
  try {
    await set(STORAGE_KEY, snapshot(), db)
    persistError.value = ''
  } catch (e) {
    persistError.value = String(e?.message || e)
  }
}

function schedulePersist() {
  if (!hydrated.value) return
  clearTimeout(saveTimer)
  saveTimer = setTimeout(() => {
    void persistNow()
  }, 250)
}

function bindWatchers() {
  if (watchersBound) return
  watchersBound = true
  watch(messages, schedulePersist, { deep: true })
  watch(mode, schedulePersist)
  watch(openState, schedulePersist, { deep: true })
  watch(sqlLab, schedulePersist)
  watch(localSql, schedulePersist)
}

export async function hydrateAgentChat() {
  if (hydrated.value) return
  bindWatchers()
  try {
    const data = await get(STORAGE_KEY, db)
    if (data) applySnapshot(data)
  } catch (e) {
    persistError.value = String(e?.message || e)
  } finally {
    hydrated.value = true
    await persistNow()
  }
}

export async function clearAgentChat() {
  messages.value = [
    {
      id: 'welcome',
      role: 'assistant',
      parts: [
        {
          type: 'text',
          text: WELCOME.parts[0].text,
        },
      ],
    },
  ]
  msgSeq = 0
  mode.value = ''
  openState.value = {}
  localResult.value = null
  input.value = ''
  status.value = 'ready'
  loading.value = false
  try {
    await del(STORAGE_KEY, db)
  } catch {
    /* ignore */
  }
  await persistNow()
}

function getText(message) {
  return message.parts
    .filter((p) => p.type === 'text')
    .map((p) => p.text)
    .join('')
}

function getSteps(message) {
  return message.parts.filter((p) => p.type !== 'text')
}

function getTables(message) {
  return message.tables || []
}

function isStreaming(message) {
  return busy.value && message === messages.value.at(-1)
}

function getSummary(message) {
  const steps = getSteps(message)
  const running = isStreaming(message) && !getText(message)
  const failed = steps.filter((p) => p.state === 'output-error').length
  const lineStatus = running ? 'running' : failed > 0 ? 'error' : undefined
  const title = running
    ? 'Analizando evidencia…'
    : `${steps.length} paso${steps.length === 1 ? '' : 's'}${failed ? ` · ${failed} con error` : ''}`
  return { running, status: lineStatus, title }
}

function stepStatus(part, streaming) {
  if (part.state === 'output-available') return undefined
  if (part.state === 'output-error') return 'error'
  return streaming ? 'running' : 'error'
}

function stepTitle(part, streaming) {
  const st = stepStatus(part, streaming)
  if (part.title) {
    if (st === 'running') return part.title.replace(/^(Leer|Inspeccionar|SQL)/, (m) => `${m}…`)
    if (st === 'error') return `Falló · ${part.title}`
    return part.title
  }
  return part.name
}

function mapApiSteps(steps) {
  return (steps || []).map((s) => ({
    type: `tool-${s.name}`,
    toolCallId: s.toolCallId,
    name: s.name,
    state: s.state,
    input: s.input || {},
    output: s.output,
    errorText: s.errorText,
    title: s.title || s.name,
  }))
}

async function scrollBottom() {
  await nextTick()
  if (scroller.value) scroller.value.scrollTop = scroller.value.scrollHeight
}

async function send(text) {
  const message = (text ?? input.value).trim()
  if (!message || loading.value) return
  await hydrateAgentChat()
  input.value = ''
  msgSeq += 1
  messages.value.push({
    id: `user-${msgSeq}`,
    role: 'user',
    parts: [{ type: 'text', text: message }],
  })
  loading.value = true
  status.value = 'submitted'
  await scrollBottom()

  const assistantId = `assistant-${msgSeq}`
  const assistant = {
    id: assistantId,
    role: 'assistant',
    parts: [],
    tables: [],
  }
  messages.value.push(assistant)
  openState.value[assistantId] = true
  status.value = 'streaming'

  try {
    const history = messages.value
      .slice(0, -1)
      .filter((m) => m.role === 'user' || m.role === 'assistant')
      .map((m) => ({
        role: m.role,
        content: getText(m),
      }))
      .filter((m) => m.content)

    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, history }),
    })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    const data = await res.json()
    mode.value = data.mode || ''

    const steps = mapApiSteps(data.steps)
    for (const step of steps) {
      assistant.parts.push({ ...step, state: 'input-available' })
      await scrollBottom()
      await new Promise((r) => setTimeout(r, 120))
      const last = assistant.parts[assistant.parts.length - 1]
      last.state = step.state
      last.output = step.output
      last.errorText = step.errorText
    }

    assistant.tables = data.tables || []
    assistant.parts.push({ type: 'text', text: data.reply || 'Sin respuesta' })
  } catch (e) {
    assistant.parts.push({
      type: 'text',
      text: `No conecté con el asistente (${e}). Arranca: \`python3 engine/assistant_api.py\``,
    })
  } finally {
    loading.value = false
    status.value = 'ready'
    openState.value[assistantId] = false
    await scrollBottom()
    await persistNow()
  }
}

async function ensureLocalMeta() {
  if (localTables.value.length) return
  try {
    const { listLocalTables } = await import('@/lib/localSql')
    localTables.value = await listLocalTables()
  } catch (e) {
    localTables.value = []
    localResult.value = { error: String(e?.message || e), columns: [], rows: [] }
  }
}

async function runBrowserSql() {
  localBusy.value = true
  localResult.value = null
  try {
    const { runLocalSql } = await import('@/lib/localSql')
    await ensureLocalMeta()
    localResult.value = await runLocalSql(localSql.value, 80)
  } catch (e) {
    localResult.value = { error: String(e?.message || e), columns: [], rows: [] }
  } finally {
    localBusy.value = false
  }
}

async function toggleSqlLab() {
  sqlLab.value = !sqlLab.value
  if (sqlLab.value) await ensureLocalMeta()
}

function outputPreview(part) {
  if (part.errorText) return part.errorText
  if (part.name === 'run_sql' && part.output) {
    return JSON.stringify(
      {
        source: part.output.source,
        columns: part.output.columns,
        rows: (part.output.rows || []).slice(0, 5),
        row_count: part.output.row_count ?? part.output.rows?.length,
      },
      null,
      2,
    )
  }
  if (part.output == null) return ''
  try {
    return JSON.stringify(part.output, null, 2).slice(0, 2500)
  } catch {
    return String(part.output)
  }
}

/** Singleton store — shared by widget + /agente */
export function useAgentChat() {
  void hydrateAgentChat()
  return {
    input,
    loading,
    mode,
    status,
    openState,
    sqlLab,
    localSql,
    localBusy,
    localTables,
    localResult,
    scroller,
    messages,
    suggestions,
    busy,
    hydrated,
    persistError,
    getText,
    getSteps,
    getTables,
    isStreaming,
    getSummary,
    stepStatus,
    stepTitle,
    send,
    runBrowserSql,
    toggleSqlLab,
    outputPreview,
    clearChat: clearAgentChat,
  }
}

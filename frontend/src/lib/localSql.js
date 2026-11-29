let SQL = null
let db = null
let loading = null

function loadScript(src) {
  return new Promise((resolve, reject) => {
    const existing = document.querySelector(`script[data-sqljs="${src}"]`)
    if (existing) {
      if (window.initSqlJs) return resolve(window.initSqlJs)
      existing.addEventListener('load', () => resolve(window.initSqlJs))
      existing.addEventListener('error', () => reject(new Error(`Falló ${src}`)))
      return
    }
    const s = document.createElement('script')
    s.src = src
    s.async = true
    s.dataset.sqljs = src
    s.onload = () => resolve(window.initSqlJs)
    s.onerror = () => reject(new Error(`No se pudo cargar ${src}`))
    document.head.appendChild(s)
  })
}

async function getInitSqlJs() {
  if (window.initSqlJs) return window.initSqlJs
  if (!loading) loading = loadScript('/data/sql-wasm.js')
  const init = await loading
  if (typeof init !== 'function') throw new Error('initSqlJs no disponible')
  return init
}

export async function getLocalDb() {
  if (db) return db
  const initSqlJs = await getInitSqlJs()
  SQL =
    SQL ||
    (await initSqlJs({
      locateFile: (file) => (file.endsWith('.wasm') ? '/data/sql-wasm.wasm' : `/data/${file}`),
    }))
  const res = await fetch('/data/analysis.sqlite')
  if (!res.ok) throw new Error(`No se pudo cargar analysis.sqlite (${res.status})`)
  const buf = await res.arrayBuffer()
  db = new SQL.Database(new Uint8Array(buf))
  return db
}

export async function runLocalSql(sql, limit = 100) {
  const database = await getLocalDb()
  const trimmed = String(sql || '').trim()
  if (!trimmed) return { error: 'SQL vacío', columns: [], rows: [] }
  const upper = trimmed.toUpperCase()
  if (!upper.startsWith('SELECT') && !upper.startsWith('WITH') && !upper.startsWith('PRAGMA')) {
    return { error: 'Solo SELECT/WITH/PRAGMA en el navegador', columns: [], rows: [] }
  }
  try {
    const result = database.exec(trimmed)
    if (!result.length) return { columns: [], rows: [], sql: trimmed, source: 'local-sql.js' }
    const columns = result[0].columns
    const rows = result[0].values.slice(0, limit).map((vals) => {
      const o = {}
      columns.forEach((c, i) => {
        o[c] = vals[i]
      })
      return o
    })
    return { columns, rows, sql: trimmed, source: 'local-sql.js', row_count: rows.length }
  } catch (e) {
    return { error: String(e?.message || e), columns: [], rows: [], sql: trimmed }
  }
}

export async function listLocalTables() {
  const out = await runLocalSql(
    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name",
    100,
  )
  return out.rows?.map((r) => r.name) || []
}

/** Ascher-like color codes → CSS paints for 2D rendering */
const SOLID = {
  W: '#f4f0e6',
  KB: '#3b2a1f',
  AB: '#a67c52',
  BL: '#6b7c8a',
  GG: '#5a7a4a',
  MB: '#6b5344',
  B: '#1a1a1a',
  YB: '#c4a35a',
  LB: '#c9b8a0',
  NB: '#2c2c2c',
  RB: '#8b4513',
  HB: '#5c4033',
  DB: '#4a3728',
  CB: '#d2b48c',
  PB: '#d4c4a8',
  BG: '#4a5d4e',
  MG: '#6b7b5a',
  LG: '#9aaa7a',
}

export function colorPaint(pattern) {
  if (!pattern) return { type: 'solid', color: '#9a9a9a', label: '—' }
  const parts = String(pattern).split(':').map((p) => p.trim()).filter(Boolean)
  if (parts.length === 1) {
    return { type: 'solid', color: SOLID[parts[0]] || '#8a7f72', label: pattern }
  }
  // mottled / joined: approximate with stripes
  return {
    type: 'stripe',
    colors: parts.map((p) => SOLID[p] || '#8a7f72'),
    label: pattern,
  }
}

export function formatValue(cord) {
  if (!cord || cord.value_status !== 'available' || cord.total_value == null) return '—'
  return String(cord.total_value)
}

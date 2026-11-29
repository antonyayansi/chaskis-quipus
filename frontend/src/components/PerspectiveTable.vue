<script setup>
import { Rows3Icon, TableIcon } from '@lucide/vue'

/**
 * Tabla analítica para el agente.
 * Perspective WASM (@finos) choca con Vite (file:// workers) — usamos grid HTML
 * tipado como "perspective-view"; datos vienen de sql.js / API.
 */
defineProps({
  title: { type: String, default: 'Tabla' },
  columns: { type: Array, default: () => [] },
  rows: { type: Array, default: () => [] },
  sql: { type: String, default: '' },
})

function colsOf(columns, rows) {
  return columns?.length ? columns : Object.keys(rows?.[0] || {})
}
</script>

<template>
  <div class="space-y-1.5 rounded-xl border bg-card p-2.5 shadow-sm">
    <div class="flex items-center justify-between gap-2 text-xs">
      <span class="inline-flex items-center gap-1.5 font-medium">
        <TableIcon class="size-3.5 text-muted-foreground" />
        {{ title?.startsWith('SQL') ? 'Tabla' : title }}
      </span>
      <span class="inline-flex items-center gap-1 text-muted-foreground">
        <Rows3Icon class="size-3" />
        {{ rows.length }}
      </span>
    </div>
    <pre
      v-if="sql"
      class="overflow-x-auto rounded bg-muted px-2 py-1 font-mono text-[10px]"
    >{{ sql }}</pre>
    <div class="max-h-56 overflow-auto">
      <table class="w-full border-collapse text-left text-[11px]">
        <thead class="sticky top-0 bg-background">
          <tr>
            <th
              v-for="c in colsOf(columns, rows)"
              :key="c"
              class="border-b px-1.5 py-1 font-medium whitespace-nowrap"
            >
              {{ c }}
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(r, i) in rows" :key="i" class="odd:bg-muted/40">
            <td
              v-for="c in colsOf(columns, rows)"
              :key="c"
              class="border-b px-1.5 py-0.5 font-mono whitespace-nowrap"
            >
              {{ r[c] }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

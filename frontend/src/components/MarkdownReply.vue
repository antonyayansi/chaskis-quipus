<script setup>
import { nextTick, onMounted, ref, watch } from 'vue'
import MarkdownIt from 'markdown-it'
import mermaid from 'mermaid'
import { sanitizeMermaid } from '@/lib/sanitizeMermaid'
import { useTheme } from '@/lib/useTheme'

const props = defineProps({
  content: { type: String, default: '' },
})

const { isDark } = useTheme()
const host = ref(null)
const html = ref('')

const md = new MarkdownIt({
  html: false,
  linkify: true,
  breaks: true,
  typographer: true,
})

const defaultFence =
  md.renderer.rules.fence ||
  ((tokens, idx, options, env, self) => self.renderToken(tokens, idx, options))

md.renderer.rules.fence = (tokens, idx, options, env, self) => {
  const token = tokens[idx]
  const lang = (token.info || '').trim().split(/\s+/)[0]
  if (lang === 'mermaid' || lang === 'mmd') {
    const id = `mmd-${env.seq++}`
    env.diagrams.push({ id, code: token.content.trim() })
    return `<div class="mermaid-slot my-3 overflow-x-auto rounded-lg border border-border bg-background p-3" data-mermaid-id="${id}"></div>`
  }
  const code = defaultFence(tokens, idx, options, env, self)
  return code.replace('<pre>', '<pre class="md-pre">').replace('<code', '<code class="md-code-block"')
}

async function renderAll() {
  const env = { seq: 0, diagrams: [] }
  html.value = md.render(props.content || '', env)
  await nextTick()
  if (!host.value) return
  mermaid.initialize({
    startOnLoad: false,
    securityLevel: 'strict',
    theme: isDark.value ? 'dark' : 'neutral',
    fontFamily: 'inherit',
  })
  for (const d of env.diagrams) {
    const el = host.value.querySelector(`[data-mermaid-id="${d.id}"]`)
    if (!el) continue
    const code = sanitizeMermaid(d.code)
    try {
      const { svg } = await mermaid.render(`${d.id}-${Date.now()}`, code)
      el.innerHTML = svg
    } catch (e) {
      // retry once with ultra-safe short labels if still broken
      try {
        const safe = code
          .split('\n')
          .map((line) =>
            line.replace(/(\b[A-Za-z][\w-]*)\[([^\]]*)]/g, (_, id, lab) => {
              const short = lab.replaceAll('"', '').slice(0, 40)
              return `${id}["${short}"]`
            }),
          )
          .join('\n')
        const { svg } = await mermaid.render(`${d.id}-safe-${Date.now()}`, safe)
        el.innerHTML = svg
      } catch (e2) {
        el.innerHTML = `<pre class="md-pre text-destructive">${escapeHtml(String(e2?.message || e2))}\n\n${escapeHtml(code)}</pre>`
      }
    }
  }
}

function escapeHtml(s) {
  return s
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
}

onMounted(renderAll)
watch(() => props.content, renderAll)
watch(isDark, renderAll)
</script>

<template>
  <div ref="host" class="md-reply" v-html="html" />
</template>

<style scoped>
.md-reply :deep(h1),
.md-reply :deep(h2),
.md-reply :deep(h3) {
  font-weight: 600;
  letter-spacing: -0.02em;
  margin: 0.75rem 0 0.35rem;
  line-height: 1.25;
}
.md-reply :deep(h1) {
  font-size: 1.15rem;
}
.md-reply :deep(h2) {
  font-size: 1.05rem;
}
.md-reply :deep(h3) {
  font-size: 0.95rem;
}
.md-reply :deep(p) {
  margin: 0.4rem 0;
}
.md-reply :deep(ul),
.md-reply :deep(ol) {
  margin: 0.4rem 0;
  padding-left: 1.2rem;
}
.md-reply :deep(li) {
  margin: 0.15rem 0;
}
.md-reply :deep(strong) {
  font-weight: 600;
}
.md-reply :deep(a) {
  text-decoration: underline;
  text-underline-offset: 2px;
}
.md-reply :deep(code:not(.md-code-block)) {
  font-family: ui-monospace, monospace;
  font-size: 0.78em;
  background: var(--muted);
  border-radius: 0.25rem;
  padding: 0.1rem 0.3rem;
}
.md-reply :deep(.md-pre),
.md-reply :deep(pre) {
  margin: 0.5rem 0;
  overflow-x: auto;
  border: 1px solid var(--border);
  border-radius: 0.5rem;
  background: var(--muted);
  padding: 0.6rem 0.75rem;
  font-size: 11px;
  line-height: 1.45;
}
.md-reply :deep(table) {
  width: 100%;
  border-collapse: collapse;
  font-size: 12px;
  margin: 0.5rem 0;
}
.md-reply :deep(th),
.md-reply :deep(td) {
  border: 1px solid var(--border);
  padding: 0.25rem 0.45rem;
  text-align: left;
}
.md-reply :deep(th) {
  background: var(--muted);
  font-weight: 600;
}
.md-reply :deep(svg) {
  max-width: 100%;
  height: auto;
}
</style>

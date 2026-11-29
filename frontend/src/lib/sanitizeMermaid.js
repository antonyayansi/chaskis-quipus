/**
 * Mermaid flowchart labels with = ( ) # , : etc. must be quoted.
 * LLMs often emit bare labels → parse errors. Normalize before render.
 */

const SPECIAL = /[=()#/,:;<>{}[\]|&!@"'`\\]/

function alreadyQuoted(label) {
  const t = label.trim()
  return (
    (t.startsWith('"') && t.endsWith('"')) ||
    (t.startsWith("'") && t.endsWith("'"))
  )
}

function quoteLabel(raw) {
  let t = String(raw).trim()
  if (alreadyQuoted(t)) {
    // normalize to double quotes, escape inner "
    t = t.slice(1, -1)
  }
  t = t.replaceAll('"', "'").replaceAll('\n', ' ').replace(/\s+/g, ' ')
  if (t.length > 72) t = `${t.slice(0, 69)}…`
  return `"${t}"`
}

function maybeQuote(label) {
  const t = String(label).trim()
  if (!t) return '""'
  if (alreadyQuoted(t) && !SPECIAL.test(t.slice(1, -1))) return t
  if (SPECIAL.test(t) || /\s/.test(t) || alreadyQuoted(t)) return quoteLabel(t)
  return t
}

/** Close truncated shape openers at end of line (common LLM cutoff). */
function closeTruncatedShapes(code) {
  return code
    .split('\n')
    .map((line) => {
      const opens = (line.match(/\[/g) || []).length
      const closes = (line.match(/\]/g) || []).length
      if (opens > closes) return `${line}${']'.repeat(opens - closes)}`
      const openP = (line.match(/\(/g) || []).length
      const closeP = (line.match(/\)/g) || []).length
      if (openP > closeP && !/-->|---|===/.test(line.slice(-3))) {
        // only auto-close if it looks like a node label, not an arrow
        if (/\w\([^)]*$/.test(line)) return `${line}${')'.repeat(openP - closeP)}`
      }
      const openB = (line.match(/\{/g) || []).length
      const closeB = (line.match(/\}/g) || []).length
      if (openB > closeB) return `${line}${'}'.repeat(openB - closeB)}`
      return line
    })
    .join('\n')
}

/**
 * Quote labels in classic flowchart shapes: id[...], id(...), id{...}, id((...))
 */
function quoteFlowchartLabels(code) {
  let out = code

  // Stadium / circle double paren: id((label))
  out = out.replace(/(\b[A-Za-z][\w-]*)\(\(([\s\S]*?)\)\)/g, (_, id, label) => {
    return `${id}((${maybeQuote(label)}))`
  })

  // Cylinder / subroutine / etc. — keep simple [ ] ( ) { }
  out = out.replace(/(\b[A-Za-z][\w-]*)\[([^\]]*)]/g, (_, id, label) => {
    return `${id}[${maybeQuote(label)}]`
  })

  out = out.replace(/(\b[A-Za-z][\w-]*)\{([^}]*)}/g, (_, id, label) => {
    return `${id}{${maybeQuote(label)}}`
  })

  // Single paren nodes: id(label) — avoid matching (( already handled
  out = out.replace(/(\b[A-Za-z][\w-]*)\((%?[^()]*?)\)/g, (full, id, label) => {
    if (full.includes('((')) return full
    return `${id}(${maybeQuote(label)})`
  })

  return out
}

/** Edge labels |text| with special chars */
function quoteEdgeLabels(code) {
  return code.replace(/\|([^|]+)\|/g, (_, label) => {
    const t = label.trim()
    if (alreadyQuoted(t) || !SPECIAL.test(t)) return `|${label}|`
    return `|${quoteLabel(t)}|`
  })
}

export function sanitizeMermaid(code) {
  if (!code || typeof code !== 'string') return ''
  let out = code.replace(/\r\n/g, '\n').trim()
  // Strip accidental markdown fences if nested
  out = out.replace(/^```(?:mermaid|mmd)?\s*/i, '').replace(/```$/i, '').trim()

  const head = out.split('\n')[0] || ''
  const isFlow =
    /^(flowchart|graph)\b/i.test(head) ||
    /^(flowchart|graph)\b/i.test(out)

  out = closeTruncatedShapes(out)
  if (isFlow) {
    out = quoteFlowchartLabels(out)
    out = quoteEdgeLabels(out)
  }

  // Soften # inside already-quoted labels only if bare # remains in unsafe places —
  // quoting above handles most cases.

  return out
}

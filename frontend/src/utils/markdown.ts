import { Marked } from 'marked'
import hljs from 'highlight.js/lib/core'
import bash from 'highlight.js/lib/languages/bash'
import css from 'highlight.js/lib/languages/css'
import diff from 'highlight.js/lib/languages/diff'
import dockerfile from 'highlight.js/lib/languages/dockerfile'
import go from 'highlight.js/lib/languages/go'
import ini from 'highlight.js/lib/languages/ini'
import java from 'highlight.js/lib/languages/java'
import javascript from 'highlight.js/lib/languages/javascript'
import json from 'highlight.js/lib/languages/json'
import markdown from 'highlight.js/lib/languages/markdown'
import nginx from 'highlight.js/lib/languages/nginx'
import plaintext from 'highlight.js/lib/languages/plaintext'
import python from 'highlight.js/lib/languages/python'
import shell from 'highlight.js/lib/languages/shell'
import sql from 'highlight.js/lib/languages/sql'
import typescript from 'highlight.js/lib/languages/typescript'
import xml from 'highlight.js/lib/languages/xml'
import yaml from 'highlight.js/lib/languages/yaml'

const languages: Record<string, any> = {
  bash,
  sh: bash,
  shell,
  css,
  diff,
  dockerfile,
  docker: dockerfile,
  go,
  ini,
  toml: ini,
  properties: ini,
  java,
  javascript,
  js: javascript,
  json,
  markdown,
  md: markdown,
  nginx,
  plaintext,
  text: plaintext,
  python,
  py: python,
  sql,
  typescript,
  ts: typescript,
  xml,
  html: xml,
  vue: xml,
  yaml,
  yml: yaml,
}

Object.entries(languages).forEach(([name, def]) => hljs.registerLanguage(name, def))

export interface TocHeading {
  id: string
  text: string
  level: number
}

export function renderMarkdown(source: string): { html: string; headings: TocHeading[] } {
  const headings: TocHeading[] = []
  let headingCounter = 0

  const marked = new Marked({
    gfm: true,
    breaks: false,
  })

  marked.use({
    renderer: {
      heading({ tokens, depth }) {
        const text = this.parser.parseInline(tokens)
        const plain = text.replace(/<[^>]+>/g, '').trim()
        headingCounter += 1
        const id = `sec-${headingCounter}`
        if (depth >= 1 && depth <= 3) {
          headings.push({ id, text: plain, level: depth })
        }
        return `<h${depth} id="${id}">${text}</h${depth}>\n`
      },
      code({ text, lang }) {
        const key = (lang || '').toLowerCase()
        const language = key && hljs.getLanguage(key) ? key : ''
        const highlighted = language
          ? hljs.highlight(text, { language }).value
          : hljs.highlightAuto(text).value
        const label = language || 'text'
        const encoded = encodeURIComponent(text)
        return `<div class="code-block-wrap">
          <div class="code-block-header">
            <span class="font-mono-num uppercase">${label}</span>
            <button type="button" class="code-copy-btn" data-code="${encoded}">复制</button>
          </div>
          <pre><code class="hljs">${highlighted}</code></pre>
        </div>`
      },
    },
  })

  const html = marked.parse(source || '') as string
  return { html, headings }
}

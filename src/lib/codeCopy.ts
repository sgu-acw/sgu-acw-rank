import { h, render, type ObjectDirective } from 'vue'
import CopyButton from '../components/ui/CopyButton.vue'

// v-html 内的代码块不经过 Vue 编译。操作栏放在 pre 外，保留原文和独立横向滚动。
const toolbars = new WeakMap<HTMLElement, HTMLElement[]>()

function clear(root: HTMLElement) {
  for (const bar of toolbars.get(root) ?? []) {
    render(null, bar)
    bar.remove()
  }
  toolbars.delete(root)
}

function attach(root: HTMLElement) {
  const bars: HTMLElement[] = []
  for (const code of root.querySelectorAll('pre > code')) {
    const text = code.textContent
    if (!text) continue
    const bar = document.createElement('div')
    bar.className = 'not-prose code-toolbar flex justify-end'
    code.parentElement?.before(bar)
    render(h(CopyButton, { label: '复制代码', text, showLabel: true }), bar)
    bars.push(bar)
  }
  toolbars.set(root, bars)
}

export const vCodeCopy: ObjectDirective<HTMLElement, string> = {
  mounted: attach,
  updated(root, { value, oldValue }) {
    if (value === oldValue) return
    clear(root)
    attach(root)
  },
  beforeUnmount: clear,
}

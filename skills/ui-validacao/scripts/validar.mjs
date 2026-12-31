#!/usr/bin/env node
// Uso: validar.mjs <url> [--saida DIR] [--larguras 360,768,1440] [--axe axe.min.js] | --autoteste
import { createRequire } from 'node:module'
import { existsSync, mkdirSync, mkdtempSync, readdirSync, writeFileSync } from 'node:fs'
import { homedir, tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { parseArgs } from 'node:util'

const aqui = dirname(fileURLToPath(import.meta.url))
const { values: o, positionals } = parseArgs({
  allowPositionals: true,
  options: {
    saida: { type: 'string' },
    larguras: { type: 'string', default: '360,768,1440' },
    axe: { type: 'string' },
    autoteste: { type: 'boolean' }
  }
})

function acharAxe() {
  const cache = join(homedir(), '.bun/install/cache')
  const pasta = existsSync(cache) && readdirSync(cache).filter((n) => n.startsWith('axe-core@')).sort().at(-1)
  return pasta ? join(cache, pasta, 'axe.min.js') : null
}

async function validar(url, saida) {
  const base = join(homedir(), '.local/lib/node_modules/@playwright/cli/package.json')
  const { chromium } = createRequire(base)('playwright-core')
  const axe = o.axe ?? acharAxe()
  const navegador = await chromium.launch()
  const telas = []
  try {
    for (const largura of o.larguras.split(',').map(Number)) {
      const pagina = await navegador.newPage({ viewport: { width: largura, height: 900 }, reducedMotion: 'reduce', bypassCSP: true })
      const console_ = []
      pagina.on('pageerror', (e) => console_.push(e.message))
      pagina.on('console', (m) => m.type() === 'error' && console_.push(m.text()))
      await pagina.goto(url, { waitUntil: 'load' })
      await pagina.waitForLoadState('networkidle', { timeout: 5000 }).catch(() => {})
      const captura = join(saida, `${largura}.png`)
      await pagina.screenshot({ path: captura, fullPage: true })
      const medidas = await pagina.evaluate(() => ({
        rolagemHorizontal: document.documentElement.scrollWidth - document.documentElement.clientWidth,
        alvosPequenos: [...document.querySelectorAll('button,input:not([type=hidden]),select,textarea,[role=button],[role=checkbox]')]
          .map((e) => ({ e, r: e.getBoundingClientRect() }))
          .filter(({ r }) => r.width > 0 && r.height > 0 && (r.width < 24 || r.height < 24))
          .slice(0, 20)
          .map(({ e, r }) => `${e.tagName.toLowerCase()} "${(e.getAttribute('aria-label') ?? e.textContent ?? '').trim().slice(0, 40)}" ${Math.round(r.width)}x${Math.round(r.height)}`)
      }))
      let violacoes = null
      if (axe) {
        await pagina.addScriptTag({ path: axe })
        violacoes = await pagina.evaluate(async () => {
          const r = await globalThis.axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] })
          return r.violations.map((v) => ({ regra: v.id, impacto: v.impact, alvos: v.nodes.slice(0, 5).map((n) => n.target.join(' ')) }))
        })
      }
      telas.push({ largura, captura, ...medidas, erros: console_, violacoes })
      await pagina.close()
    }
  } finally {
    await navegador.close()
  }
  const relatorio = { url, axe: axe ? 'executado' : 'não executado', telas }
  writeFileSync(join(saida, 'relatorio.json'), JSON.stringify(relatorio, null, 1))
  return relatorio
}

const temAchado = (r) =>
  r.telas.some((t) => t.rolagemHorizontal > 0 || t.alvosPequenos.length || t.erros.length || t.violacoes?.length)

try {
  const saida = o.saida ?? mkdtempSync(join(tmpdir(), 'ui-validacao-'))
  mkdirSync(saida, { recursive: true })
  if (o.autoteste) {
    const f = (n) => pathToFileURL(join(aqui, '../fixtures', n)).href
    const bom = await validar(f('bom.html'), saida)
    const ruim = await validar(f('ruim.html'), saida)
    const regras = new Set(ruim.telas.flatMap((t) => t.violacoes ?? []).map((v) => v.regra))
    const ok = !temAchado(bom) && ruim.telas[0].rolagemHorizontal > 0 && ruim.telas[0].alvosPequenos.length > 0 &&
      ruim.telas[0].erros.length > 0 && regras.has('label') && regras.has('color-contrast')
    console.log(ok ? 'autoteste ok' : JSON.stringify({ bom, ruim }, null, 1))
    process.exitCode = ok ? 0 : 1
  } else if (!positionals[0]) {
    console.error('informe a URL')
    process.exitCode = 2
  } else {
    const r = await validar(positionals[0], saida)
    console.log(JSON.stringify(r, null, 1))
    process.exitCode = temAchado(r) ? 1 : 0
  }
} catch (e) {
  console.error(e.message)
  process.exitCode = 2
}

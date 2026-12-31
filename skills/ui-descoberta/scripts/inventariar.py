#!/usr/bin/env python3
"""inventariar.py <owner/repo> [...]: grava fatos de UI em memory/repos/, só leitura via gh.

Regrava apenas a parte entre os marcadores FATOS; notas escritas fora deles são preservadas.
Lê a branch dev quando existe; senão, a padrão. Pula o repositório se o SHA não mudou (use --forcar).
"""
import json, re, subprocess, sys, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath
from urllib.parse import quote

DESTINO = Path(__file__).resolve().parents[3] / 'memory/repos'
INI, FIM = '<!-- FATOS -->', '<!-- /FATOS -->'
UI = re.compile(r'^(react|react-dom|next|vue|svelte|@sveltejs/kit|astro|expo|react-native|vite|tailwindcss|typescript|storybook|'
                r'@playwright/test|vitest|jest|axe-core|@axe-core/.+|@testing-library/react|sonner|cmdk|input-otp|@number-flow/react|embla-carousel.*|'
                r'@dnd-kit/.+|react-day-picker|react-dropzone|@tanstack/.+|@floating-ui/.+|radix-ui|@radix-ui/.+|@base-ui.*/.+|react-aria.*|'
                r'lucide-react|@phosphor-icons/.+|@tabler/icons-react|react-hook-form|zod|nuqs|recharts|echarts.*|motion|framer-motion|react-resizable-panels|'
                r'class-variance-authority|@mui/.+|antd|@chakra-ui/.+|@mantine/.+|styled-components|@emotion/.+)$')
FORA = re.compile(r'(^|/)(node_modules|dist|build|vendor|\.next|coverage)/')


def gh(caminho, bruto=False):
    cmd = ['gh', 'api', caminho] + (['-H', 'Accept: application/vnd.github.raw'] if bruto else [])
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    if r.returncode:
        raise RuntimeError(r.stderr.strip()[:200])
    return r.stdout if bruto else json.loads(r.stdout)


def inventariar(repo, forcar):
    if not re.fullmatch(r'[\w.-]+/[\w.-]+', repo):
        raise RuntimeError('nome inválido')
    ramo, ramos = gh(f'repos/{repo}')['default_branch'], gh(f'repos/{repo}/git/matching-refs/heads/dev')
    if any(r['ref'] == 'refs/heads/dev' for r in ramos):     # nos produtos do proprietário o trabalho integra em dev
        ramo = 'dev'
    sha = gh(f'repos/{repo}/commits/{quote(ramo, safe="")}')['sha']
    arq = DESTINO / (repo.replace('/', '--') + '.md')
    antigo = arq.read_text() if arq.exists() else ''
    if sha in antigo and not forcar:
        return f'{repo}: sem mudança ({sha[:8]})'
    arvore = gh(f'repos/{repo}/git/trees/{sha}?recursive=1')
    arqs = [t['path'] for t in arvore['tree'] if t['type'] == 'blob' and not FORA.search(t['path'])]
    pacotes, gerente = [], None
    for p in [a for a in arqs if PurePosixPath(a).name == 'package.json'][:25]:
        try:
            j = json.loads(gh(f'repos/{repo}/contents/{quote(p)}?ref={sha}', True))
        except ValueError:
            continue
        gerente = gerente or j.get('packageManager')
        deps = {k: v for k, v in ({**j.get('devDependencies', {}), **j.get('dependencies', {})}).items() if UI.match(k)}
        cmds = [s for s in j.get('scripts', {}) if re.match(r'^(dev|start|build|test|lint|typecheck|storybook|e2e|check)', s)]
        if deps:
            pacotes.append((p, deps, cmds))
    telas = [a for a in arqs if a.endswith(('.tsx', '.jsx', '.vue', '.svelte', '.astro', '.html', '.swift', '.kt')) and not re.search(r'\.(test|spec|stories)\.', a)]
    comps = Counter(str(PurePosixPath(a).parent) for a in telas if re.search(r'(^|/)(components|ui)(/|$)', str(PurePosixPath(a).parent)))
    prim = sorted(PurePosixPath(a).stem for a in telas if PurePosixPath(a).parent.name == 'ui')
    acha = lambda rx, n=15: [a for a in arqs if re.search(rx, a, re.I)][:n]
    lista = lambda xs: ', '.join(f'`{x}`' for x in xs) or 'não encontrado'
    f = [INI, f'- Branch `{ramo}`, SHA `{sha}`, lido em {time.strftime("%Y-%m-%d")}{" (árvore truncada)" if arvore.get("truncated") else ""}',
         f'- Arquivos de interface: {len(telas)}; gerenciador: {gerente or "não declarado"}; lockfile: {lista(acha(r"(^|/)(pnpm-lock.yaml|bun.lockb?|yarn.lock|package-lock.json)$", 4))}',
         f'- Regras e design: {lista(acha(r"(^|/)(AGENTS|CLAUDE|DESIGN|PRODUCT|GLOSSARY)[^/]*[.]md$|design-system[^/]*[.]md$"))}',
         f'- Estilo e tokens: {lista(acha(r"(^|/)(components[.]json|tailwind[.]config[.][a-z]+|globals?[.]css|(tokens?|theme)[^/]*[.](css|ts|json|kt|swift))$"))}',
         f'- Pastas de componentes: {", ".join(f"`{d}` ({n})" for d, n in comps.most_common(12)) or "não encontrado"}',
         f'- Primitivas em `ui/`: {", ".join(dict.fromkeys(prim)) or "não encontrado"}',
         f'- Testes: {sum(bool(re.search(r"[.](test|spec)[.]", a)) for a in arqs)} arquivos; stories: {sum(".stories." in a for a in arqs)}; Playwright: {lista(acha(r"playwright[^/]*[.]config[^/]*$", 4))}']
    for p, deps, cmds in pacotes:
        f.append(f'- `{p}`: {", ".join(f"{k} {v}" for k, v in sorted(deps.items()))}. Scripts: {", ".join(cmds[:14]) or "nenhum"}')
    bloco = '\n'.join(f + [FIM])
    if INI in antigo and FIM in antigo:
        novo = antigo[:antigo.index(INI)] + bloco + antigo[antigo.index(FIM) + len(FIM):]
    else:
        novo = f'# {repo}\n\n## Fatos (gerados)\n\n{bloco}\n\n## Notas\n\nSem decisões aprovadas registradas. Telas ainda não avaliadas no navegador.\n'
    DESTINO.mkdir(parents=True, exist_ok=True)
    arq.write_text(novo)
    return f'{repo}: {sha[:8]}, {len(telas)} arquivos de interface, {sum(comps.values())} em pastas de componentes'


args = sys.argv[1:]
if not [a for a in args if not a.startswith('-')]:
    sys.exit(__doc__)


def tentar(repo):
    try:
        return inventariar(repo, '--forcar' in args), 0
    except Exception as e:
        return f'{repo}: FALHOU ({e})', 1


with ThreadPoolExecutor(4) as fila:                    # teto baixo por causa do limite da API
    saidas = list(fila.map(tentar, [a for a in args if not a.startswith('-')]))
print('\n'.join(texto for texto, _ in saidas))
sys.exit(max(erro for _, erro in saidas))

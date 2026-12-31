---
name: ui-descoberta
description: Localizar e escolher componentes, tokens e bibliotecas antes de criar qualquer elemento de interface, e inventariar um repositório com UI. Use ao planejar ou implementar telas, avaliar uma dependência de frontend ou atualizar o índice de projetos.
---

# Descoberta e reutilização

**Entradas**: repositório (owner/nome), branch ou SHA, necessidade do usuário.

## Procedimento

1. Leia `memory/repos/<owner>--<repo>.md`. Se o SHA registrado diferir do HEAD, rode `scripts/inventariar.py <owner/repo>` (só leitura, via `gh`) e trate as notas antigas como desatualizadas até conferir.
2. Leia o `AGENTS.md` e o documento de design do projeto. Eles prevalecem sobre estas skills.
3. Pare na primeira opção que resolve: componente do projeto, composição ou extensão simples dele, primitiva já instalada, recurso nativo da plataforma, dependência já instalada, biblioteca consolidada, implementação própria.
4. Dependência nova só com justificativa. Verifique na origem atual: licença, manutenção, versões de framework aceitas, acessibilidade, SSR, custo no bundle, dependências transitivas. Candidatas em [references/catalogo.md](references/catalogo.md).
5. Preserve o lockfile e o `packageManager`. Use pnpm onde compatível; nunca npm ou npx.

**Testes**: aponte `arquivo:linha` de cada componente reutilizado; uma busca pelo nome e por sinônimos precede a afirmação "não existe".

**Saída**: o que reutilizar, o que estender, o que falta e por quê. Separe fato, inferência e proposta.

**Limites**: não instale por prevenção nem copie catálogos. Leitura de código não prova que uma tela é ruim.

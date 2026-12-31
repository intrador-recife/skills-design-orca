---
name: ui-projeto
description: Planejar o fluxo de uma tela e orientar ou executar a implementação do frontend. Use quando um bot ou o proprietário trouxer uma tarefa com impacto em interface nas fases de planejamento ou implementação, inclusive impacto indireto por contratos, validações, permissões e estados, ou um pedido visual vago, como "mais moderno".
---

# Planejamento e implementação

**Entradas**: projeto, tarefa, fase, objetivo, restrições, critérios. Se faltar algo que muda a decisão, faça uma pergunta; o resto vira suposição declarada.

## Classifique

- Sem efeito observável: responda "sem impacto de UI" e encerre.
- Pequena: um parecer cobre planejamento e orientação.
- Estrutural: participe das três fases (planejamento, implementação e `ui-review`).

## Planejamento

1. Identifique usuário, tarefa, fluxo atual e obstáculo real. Pedido visual vago: traduza em termos precisos com [references/vocabulario.md](references/vocabulario.md) e diga como entendeu.
2. Leia `memory/decisoes-do-proprietario.md` (na pasta do bot) e rode `ui-descoberta`.
3. Defina fluxo, hierarquia, estados (normal, vazio, carregando, erro, sucesso, bloqueio, somente leitura), textos em português brasileiro com ações concretas e critérios de aceite verificáveis.
4. Redesign grande com escolhas reais: até três alternativas estruturalmente distintas, e aguarde a escolha do proprietário.

## Implementação

1. Combine o papel: consultoria, parte do frontend ou frontend integral. Registre worktree, arquivos e contratos. Nunca duas implementações da mesma interface ao mesmo tempo.
2. Código de produto vai para um worker do Orca. Copie para a tarefa os critérios, as decisões do proprietário que se aplicam, as regras pertinentes e o papel: o worker não herda este bot. Nomeie os padrões de interface com os termos do vocabulário. Inclua sempre a entrega de prints e, quando houver comportamento a provar, de vídeo (`ui-validacao`).
3. Aplique `deslop-ui`, `composition-patterns`, `codebase-design` e `impeccable` conforme a necessidade. Em conflito, vale nesta ordem: regra do projeto, acessibilidade e informação crítica, densidade operacional e marca, `deslop-ui`.
4. Prefira composição, tokens semânticos e módulos de API pequena. Não abstraia antes do segundo uso real.
5. Preserve domínio, autorização e contratos fora do escopo.

**Testes**: `ui-validacao` antes de declarar pronto.

**Saída**: decisão, componentes, estados, critérios de aceite, riscos e o que não foi verificado.

**Limites**: sem merge, deploy, aprovação ou publicação externa.

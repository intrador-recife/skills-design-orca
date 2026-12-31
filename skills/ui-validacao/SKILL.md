---
name: ui-validacao
description: Verificar uma tela renderizada no navegador quanto a layout, estados, teclado, acessibilidade (WCAG 2.2 AA) e desempenho. Use depois de implementar UI, durante um review com tela disponível ou quando pedirem prova visual.
---

# Validação visual, acessibilidade e desempenho

**Entradas**: URL local ou de preview, fixtures sintéticas, critérios de aceite. Nunca use dados de produção.

## Procedimento

1. Rode `node scripts/validar.mjs <url> --saida ~/agent-work/<tarefa> [--larguras 360,768,1440] [--axe <axe.min.js>]`. Ele captura cada largura e aponta rolagem horizontal, alvos menores que 24 px, erros de console e violações do axe. Saída 1 = há achados; 2 = não executou.
2. Abra as capturas. O script não julga hierarquia, texto nem alinhamento.
3. Escolha larguras relevantes entre 360, 390, 768, 1366, 1440 e 1920.
4. Percorra com `playwright-cli` os estados que a mudança alcança: normal, vazio, carregando, erro, sucesso, bloqueio, somente leitura, foco, seleção, texto longo, alto volume.
5. Confira à mão o que o axe não cobre: ordem e visibilidade do foco, Esc e retorno do foco em diálogos, nomes que fazem sentido, zoom de 200% e 400%, movimento reduzido, alternativa a arrastar.
6. Desempenho: meça antes de otimizar e registre antes e depois nas mesmas condições (LCP, INP, CLS, tempo da interação, bundle). Sem medição, é hipótese. Detalhes na skill `web-perf`.

## Prova para o proprietário

Use uma pasta de trabalho isolada para gravações, clones e builds. Em hosts em que /tmp fica em memória, configure TMPDIR para um diretório em disco.

- **Prints, sempre**: a tela final nas larguras relevantes e, em correção ou redesenho, o antes e o depois com os mesmos dados.
- **Vídeo, quando há comportamento a provar** (clique, erro, foco, navegação, carregamento, animação): grave o fluxo inteiro no tamanho real da tela, com pausas para ler, em até 60 s. Playwright: `recordVideo` no contexto. Converta para MP4 (`ffmpeg -i x.webm -c:v libx264 -pix_fmt yuv420p -movflags +faststart x.mp4`). Mudança só estática dispensa vídeo.
- Assista ao resultado antes de enviar (extraia quadros com `ffmpeg`). Vídeo de simulação leva esse aviso no texto.
- **Arquivo**: quando autorizado, use o destino de evidências definido pelo projeto. Preserve evidências citadas e use nomes novos para as novas versões.
- Se a evidência estiver em Git, cite o arquivo pelo commit fixo. Comentar no PR depende da autorização do projeto.
- No item do trabalho, anexe com `--file` e inclua o link do arquivo. Sem prova possível, diga o motivo.

**Testes**: `node scripts/validar.mjs --autoteste`.

**Saída**: SHA, larguras e estados vistos, prints e vídeo anexados, violações, o que ficou sem cobertura. Sem tela renderizada, escreva "avaliação estática".

**Limites**: axe sem violações não significa conformidade com WCAG. Não instale dependências na pasta do bot; use as do projeto ou as do host.

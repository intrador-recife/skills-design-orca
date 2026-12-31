# Vocabulário de design

50 termos para trocar pedido vago por especificação. Adaptado de "50 design words that make AI build what you actually want", de Isaac (@isaacdsign no X), enviado pelo proprietário em 2026-12-27. Os cuidados são nossos.

Um termo aqui é nome, não recomendação. Primeiro o problema do usuário, depois o padrão que o resolve; valem antes as regras do projeto, a acessibilidade e `deslop-ui`.

## Como especificar

Ordem: layout, componentes, aparência, estados, movimento. Para cada parte: **termo + onde + medida ou token + comportamento no celular + o que não fazer**. Use os tokens do projeto; os números das categorias são só pontos de partida para quando ele não tem.

- Vago: "deixe a lista de notas mais moderna".
- Específico: "Na lista de notas, abra os detalhes em um drawer à direita de 480px, com a tabela visível atrás; no celular, bottom sheet. Badge só em nota rejeitada. Skeleton com o formato da tabela. Sem sombras: hairline com o token de borda."

Se o proprietário pedir algo vago, traduza e diga em uma frase como entendeu. Pergunte só se duas leituras levarem a telas diferentes. Com ele, use o nome em português e o termo técnico entre parênteses na primeira vez. Se nem você souber o nome, parta de um print e descreva o padrão.

## Índice

Abra só a categoria dos termos que a tarefa usa, para ver definição e cuidados. Se o nome já basta para decidir, não abra nenhuma. Ao worker, copie só as linhas usadas, nunca o arquivo.

| Categoria | Para | Termos |
| --- | --- | --- |
| [Layout](vocabulario/layout.md) | organizar a página | Bento grid, Masonry, Full-bleed, Container, Split layout, Zigzag layout, Sticky header, Floating nav |
| [Componentes](vocabulario/componentes.md) | navegar, escolher, filtrar, agir | Breadcrumbs, Progress stepper, Tabs, Segmented control, Command palette, Combobox, Chip, Badge, Kebab menu, Split button |
| [Sobreposições](vocabulario/sobreposicoes.md) | algo que abre por cima da página | Drawer, Bottom sheet, Popover, Tooltip, Toast, Banner |
| [Superfícies](vocabulario/superficies.md) | aparência, bordas, sombras, fundos | Scrim, Backdrop blur, Mesh gradient, Grain, Hairline, Elevation, Dot grid, Edge fade |
| [Texto](vocabulario/texto.md) | títulos e texto que não cabe | Eyebrow, Subhead, Line clamp, Balanced text |
| [Estados](vocabulario/estados.md) | carregando, vazio, erro, foco, envio | Skeleton, Empty state, Focus ring, Inline validation, Progressive disclosure, Optimistic UI |
| [Movimento](vocabulario/movimento.md) | animação e transição | Ease-out, Spring, Scroll reveal, Stagger, Marquee, Parallax, Crossfade, Shared element transition |

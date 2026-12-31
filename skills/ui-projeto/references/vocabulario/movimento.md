# Movimento

Todo movimento respeita `prefers-reduced-motion`. Em sistema de trabalho, curto e só para explicar uma mudança.

| Termo | O que é | Cuidado |
| --- | --- | --- |
| Ease-out | começa rápido e desacelera | padrão para o que entra na tela, cerca de 200ms |
| Spring | movimento de mola, pode passar do ponto | arrastar e alternar; pouco salto |
| Scroll reveal | surge ao rolar | página institucional, uma vez; o conteúdo existe sem JavaScript |
| Stagger | itens entram em sequência | cerca de 50ms entre itens, poucos itens; não atrase dados |
| Marquee | faixa que anda sem parar | precisa de botão de pausa: parar só no hover não atende teclado e toque |
| Parallax | camadas em velocidades diferentes | raro e sutil |
| Crossfade | um some enquanto outro aparece no mesmo lugar | cerca de 150ms; sem mudar a altura |
| Shared element transition | o elemento cresce de uma tela para a outra | funciona também ao voltar; não atrase a navegação |

# Code searches

Starting points, not proof: check each hit on the screen, and against "Leave it alone when" in SKILL.md. Adapted from una/unslop-ui (MIT).

| Looking for | Search for |
| --- | --- |
| Stripes | `border-left:`, `border-inline-start`, `border-l-` |
| Gradients and glows | `linear-gradient`, `radial-gradient`, `bg-gradient`, `background-clip: text`, `blur-3xl` |
| Grid backgrounds | `background-size` next to a gradient with `1px, transparent 1px` |
| Too many sizes | every distinct `font-size`, then count them |
| Unrelated corners | every distinct `border-radius`, `rounded-`, then compare parent and child |
| Capitals | `text-transform: uppercase`, `letter-spacing: .1em`, `tracking-wide` |
| Characters as icons | `✓ ✕ × ★ → ✨ •` inside markup or strings |
| Separators | `·`, `•` or a spaced `\|` or `/` in strings, `.join(' · ')` |
| False steps | `01`, `02`, `padStart(2` near an index |
| Vague buttons | `>Enviar<`, `>OK<`, `>Confirmar<`, `>Submit<` |
| Vague errors | `Algo deu errado`, `Ops`, `tente novamente mais tarde`, `Something went wrong` |
| Greetings | `Bom dia`, `Bem-vindo`, `Welcome back` |
| Needless messages | `toast.success(`, `com sucesso`, `successfully` |
| Fade-ins | `whileInView`, `IntersectionObserver`, `data-aos`, `fade-in-up` |
| Loose numbers | amounts in tables without `tabular-nums` and right alignment |
| Stacked dialogs | every place that opens a dialog, and what may already be open there |
| Missing hover | clickable elements with no `:hover` rule |
| Lost filters | filter state that never reaches `URLSearchParams`, `history.replaceState` or the router |
| Mixed formats | `toLocaleDateString` options that differ, `min` and `minutos` |

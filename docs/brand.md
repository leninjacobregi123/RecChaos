# Brand & style guide

One visual system for the whole RecChaos journey: this docs site, the GitHub repo, YouTube thumbnails, LinkedIn posts, Medium articles and the final report. Four colours, each with **one job**.

## Colour

<div class="rc-swatches">
  <div class="rc-swatch"><div style="background:#0a0e17"></div><div><strong>Ink black</strong>#0A0E17<br>Structure</div></div>
  <div class="rc-swatch"><div style="background:#ffffff"></div><div><strong>Paper white</strong>#FFFFFF<br>Surface</div></div>
  <div class="rc-swatch"><div style="background:#0ea5e9"></div><div><strong>Sky blue</strong>#0EA5E9<br>Signal</div></div>
  <div class="rc-swatch"><div style="background:#dc2626"></div><div><strong>Alert red</strong>#DC2626<br>Faults only</div></div>
</div>

| Colour | Role | Use it for | Never use it for |
| --- | --- | --- | --- |
| Ink black `#0A0E17` | Structure | Header, nav, table heads, headings, dark backgrounds | Large body text blocks on white (use `#1F2937`) |
| Paper white `#FFFFFF` | Surface | Page background, text on black | Text on sky blue |
| Sky blue `#0EA5E9` | Signal | Links, buttons, highlights, healthy metrics, the "system working" line | Errors or warnings |
| Alert red `#DC2626` | Faults | Injected faults, detected failures, regressions, the anomaly dot | Decoration, emphasis, branding |

!!! danger "The one rule"
    Red means something is broken. If a chart, slide or thumbnail uses red, the viewer should be able to point at the fault.

### Accessible variants

| Token | Hex | Where |
| --- | --- | --- |
| `--rc-sky-deep` | `#0369A1` | Link text on white (passes WCAG AA) |
| `--rc-sky-light` | `#38BDF8` | Link text and lines on black |
| `--rc-red-light` | `#F87171` | Red text on black |
| `--rc-grey-500` | `#64748B` | Captions, secondary text |

## Type

- **Inter**: all text. Headings 700–800 weight with slightly tight letter-spacing.
- **JetBrains Mono**: code, table headers, metric labels and status tags.

## Status tags

Use these in docs, slides and charts, always in this order:

<span class="rc-neutral">planned</span> <span class="rc-ok">healthy</span> <span class="rc-fault">fault injected</span> <span class="rc-alert">detected</span> <span class="rc-ok">resolved</span>

```html
<span class="rc-neutral">planned</span>
<span class="rc-ok">healthy</span>
<span class="rc-fault">fault injected</span>
<span class="rc-alert">detected</span>
```

## Logo

![RecChaos logo](assets/logo.svg){ width="72" }

A black tile with a sky-blue signal trace and a red anomaly dot: a healthy system with one fault. On dark backgrounds use it as is. On white backgrounds the black tile carries it.

## Across channels

| Channel | Background | Accent | Red |
| --- | --- | --- | --- |
| YouTube thumbnails | Ink black | Sky blue title word | The fault being shown that episode |
| LinkedIn posts / carousels | Paper white | Sky blue headings and charts | Only on the metric that dropped |
| Medium articles | Paper white | Sky blue charts | Only on fault markers in charts |
| Charts (all) | Matches the page | Sky blue = baseline / healthy series | Red = fault window or failing series; grey for everything else |

## Where it lives in the code

| File | Contents |
| --- | --- |
| `docs/stylesheets/tokens.css` | Every colour, font and radius as a CSS variable. The only place values are defined. |
| `docs/stylesheets/extra.css` | Components (header, tables, cards, buttons, tags) built only from tokens. |
| `docs/assets/logo.svg` | Logo and favicon. |
| `mkdocs.yml` | Theme features, palette toggle, navigation. |

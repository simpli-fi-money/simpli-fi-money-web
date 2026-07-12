# Simpli-FI Money — Design System

The shared visual identity for the Simpli-FI Money division and its products. The brand site in [`www/`](www/) is the reference implementation.

## Concept: "instruments of value"

The visual language is **guilloché** — the engraved rosette lattice found on banknotes, certificates, and stock instruments. It is literally the visual grammar of *things that hold value and must be trusted*, which is exactly what this division builds software for. It is rendered as a live canvas figure (`www/guilloche.js`), not a static image.

The palette is **"brass & ledger."** It deliberately avoids the two reflexes of the category:
- **Not** the fintech navy-and-gold cliché.
- **Not** the reflexive "terminal-native dark mode" counter-move.

Instead: graphite ink on document-white (light) / lamplit near-black (dark), with a single restrained aged-brass primary and a deep ledger-green accent. The mood is a private-bank library and a well-set annual report — exact, substantial, unshowy.

## Color (OKLCH, both themes)

Tokens are defined on `:root` and redefined in full under `@media (prefers-color-scheme: dark)`, `:root[data-theme="dark"]`, and `:root[data-theme="light"]`. **Always redefine the complete token set under every theme selector** — a partial override is how a dark-OS visitor toggling to light gets a broken control (this bit us once; see the button-contrast fix in `www/styles.css`).

| Token | Light | Dark | Role |
|---|---|---|---|
| `--bg` | `oklch(0.992 0 0)` | `oklch(0.163 0.008 60)` | page ground |
| `--surface` | `oklch(0.963 0.003 65)` | `oklch(0.203 0.010 60)` | panels / alternating sections |
| `--ink` | `oklch(0.205 0.012 55)` | `oklch(0.935 0.006 70)` | body text |
| `--muted` | `oklch(0.435 0.013 55)` | `oklch(0.705 0.013 65)` | secondary text |
| `--faint` | `oklch(0.505 0.012 55)` | `oklch(0.60 0.012 65)` | small meta / labels |
| `--brass` | `oklch(0.585 0.135 55)` | `oklch(0.72 0.132 60)` | primary brand |
| `--brass-ink` | `oklch(0.485 0.128 52)` | `oklch(0.75 0.13 60)` | brass for small marks/links on ground |
| `--brass-btn` | `oklch(0.455 0.13 52)` | `oklch(0.72 0.132 60)` | filled button (holds white text in light) |
| `--ledger` | `oklch(0.415 0.078 155)` | `oklch(0.68 0.10 156)` | accent — deep ledger green |

**Contrast is non-negotiable.** Every text pair must clear WCAG AA (≥4.5:1 body, ≥3:1 large). The reference site passes in both themes (body ~7.3–7.8, brass emphasis ~6.5–8.4, small print ~4.9–5.8, filled button ~7.5). Verify with real rendered RGB, and **measure after transitions settle** — a synchronous read right after a theme flip catches the pre-transition color and lies.

## Typography

Two families, paired on a contrast axis, **self-hosted** (`www/fonts/`, `@font-face` from local `.woff2`) — a privacy-conscious financial brand does not leak visitors to a font CDN.

- **Display — Libre Caslon Display.** Document/letterhead authority. Used for the one dramatic hero statement and section headings. Off the reflex-reject list (not Fraunces/Playfair/Cormorant).
- **Text/UI — Libre Franklin** (variable). Institutional American gothic (Franklin Gothic lineage). Body, labels, ledger, UI.

Hero ceiling `clamp()` max ≈ 5.4rem; display letter-spacing ≈ −0.02em; `text-wrap: balance` on h1–h3; body 65–75ch.

## Layout

Typographic and index-like, generous negative space. The four products render as a **ledger/register** (hairline-ruled rows: name · description · status), *not* an identical card grid. Status is honest and understated ("In development," "Research preview") — never a loud green "live" pill for something that isn't.

## Motion

The guilloché is never fully at rest: it turns slowly and continuously — a banknote-slow rotation (~150s per revolution) that **quickens slightly as the visitor scrolls, then settles**. Below the fold, content rises into view as it enters — staggered across the ledger rows, the principles, and the audience list — and the hero plate carries a gentle parallax. The register still reads as a private-bank library, not a startup: the motion is slow, weighted, and purposeful — a turning instrument, never bouncy or decorative-for-its-own-sake.

All kinetic motion is **fail-open and accessible**. It is enabled only behind `html.sfm-motion`, set at load when the visitor hasn't asked for reduced motion *and* `IntersectionObserver` exists; the rotation loop self-disables under the same condition and pauses when the figure is off-screen; and a load-time failsafe guarantees content is never left hidden. `prefers-reduced-motion` (and no-JS) get the full static site — the guilloché draws once and holds. Implementation: rotation via a compositor-only `transform` on the canvas element (no per-frame redraw); reveals via a single `IntersectionObserver`.

## Bans (in addition to the shared ones)

No "un-freezable"/"no-custody"/"licensed"/"certified"/"live" language on any surface until it is verifiably true (see `governance/SECURITY.md` and the honest-copy rule in `CLAUDE.md`). No side-stripe card borders, no gradient text, no glassmorphism-by-default, no hero-metric template, no eyebrow-on-every-section, no fabricated logos/metrics/testimonials.

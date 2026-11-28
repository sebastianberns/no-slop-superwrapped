# Louis Vuitton brand guide
> Source: https://www.louisvuitton.com/ · Captured: 2026-11-28 · Reference extraction; assets belong to their owners.

> **Extraction status: blocked.** louisvuitton.com returned an Akamai "Access denied" page to both static fetch (HTTP 403) and the headless browser. Nothing was bypassed. Style values below are **(from brand knowledge)** unless marked inferred; imagery and logo are public Wikimedia Commons files with licences recorded in `brand.json`.

## Overview
Louis Vuitton is a French fashion house founded in Paris in 1854 as a trunk maker. Its collections include luggage, handbags, clothing, shoes and accessories (from the brief). It is the flagship maison of LVMH and positions itself on heritage travel craftsmanship ("L'Art du Voyage"), iconic canvases (Monogram, Damier) and cultural patronage (fashion shows, artist collaborations, Fondation Louis Vuitton) (from brand knowledge).

## Brand vibe and audience
Assured, understated, heritage-proud, cinematic and travel-minded: a maison that whispers rather than sells. It is deliberately *not* trendy-loud, discount-driven, playful-startup or tech-minimal; every surface feels like a gallery wall for one object. The audience (inferred from category and price points in the thousands) is affluent, style-literate adults worldwide plus aspirational buyers entering through small leather goods; they want status, longevity and the story of craft, and they already know the codes (Monogram, Speedy, Neverfull), so copy never explains the basics.

## Visual theme
Bright white, airy and low-density: a centred black wordmark, full-bleed campaign photography or film, one short line and one call to action per screen. Warmth comes from the products themselves (Monogram brown canvas, cognac leather, brass hardware) rather than from UI colour. Corners are square, shadows absent, typography light and widely spaced (from brand knowledge).

## Logo
| Asset id | Source URL | Use | Background |
|---|---|---|---|
| `logo-primary-png` (primary, registered in fal) | https://thumb.wikimedia.org/wikipedia/commons/thumb/7/76/Louis_Vuitton_logo_and_wordmark.svg/1920px-Louis_Vuitton_logo_and_wordmark.svg.png | LV monogram above LOUIS VUITTON wordmark, 1920px PNG | White / light |
| `logo-primary` (alternate, SVG; fal Assets rejected it) | https://upload.wikimedia.org/wikipedia/commons/7/76/Louis_Vuitton_logo_and_wordmark.svg | Same lockup as vector | White / light, or knocked out to white on dark |

- Website header uses the wordmark alone, centred, in #19110B (from brand knowledge). For a mark-only use, crop the interlocking serif LV from `logo-primary`.
- Clear space: at least the cap height of the wordmark on every side. Minimum wordmark width ~80px.
- Solid black or solid white only. Never recolour (no brown/gold logos), outline, gradient, rotate, stretch, add shadows, or tile the logo over imagery.

## Color
| Role | Name | Hex | oklch | Usage |
|---|---|---|---|---|
| background | White | #FFFFFF | oklch(100% 0 0) | Page/canvas |
| surface | Warm off-white | #F6F5F3 | oklch(97.0% 0.003 85) | Product tiles, panels, footer |
| foreground | LV black | #19110B | oklch(18.6% 0.018 58) | Text, wordmark, primary buttons |
| muted | Warm grey | #6F6A64 | oklch(52.7% 0.011 73) | Secondary text (inferred) |
| border | Hairline | #E1DFDB | oklch(90.4% 0.006 85) | 1px dividers (inferred) |
| accent | Monogram brown | #5A3E2B | oklch(39.1% 0.050 55) | Brand accent from the canvas; sparing |
| accent-secondary | Monogram ochre / brass | #B8915A | oklch(68.1% 0.086 75) | Motif/hardware details, on dark only |
| accent-tertiary | Saffron packaging orange | #D9622B | oklch(63.5% 0.164 43) | Gift boxes and bags in imagery, never text |
| error | Error red | #C1272D | oklch(52.9% 0.189 25) | Form errors (inferred) |

Dark mode (end cards, film titles): background #19110B, surface #2A221C, foreground #F6F5F3, muted #A39E97.

Contrast (WCAG): foreground/background 18.64 AA; foreground/surface 17.11 AA; muted/background 5.36 AA; accent/background 9.73 AA; accent-secondary/background **2.9 fails** (use on dark: 6.42 AA); accent-tertiary/background **3.66 fails** for text; dark muted/dark background 7.01 AA.

Gradients: none. The brand uses flat colour and photography.

## Typography
- **Display and body:** *Louis Vuitton Web* (proprietary house sans) (from brand knowledge). Stand-in: **Jost** (Google Fonts, Futura-like geometric, matches the wordmark's construction), then Futura, Helvetica Neue, Arial.
- Weights: 300-400 for headlines, 400 body, 500 at most for small labels. Never bold display.
- Scale (inferred): h1 32px/1.2 with +0.04em tracking, often uppercase; h2 24px/1.25; body 14px/1.5 +0.02em; captions 12px uppercase +0.06em.
- Files: none captured (site blocked). Jost: https://fonts.googleapis.com/css2?family=Jost:wght@300;400;500&display=swap
- Licence: the house face is proprietary to Louis Vuitton; do not imitate it with traced glyphs.

## Voice and tone
- Adjectives: assured, understated, heritage-proud, poetic, travel-minded.
- Person: speaks of itself as "the Maison" / "Louis Vuitton"; addresses the reader only in invitations ("Discover").
- Casing: Title Case for product and collection names (Monogram, Speedy, Neverfull, Keepall); sentence case body; uppercase nav labels and wordmark.
- Short declarative lines, no exclamation marks, no urgency, no prices in hero copy.
- Use: Maison, savoir-faire, the Art of Travel, Monogram canvas, craftsmanship, creations, discover, collection, since 1854.
- Avoid: sale, deal, cheap, hurry, limited time, must-have, slang, emoji.
- Examples (from brand knowledge, not captured from the live site): "L'Art du Voyage" · "Core Values" (campaign) · "Where will life take you?" · CTA "Discover the Collection" · CTA "Shop Now".

## Imagery and video
Style: editorial luxury photography and cinematic film; heritage trunks; clean still lifes of leather goods; flagship architecture. Warm tones (canvas brown, cognac, brass), natural or soft studio light, generous negative space, product as hero.

Sample gallery (public Wikimedia Commons; licences in `brand.json`):
- `storefront-paris-trunk`: https://thumb.wikimedia.org/wikipedia/commons/thumb/3/34/Louis_Vuitton_%40_Paris_%2825741164594%29.jpg/1920px-Louis_Vuitton_%40_Paris_%2825741164594%29.jpg (building wrapped as a giant trunk)
- `trunk-trianon-antique`: https://thumb.wikimedia.org/wikipedia/commons/thumb/f/f1/Antique_Louis_Vuitton_Trianon_Luggage%2C_Madrid%2C_Spain%2C_2016.jpg/1920px-Antique_Louis_Vuitton_Trianon_Luggage%2C_Madrid%2C_Spain%2C_2016.jpg
- `trunk-shoe-1920s`: https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c4/1920s_Louis_Vuitton_Shoe_Trunk_%285774633834%29.jpg/1920px-1920s_Louis_Vuitton_Shoe_Trunk_%285774633834%29.jpg
- `trunk-desk`: https://thumb.wikimedia.org/wikipedia/commons/thumb/4/41/Baul_escritorio_Louis_Vuitton.jpg/1920px-Baul_escritorio_Louis_Vuitton.jpg
- `ad-1898`: https://upload.wikimedia.org/wikipedia/commons/8/89/Advertisement_for_Louis_Vuitton_July_1898.jpg
- `store-brisbane-interior`: https://thumb.wikimedia.org/wikipedia/commons/thumb/2/2e/Louis_Vuitton_Brisbane_shop%2C_2023%2C_01.jpg/1920px-Louis_Vuitton_Brisbane_shop%2C_2023%2C_01.jpg
- `store-singapore-marina-bay`: https://thumb.wikimedia.org/wikipedia/commons/thumb/8/8c/Marina_Bay_Sands_and_illuminated_polyhedral_building_Louis_Vuitton_over_the_water_at_blue_hour_with_pink_clouds_in_Singapore.jpg/1920px-Marina_Bay_Sands_and_illuminated_polyhedral_building_Louis_Vuitton_over_the_water_at_blue_hour_with_pink_clouds_in_Singapore.jpg
- `store-paris-facade`: https://upload.wikimedia.org/wikipedia/commons/8/86/Tienda_Louis_Vuitton_Par%C3%ADs.jpg
- `fondation-foyer`: https://thumb.wikimedia.org/wikipedia/commons/thumb/a/aa/Louis_Vuitton_Foundation%2C_foyer.jpg/1920px-Louis_Vuitton_Foundation%2C_foyer.jpg

Video: none captured (site blocked). Motion (from brand knowledge): slow crossfades, slow push-ins, natural light, travel and atelier close-ups; no bouncy easing.

## Layout and components
- Radius 0: square buttons, tiles, inputs.
- Borders 1px hairline #E1DFDB; no drop shadows.
- 8px spacing grid with very generous section padding; low density, one idea per screen.
- Header: centred wordmark, sparse icons, white, hairline under it.
- Primary button: solid #19110B, white label; secondary: 1px #19110B outline, transparent fill.
- Product cards: image on #F6F5F3, name in Title Case below, price muted, no badges.

## Dos and don'ts
- Do keep the background white or LV black; let products and photography carry the colour.
- Do use the logo in solid black or white only, centred, small, with ample clear space.
- Do show craft: canvas texture, stitching, brass hardware, the trunk heritage.
- Do keep copy to one short line plus one CTA; Title Case product names.
- Do use slow, cinematic motion and natural light.
- Don't use gradients, neon, glassmorphism, rounded pill buttons or drop shadows.
- Don't invent Monogram patterns (the motif is LV initials, a four-petal flower, a four-pointed star and a flower in a circle); if unsure, use plain canvas brown.
- Don't use sales language, prices in hero copy, exclamation marks or emoji.
- Don't put ochre/brass or saffron text on white (fails contrast).
- Don't recolour the logo brown or gold.

## Agent prompt guide
Paste-ready: "Louis Vuitton, the Paris maison founded in 1854 as a trunk maker. Quiet, assured luxury: white or warm brown-black (#19110B) grounds, generous negative space, a small centred black LOUIS VUITTON wordmark in a light geometric sans with wide tracking. Warmth comes only from the products: Monogram canvas brown (#5A3E2B), cognac leather, polished brass hardware, the occasional saffron-orange gift box. Cinematic, natural light, slow camera moves, heritage trunks, travel and atelier craft close-ups. One short, poetic line; no sales language, no gradients, no rounded UI, no logo tiling."

```css
:root {
  --lv-bg: #FFFFFF;
  --lv-surface: #F6F5F3;
  --lv-fg: #19110B;
  --lv-muted: #6F6A64;
  --lv-border: #E1DFDB;
  --lv-accent: #5A3E2B;       /* Monogram brown */
  --lv-accent-2: #B8915A;     /* ochre / brass, dark bg only */
  --lv-accent-3: #D9622B;     /* saffron packaging, imagery only */
  --lv-radius: 0px;
  --lv-font: "Louis Vuitton Web", "Jost", "Futura", "Helvetica Neue", Arial, sans-serif;
}
```

Example prompts:
1. "Slow push-in on a vintage Louis Vuitton Monogram canvas trunk on a stone floor in soft morning Paris light, brass corners catching a highlight, white negative space above, 35mm film look, no text."
2. "Macro shot of hand-stitching on cognac leather beside brown Monogram canvas in an atelier, warm natural window light, shallow depth of field, calm and precise."
3. "End card: warm brown-black #19110B background, small centred white LOUIS VUITTON wordmark, one line beneath in light wide-tracked sans: 'The Art of Travel'."

## Provenance
- **Measured:** nothing from louisvuitton.com (Akamai block: HTTP 403 static; "Access denied" page in headless browser, reference ID logged in session). Measured: logo and imagery URLs exist and render (fetched from Wikimedia Commons and viewed; inspection copies in `_evidence/inspect/`), their licences (Commons API), and the oklch/contrast maths for the palette.
- **From brand knowledge:** all colours, typography, voice examples, layout and motion rules, tagline.
- **Inferred:** muted, border, error and dark surface/muted colours; type scale; audience.
- **fal registration:** 10 of 11 assets registered; the SVG logo was rejected (HTTP 400), its PNG raster is registered and is the primary logo. Collection creation returned 409 (a collection named `hidden-01-louis-vuitton` already exists), so assets were registered without a collection.
- **Gaps:** no site screenshot, CSS, computed styles or font files; no official videos; no mark-only or white logo file; proprietary font (Jost is a stand-in); saffron packaging hex is approximate. Re-run extraction from an unblocked network or supplied HTML/screenshots to replace brand-knowledge values with measurements.

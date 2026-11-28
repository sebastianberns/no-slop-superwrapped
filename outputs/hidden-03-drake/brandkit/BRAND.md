# Drake Related brand guide
> Source: https://drakerelated.com/ · Captured: 2026-11-28 · Reference extraction; assets belong to their owners (Drake / OVO / Drake Related).

## Overview
Drake Related is "the official website of Drake": a Shopify store presented as an explorable 3D house. Visitors move between rooms (Front, Studio, Bedroom, Closet, El Chico Studios, Air Drake, Pool, Kitchen) and shop album merch, vinyl and partner lines (Certified Lover Boy, NOCTA, OVO, October's Very Own, Better World Fragrance House, El Chico Studios). Albums are organised as eras from *So Far Gone* to *$ome $exy $ongs 4 U*. Drake himself is a Toronto rapper, singer and songwriter (from the brief).

## Brand vibe and audience
Quiet luxury with an inside joke: cool, private, assured, and a little playful. It shows you around the house and doesn't sell at you. It is deliberately *not* loud hype-merch, not a concert-photo fan page, and not neon streetwear. The current version of the house is entirely frozen, an icy, cinematic mood (inferred to be an era/campaign theme). The audience (inferred) is Drake fans and OVO/NOCTA collectors, 18-35. They already know the catalogue, recognise references like "Anita Max Wynn" or "Hotline Bling Pool Float" without explanation, and buy limited drops (most items are SOLD OUT; vinyl around $40, fragrance $54-195).

## Visual theme
A single photoreal isometric 3D render fills the screen edge to edge, like a dollhouse cutaway of a mansion. Right now everything is frozen over: frost, icicles, snow-covered G-Wagons, a pool locked in ice, all in cool blue-grey with small warm lamp glows. The interface stays nearly invisible: white 16px Helvetica Neue labels in the four corners and small circular arrow hotspots. Shop and product pages switch to plain white with black text.

## Logo
There is no image wordmark. The wordmark is live text **"Drake Related"** in Helvetica Neue Bold 16px, centred at the top. The mark is a plain circled R (®), used as the favicon and as the bottom-right menu button.

| Asset id | Source URL | Use | Background |
|---|---|---|---|
| `logo-primary` | https://cdn.shopify.com/oxygen-v2/27038/49697/104294/3591016/assets/favicon-BaeAQNqa.png | circled-R mark, 512px PNG | white (black mark) |
| `logo-mark-webp` | https://cdn.shopify.com/s/files/1/0454/5616/2972/files/favicon.webp | same mark, webp | white |

- Wordmark: set "Drake Related" in Helvetica Neue Bold, same size as surrounding UI. Use white over imagery and black on white.
- Clear space: at least the cap height on all sides. Minimum size: 16px text / 16px mark.
- Misuse: don't add colour, gradients, outlines or effects; don't enlarge the wordmark into a giant headline; don't swap in OVO owl or other sub-brand marks as the Drake Related logo.

## Color
The UI is pure black and white. All chromatic colour comes from the renders.

| Role | Name | Hex | oklch | Usage |
|---|---|---|---|---|
| background | White | `#ffffff` | oklch(100% 0 0) | page/loader background (`body{background:#fff}`) |
| surface | Black | `#000000` | oklch(0% 0 0) | room-viewer wrapper behind renders |
| foreground | Black | `#000000` | oklch(0% 0 0) | body text on white |
| foreground-on-image | White | `#ffffff` | oklch(100% 0 0) | nav, wordmark, hotspot arrows over renders |
| muted | Graphite | `#5e5e5e` | oklch(48.2% 0 0) | secondary text |
| muted-light | Cool grey | `#9da3af` | oklch(71.4% 0.019 264.4) | form labels only |
| border | Neutral 300 | `#d4d4d4` | oklch(87% 0 0) | mobile Cart/Menu button border |
| surface-alt | Pale stone | `#e2e0e1` | oklch(90.9% 0.003 345.2) | product tile backgrounds |
| accent | Frost blue | `#8fa6c4` | oklch(71.8% 0.051 255.2) | *derived from imagery*: dominant hue of the frozen renders; use as a grade/tint |
| accent-secondary | Studio ember | `#c8402f` | oklch(56.5% 0.175 30.4) | *derived from imagery*: warm red of the og:image studio; one warm highlight |
| error | Red 500 | `#fb2c36` | oklch(63.7% 0.237 25.3) | validation errors only |

**Dark mode:** the room viewer is effectively dark mode, with black `#000` behind a full-bleed render and white type.

**Contrast:** black on white 21:1 (AA); graphite on white 6.48:1 (AA); cool grey on white 2.53:1 (**fails**, labels only); black on pale stone 15.98:1 (AA); black on frost blue 8.42:1 (AA); white on frost blue 2.49:1 (**fails**); white on ember 4.96:1 (AA).

**Gradients:** none. White text over the renders relies on the image's darker areas and a soft `0 0 10px rgba(0,0,0,.2)` shadow.

## Typography
- **Primary (everything): Helvetica Neue LT Pro** (CSS family `Helvetica Neue wf`), Roman 400 and Bold 700. Nav uses 600, wordmark 700. Fallbacks: Helvetica, Arial, sans-serif. Stand-in when unlicensed: **Inter Tight** (stand-in for Helvetica Neue).
  - Files: [Roman woff2](https://cdn.shopify.com/oxygen-v2/27038/49697/104294/3591016/assets/HelveticaNeueLTPro-Roman-Ss2npeHW.woff2), [Bold woff2](https://cdn.shopify.com/oxygen-v2/27038/49697/104294/3591016/assets/HelveticaNeueLTPro-Bd-8YaHn8ov.woff2)
- **Secondary (optional): Superstudio** (Lineto), declared via `@font-face` ([ttf](https://cdn.shopify.com/oxygen-v2/27038/49697/104294/3591016/assets/SuperstudioLLWeb-Regular-D8RE70tW.ttf)), but no rule on the home page uses it. Stand-in: Space Grotesk.
- **Scale:** almost flat. UI is 16px/1.5 throughout; small 14px, xs 12px; largest token 36px (`--text-4xl`). Hierarchy comes from position and weight, not size.
- Licence: both faces are commercial. The file URLs are for reference only.

## Voice and tone
- **Adjectives:** understated, deadpan, insider, confident without saying so.
- **Person:** third person about Drake ("Drake's eighth studio album is here"). "You" appears only in utility copy (FAQ, subscribe).
- **Casing:** Title Case for nav and product names; ALL CAPS on some merch (SCORPION HOODIE, VIEWS SWEATPANT); sentence case for descriptions. Uses `$` for S in *$ome $exy $ongs 4 U* / "$$$4U".
- **Use:** Explore, Shop All, Projects, Albums, room names, Toronto, song/meme references left unexplained.
- **Avoid:** hype adjectives, exclamation marks, "elevate/unleash/iconic", explaining the joke.
- **Verbatim examples:**
  - "Drake Related – The Official Website of Drake"
  - "Drake's eighth studio album is here–with SZA, Bad Bunny, J. Cole, and more."
  - "Add to Cart (Vinyl)"
  - "Someone in Toronto Hoodie" · "Hotline Bling Pool Float" · "Anita Max Wynn Hat"
  - "Receive email updates about launches, new product info, exclusive access, and more."

## Imagery and video
**Style:** photoreal isometric 3D renders of Drake's house, seen from a high three-quarter "dollhouse" angle. In the current frozen era, every surface has frost and icicles, the palette is cool blue-grey, and a few warm lamps glow. The og:image shows the earlier warm red studio. **Treatment:** full-bleed with no frames or radius. Images load blurred (24px) and sharpen. Product shots sit flat on pale stone.

Gallery (source URLs, asset ids):
- `room-front-frozen`: https://cdn.shopify.com/s/files/1/0454/5616/2972/files/front_frozen.png (home hero, mansion forecourt with frozen G-Wagons)
- `social-card`: https://cdn.shopify.com/s/files/1/0454/5616/2972/files/cover-image_1b6f9254-77d4-4b0a-abdf-e3119f0ff44a.webp (warm red studio, og:image)
- `room-studio-frozen`: https://cdn.shopify.com/s/files/1/0454/5616/2972/files/studio_frozen.png
- `room-bedroom-frozen`: https://cdn.shopify.com/s/files/1/0454/5616/2972/files/bedroom_frozen.png
- `room-closet-frozen`: https://cdn.shopify.com/s/files/1/0454/5616/2972/files/closet_frozen.png
- `room-pool-frozen`: https://cdn.shopify.com/s/files/1/0454/5616/2972/files/pool_frozen.png
- `room-kitchen-frozen`: https://cdn.shopify.com/s/files/1/0454/5616/2972/files/kitchen_frozen.png
- `room-air-drake-frozen`: https://cdn.shopify.com/s/files/1/0454/5616/2972/files/air_drake_frozen.png
- `room-el-chico-frozen`: https://cdn.shopify.com/s/files/1/0454/5616/2972/files/gallery_frozen.png
- `product-sss4u-vinyl`: https://cdn.shopify.com/s/files/1/0454/5616/2972/files/20250331_SSS4U_VINYL.jpg
- `product-fatd-tee`: https://cdn.shopify.com/s/files/1/0454/5616/2972/files/FATD_BLACK_FRONT.jpg

**Video:** none on the home or room pages. Album pages list music videos (e.g. "8AM in Charlotte", "Another Late Night ft. Lil Yachty"), but no files were captured.

## Layout and components
- **Radius:** 0 on imagery and buttons; 50% on circular arrow hotspots (12.5px).
- **Borders:** none on desktop; 1px `#d4d4d4` around mobile Cart/Menu.
- **Shadow:** only `0 0 10px rgba(0,0,0,.2)` behind white hotspots.
- **Spacing:** Tailwind 4px base; generous empty space, with UI pinned to the four corners.
- **Nav:** top-left "Albums · Projects · Shop All"; top-centre wordmark; top-right "Cart ( 0 )"; bottom-left "Explore"; bottom-right "®".
- **Buttons/cards:** text-only buttons, no fills. Product grid tiles have no card chrome.

## Dos and don'ts
- Do let one full-bleed isometric render carry the frame; keep the UI to small white corner labels.
- Do use the frozen-mansion world (frost, icicles, cool blue-grey, warm lamp points) as the current visual signature.
- Do set all type in Helvetica Neue (or Inter Tight stand-in) at one size; build hierarchy with weight and position.
- Do keep copy short, factual and in-joke-literate; product names carry the personality.
- Do use black on white for commerce/info screens.
- Don't add gradients, glows, neon or coloured buttons; colour comes only from the imagery.
- Don't use giant display headlines or the generic indigo/purple tech palette.
- Don't use hype language or exclamation marks.
- Don't put white text on light frost areas (white on frost blue is 2.5:1). Place it over darker parts of the render.
- Don't show the artist's face as the hero; the house stands in for him.

## Agent prompt guide
Paste-ready brief:

> Drake Related look: a single photoreal isometric 3D render of a luxury mansion interior or exterior, seen from a high three-quarter dollhouse angle and completely frozen over: frost on every surface, long icicles, snow-dusted supercars and furniture, a cool blue-grey palette (#8fa6c4 frost) with a few warm amber lamp glows. Cinematic, quiet, expensive. Interface overlay is minimal: white Helvetica Neue 16px semibold labels pinned to the corners ("Albums", "Projects", "Shop All", "Drake Related" centred top, "Explore" bottom-left, "®" bottom-right). No gradients, no neon, no big headlines, no people in focus. Copy is short and deadpan, Title Case, with insider references.

```css
:root {
  --dr-bg: #ffffff;
  --dr-surface: #000000;
  --dr-fg: #000000;
  --dr-fg-on-image: #ffffff;
  --dr-muted: #5e5e5e;
  --dr-border: #d4d4d4;
  --dr-surface-alt: #e2e0e1;
  --dr-accent: #8fa6c4;        /* frost, from imagery */
  --dr-accent-2: #c8402f;      /* studio ember, from imagery */
  --dr-error: #fb2c36;
  --dr-font: "Helvetica Neue LT Pro", "Helvetica Neue", "Inter Tight", Helvetica, Arial, sans-serif;
  --dr-text: 16px;
  --dr-radius: 0;
  --dr-ease: cubic-bezier(.4,0,.2,1);
}
```

Example prompts:
1. "Isometric 3D render, high three-quarter view, of a private recording studio entirely frozen in ice: sectional sofa, mixing desk, mic stand and synths covered in frost and icicles, cool blue-grey light with one warm amber lamp, photoreal, ultra-detailed, no people."
2. "Slow isometric camera drift across a frozen mansion forecourt at dusk: snow-covered G-Wagon and Rolls-Royce, icicles on French limestone facade, lanterns glowing warm, white small sans-serif text 'Drake Related' centred at top, nothing else on screen."
3. "Overhead isometric render of a luxury pool frozen solid, pink striped pool floats locked in ice, striped cabanas, snow-white deck, soft blue light, end card with white Helvetica Neue text 'Shop All' bottom-left and a small ® bottom-right."

## Provenance
**Measured:** the page rendered via agent-browser (the static harvest timed out on the first try). The following come from CSS and computed styles: colors `#fff`/`#000`/`#5e5e5e`/`#9da3af`/`#d4d4d4`/`#e2e0e1`/`#fb2c36`, fonts (Helvetica Neue LT Pro and Superstudio `@font-face`, `body` font-family), the 16px/600-700 nav and wordmark sizes, radius, shadow, motion tokens and the loader animation. Room render URLs came from each `/rooms/*` page, fetched in the browser session. Product images and copy came from `/collections/shop-all`, `/collections/for-all-the-dogs` and `/pages/faqs`. Logo candidates were viewed: both favicons are the circled-R; the inline SVG was a hotspot arrow and was discarded. Screenshot: `_evidence/screenshot.png`.

**Inferred:** the accent (#8fa6c4) and accent-secondary (#c8402f) were eyeballed from the render images, not from CSS. The "frozen" theme being a campaign/era, and the audience description, are also inferred.

**Gaps:** no image wordmark exists (live text only). No hero video on the site. Superstudio usage was not located. Plain `curl` of sub-pages hits a Cloudflare "Verifying your connection" check (saved in `_evidence/inspect/`), so sub-pages were read through the real browser session; nothing was bypassed. The fonts are proprietary.

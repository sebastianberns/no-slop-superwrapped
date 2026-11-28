# No Slop Allowed brand guide
> Source: https://luma.com/x0qhqiyl · Captured: 2026-11-28 · Reference extraction; assets belong to their owners (36 Labs, fal, Luma).

## Overview
**No Slop Allowed: A Creative Harness Hackathon by 36 Labs X fal** is a one-day creative AI hackathon, held Saturday 28 November 2026, 09:00–18:00, at Ramen Space, Dalston, London. It is co-branded by two hosts:
- **36 Labs** is "a seed-stage AI startup improving how models reason about creative decisions".
- **fal** is "the generative media platform trusted by millions of developers, putting leading image, video and audio models within reach through one API".

The challenge: "build a creative harness that turns a brief into content worth paying attention to." There are $4,000 in prizes, food and drink are provided, and winners can fast-track interviews at 36 Labs.

## Brand vibe and audience
**Vibe:** hot, graphic, underground and craft-proud. It reads like a club flyer for engineers, with halftone gradient on grainy black and white type. It is deliberately *not* corporate SaaS: no indigo-on-white gradients, no glossy 3D, no hype words. The name itself is a stance against generic AI output. **Audience (inferred from copy and venue):** London AI engineers, creative technologists and founders. They can wire up models already. They want to prove they have taste and judgement, win prizes and get noticed by an AI startup that is hiring. They are expert, so do not explain basics to them.

## Visual theme
Dark, high-contrast and sparse. Use a near-black grainy ground with one liquid band of saturated gradient (orange → red → magenta → violet), rendered as halftone dots with a white-hot fringe. White type sits centred in the negative space. It should feel printed and tactile rather than digital-glossy, and confident rather than busy.

## Logo
The event has no standalone logo. Its identity is the white co-brand lockup **36 × fal**.

| asset id | source URL | use | background |
|---|---|---|---|
| `key-art-cover` (primary) | https://images.lumacdn.com/uploads/xh/bcdbccdb-f374-479f-a8bb-896d104e978b.png | Full lockup "36 × fal" in context: key art and end card | grainy black + gradient |
| `logo-36labs` (mark) | https://images.lumacdn.com/uploads/o4/2d62232d-fa3d-40db-8dc5-cc08edd76779.png | 36 Labs wide "36" numerals | near-black square |
| `logo-fal-mark` (alternate) | https://cdn.prod.website-files.com/6a72ef21c470312422dea9b3/6adae13abdc166c414048332_fal-icon-favicon.png | fal symbol on pink tile | fal pink #f580c4 |

- **Lockup:** the 36 numerals, then a thin "×", then the fal symbol and the lowercase "fal" wordmark. Set everything in white on one baseline at matched height.
- **Clear space:** at least the height of the "36" on every side. Minimum width is 160px for the full lockup.
- **Misuse:** do not recolor the marks to gradient, add the Luma wordmark, set "No Slop Allowed" as a logo (it is a small sans line), or capitalise "fal".

## Color
| role | name | hex | oklch | usage |
|---|---|---|---|---|
| background | Grain Black | #151011 | oklch(18.0% 0.009 4) | Main ground; key art uses #0d0d0d with grain (`--brand-100`) |
| surface | Wine Black | #211015 | oklch(19.9% 0.030 1) | Cards and panels (`--brand-90`) |
| foreground | Blush White | #fef1f4 | oklch(96.9% 0.015 2) | Text and logos; pure #ffffff in key art (`--brand-5`) |
| muted | Ash | #b7b3b4 | oklch(77.0% 0.005 0) | Secondary text (`--secondary-color`) |
| border | Deep Plum | #341720 | oklch(25.0% 0.048 1) | Dividers, nav (`--nav-bg-color`) |
| accent | Cranberry | #d53f76 | oklch(60.0% 0.190 3) | UI accent (`--brand-40`, most frequent) |
| accent-secondary | Flare Orange | #ff7a1a | oklch(72.4% 0.187 49) | Gradient warm edge (estimated from key art) |
| accent-tertiary | Hot Magenta | #e0189a | oklch(60.6% 0.245 348) | Gradient middle (estimated) |
| accent-quaternary | Electric Violet | #7b2cf0 | oklch(53.0% 0.261 293) | Gradient core (estimated) |
| signal-red | Signal Red | #ff1f3d | oklch(63.9% 0.246 23) | Gradient between orange and magenta (estimated) |
| button | RSVP Pink | #ca346e | oklch(56.9% 0.190 2) | Primary button, hover #d46688 |
| fal-pink | fal Pink | #f580c4 | oklch(75.1% 0.162 346) | fal tile only |

**Light mode:** Luma's light tint is #ffe8ed (theme-color #ffecf0). Use dark for anything video- or social-facing.

**Contrast:** foreground on background 17.15:1 (AA); muted on background 9.08:1 (AA); white on button 4.97:1 (AA); accent #d53f76 on background 4.31:1 is large text only, so use #e05a86 (5.36:1) for small accent text. Flare orange on background is 7.23:1.

**Gradients:**
- Key-art band: `linear-gradient(100deg, #ff7a1a 0%, #ff1f3d 30%, #e0189a 60%, #7b2cf0 100%)`, shown as a halftone dot screen with a soft white fringe where it meets black.
- Social-card backdrop (Luma generated): `linear-gradient(120deg, #51122a, #a82d5b, #b0208f)`.

## Typography
- **Display:** the 36 Labs "36" is custom wide extended lettering. Use **Unbounded** 700/800 as a stand-in, with Archivo Expanded as a fallback. Use it for single words and numerals only ("36", "4,000", "NO SLOP").
- **Body:** **Inter** 400/500/600, falling back to system-ui. The key-art footer "No Slop Allowed · Sat 28 Nov · Ramen Space, Dalston" is set in this kind of neutral grotesk. Luma's own UI uses Inter (from brand knowledge).
- **Mono (optional, not observed):** JetBrains Mono, for harness or code UI.
- **Scale:** H1 ~32px/1.15 semibold; body 16px/1.5; caption 13–14px.
- **Files:** no font files were captured because the CSS was unreachable. Use the Google Fonts URLs in brand.json. The brand's own faces may be licensed.

## Voice and tone
- **Adjectives:** direct, ambitious, builder-to-builder, anti-slop, warm.
- **Person:** we/you, as in "We'll provide starting briefs; you bring your approach."
- **Casing:** sentence case for copy; Title Case for the event name; always lowercase **fal**; "36 Labs" with a space.
- **Rhythm:** a short challenge line, then a verb list ("explores ideas, chooses how to bring them to life, critiques its own output and makes it better"). Plain hyphen for asides. No exclamation marks.
- **Use:** creative harness, brief, worth watching, worth paying attention to, builders, frontier, creative decisions, slop.
- **Avoid:** revolutionary, unleash, game-changing, magic, emoji-heavy hype, "AI-generated" as a selling point.
- **Verbatim:**
  - "No Slop Allowed"
  - "Your challenge: build a creative harness that turns a brief into content worth paying attention to."
  - "Build a system that explores ideas, chooses how to bring them to life, critiques its own output and makes it better."
  - "Your job is to build the intelligence that makes something worth watching."
  - "a full day of building at the frontier of creative AI."

## Imagery and video
- **Style:** an abstract liquid gradient band with a halftone dot screen and film grain on near-black. It is saturated and hot, with a lot of negative space.
- **Subjects:** abstract flow, the co-brand lockup and a single metadata line. There are no people and no product UI in the official art.
- **Treatment:** halftone, grain, a white-hot fringe and centred white type.
- **Avoid:** glossy 3D blobs, purple-on-white SaaS gradients, stock laptop photos, robots and brains, fantasy AI art, lens flares.

Gallery:
- `key-art-cover`: https://images.lumacdn.com/uploads/xh/bcdbccdb-f374-479f-a8bb-896d104e978b.png (square key art)
- `social-card`: https://images.lumacdn.com/event-social/ny/456d9450-2e42-4310-b7a6-f18dffc653f7.png (1200×630 Luma card)

**Video:** none on the page.

## Layout and components
- **Radius:** cards ~12px; buttons are full pills.
- **Borders:** 0.5px inset hairlines.
- **Shadows:** soft glass (`inset 0 0 0 .5px #ffffff80, inset 0 1px 3px #ffffff40, 0 1px 4px #00000059`).
- **Spacing:** gap 1.25rem, card padding 1rem.
- **Posture:** dark ground, a centred lockup and one gradient element per frame. Put metadata in a single middot-separated line. CTAs are pills, white or RSVP pink.

## Dos and don'ts
- Do keep frames dark (#0d0d0d–#151011) with a single hot gradient element.
- Do render gradients with a halftone dot texture and grain, not smooth vector fills.
- Do set the lockup in white: "36 × fal", lowercase fal.
- Do write in short, confident sentences that speak to builders ("you").
- Do use the middot line for date and venue: "Sat 28 Nov · Ramen Space, Dalston".
- Don't use purple-on-white or indigo SaaS gradients, glossy 3D or stock photos.
- Don't recolor the logos or put the gradient inside the logo shapes.
- Don't use hype words or exclamation marks. The name already carries the attitude.
- Don't put small cranberry text on black. Use #e05a86 or white.
- Don't add the Luma wordmark to event creative.

## Agent prompt guide
Paste-ready: "No Slop Allowed, a creative AI hackathon by 36 Labs × fal in Dalston, London. The look is a near-black grainy background (#0d0d0d) with a single flowing liquid band of hot gradient (orange #ff7a1a → red #ff1f3d → magenta #e0189a → violet #7b2cf0), rendered as a coarse halftone dot screen with a soft white-hot fringe. Add lots of negative space and centred white sans typography, so it feels like a risograph club flyer. Avoid glossy 3D, stock photography, robots and purple-on-white SaaS gradients. The tone is confident, builder-to-builder and anti-slop."

```css
:root {
  --bg: #151011; --bg-deep: #0d0d0d; --surface: #211015;
  --fg: #fef1f4; --muted: #b7b3b4; --border: #341720;
  --accent: #d53f76; --accent-text: #e05a86; --button: #ca346e;
  --flare-orange: #ff7a1a; --signal-red: #ff1f3d; --hot-magenta: #e0189a; --electric-violet: #7b2cf0;
  --gradient-band: linear-gradient(100deg, #ff7a1a 0%, #ff1f3d 30%, #e0189a 60%, #7b2cf0 100%);
  --font-display: "Unbounded", "Archivo Expanded", sans-serif;
  --font-body: "Inter", system-ui, sans-serif;
  --radius-card: 12px; --radius-pill: 1000px;
}
```

Example prompts:
1. "Macro shot of a liquid ribbon of orange-to-violet light flowing across pure black, printed as a coarse halftone dot screen with film grain, white-hot edge glow, vast negative space, risograph texture, 9:16."
2. "End card: grainy black frame, centred white '36 × fal' lockup, a single halftone gradient band (orange, red, magenta, violet) sweeping behind it, small white line 'No Slop Allowed · Sat 28 Nov · Ramen Space, Dalston'."
3. "Kinetic type: the words 'NO SLOP' in wide extended white letters on black, a halftone gradient wave wipes through them, grain overlay, confident hard cut, no glossy 3D."

## Provenance
**Measured** (from the event page HTML, fetched via DNS-over-HTTPS because luma.com did not resolve locally):
- Luma theme CSS variables: --brand-5…100, --event-primary-button-bg-color, gray scale, radius, shadow, gap.
- Theme "grain-dark" and theme-color #ffecf0.
- Event copy (all voice examples are verbatim), date, venue, hosts and prizes.
- The cover and social image URLs, and the 36 Labs avatar.
- The fal icon URL, taken from fal.ai `<link rel=icon>`.

**Estimated by eye:** the key-art gradient colors (orange, red, magenta, violet) and fal pink. No pixel sampler was available, so treat these hexes as ±10%.

**Inferred:** the audience, the vibe, the display-font stand-in (Unbounded) and motion notes. The body font is Inter (from brand knowledge).

**Gaps:**
- The page stylesheet could not be fetched (DNS), so computed styles and --title-font are unresolved.
- No font files were found.
- There is no standalone event logo, no fal wordmark file (only the symbol) and no video.
- Only 2 imagery samples exist, below the 6–12 target, because the page has just one key art.
- `_evidence/logos/inline-svg-0.svg` is Luma UI chrome and is not used.

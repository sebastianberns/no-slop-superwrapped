# brand.json schema

Must parse as JSON. Media is never downloaded: it lives in `assets` as source URLs (registered in fal by `register.py`). `logo`, `imagery.samples` and `videos` reference assets by `id`. Only inline-SVG logos use a local `file` (relative to the kit directory, must exist).

```json
{
  "name": "Acme", "product": null, "slug": "acme",
  "tagline": "", "description": "2-3 sentences, from site copy",
  "sourceUrl": "https://acme.com", "capturedAt": "YYYY-MM-DD",
  "assets": [
    { "id": "logo-primary", "type": "image", "url": "https://acme.com/logo.svg", "caption": "wordmark, dark on light",
      "fal_asset_id": null },
    { "id": "logo-mark", "type": "image", "file": "logos/inline-svg-0.svg", "caption": "symbol (inline SVG, local only)" },
    { "id": "hero-home", "type": "image", "url": "https://acme.com/hero.webp", "caption": "" },
    { "id": "hero-loop", "type": "video", "url": "https://acme.com/hero.mp4", "caption": "" }
  ],
  "fal_collection_id": null,
  "logo": { "primary": "logo-primary", "mark": "logo-mark",
            "alternates": [], "notes": "usage, min size, clear space, backgrounds" },
  "colors": [
    { "role": "background", "hex": "#f5f4ed", "oklch": "oklch(96% 0.01 90)", "name": "Parchment",
      "usage": "page background", "source": "--bg on :root" }
  ],
  "colorModes": { "dark": [ { "role": "background", "hex": "#000000" } ] },
  "contrast": [ { "fg": "foreground", "bg": "background", "ratio": 15.2, "aa": true } ],
  "gradients": ["linear-gradient(...)"],
  "typography": {
    "display": { "family": "", "fallbacks": [], "weights": [], "urls": ["https://acme.com/fonts/x.woff2"], "googleFontsUrl": null, "notes": "" },
    "body": {}, "mono": {},
    "scale": { "h1": "64px/1.05 -0.02em", "body": "16px/1.5" }
  },
  "voice": { "adjectives": [], "tone": "", "person": "we/you", "casing": "sentence",
             "messagingPillars": [], "vocabulary": { "use": [], "avoid": [] },
             "examples": [ { "kind": "headline", "text": "verbatim", "page": "/" } ] },
  "imagery": { "style": "", "subjects": [], "treatment": "", "avoid": [],
               "samples": [ { "asset": "hero-home", "kind": "hero", "caption": "" } ] },
  "videos": [ { "asset": "hero-loop", "caption": "", "durationSec": null } ],
  "embeds": [],
  "layout": { "radius": "12px", "borderWeight": "1px", "shadow": "", "spacing": "8px grid", "postureRules": [] },
  "motion": { "notes": "easing/duration observed, if any" }
}
```

Extra color roles (accent-tertiary, info, success, warning, error) and extra keys are allowed; dark-mode entries should include oklch too.

Each asset has exactly one of `url` or `file`. `register.py` fills `fal_asset_id` and `fal_url` (the fal-hosted copy the pipeline uses) (and `fal_collection_id`, or `register_error` on failure).

Required: `name, sourceUrl, assets, logo.primary, colors` (roles background, foreground, accent minimum), `typography.display|body`, `voice.tone`.

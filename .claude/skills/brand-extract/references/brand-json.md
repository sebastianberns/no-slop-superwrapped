# brand.json schema

Must parse as JSON. Paths are relative to the kit directory and must exist.

```json
{
  "name": "Acme", "product": null, "slug": "acme",
  "tagline": "", "description": "2-3 sentences, from site copy",
  "sourceUrl": "https://acme.com", "capturedAt": "YYYY-MM-DD",
  "logo": { "primary": "logos/logo-primary.svg", "mark": "logos/logo-mark.svg",
            "alternates": ["logos/logo-white.svg"], "notes": "usage, min size, clear space, backgrounds" },
  "colors": [
    { "role": "background", "hex": "#f5f4ed", "oklch": "oklch(96% 0.01 90)", "name": "Parchment",
      "usage": "page background", "source": "--bg on :root" }
  ],
  "colorModes": { "dark": [ { "role": "background", "hex": "#000000" } ] },
  "contrast": [ { "fg": "foreground", "bg": "background", "ratio": 15.2, "aa": true } ],
  "gradients": ["linear-gradient(...)"],
  "typography": {
    "display": { "family": "", "fallbacks": [], "weights": [], "files": ["fonts/x.woff2"], "googleFontsUrl": null, "notes": "" },
    "body": {}, "mono": {},
    "scale": { "h1": "64px/1.05 -0.02em", "body": "16px/1.5" }
  },
  "voice": { "adjectives": [], "tone": "", "person": "we/you", "casing": "sentence",
             "messagingPillars": [], "vocabulary": { "use": [], "avoid": [] },
             "examples": [ { "kind": "headline", "text": "verbatim", "page": "/" } ] },
  "imagery": { "style": "", "subjects": [], "treatment": "", "avoid": [],
               "samples": [ { "file": "imagery/hero-home.webp", "kind": "hero", "caption": "" } ] },
  "videos": [ { "file": "videos/hero.mp4", "caption": "", "durationSec": null } ],
  "embeds": [],
  "layout": { "radius": "12px", "borderWeight": "1px", "shadow": "", "spacing": "8px grid", "postureRules": [] },
  "motion": { "notes": "easing/duration observed, if any" }
}
```

Extra color roles (accent-tertiary, info, success, warning, error) and extra keys are allowed; dark-mode entries should include oklch too.

Required: `name, sourceUrl, logo.primary, colors` (roles background, foreground, accent minimum), `typography.display|body`, `voice.tone`.

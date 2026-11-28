# Submission

Fill this in before the submission deadline and submit your fork link through the hackathon portal.

## Team

- **Team name**:
- **Members**:
- **Hidden brief(s) run**: hidden-01-louis-vuitton, hidden-02-no-slop-allowed, hidden-03-drake (all three, in parallel with `run-all`)

## How it works

Short overview of your system and how it turns a brief into a finished video.

## How to run

Setup and command to pass in a brief and produce a final video plus `traces.json`.

```bash
# Example:
# <your command> briefs/01-ep-133.md
```

Required environment variables (names only, no keys):
- `FAL_KEY`

## Outputs

Include the final video (repo path or public link) and `traces.json` path for each hidden brief:

| Brief | Final video | Trace |
|---|---|---|
| hidden-01-louis-vuitton | [`outputs/hidden-01-louis-vuitton/20261128-154304/final.mp4`](outputs/hidden-01-louis-vuitton/20261128-154304/final.mp4) (finished after the deadline; final gate 48.8/100, rejected for visible morphing/flicker) | [`outputs/hidden-01-louis-vuitton/20261128-154304/traces.json`](outputs/hidden-01-louis-vuitton/20261128-154304/traces.json) |
| hidden-02-no-slop-allowed | [`outputs/hidden-02-no-slop-allowed/20261128-154304/final.mp4`](outputs/hidden-02-no-slop-allowed/20261128-154304/final.mp4) (finished after the deadline; final gate 31.2/100, revise) | [`outputs/hidden-02-no-slop-allowed/20261128-154304/traces.json`](outputs/hidden-02-no-slop-allowed/20261128-154304/traces.json) |
| hidden-03-drake | [`outputs/hidden-03-drake/20261128-154304/final.mp4`](outputs/hidden-03-drake/20261128-154304/final.mp4) (finished after the deadline; final gate 31.2/100, revise, no hard fails) | [`outputs/hidden-03-drake/20261128-154304/traces.json`](outputs/hidden-03-drake/20261128-154304/traces.json) |

Each brief's measured brand kit (from the brand-extract skill) is in `outputs/<brief>/brandkit/`.

## Notes for judges

Anything worth flagging about what worked, what broke or what you would build next.

- **The hidden-brief runs were still in progress at the deadline.** All three started together
  at 15:43 UTC. Their brand kits were extracted and validated in 4-7.5 minutes. After that,
  fal's LLM queue was heavily congested: a one-word test prompt sat in the queue for over 90
  seconds, and each reasoning call took 5-8 minutes against about 30 seconds earlier in the
  day. The traces committed here are those runs as they stood. Final videos and complete
  traces will be added to these same folders when the runs finish.
- **The pipeline has run end to end.** A full live run on Granola produced a 1920x1080 video in
  `outputs/04-granola/`. It went through brand-extract, the three whats-good gates (concept,
  keyframes, final) and Kling video. The final critic's main complaints (no sound, objects
  changing between shots) are what the later sound, finishing-layer and keyframe-chaining
  work on `main` addresses.

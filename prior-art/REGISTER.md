# Prior art register

These projects are **inspiration only**. We use no code or assets from them. Rules we
adapted are written in our own words in `src/no_slop_superwrapped/goodness/rules.yaml`,
and each rule's `source` field points back to an entry here.

| Key | Project | Licence | What informed us |
|---|---|---|---|
| `brag` | [latent-spaces/brag](https://github.com/latent-spaces/brag) | MIT | Its "creative laws" (hook first, stranger test, show the real thing, specificity, reading time, every frame postable), its tone presets as a diversity axis, and the shape of its storyboard plan |
| `cvt:video-design` | [digitalsamba/claude-code-video-toolkit](https://github.com/digitalsamba/claude-code-video-toolkit), `video-design` skill | MIT | One dominant thing per scene, colour changing only when the story turns, a background drawn from the subject's own structure, and critiquing a contact sheet of stills |
| `cvt:copy_lint` | same repo, `tools/copy_lint.py` | MIT | The idea of linting on-screen copy for stock AI and marketing phrasing |
| `36labs` | Our own team rules | n/a | Rules written by the team |

## Deliberately left out

- **VAD (valence, arousal, dominance) emotion scoring.** A VAD score only means something once it is checked against real viewer reactions, and we have no way to run that check here. The optional `Territory.emotional_arc` field keeps VAD as *planning vocabulary* without producing a score.

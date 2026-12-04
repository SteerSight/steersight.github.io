# SteerSight website

The public landing page for SteerSight, served by GitHub Pages from this
repository's `main` branch. It is one static page, `index.html`, with the
logo files beside it; there is no build step.

The logo files are generated (the meshed S is a triangulation of Inter Display
Bold's S, and the catheter follows the glyph's skeleton):

| File | Use |
|---|---|
| `steersight-logo.svg` | the wordmark, on light backgrounds |
| `steersight-logo-dark.svg` | the wordmark on its navy background |
| `steersight-avatar.svg` | the square mark: the org avatar and the favicon |
| `og-image.png` | the link preview image |
| `video/` | the simulator hero video and its poster frame |

`brand/` holds the logo generator and the layout for `og-image.png`; see
[brand/README.md](brand/README.md) to regenerate or tweak them.

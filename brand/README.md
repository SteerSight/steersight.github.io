# Logo generator

`logo.py` makes every SteerSight logo file. The meshed S is a Delaunay
triangulation of Inter Display Bold's S. The catheter follows the glyph's
skeleton, then runs on as the underline and dips under the g at a constant
distance from the letter.

## Regenerate

You need Inter Display Bold (`fonts-inter` on Debian and Ubuntu, or download
it from rsms.me/inter) and Python 3 with the packages in `requirements.txt`:

```sh
python3 -m venv venv && venv/bin/pip install -r brand/requirements.txt
mkdir -p /tmp/logo && cd /tmp/logo
SW_FONT=/path/to/InterDisplay-Bold.otf ~/path/to/venv/bin/python ~/path/to/brand/logo.py
```

It writes four files into the current directory:

| File | Goes to |
|---|---|
| `steersight-logo.svg` | this repo's root, and `profile/` in `steersight/.github` |
| `steersight-logo-dark.svg` | this repo's root (navy background; the header and link preview) |
| `steersight-logo-ondark.svg` | `profile/` in `steersight/.github` (transparent, for GitHub's dark mode) |
| `steersight-avatar.svg` | this repo's root (the org avatar and the favicon) |

With the defaults, the output matches the committed files byte for byte.

`steersight-avatar.png` (1000 × 1000, in this folder) is the avatar as a PNG,
for places that don't take SVG, such as the GitHub org's profile picture. To
remake it, screenshot `steersight-avatar.svg` at 1000 × 1000 in a browser.

## Settings

All are environment variables:

| Variable | Default | What it does |
|---|---|---|
| `SW_NAME` | `SteerSight` | the word to set; also the file prefix, lowercased |
| `SW_FONT` | `/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf` | the font file |
| `SW_FILLET` | `2.2` | how gently the underline bends into and out of the dip under a descender; larger is gentler |
| `SW_INK`, `SW_GROUND` | `#0B1F3A` | lettering and the dark background |
| `SW_CATH`, `SW_CATH_DK` | `#E8473C`, `#FF6B5E` | the catheter, on light and on dark |
| `SW_FACET` | `#0B1F3A` | the mesh lines in the S |

The gold marker bands near the catheter tip are fixed at `#FFCC33`.

## Link preview image

`og-image.html` lays out `og-image.png` (1200 × 630): the dark logo and the
tagline on navy. Open it in a browser at a 1200 × 630 viewport and take a
screenshot, for example with Playwright:

```js
const {chromium} = require('playwright');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({viewport: {width: 1200, height: 630}});
  await p.goto('file://' + process.cwd() + '/brand/og-image.html');
  await p.screenshot({path: 'og-image.png'});
  await b.close();
})();
```

Use `deviceScaleFactor: 2` for a sharper copy to post in chat.

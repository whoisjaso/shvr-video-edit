# Troubleshooting (things that already went wrong once)

| Symptom | Cause | Fix |
|---|---|---|
| Font files are tiny and "JSON text data" | github.com/.../raw is blocked in Claude Code cloud sessions | Fetch from raw.githubusercontent.com (fetch_assets.sh already does) |
| ElevenLabs music returns 402 | The Music API needs a paid plan | Use the Mixkit bed (fetch_assets.sh); sound generation and TTS work |
| TTS 403 "output_format_not_allowed" / 402 "library voices" / 429 "concurrent" | Account on ElevenLabs Free (Dec 2026): 10,000 characters a month, 128 kbps max, premade voices only, 2 requests at a time | Use mp3_44100_128, run lines one after another, check `GET /v1/user/subscription` before a batch. Free-plan audio is not licensed for commercial use: Starter or higher before tutorials go to franchises |
| A dark strip along the card's bottom | `body` box includes the GIF's dark backdrop | Trim `body` (run detect.py, check the still) |
| Logo looks tiny | Square or tall logo at a fixed height | `logo_scale` in the kit's theme.json |
| Logo invisible | Light logo on a light kit (or dark on dark) | Use the other logo version, or `logo_tint` |
| App UI changed colour | The app itself has orange elements and they got recoloured | `"recolor_highlights": false` in tutorial.json |
| Click ring hard to see | `mark` too light on a white app (pink, lime) | Set a deeper `mark` in the kit |
| Clicks land before or after the voice | `at` values guessed | Re-time from the line length (writing.md) |
| A blur shows text when zoomed | Box too tight; zoom magnifies the edge | Pad privacy boxes by 6 to 10 px |
| Render takes too long | Two formats × brands on 4 CPUs | `--stills` first; `--format 16x9` while iterating; brands in parallel |
| `rm` of outputs denied | A safety check blocks bulk deletes | Overwrite by re-rendering; don't bundle rm with other commands |
| Edited JSON balloons in the diff | json.dump reformatting | Edit tutorial.json and style.json as text (sed or the Edit tool) |

## Rasterising an SVG or WEBP logo (Chromium, transparent)
```js
// node raster.js <dir> <file...>   (NODE_PATH=$(npm root -g))
const { chromium } = require('playwright'); const fs = require('fs'); const path = require('path');
(async () => { const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 2400, height: 1200 } });
  for (const f of process.argv.slice(3)) { const abs = path.join(process.argv[2], f);
    const mime = f.endsWith('.svg') ? 'image/svg+xml' : f.endsWith('.webp') ? 'image/webp' : 'image/png';
    await p.setContent(`<body style="margin:0;background:transparent"><img id=i src="data:${mime};base64,${fs.readFileSync(abs).toString('base64')}" style="height:600px">`);
    await p.waitForFunction(() => document.getElementById('i').complete);
    await (await p.$('#i')).screenshot({ path: abs.replace(/\.(svg|webp|png)$/, '') + '_600.png', omitBackground: true }); }
  await b.close(); })();
```
SHVR's wordmark is only inline in the site's JS bundle (a `data:image/svg+xml` URI with viewBox `0.00 -1.50 397.66 103.00`); it's
saved as `brand/shvr/logo_white.svg`.

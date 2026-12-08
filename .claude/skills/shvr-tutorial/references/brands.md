# Brands: the SHVR template and when a brand changes it

Most tutorials are the **SHVR template**: SHVR's kit, SHVR's words, one video every brand can watch. A brand only gets its own
version when something about that brand is actually different. Decide which case you're in before rendering.

## What changes per brand, and where it goes
| Difference | Example | Where it goes | Re-voice? |
|---|---|---|---|
| None: the flow is the same in every brand's SHVR | Booking a job | Default `shvr` kit. One folder, one video | No |
| Only the look: the franchise wants its own colours and logo | A That 1 Painter office manager | Same folder, render `--brand t1p` → `<topic>_t1p_<fmt>.mp4` | No |
| The words differ: the brand calls things by its own names | "project" instead of "job", a brand-only service type | New folder `tutorials/<topic>--<brand>/` with `"brand_kit": "<brand>"` and its own lines | Yes |
| The steps differ: the brand's SHVR setup has extra or different screens | A brand-only approval step, different fields | New folder `tutorials/<topic>--<brand>/` with its own screenshots | Yes |
| A brand-wide visual tweak | A square logo reads small | The kit's `theme.json` (`logo_scale`, colours), never the renderer | No |
Rules that never change by brand: privacy, the structure (title, steps, done), the motion timings, 60 fps 16:9 + 9:16, the voice,
-16 LUFS, the gates, Jason's review.

Name brand variant folders `<topic>--<slug>` (e.g. `book-job-from-estimate--pinks`) and say in its README what differs and why.

## The kits (what each one looks like and its quirks)
| Slug | Mode | Look | Quirks to know |
|---|---|---|---|
| `shvr` | dark | Near-black, teal glow from above, white type, teal accent, last title word in teal | The default. Matched to the shvr.app sign-in page (`brand/shvr/site_reference.png`) |
| `t1p` | dark | Deep navy, bright blue accent, white logo | The book-job screenshots come from a That 1 Painter store, so this kit is the natural franchise match |
| `pinks` | light | White to blush, navy ink, pink badges with navy numbers | Pink is too light for click rings on a white app, so `mark` is a deeper pink (#E87678) |
| `montys` | dark | Warm charcoal, cream type, gold accent | Logo is cream + gold, made for dark |
| `action` | light | Cream, oxblood ink, red accent | Logo is red on cream; keep it light |
| `elefence` | light | Cream, near-black ink, orange accent | Bungee hero font is all caps by design; the done title reads in caps. Square logo: `logo_scale` 1.9 |
| `garageup` | light | White, teal ink and badges, lime numbers | Lime is the button colour on their site but too light for marks, so marks are teal. Logo source is small (254 px) |
| `resibrands` | light | Light grey, near-black ink, gold accent | The parent company. Logo is white on the site; the kit tints it to ink |
Any kit other than `shvr` shows a small SHVR mark on the title card, so the viewer knows which app this is.

## Adding or updating a brand
1. Find the brand's site. `firecrawl_scrape` with `formats: ["branding"]` returns colours, fonts and the logo URL; check against a
   screenshot of the site (`formats: ["screenshot"]`), because scraped colours can be off.
2. `brand/<slug>/`: download the logo. SVG or WEBP → rasterise with Chromium (the Playwright snippet in `troubleshooting.md`) to
   `logo_600.png` (600 px tall, transparent). Pick the version that reads on the kit's background.
3. `theme.json`: copy a kit of the same mode, set the colours from the site, keep `mark` dark enough to read on a light app screenshot,
   `accent_ink` readable on the accent.
4. Fonts: the site's own if it's OFL (Google Fonts); otherwise the closest OFL twin. Add it to `standard/fetch_assets.sh`.
5. `python3 standard/render_tutorial.py tutorials/book-job-from-estimate --format both --brand <slug> --stills` and look at every still.
6. Add the row to `brand/README.md` and the table above, and log it in `decisions.md`.

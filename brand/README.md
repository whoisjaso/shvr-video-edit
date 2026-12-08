# Brand kits

One folder per brand that runs on SHVR. Each has the brand's real logo (from its own website) and a `theme.json` the renderer reads
(`--brand <slug>` or `"brand_kit"` in tutorial.json). Colours were taken from each site on 2026-12-02 (Firecrawl branding scrape,
checked against screenshots). Logos are the brands' own marks, used here only to dress their own staff tutorials.

| Slug | Brand | Site | Logo file | Colours | Site fonts | Fonts used (OFL, fetched) |
|---|---|---|---|---|---|---|
| shvr | SHVR | shvr.app | logo_white.svg (from the site bundle), _600.png | bg #060B0E, teal #5CBDB9, deep teal #1A5A5A, icon #025D5B | Plus Jakarta Sans, Inter | same |
| t1p | That 1 Painter | that1painter.com | logo_white.png | blue #148BE6, navy #07152C | Proxima Nova, TT Commons Pro | Montserrat, DM Sans |
| pinks | Pink's Window Services | pinkswindows.com | logo_icon.svg, _600.png | pink #F9ABAC, navy #003953 | DDCHardware, DM Sans | Oswald, DM Sans |
| montys | Monty's Handyman Services | getmontys.com | logo.svg, _600.png | gold #D7A614, ink #171411, cream #FFF8E1 | Francois One, Overpass | same |
| action | Action Exteriors | actionexteriors.com | logo.webp, _600.png | red #BE4847, gold #F3B644, cream #F3EFE7, ink #3F0808 | Futura Now, Jost | Jost |
| elefence | EleFence | elefence.com | logo.svg, _600.png | orange #EE8217, cream #F6F2E4, ink #1A130E | Bungee, Nunito Sans | same |
| garageup | Garage Up | garageup.com | logo_icon.png (254 px, the largest the site serves) | teal #00494B, lime #DBFC54 | Futura Now | Jost |
| resibrands | ResiBrands | resibrands.com | logo.png (white, tinted to ink on light) | gold #E8B53C, ink #16181D | Space Grotesk, DM Sans | same |

`systems/` holds the marks of the outside tools the training courses name (Housecall Pro, Jobber, Google Sheets); see `systems/NOTICE.md`.

`shvr/site_reference.png` is the shvr.app sign-in page the SHVR kit was matched to; `shvr/app_icon_512.png` is its app icon.

## theme.json
`mode` (dark/light), `logo`, optional `logo_tint` and `logo_scale`, `colors` (bg_top, bg_bottom, glow, ink, muted, accent, accent_ink
= text on the accent, mark = highlight boxes / ripple, line, paper, dot_done, dot_next, shadow), `fonts` (hero, heading, body, label:
[file in standard/fonts, variable-font weight or null]), `accent_last_word`, `card_glow`, `radius`, `show_shvr` (small SHVR mark on
the title card), `source`.

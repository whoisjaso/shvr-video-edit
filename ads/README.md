# Ads

Ads for SHVR itself (not staff tutorials). The skill: `.claude/skills/shvr-ad/SKILL.md`. One folder per ad: `ad.json` (one entry per voice line), `vo/`, `source/` (product screens),
`frames/` (the screens after the privacy blur: check these), `output/`.

```
python3 ads/render_ad.py ads/<name> --format both --stills   # look first
python3 ads/render_ad.py ads/<name> --format both            # about a minute per format
python3 ads/make_voice.py ads/<name> --dry                   # characters needed and left; drop --dry to voice it
python3 ads/gates.py ads/<name>                              # before anyone sees it
```

Rules: the same as the tutorials (60 fps, 16:9 and 9:16, Brian, -16 LUFS, title-case headings, no em dashes, no dollar figures, a sound on
every beat, owned or CC0 sounds only). Claims come from shvr.app as published. Nothing runs until Jason has watched it (`review.jason_watched`).

| Ad | What | State |
|---|---|---|
| `home-services` | 48 s onboarding ad for home service owners: the missed call at dinner, then the morning with SHVR | rendered 2026-12-04, not yet watched |

Before an ad is published: ElevenLabs must be on Starter or higher (the free plan is not licensed for commercial use), the music bed's
licence must cover paid ads, and the voice says the name as "Shiver" (`say_name_as` in ad.json): confirm that with Jason.

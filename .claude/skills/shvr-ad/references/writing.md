# Writing ad.json

Start from `assets/ad.example.json`. The renderer title-cases every `head`, `head2`, `chip` and `button`; write them in sentence case.

| Field | Job | Rules |
|---|---|---|
| `slug` | output file name | lower case, hyphens |
| `brand_kit` | which kit dresses it | `shvr` unless the ad is for a franchise brand |
| `audience` | the one viewer | written out; it steers every line |
| `say_name_as` | how the voice says SHVR | "Shiver" until Jason says otherwise; write it that way inside `say` |
| `lines[]` | one entry per voice line = one scene | 6 to 10 lines |
| line `scene` | `ring`, `missed`, `pile`, `shot`, `morning`, `cta` | see scenes.md |
| line `say` | what Brian says | spoken spelling ("seven forty"), one thought, under 140 characters |
| line `head` | the headline on screen | under 6 words; the last word takes the accent colour, so end on the word that matters |
| line `sub` | one muted line under it | optional, under 8 words |
| line `kicker` | small caps label above | optional ("7:40 PM", "Now picture this") |
| line `shot`, `chip` | which screen, and its stamp | chip = the outcome in two words, past tense |
| `head2` (morning) | the brand line that replaces the headline | SHVR's own: "From first call to final payment." |
| `button`, `url` (cta) | the ask | the site's own call to action |
| `shots` | privacy and crops per screen | scenes.md |
| `phone.pile`, `phone.morning` | notification cards | [title, small line, "red"/"amber"] and [title, small line] |
| `privacy_notes` | what was blurred in each shot | required by the gates |
| `review.jason_watched` | false until he says so | never set it yourself on a guess |

## Voice (Brian, talking to one owner)
- Second person, present tense, contractions. Short sentences a person would say across a truck hood.
- Pain lines name things they touch: the phone, dinner, voicemails, checks, the truck.
- Future lines start with the thing handled, not with SHVR: "The phone gets answered while you eat."
- The brand arrives once, late, with its own line. The close is one ask.
- The on-screen headline is not the voice line shortened; it's the thought someone gets with the sound off.

## Claims
Only what shvr.app says, at the strength it says it ("can answer", "when enabled" features are fine to show as the future, never as a guarantee).
Never: dollar figures, percentages, "double", "guaranteed", income or revenue promises, competitor names, customer or staff names.

## Banned
Em dashes. "Simply", "just", "seamless", "powerful", "streamline", "game changer", "Here's the thing", "Let's dive in", emoji.

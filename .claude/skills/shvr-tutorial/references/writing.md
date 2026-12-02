# Writing: titles, detail lines, narration

The viewer has the app open next to the video. Every word should help them click the right thing next. Write in tutorial.json;
the renderer sets the type and applies title case to headings.

## Fields and their jobs
| Field | Job | Rules | Book-job example |
|---|---|---|---|
| `title` | Task name on the title card and top bar | "How to ..." + the task. Normal case in JSON; renderer title-cases it | "How to book a job" |
| `subtitle` | Where they start | lower case "from ..." phrase, under 6 words | "from an approved estimate" |
| `intro_say` | First voice line | "Here's how to [task]. It takes [N] quick steps." | "Here's how to book a job from an approved estimate. It takes seven quick steps." |
| step `title` | What to do on this screen | Imperative, starts with the verb, names the button exactly, under 7 words | "Click a free time on the calendar" |
| step `text` | One line of detail under the title | Where it is, what happens after. Sentence case. One or two short sentences | "Click an open spot on the calendar on the right. Start Date and Start Time fill in for you." |
| step `say` | What the narrator says on this step | Same content as title + text, warmer, spoken | "Now click a free time on the calendar on the right. The start date and start time fill in for you." |
| `outro.title` | The done state, past tense | "The [thing] is [done]." | "The job is booked." |
| `outro.line` | What is now true, in their world | One sentence | "It now shows on the schedule with your crew." |

## Narration voice (Brian, a patient colleague sitting next to them)
- Second person, contractions, plain words. "You'll see", "it's", "they'll get".
- One action per sentence. Say where before what: "In the menu on the left, click Sales."
- Name every button exactly as labelled, with its capital letters: Book Job, Assign To, Notify customer.
- Numbers the way a person says them: "twenty-two eleven", not "two two one one".
- Small connective words make it human: "First", "Now", "Then", "Once ...".
- The last step ends with the close: "And that's it. You're done."
- Never add a click the screen doesn't show, never explain what the viewer can see, never sell SHVR.

## Banned (gates catch some, you catch the rest)
- Em dashes anywhere. Dollar figures in text or narration ("$" + digits). Prices.
- Filler: "simply", "just", "easily", "basically", "go ahead and".
- Hype or AI tells: "seamless", "powerful", "streamline", "Let's dive in", "Here's the thing".
- Customer, staff or crew names in any line, even if the screenshot is blurred.

## Brand words
The narration names SHVR's buttons, not the brand. Don't say "That 1 Painter" in the steps; the kit carries the brand. If a brand
uses its own words for something (e.g. a "project" vs a "job"), that's a brand variant: see `brands.md`.

## Timing the clicks
After `make_voice.py`, set each target's `at` (seconds into the step) to when the voice names the button. The voice starts 0.25 s into
the step. `ffprobe -v error -show_entries format=duration -of csv=p=0 tutorials/<topic>/vo/lineK.mp3` gives the line length; button names
usually land at 40 to 70 % of the line. Two targets: at least 1.6 s apart so the camera can glide. Last click at least 1.6 s before the
step ends (the renderer extends the step if needed).

# Ideation: from "she's stuck" to a tutorial worth making

A tutorial exists to remove one real point of confusion for one real person, so they finish the task without calling anyone.
Start every video here, before any screenshot is taken.

## 1. Intake (ask, or pull from what Jason sent)
Write the answers into tutorial.json (`audience`, `problem`) before anything else.

| Question | Why it matters | Example (book-job) |
|---|---|---|
| Who is stuck? Role, not just name. | Sets vocabulary and pace. Office staff ≠ crew lead ≠ franchise owner. | Office staff, Stephanie first |
| What are they trying to finish? | The one task. The title comes from it. | Book a job from an approved estimate |
| Where do they start, and what do they see? | The first screenshot and the subtitle ("from ...") | Estimate says Approved, job not on the schedule |
| What does "done" look like on screen? | The done card ("The job is booked.") and the last step | Job shows on the schedule with the crew |
| Which brand do they work for? | The kit (`brand_kit`) | That 1 Painter staff on SHVR → `t1p` or the default `shvr` |
| Where do they get lost today? | Where to slow down, zoom and say the button name twice | Not knowing "Book job" lives on the estimate |
| Is there anything they must NOT do? | One warning line in the step text, never a lecture | (none) |

If the answer to "what are they trying to finish" has an "and" in it, it is two videos.

## 2. Is it worth a video?
Make it when at least one is true: people ask about it more than once, getting it wrong costs a job or a customer, it is a new
feature rolling out across the brands, or a franchise owner asked for it. Skip it (or make a one-screen still) when the task is a
single obvious click.

Scope rules: one task, 3 to 9 steps, under 75 seconds. Longer means split (e.g. "Book a job" and "Reschedule a job" are two videos).

## 3. Backlog: likely SHVR tutorials by role
SHVR's own pitch: it "answers the phone, sends the quote, books the crew and takes the payment"; it manages leads, estimates, jobs
and invoices across franchise locations. Confirm each flow exists in the app before planning it; this list is a starting point only.

| Role | Tasks worth a video |
|---|---|
| Office staff | Book a job from an approved estimate (done), reschedule a job, assign or change the crew, find a customer's history, send an invoice, record a payment |
| Sales / estimators | Create a lead, build and send an estimate, follow up a quote, mark an estimate accepted |
| Crew leads | See today's jobs, mark a job complete, add photos or notes |
| Franchise owners | Read the pipeline, see who's booked this week, check unpaid invoices |
Record new ideas in the repo README's table with "Idea" in the Review column, so the backlog lives in one place.

## 4. Screenshots: how to capture them (what to ask Jason or the staff member for)
- One screenshot per click, in order, of the real app at desktop width (about 1280 px wide is ideal; the book-job set is 1280x860).
- Draw an orange box (#FF6A00, about 4 px, rounded corners) around the exact spot to click, and a small orange number badge.
  The renderer finds these boxes (`detect.py`) and recolours them to the brand.
- A walkthrough GIF of those annotated screens works too (`extract_frames.py`).
- Use a test or demo record where possible. If a real record is on screen, it gets blurred (privacy boxes), and nobody exports or
  copies a live store's data to make the video. Screenshots only.
- Avoid browser chrome, notifications and personal tabs in the shot; crop to the app.

## 5. Plan the beats before writing
For each step write one line: the screen, the click, what changes. Then check:
- Each step is one screen and one or two clicks (two targets max; the camera glides between them).
- The viewer always knows why they're clicking ("The estimate says Accepted, not booked. Click Book job.").
- The last step ends on the moment "done" is visible.
Then go to `writing.md`.

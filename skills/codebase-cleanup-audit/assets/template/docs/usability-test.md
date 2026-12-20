# Usability test before launch

**Run by a person, not by an agent.** The rule is in `SPEC.md` Section 12 (the usability check) and the launch
checklist in Section 13: 3–5 people from the target audience try the main use cases on the release build, and every
finding rated serious is fixed or accepted in writing by the owner before launch.

A few people won't find every problem, but they reliably find the big ones: where people get stuck or misread what
matters. That's what this test is for.

## Who
<!-- TEMPLATE: who counts as the target audience (Section 2), and the mix you need: ages, how often they use
similar products, devices, languages. -->
- Not the team, their close family, or anyone who has seen the product.
- At least one person who rarely uses products like this one.

## Setup
- **When:** once the release build is on a demo or staging host, so they test the real thing. Run every session
  within a week, and change nothing between sessions.
- **Where:** somewhere quiet, about 30 minutes each, on the person's own device and usual browser.
- **Roles:** one person runs the session and only reads the tasks; a second takes notes. Neither helps or explains
  during a task.
- **Consent:** say what the test is, that it tests the product and not them, and that they can stop at any time.
  Record the screen or audio only if they agree out loud. Never write down their name or phone number: call them P1
  to P5.

## Script
**Opening (read aloud, in their language):** thank them; say you're testing the product, not them, and there are no
wrong answers; ask them to think aloud; say you can't help during a task but will answer questions afterwards.

**Tasks.** Read each one aloud, then stay quiet. Stop a task after 3 minutes, or if they give up. Phrase each task
as a goal in the user's words, never with the name of a button or page.

| # | Read aloud | Done when | Watch for |
|---|---|---|---|
| 1 | <!-- TEMPLATE: one row per main use case in Section 2.3 --> | | |

**After the tasks (ask, and write the answers word for word):**
1. What did you like most, and what annoyed you most?
2. Would you use this again for the same need? Why?
3. Was there anything you expected to find and didn't?

## What to record, per task
- Finished without help: yes, with difficulty, or no.
- Time taken, roughly.
- Where they hesitated, tapped the wrong thing, or misread something, with what they said at that moment.

## Rating each finding
- **Serious:** someone couldn't finish a task, or misread something that matters (a price, a date, a status). Fix
  before launch, or the owner accepts it in writing.
- **Moderate:** they finished, but slowly or after a wrong turn. Fix if it's cheap; otherwise record it in Section 15
  with the phase that fixes it.
- **Minor:** a comment or small confusion that didn't stop them.

A problem seen by two or more people counts one level higher.

## Results

| Finding | Task | Seen by (P1–P5) | Rating | What we'll do |
|---|---|---|---|---|

**Owner's sign-off:** date, and each serious finding fixed or accepted.

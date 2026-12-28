# Weekly run (Saturday, 06:46 IST)

Start and finish as in `prompts/runs/_common.md`. Then:

1. `python scripts/dsys.py period` gives `this_week` (ending tomorrow) and `next_week` (the week to plan).
2. **Feedback for `this_week`**: if `inbox/feedback.md` has content, follow `prompts/feedback.md` for period `this_week` (and older periods if the feedback refers to them). If no feedback was given, do nothing: unmentioned items expire quietly. Do not invent feedback.
3. Inbox ideas: `prompts/inbox.md`.
4. **Poll answers:** follow `prompts/runs/poll_collect.md` for the weekly poll of `next_week`.
5. Plan `next_week`: follow `prompts/weekly.md`.
6. **Papers of the week (required):** create next week's list with at least 3 entries, following `prompts/reading_list.md`. The daily runs add to it during the week.
7. **Research updates this week:** for `this_week`, follow "Research updates this week" in `prompts/reading_list.md` (a Sonnet helper is enough).
8. Validate, commit `weekly: <next_week>`, push. The daily run announces it in Slack.
9. Final message: the themes of Research updates this week, then the items grouped by part (Papers of the week, Research, Knowledge by subject, Exploration, Languages), titles only; then one line saying they can reply in `inbox/feedback.md` or a Claude chat, or ignore it.

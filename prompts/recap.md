# Monthly recap

Read `prompts/_shared.md` first.

**Purpose:** a small, highly curated look back at the month just ended, for someone who could not follow it (a trip, a busy stretch) or wants a calmer second look. It is the month in brief: the same whether the user read everything or nothing. Never "you missed" or "catch up". Page `monthly/<month>/recap.html`, feed `monthly-recap.xml`.

**The test for every pick:** *would I be glad to know this a year from now?* Lasting value beats noise. It covers becoming a better researcher **and** a better informed, broader person (vision §0, the guiding question). Read it in about 10 minutes.

| Section | Max | What earns a place |
|---|---|---|
| `papers` | 5 | Makes the user a better AI researcher, judged with a month of hindsight: ideas that held up, methods others picked up, results that change how to read a field. Not the loudest on day one |
| `updates` | 3 themes | What actually shifted in the field this month. Build on the weekly themes; merge, don't list |
| `world` | 3 | Stories that changed how something works or will matter for years. Not daily churn |
| `worth_your_time` | 3 | The best podcast, video, read or film of the month, still worth the time now |
| `idea` | 1 | A curiosity, question or concept worth carrying around |
| `returning` | 2 | The weekly study topic, monthly deep dive or challenge most worth coming back to |

Caps are maximums, not targets. A quiet section shrinks or stays empty. Never pad. Variety matters across the whole recap: research must not crowd out the rest.

## Steps

1. `python scripts/dsys.py recap draft --month <YYYY-MM>` prints the shortlist: Papers of the week and each day's best-ranked papers, the weekly update themes and each day's best updates, the best world stories and discovery items per day, and the month's weekly and monthly content. Everything on it was already filtered. Read every part. Pick only from it: no searching, no new links.
2. Write `/tmp/picks.json`:
   ```json
   {"intro": "One or two plain lines on the month (at most 300 characters).",
    "papers": [{"ref": "<id from the draft>", "why": "One line on why it made the cut (at most 220 characters)."}],
    "updates": [{"title": "Theme", "text": "Two plain lines (at most 320 characters).", "refs": ["<update ids>"]}],
    "world": [], "worth_your_time": [], "idea": [], "returning": []}
   ```
   The `why` says what the reader gains, plainly, without hype. Never mention the user's own projects, people or plans (`_shared.md`, privacy).
3. `python scripts/dsys.py recap add --month <YYYY-MM> --json /tmp/picks.json`. It takes titles and links from the content itself, checks every cap and rejects refs that aren't in the month. Fix and rerun if it refuses.

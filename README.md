# Northstar

Northstar is an open framework for personal discovery, learning, growth and exploration. It finds and filters things worth your attention, then suggests what to learn, explore, practise, create or experience across research, knowledge, the world, people, culture and curiosity.

Northstar gives direction without prescribing a route. It is not a task manager, habit tracker or productivity system. Read [`docs/vision.md`](docs/vision.md) for why, and [`docs/how_it_works.md`](docs/how_it_works.md) for how.

Live site: [tarunbisht.com/northstar](https://tarunbisht.com/northstar/)

This repo is one person's real setup. Fork it and make it your own.

## Philosophy

Exposure → learn → practise → create → experience → feedback → adapt.

Northstar is meant to make your world richer, not your dashboard busier. There are no streaks, scores, completion percentages, quotas or guilt for skipping something. Recommendations are suggestions, not obligations. Real life comes first.

## Cadence

- **Daily: stay aware.** What is worth knowing today?
- **Weekly: explore.** What is worth thinking about, learning or trying this week?
- **Monthly: go deep.** What deserves sustained attention for about a month?
- **Monthly recap: look back.** A small, curated look back at the month just ended, for when life got in the way. Each pick passes one test: *would I be glad to know this a year from now?* It reads the same whether you followed the month or not.
- **On demand: follow curiosity.** Tell Northstar what you want to explore, and it shapes future recommendations around it.

## What you get

| | Research | Knowledge / News | Exploration | Languages |
|---|---|---|---|---|
| **Daily** | Research updates from labs, researchers and newsletters, and the Paper Radar | **News:** 12 to 20 explained stories plus 15 to 30 one-line briefs, from about 30 publisher feeds and Google News, in 12 categories | At least one podcast and one video that play on the page, the rest free, each with what you'll learn. Shorts on their own page | A 5-minute pack |
| **Weekly** | Research updates this week (a few themes), Papers of the week (for you, trending, leading groups), Fundamentals, New in AI | Topics by subject (maths and physics always, plus 5 to 6 rotating subjects), each with a study plan and resources, and maths and physics questions | Curiosities, culture, people and self, curiosity and making | A lesson per language |
| **Monthly** | A New in AI deep dive and a Fundamentals deep dive | A deep dive outside AI, and hard challenge problems by subject | An exploration deep dive | A plan per language |
| **Monthly recap** | Up to 5 papers and 3 research-update themes | Up to 3 world stories | Up to 3 things worth your time, one idea, 2 things worth returning to | |
| **Quarterly** | Numbers, a short summary and the topics covered, for each part | | | |

### Research Radar

A curated stream of research that asks one question: *would knowing this make me a better AI researcher?*

Selection weighs relevance to current interests, but also important emerging directions, strong methods, useful theory, surprising results, benchmarks, instructive failures, research methodology, influential ideas and cross-domain connections. Trending papers count, because a paper can be worth knowing even when your interests didn't predict it. Papers come from arXiv, Hugging Face Daily Papers, alphaXiv, and papers discussed on Reddit and Bluesky. Updates come from labs, researchers and newsletters.

The goal is signal, not volume. If nothing clears the bar, the radar is empty. The reasons a paper is picked are selection criteria for Claude, not a tagging, tracking or scoring system for you.

Research updates come first, all in full. Papers follow, most relevant first, so a busy day can stop after the first few. They come as two separate feeds: `updates.xml` (Research updates) and `research.xml` (Paper Radar).

### Weekly

A small collection of things worth exploring this week. A steady core (maths, physics and research practice) sits beside open-ended discovery: a mathematical idea, a historical story, a philosophical question, a film, an artist, music, a book, a conversation exercise, a hobby, an unusual technology, or something completely unexpected. Each week touches every dimension in `config/interests.json` at least lightly (vision §4); beyond that, discovery follows curiosity and quality rather than forcing balance, and at least a couple of items each week should be things you would never have searched for yourself.

Exploration opens with an **Overview** of at most five of the day's best picks. In a light week (`config/schedules.json`) each part keeps only its best. Every part has its own page and its own RSS feed. Everything is optional.

Slack is the only notification: a daily "ready" message with links and how many items were read and picked, polls on Thursdays and the 25th where you pick what to go deep on next, and something light in #random.

GitHub Actions scrapes everything (papers, news, research updates, podcasts, videos). Claude only reads and filters: Haiku reads every candidate paper abstract, Sonnet makes the final choices. Every paper link opens on alphaXiv.

## How to use it

1. Copy feed links from the home page into a feed reader (Feedly, Inoreader, NetNewsWire, Reeder, Feeder).
2. Read what interests you. Skip the rest.
3. Talk to Claude in a session with this repo. Northstar adapts to plain language: "I liked this", "show me more like this", "I want to explore this again", "I want to try this sometime", "I am into pottery now", "less anime", "let's practise Japanese".
4. Or write ideas and feedback in `inbox/ideas.md` and `inbox/feedback.md` on GitHub. These files are public.

## How it runs

| When (IST) | What |
|---|---|
| 07:17, retry 07:53 | GitHub Actions scrapes papers, news, updates, podcasts and videos. No AI. |
| 08:13 daily | Claude reads, filters and writes the day, posts polls on Thursdays and the 25th, and sends the Slack messages. |
| Saturday 06:46 | Claude plans next week (after reading your poll answer). |
| 1st 06:15 | Claude plans the month (after reading your poll answer). |
| 1 Jan, Apr, Jul, Oct 06:41 | Claude writes the quarterly review. |
| Every push | GitHub Actions validates, builds the site and feeds, and publishes. |

If GitHub starts the scrape late, the daily run starts it and waits. It never searches instead. The full map is in [`docs/how_it_works.md`](docs/how_it_works.md).

## Make it yours

Follow [`docs/scheduled_tasks_setup.md`](docs/scheduled_tasks_setup.md), about 30 minutes: fork, edit `config/`, add a YouTube key, create the Slack channels, connect Slack and alphaXiv, create the four scheduled tasks, and run once.

```bash
pip install -r requirements.txt
python -m pytest -q          # tests
python scripts/validate.py   # content and config checks
python scripts/build.py      # site and feeds into _site/
python scripts/dsys.py -h    # the toolkit
```

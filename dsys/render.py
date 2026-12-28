"""HTML fragments for items and packages, shared by RSS (content:encoded) and the site.

Fragments use plain semantic HTML so they read well in RSS readers that strip CSS.
Class names are hooks for the site's stylesheet only.
"""

from __future__ import annotations

import datetime as dt
import html
import re

from . import youtube as yt

_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")

DIMENSION_NAMES = {  # defaults; replaced from config/interests.json -> dimensions by configure()
    "research": "Research",
    "knowledge": "Knowledge",
    "world": "World",
    "people": "People & self",
    "culture": "Culture & life",
    "curiosity": "Curiosity",
}



DIMENSION_SHORT: dict[str, str] = {}  # compact labels (e.g. for the dial); falls back to the full name


def configure(repo) -> None:
    """Load dimension display names from config so forks can rename or add areas."""
    try:
        areas = repo.config("interests").get("dimensions", {})
    except FileNotFoundError:
        return
    if areas:
        DIMENSION_NAMES.clear()
        DIMENSION_SHORT.clear()
        for k, v in areas.items():
            DIMENSION_NAMES[k] = v.get("name", k) if isinstance(v, dict) else k.replace("_", " ").capitalize()
            DIMENSION_SHORT[k] = (v.get("short") if isinstance(v, dict) else None) or DIMENSION_NAMES[k]


TIME_LABEL = {"10-30m": "10 to 30 min", "30-60m": "30 to 60 min", "1-2h": "1 to 2 hours", "few_hours": "a few hours",
              "real_world_practice": "real-world practice"}


def esc(s) -> str:
    return html.escape(_CTRL.sub("", str(s if s is not None else "")), quote=True)


_ARXIV_ABS = re.compile(r"https?://(?:www\.)?arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})(?:v\d+)?")


def paper_link(url: str) -> str:
    """Every arXiv paper link goes to alphaXiv, where the paper, its summary and discussion live."""
    m = _ARXIV_ABS.match(url or "")
    return f"https://www.alphaxiv.org/abs/{m.group(1)}" if m else url


def a(url: str, text: str | None = None) -> str:
    """A link. Links that leave the site open in a new tab, on the site and in RSS. arXiv paper
    links go to alphaXiv."""
    url = paper_link(url)
    ext = ' target="_blank" rel="noopener noreferrer"' if str(url).startswith(("http://", "https://")) else ""
    return f'<a href="{esc(url)}"{ext}>{esc(text or url)}</a>'


def youtube_player(vid: str, title: str = "", short: bool = False) -> str:
    """A responsive YouTube player that works inside RSS readers and on the site: the referrer
    policy avoids YouTube's error 153 in web views, and a link below covers videos whose owners
    turned off embedding."""
    w, h, ratio = (315, 560, "9/16") if short else (560, 315, "16/9")
    link = yt.shorts_url(vid) if short else yt.watch_url(vid)
    return (f'<div class="yt"><iframe src="{esc(yt.embed_url(vid))}" title="{esc(title)}" width="{w}" height="{h}" '
            f'style="width:100%;max-width:{w}px;height:auto;aspect-ratio:{ratio};border:0" frameborder="0" loading="lazy" '
            f'allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" '
            f'referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>'
            f'<p class="yt-link"><a href="{esc(link)}" target="_blank" rel="noopener noreferrer">Watch on YouTube</a></p>')


def media_embed(url: str | None, title: str = "", audio_url: str | None = None) -> str:
    """Play a video or podcast on the page: YouTube, Spotify and Apple Podcasts embeds, or a direct audio file.
    The player sits in a closed <details>, so nothing loads until it is opened."""
    if audio_url:
        return f'<audio controls preload="none" src="{esc(audio_url)}"></audio>'
    if not url:
        return ""
    src, h = None, 352
    vid = yt.extract_id(url) if "youtu" in url else None
    if vid:
        return f'<details class="play"><summary>Play here</summary>{youtube_player(vid, title, "/shorts/" in url)}</details>'
    else:
        m = re.match(r"https://open\.spotify\.com/(episode|show)/([A-Za-z0-9]+)", url)
        if m:
            src, h = f"https://open.spotify.com/embed/{m.group(1)}/{m.group(2)}", 232
        elif url.startswith("https://podcasts.apple.com/"):
            src, h = "https://embed.podcasts.apple.com/" + url[len("https://podcasts.apple.com/"):], 175
    if not src:
        return ""
    return (f'<details class="play"><summary>Play here</summary><iframe src="{esc(src)}" title="{esc(title)}" '
            f'width="100%" height="{h}" frameborder="0" loading="lazy" '
            f'allow="autoplay; clipboard-write; encrypted-media; picture-in-picture" allowfullscreen></iframe></details>')


def human(s) -> str:
    return esc(str(s).replace("_", " "))


def nice_date(iso: str, with_year: bool = False) -> str:
    try:
        d = dt.date.fromisoformat(iso)
    except (TypeError, ValueError):
        return esc(iso)
    return d.strftime(f"%-d %b{' %Y' if with_year else ''}")


def meta(*parts) -> str:
    """A one-line description of an item, written as a phrase rather than a tag soup."""
    bits = [p for p in parts if p]
    return f'<p class="meta">{", ".join(bits)}</p>' if bits else ""


def _field(label: str, value, cls: str = "") -> str:
    if not value:
        return ""
    c = f' class="{cls}"' if cls else ""
    return f"<p{c}><strong>{esc(label)}.</strong> {esc(value)}</p>"


def _list(label: str, values, cls: str = "") -> str:
    if not values:
        return ""
    c = f' class="{cls}"' if cls else ""
    return f"<p{c}><strong>{esc(label)}</strong></p><ul>" + "".join(f"<li>{esc(v)}</li>" for v in values) + "</ul>"


def dimension_line(item) -> str:
    ps = item.get("dimensions") or []
    if not ps:
        return ""
    spans = "<span class='sep'> · </span>".join(f'<span class="pl pl-{esc(p)}">{esc(DIMENSION_NAMES.get(p, p))}</span>' for p in ps)
    return f'<p class="areas">{spans}</p>'


def _source(s: dict) -> str:
    if not s:
        return ""
    when = f" ({nice_date(s['published'])})" if s.get("published") else ""
    return f"{a(s['url'], s['name'])}{when}"


def _resources(label: str, res) -> str:
    if not res:
        return ""
    lis = []
    for r in res:
        title = a(r["url"], r["title"]) if r.get("url") else esc(r["title"])
        by = ", ".join(esc(x) for x in (r.get("creator"), r.get("year"), r.get("chapters")) if x)
        note = f". {esc(r['note'])}" if r.get("note") else ""
        lis.append(f"<li>{title}{', ' + by if by else ''} <span class='kind'>({human(r['type'])})</span>{note}</li>")
    return f"<p><strong>{esc(label)}</strong></p><ul class='resources'>{''.join(lis)}</ul>"


def cross_domain_line(item) -> str:
    cd = item.get("cross_domain")
    if not cd:
        return ""
    return (f'<p class="cross"><strong>Connects {esc(" and ".join(cd["fields"]))}.</strong> '
            f'{esc(cd["connection"])}</p>')


# --- the parts every page is split into (each part has its own URL and RSS feed) ------------
DAILY_PARTS = [  # (key, heading, streams)
    ("research", "Research", ["research_updates", "arxiv"]),  # updates first, then papers, best first
    ("news", "News", ["world"]),
    ("exploration", "Exploration", ["discovery"]),
    ("shorts", "Shorts", ["youtube_shorts"]),  # its own page, so it doesn't distract from the rest
    ("languages", "Languages", ["language"]),
]
DAILY_GROUPS = DAILY_PARTS  # old name


WEEKLY_PARTS = [("papers", "Papers of the week"), ("research", "Research"), ("knowledge", "Knowledge"),
                ("exploration", "Exploration"), ("languages", "Languages")]
MONTHLY_PARTS = [("research", "Research"), ("knowledge", "Knowledge"), ("exploration", "Exploration"),
                 ("languages", "Languages")]
QUARTERLY_PARTS = [("research", "Research"), ("knowledge", "Knowledge"), ("exploration", "Exploration")]
PERIOD_PARTS = QUARTERLY_PARTS  # old name
DISCOVERY_SECTIONS = [  # (key, label, recommendation types)
    ("podcasts", "Podcasts", {"podcast"}),
    ("videos", "Videos and lectures", {"video", "lecture", "documentary", "playlist", "course"}),
    ("reads", "Reads", {"article", "paper", "book", "website"}),
    ("culture", "Watch and listen", {"film", "series", "anime", "album", "music", "artwork"}),
    ("try", "Try, make or go", {"place", "experience", "project", "tool", "idea", "person", "other"}),
]


def group_discovery(items: list[dict]) -> list[tuple[str, str, list[dict]]]:
    out = []
    for key, label, types in DISCOVERY_SECTIONS:
        its = [r for r in items if r.get("type") in types]
        if its:
            out.append((key, label, its))
    known = set().union(*(t for _, _, t in DISCOVERY_SECTIONS))
    rest = [r for r in items if r.get("type") not in known]
    if rest:
        out.append(("other", "More", rest))
    return out


SUBJECTS = [  # (key, label): knowledge is grouped by subject, maths and physics first
    ("maths", "Mathematics"), ("probability", "Probability and statistics"), ("physics", "Physics"),
    ("computer_science", "Computer science"), ("chemistry", "Chemistry"), ("biology", "Biology"),
    ("neuroscience", "Neuroscience"), ("astronomy", "Astronomy"), ("earth_science", "Earth and climate"),
    ("history", "History"), ("philosophy", "Philosophy"), ("economics", "Economics"), ("world", "The world"),
    ("geography", "Geography"), ("psychology", "Psychology"), ("linguistics", "Linguistics"),
    ("literature", "Literature"), ("art", "Art and design"), ("music", "Music"), ("other_science", "Other science"),
    ("other", "Other"),
]
SUBJECT_LABEL = dict(SUBJECTS)
CORE_SUBJECTS = {"maths", "probability", "physics"}  # always there; the rest rotate

WEEKLY_SECTIONS = [  # (key, label, what belongs, part)
    ("research_practice", "Fundamentals", "a core idea worked through: derivation, proof, implementation or critique", "research"),
    ("research_reading", "New in AI", "a concept that is trending in AI right now, learned properly", "research"),
    ("knowledge", "Topics to study", "one topic per subject, with a study plan and resources", "knowledge"),
    ("questions", "Questions", "problems to test yourself, with hints", "knowledge"),
    ("curiosities", "Curiosities", "surprising things worth knowing and bringing up in conversation", "exploration"),
    ("culture", "Culture", "music, art, books, films, anime and the people behind them", "exploration"),
    ("people_self", "People and self", "practice with real people: listening, conversation, courage, leadership", "exploration"),
    ("curiosity_making", "Curiosity and making", "hobbies, experiments, things to build or try", "exploration"),
]
_CATEGORY_SECTION = {"research_fundamentals": "research_practice", "ai_study": "research_reading",
                     "paper": "research_reading", "question": "questions", "talking_point": "curiosities",
                     "new_knowledge": "knowledge", "people": "people_self", "teaching": "people_self",
                     "reflection": "people_self", "culture": "culture", "making": "curiosity_making",
                     "random_curiosity": "curiosities", "world_understanding": "knowledge"}
_OLD_WEEKLY = {"talking_points": "curiosities", "things_to_know": "curiosities", "world": "knowledge"}
SECTION_PART = {k: part for k, _, _, part in WEEKLY_SECTIONS}


def weekly_section(it: dict) -> str:
    sec = it.get("section")
    if sec:
        return _OLD_WEEKLY.get(sec, sec)
    if it.get("category") == "user_idea":
        return "research_reading" if "research" in (it.get("dimensions") or []) else "curiosity_making"
    return _CATEGORY_SECTION.get(it.get("category"), "curiosity_making")


def weekly_part(it: dict) -> str:
    return SECTION_PART[weekly_section(it)]


def item_subject(it: dict) -> str:
    if it.get("subject"):
        return it["subject"]
    if it.get("section") == "world" or it.get("category") == "world_understanding":
        return "world"
    return "other"


MONTHLY_SECTIONS = [  # (key, label, part)
    ("research", "New in AI deep dive", "research"),
    ("fundamentals", "Fundamentals deep dive", "research"),
    ("knowledge", "Knowledge deep dive", "knowledge"),
    ("exploration", "Exploration deep dive", "exploration"),
]
MONTHLY_SECTION_PART = {k: part for k, _, part in MONTHLY_SECTIONS}
_KIND_SECTION = {"ai_deep_dive": "research", "research_exploration": "research", "non_ai_deep_dive": "knowledge",
                 "exploration_theme": "exploration", "people": "exploration", "teaching": "exploration",
                 "creative_project": "exploration", "hobby_skill": "exploration"}
_OLD_MONTHLY = {"culture_life": "exploration", "people_self": "exploration", "making": "exploration"}


def monthly_section(pj: dict) -> str:
    if pj.get("section"):
        return _OLD_MONTHLY.get(pj["section"], pj["section"])
    if pj.get("kind") == "user_idea":
        return "research" if "research" in (pj.get("dimensions") or []) else "knowledge"
    return _KIND_SECTION.get(pj.get("kind"), "knowledge")


def monthly_part(pj: dict) -> str:
    return MONTHLY_SECTION_PART[monthly_section(pj)]


WORLD_SECTIONS = [  # (key, label): news categories, shown in this order
    ("india", "India"),
    ("geopolitics", "Geopolitics and international relations"),
    ("leadership", "Leadership changes"),
    ("conflict_disaster", "Conflicts and disasters"),
    ("economy_markets", "Economy, finance and markets"),
    ("business", "Business and companies"),
    ("technology", "Technology and AI"),
    ("science_space", "Science and space"),
    ("health", "Health"),
    ("climate_energy", "Climate, energy and environment"),
    ("society", "Society, demographics and migration"),
    ("explainers", "Explainers and analysis"),
]
_TOPIC_SECTION = {"economics": "economy_markets", "finance": "economy_markets", "trade": "economy_markets",
                  "business": "business", "technology": "technology",
                  "science": "science_space", "health": "health",
                  "environment": "climate_energy", "climate": "climate_energy", "energy": "climate_energy",
                  "society": "society", "culture": "society", "migration": "society", "demographics": "society",
                  "conflict": "conflict_disaster", "disaster": "conflict_disaster",
                  "geopolitics": "geopolitics", "international_relations": "geopolitics"}
_OLD_SECTION = {"world": "geopolitics", "science_tech": "science_space", "business_tech": "technology",
                "science_health": "science_space"}


def world_section(w: dict) -> str:
    """The item's news category, or one derived from its topic and regions for older items."""
    sec = w.get("section")
    if sec:
        return _OLD_SECTION.get(sec, sec)
    india = any(r.lower() == "india" for r in w.get("regions", []))
    if india and w.get("topic") in ("politics", "society", "other", None):
        return "india"
    return _TOPIC_SECTION.get(w.get("topic"), "india" if india else "geopolitics")


def group_world(items: list[dict], briefs: list[dict] | None = None) -> list[tuple[str, str, list[dict]]]:
    """Explained items by category. With briefs, categories that only have briefs are included too."""
    by: dict[str, list] = {}
    for w in items:
        by.setdefault(world_section(w), []).append(w)
    keys = set(by) | {_OLD_SECTION.get(b["section"], b["section"]) for b in (briefs or [])}
    return [(k, label, by.get(k, [])) for k, label in WORLD_SECTIONS if k in keys]


def world_briefs(briefs: list[dict], section: str) -> str:
    """'Also in the news': one line per headline, linking straight to the article."""
    rows = [b for b in briefs or [] if _OLD_SECTION.get(b["section"], b["section"]) == section]
    if not rows:
        return ""
    return ("<p class='also'><strong>Also in the news</strong></p><ul class='briefs'>" + "".join(
        f"<li>{a(b['url'], b['title'])} <span class='meta'>{esc(b['source'])}</span>"
        + (f"<br/>{esc(b['line'])}" if b.get("line") else "") + "</li>" for b in rows) + "</ul>")


# --- daily items ---------------------------------------------------------------
KIND_LABEL = {"ai_deep_dive": "AI deep dive", "non_ai_deep_dive": "non-AI deep dive", "user_idea": "your idea",
              "ai_study": "AI study", "question": "question", "talking_point": "talking point"}
TIER_LABEL = {"established": "established", "growth": "growth", "exploration": "exploration"}
MODE_LABEL = {"learn": "learn", "practise": "practise", "create": "make something", "experience": "go and experience",
              "reflect": "reflect"}


def tags_line(tags) -> str:
    """Tags as pills on the site; the ' · ' separators keep them readable in RSS readers that drop CSS."""
    if not tags:
        return ""
    return "<p class='tags'>" + "<span class='sep'> · </span>".join(f"<span class='tag'>{esc(t)}</span>" for t in tags) + "</p>"


def abstract_toggle(text: str) -> str:
    """The abstract behind a show/hide toggle (site and feeds). Readers without <details> support
    simply show it."""
    return (f'<details class="abs"><summary>Abstract</summary>'
            f'<blockquote class="abstract">{esc(text)}</blockquote></details>') if text else ""


def arxiv_item(p: dict) -> str:
    links = a(paper_link(p["url"]), f"Read on alphaXiv (arXiv:{p['arxiv_id']})")
    affs = f"<p class='meta'>{esc('; '.join(p['affiliations'][:4]))}</p>" if p.get("affiliations") else ""
    hf = f", {p['hf_upvotes']} upvotes on Hugging Face" if p.get("hf_upvotes") else ""
    return "".join([
        tags_line(p["tags"]),
        f'<p class="authors">{esc(", ".join(p["authors"][:8]))}{" et al." if len(p["authors"]) > 8 else ""}</p>',
        affs,
        abstract_toggle(p["abstract"]),
        f'<p class="links">{links}. {esc(p["research_area"])}, {esc(" ".join(p["categories"]))}, '
        f'submitted {nice_date(p["submitted"])}{hf}</p>',
    ])


def _reading_entry(pp: dict) -> str:
    by = f"<p class='authors'>{esc(', '.join(pp['authors'][:6]))}</p>" if pp.get("authors") else ""
    note = f"<p>{esc(pp['note'])}</p>" if pp.get("note") else ""
    votes = ", ".join(x for x in (f"{pp['alphaxiv_votes']} alphaXiv votes" if pp.get("alphaxiv_votes") else "",
                                  f"{pp['hf_upvotes']} Hugging Face upvotes" if pp.get("hf_upvotes") else "") if x)
    return (f"<article class='entry'><h3>{a(paper_link(pp['url']), pp['title'])}</h3>{tags_line(pp['tags'])}{by}{note}"
            f"<p class='links'>{esc(pp['source'].replace('_', ' '))}, added {nice_date(pp['added'])}"
            f"{', ' + votes if votes else ''}</p></article>")


READING_GROUPS = [("for_you", "For you"), ("trending", "Trending this week"), ("lab", "From leading groups")]


def reading_list(doc: dict) -> str:
    """Up to three groups: papers for you, the week's trending papers, strong work from leading groups."""
    papers = doc["papers"]
    if not papers:
        return "<p class='empty'>No papers yet.</p>"
    groups = [(label, [pp for pp in papers if pp.get("kind", "for_you") == k]) for k, label in READING_GROUPS]
    groups = [(label, ps) for label, ps in groups if ps]
    if len(groups) == 1:
        return "".join(_reading_entry(pp) for pp in papers)
    return "".join(f"<h4 class='sub-h'>{label}</h4>" + "".join(_reading_entry(pp) for pp in ps) for label, ps in groups)


def update_item(u: dict) -> str:
    srcs = [u["source"]] + u.get("additional_sources", [])
    return "".join([
        meta(human(u["kind"]), esc(u.get("research_area")), nice_date(u["published"])),
        f"<p>{esc(u['what_happened'])}</p>",
        _field("Why it matters", u["why_it_matters"]),
        _field("What to watch", u["what_to_watch"]),
        _field("Uncertain", u.get("uncertainty"), "uncertain"),
        f'<p class="source">Source: {"; ".join(_source(s) for s in srcs)}</p>',
    ])


def world_item(w: dict) -> str:
    deeper = "".join([
        _list("Confirmed", w["confirmed_facts"]),
        _field("Context", w.get("context")),
        _field("Analysis (interpretation, not fact)", w.get("analysis")),
    ])
    return "".join([
        meta(human(w["topic"]), esc(", ".join(w["regions"])), nice_date(w["published"])),
        f"<p>{esc(w['what_happened'])}</p>",
        _field("Why it matters", w["why_it_matters"]),
        _field("What to watch", w["what_to_watch"]),
        _field("Uncertain", w.get("uncertainty"), "uncertain"),
        lesson_block(w.get("lesson")),
        f'<details><summary>Facts, context and analysis</summary>{deeper}</details>' if deeper else "",
        f'<p class="source">Sources: {"; ".join(_source(s) for s in w["sources"])}</p>',
    ])


def lesson_block(ls: dict | None) -> str:
    """The idea behind a story: the concept it teaches, explained, with somewhere to learn more."""
    if not ls:
        return ""
    more = f" {a(ls['learn_more']['url'], ls['learn_more']['title'])}" if ls.get("learn_more", {}).get("url") else ""
    return (f"<div class='lesson'><p><strong>The idea behind it: {esc(ls['concept'])}.</strong> "
            f"{esc(ls['explanation'])}{more}</p></div>")


def recommendation_item(r: dict) -> str:
    return "".join([
        meta(esc(r.get("creator")), human(r["type"]), esc(r["category"]),
             human(r.get("duration") or r.get("time_required") or ""), TIER_LABEL.get(r.get("tier"))),
        f"<p>{esc(r['description'])}</p>",
        f'<p class="why">{esc(r["why_recommended"])}</p>',
        cross_domain_line(r) or _field("Connects", r.get("connection_to_interests")),
        _field("What you'll learn", r.get("what_i_might_get_from_it")),
        media_embed(r.get("url"), r.get("title", ""), r.get("audio_url")),
        f'<p class="links">{a(r["url"], "Open")}</p>' if r.get("url") else "",
        dimension_line(r),
    ])


def video_item(v: dict, embed: bool = True) -> str:
    vid = v["video_id"]
    watch = v["url"]
    thumb = v.get("thumbnail") or yt.thumbnail_url(vid)
    parts = []
    if embed:
        parts.append(youtube_player(vid, v["title"], short=v.get("format") == "short" or "/shorts/" in watch))
    else:
        parts.append(f'<p><a href="{esc(watch)}"><img src="{esc(thumb)}" alt="{esc(v["title"])}" width="320" loading="lazy"/></a></p>')
    dur = f", {v['duration_seconds']} s" if v.get("duration_seconds") else ""
    kind = {"short": "Short", "short_form": "short video", "unknown": "short video"}.get(v.get("format"), "video")
    parts.append(f"<p>{a(watch, 'Watch on YouTube')}. {esc(v['channel']['name'])}, {kind}{dur}</p>")
    parts.append(f'<p class="why">{esc(v["why_it_matches"])}</p>')
    if v.get("description"):
        parts.append(f"<p>{esc(v['description'])}</p>")
    parts.append(meta(esc(v["category"]), esc(v["topic"])))
    return "".join(parts)


def _line(l: dict) -> str:
    rom = f' <span class="rom">{esc(l["romanization"])}</span>' if l.get("romanization") else ""
    note = f' <span class="meta">({esc(l["note"])})</span>' if l.get("note") else ""
    return f'<li><span class="native">{esc(l["text"])}</span>{rom}: {esc(l["meaning"])}{note}</li>'


def _questions(qs: list) -> str:
    out = []
    for i, q in enumerate(qs, 1):
        hint = f"<p class='meta'>Hint: {esc(q['hint'])}</p>" if q.get("hint") else ""
        out.append(f"<li>{esc(q['question'])}{hint}<details><summary>Answer</summary><p>{esc(q['answer'])}</p></details></li>")
    return "<ol class='qs'>" + "".join(out) + "</ol>"


def language_pack(p: dict) -> str:
    res = _resources("Listen", [p["resource"]]) if p.get("resource") else ""
    return "".join([
        meta(esc(p["language"].capitalize()), esc(p["theme"]), f"{p['minutes']} min"),
        "<p><strong>Phrases</strong></p><ul class='lang'>" + "".join(_line(l) for l in p["phrases"]) + "</ul>",
        "<p><strong>Dialogue</strong></p><ul class='lang'>" + "".join(_line(l) for l in p["dialogue"]) + "</ul>",
        "<p><strong>Practice</strong></p>" + _questions(p["practice"]),
        _field("Say it aloud today", p.get("say_aloud")),
        res,
    ])


def language_lessons(block: dict) -> str:
    out = ["<h2>Languages</h2>"]
    for ls in block.get("lessons", []):
        out.append(f"<section class='activity'><h3>{esc(ls['language'].capitalize())}: {esc(ls['title'])}</h3>"
                   f"<p>{esc(ls['explanation'])}</p>"
                   "<p><strong>Examples</strong></p><ul class='lang'>" + "".join(_line(l) for l in ls["examples"]) + "</ul>"
                   "<p><strong>Questions</strong></p>" + _questions(ls["questions"])
                   + _list("Practice", ls["practice"]) + _resources("Resources", ls.get("resources")) + "</section>")
    return "".join(out)


def language_plans(block: dict) -> str:
    out = ["<h2>Languages this month</h2>"]
    for pl in block.get("plans", []):
        weeks = "".join(f"<li><strong>Week {w['week']}: {esc(w['focus'])}</strong>"
                        + ("<ul>" + "".join(f"<li>{esc(t)}</li>" for t in w.get("tasks", [])) + "</ul>" if w.get("tasks") else "")
                        + "</li>" for w in pl["weeks"])
        out.append(f"<section class='activity'><h3>{esc(pl['language'].capitalize())}</h3>"
                   f"{_field('Goal', pl['goal'])}<ol class='weeks'>{weeks}</ol>{_resources('Resources', pl['resources'])}</section>")
    return "".join(out)


ITEM_RENDERERS = {
    "arxiv": arxiv_item,
    "research_updates": update_item,
    "world": world_item,
    "discovery": recommendation_item,
    "youtube_shorts": video_item,
    "language": language_pack,
}


# --- packages --------------------------------------------------------------------
def activity(it: dict, heading: str = "h3") -> str:
    origin = {"user_idea": "your idea", "continued": "continued from before"}.get(it["origin"])
    out = [f"<{heading}>{esc(it['title'])}</{heading}>",
           meta((KIND_LABEL.get(it["category"]) or human(it["category"])) if it["category"] != "user_idea" else None,
                TIER_LABEL.get(it.get("tier")), MODE_LABEL.get(it.get("mode")), TIME_LABEL.get(it["time_estimate"], esc(it["time_estimate"])),
                esc(it.get("difficulty")), origin),
           f"<p>{esc(it['description'])}</p>",
           f'<p class="why">{esc(it["why"])}</p>',
           cross_domain_line(it),
           _field("Then", it.get("then"), "then")]
    ex = it.get("explain")
    if ex:
        inner = "".join(_field(k.replace("_", " ").capitalize(), ex.get(k))
                        for k in ("what", "why", "how", "limitations", "research_relevance"))
        inner += _list("Components", ex.get("components"))
        out.append(f"<details><summary>What, why, how</summary>{inner}</details>")
    pp = it.get("paper")
    if pp:
        out.append(f"<p><strong>Paper.</strong> {a(pp['url'], pp['title'])}, {esc(', '.join(pp['authors']))}, {pp['year']}</p>")
        out.append(_field("Notice", pp.get("what_to_notice")))
        out.append(_field("Reading time", pp.get("reading_time")))
    if it.get("steps"):
        out.append("<ol class='steps'>" + "".join(f"<li>{esc(s)}</li>" for s in it["steps"]) + "</ol>")
    hints = it.get("hints")
    if hints:
        hs = "".join(f"<details class='hint'><summary>Hint {i}</summary><p>{esc(h)}</p></details>"
                     for i, h in enumerate(hints, 1))
        out.append(f"<div class='hints'><p class='meta'>Stuck? Open one hint at a time.</p>{hs}</div>")
    if it.get("source"):
        out.append(f"<p class='meta'>Source: {a(it['source_url'], it['source']) if it.get('source_url') else esc(it['source'])}</p>")
    if it.get("solution"):
        out.append(f"<details><summary>Solution</summary><p>{esc(it['solution'])}</p></details>")
    out.append(_resources("Resources", it.get("resources")))
    out.append(dimension_line(it))
    return "".join(out)


LOAD_TEXT = {"light": "a busy stretch, so it's kept light", "normal": "an ordinary week",
             "free": "some free time, so there's room to go deeper"}


def _week_header(doc: dict) -> list[str]:
    return [f'<p class="lede">{esc(doc["intro"])}</p>',
            f"<p class='meta'>{nice_date(doc['start_date'])} to {nice_date(doc['end_date'], True)}, "
            f"planned for {LOAD_TEXT.get(doc['load'], doc['load'])}. All optional.</p>"]


def _act(it: dict) -> str:
    return f'<section class="activity e-{(it.get("dimensions") or ["research"])[0]}">{activity(it)}</section>'


def knowledge_by_subject(items: list[dict]) -> str:
    """Knowledge grouped under subject names: study topics first, then questions, maths and physics first."""
    out = []
    order = [k for k, _ in SUBJECTS]
    subs = sorted({item_subject(it) for it in items}, key=lambda k: order.index(k) if k in order else len(order))
    for sub in subs:
        its = [it for it in items if item_subject(it) == sub]
        topics = [it for it in its if weekly_section(it) != "questions"]
        qs = [it for it in its if weekly_section(it) == "questions"]
        out.append(f"<h2 id='{esc(sub)}'>{esc(SUBJECT_LABEL.get(sub, human(sub)))}</h2>")
        out += [_act(it) for it in topics]
        if qs:
            out.append("<h3 class='sub-h'>Questions</h3>")
            out += [f'<section class="activity question">{activity(q, "h4")}</section>' for q in qs]
    return "".join(out)


def update_themes(themes: list[dict], heading: str = "h3") -> str:
    """Research updates grouped into themes: a title, two plain lines, and the updates behind it."""
    return "".join(f"<section class='entry theme'><{heading}>{esc(t['title'])}</{heading}><p>{esc(t['text'])}</p>"
                   f"<p class='links'>" + " · ".join(a(l["url"], l["title"]) for l in t["links"]) + "</p></section>"
                   for t in themes)


def week_updates(reading: dict | None) -> str:
    uw = (reading or {}).get("updates_week")
    if not uw or not uw.get("themes"):
        return ""
    span = f"{nice_date(uw['start_date'])} to {nice_date(uw['end_date'])}"
    return (f"<h2 id='updates_week'>Research updates this week</h2><p class='stream-note'>The week's updates "
            f"({esc(span)}) in a few themes.</p>" + update_themes(uw["themes"]))


RECAP_SECTIONS = [("papers", "Papers"), ("updates", "Research updates"), ("world", "The world"),
                  ("worth_your_time", "Worth your time"), ("idea", "One idea"), ("returning", "From your weeks and month")]


def recap(doc: dict) -> str:
    """The monthly recap: few items, one line each on why it made the cut. Empty sections are left out."""
    out = [f"<p class='lede'>{esc(doc['intro'])}</p>"]
    for key, label in RECAP_SECTIONS:
        its = doc.get(key) or []
        if not its:
            continue
        out.append(f"<h2 id='{key}'>{esc(label)}</h2>")
        if key == "updates":
            out.append(update_themes(its))
            continue
        for p in its:
            when = nice_date(p["when"]) if len(p["when"]) == 10 else esc(p["when"])
            note = ", ".join(x for x in (human(p.get("label")) if p.get("label") else "", when) if x)
            out.append(f"<article class='entry'><p class='etitle'><strong>{a(p['url'], p['title'])}</strong></p>"
                       f"<p>{esc(p['why'])}</p><p class='links'>{note}</p></article>")
    return "".join(out)


def weekly_package(doc: dict, part: str | None = None, reading: dict | None = None) -> str:
    out = _week_header(doc) if doc else []
    if part in (None, "papers") and reading:
        out.append(week_updates(reading))
        out.append(("<h2>Papers of the week</h2>" if part is None or reading.get("updates_week") else "")
                   + reading_list(reading))
    if doc:
        for p in ("research", "knowledge", "exploration"):
            if part not in (None, p):
                continue
            its = [it for it in doc["items"] if weekly_part(it) == p]
            if p == "knowledge":
                out.append(knowledge_by_subject(its))
                continue
            for key, label, _, sec_part in WEEKLY_SECTIONS:
                sec = [it for it in its if weekly_section(it) == key]
                if sec_part == p and sec:
                    out.append(f"<h2 id='{key}'>{esc(label)}</h2>")
                    out += [_act(it) for it in sec]
        if doc.get("reflection_prompt") and part in (None, "exploration"):
            out.append(f"<h3>If you feel like reflecting</h3><p>{esc(doc['reflection_prompt'])}</p>")
        if doc.get("language") and part in (None, "languages"):
            out.append(language_lessons(doc["language"]))
    return "".join(out)


def challenge(c: dict) -> str:
    src = a(c["source_url"], c["source"]) if c.get("source_url") else esc(c["source"])
    hints = "".join(f"<details class='hint'><summary>Hint {i}</summary><p>{esc(h)}</p></details>"
                    for i, h in enumerate(c.get("hints", []), 1))
    sol = ""
    if c.get("solution") or c.get("solution_url"):
        inner = f"<p>{esc(c['solution'])}</p>" if c.get("solution") else ""
        inner += f"<p>{a(c['solution_url'], 'Full solution')}</p>" if c.get("solution_url") else ""
        sol = f"<details><summary>Solution</summary>{inner}</details>"
    return "".join([
        f"<h4>{esc(c['title'])}</h4>",
        meta(esc(SUBJECT_LABEL.get(c["subject"], human(c["subject"]))), human(c.get("level")), src),
        f"<p>{esc(c['question'])}</p>",
        _field("Tests", c.get("tests")),
        f"<div class='hints'>{hints}</div>" if hints else "", sol,
        _resources("If you get stuck, study", c.get("resources")),
    ])


def challenges_by_subject(cs: list[dict]) -> str:
    if not cs:
        return ""
    order = [k for k, _ in SUBJECTS]
    out = ["<h2 id='challenges'>Challenge problems</h2>",
           "<p class='meta'>Hard on purpose: olympiad, entrance-exam and university level. Use them to find gaps.</p>"]
    for sub in sorted({c["subject"] for c in cs}, key=lambda k: order.index(k) if k in order else len(order)):
        out.append(f"<h3 class='sub-h'>{esc(SUBJECT_LABEL.get(sub, human(sub)))}</h3>")
        out += [f"<section class='activity question'>{challenge(c)}</section>" for c in cs if c["subject"] == sub]
    return "".join(out)


def project(pj: dict, heading: str = "h3") -> str:
    out = [f"<{heading}>{esc(pj['title'])}</{heading}>",
           meta(KIND_LABEL.get(pj["kind"]) or human(pj["kind"]), esc(SUBJECT_LABEL.get(pj.get("subject"))) if pj.get("subject") else None,
                TIER_LABEL.get(pj.get("tier")), esc(pj["time_estimate"])),
           f'<p class="why">{esc(pj["why"])}</p>',
           _field("Goal", pj["objective"]),
           _field("Before you start", ", ".join(pj.get("prerequisites", [])))]
    if pj.get("primary_resource"):
        out.append(_resources("Main resource", [pj["primary_resource"]]))
    weeks = "".join(
        f"<li><strong>Week {w['week']}: {esc(w['focus'])}</strong>"
        + ("<ul>" + "".join(f"<li>{esc(t)}</li>" for t in w.get("tasks", [])) + "</ul>" if w.get("tasks") else "")
        + "</li>" for w in pj["weeks"])
    out.append(f"<ol class='weeks'>{weeks}</ol>")
    out += [_resources("Resources", pj.get("resources")), _list("Exercises", pj.get("exercises")),
            _field("Make", pj["deliverable"]), _field("Done when", pj["definition_of_done"]),
            _field("Pull it together", pj.get("final_synthesis")),
            _field("If the month gets busy", pj.get("light_version"), "light"),
            _field("Possible next step (not scheduled)", pj.get("continuation")), dimension_line(pj)]
    return "".join(out)


def monthly_package(doc: dict, part: str | None = None) -> str:
    out = [f'<p class="lede">{esc(doc["intro"])}</p>',
           f"<p class='meta'>Planned for {LOAD_TEXT.get(doc['load'], doc['load']).replace('week', 'month')}. "
           "Pick one, or none.</p>"]
    for key, label, sec_part in MONTHLY_SECTIONS:
        if part and sec_part != part:
            continue
        pjs = [pj for pj in doc["items"] if monthly_section(pj) == key]
        if pjs:
            out.append(f"<h2 id='{key}'>{esc(label)}</h2>")
            out += [f'<section class="activity e-{(pj.get("dimensions") or ["research"])[0]}">{project(pj)}</section>'
                    for pj in pjs]
    if part in (None, "knowledge"):
        out.append(challenges_by_subject(doc.get("challenges", [])))
    if doc.get("reflection_prompts") and part in (None, "exploration"):
        out.append(_list("If you feel like reflecting", doc["reflection_prompts"]))
    if doc.get("language") and part in (None, "languages"):
        out.append(language_plans(doc["language"]))
    return "".join(out)


STAT_LABEL = {"arxiv": "papers on the radar", "reading_list_papers": "reading-list papers",
              "research_updates": "research updates", "discovery": "discoveries", "language": "language packs",
              "world": "news items", "youtube_shorts": "shorts", "weekly_packages": "weekly packages",
              "weekly_items": "weekly items", "monthly_packages": "monthly packages", "monthly_items": "monthly items"}


def quarterly_stats(doc: dict) -> str:
    st = doc["stats"]
    counts = st["counts"]
    order = ["arxiv", "reading_list_papers", "research_updates", "discovery", "weekly_items", "monthly_items",
             "language", "world", "youtube_shorts"]
    rows = "".join(f"<li><strong>{counts[k]}</strong> {esc(STAT_LABEL.get(k, human(k)))}</li>" for k in order if counts.get(k))
    tiers = ", ".join(f"{n} {t}" for t, n in st["discovery_by_tier"].items())
    news = ", ".join(f"{human(k)} ({n})" for k, n in (st.get("news_by_category") or {}).items())
    tags = ", ".join(f"{t} ({n})" for t, n in st["top_paper_tags"])
    areas = ", ".join(f"{t} ({n})" for t, n in st["top_research_areas"])
    return "".join([f"<p class='meta'>{nice_date(doc['from'], True)} to {nice_date(doc['to'], True)}, "
                    f"{st['days_with_content']} days with content</p>",
                    "<h2>In numbers</h2>", f"<ul class='stats'>{rows}</ul>" if rows else "<p class='empty'>No content yet.</p>",
                    _field("Paper tags", tags), _field("Research areas", areas),
                    _field("News by category", news), _field("Discovery by tier", tiers)])


def quarterly_part(doc: dict, part: str) -> str:
    pt = doc["parts"][part]
    out = [f'<p class="lede">{esc(pt["summary"])}</p>' if pt["summary"] else "<p class='empty'>Nothing in this part this quarter.</p>"]
    for kind, label in (("monthly", "Monthly deep dives"), ("weekly", "Weekly topics")):
        group = [t for t in pt["topics"] if t["kind"] == kind]
        if group:
            out.append(f"<h2>{label}</h2><ul class='topics'>" + "".join(
                f"<li><strong>{a(t['url'], t['title']) if t.get('url') else esc(t['title'])}</strong>"
                f" <span class='meta'>({esc(t['period'])})</span><br/>{esc(t['about'])}</li>" for t in group) + "</ul>")
    return "".join(out)


def quarterly_review(doc: dict, part: str | None = None) -> str:
    """One part, or (part=None) the overview: every part's summary plus the numbers."""
    if part:
        return quarterly_part(doc, part)
    out = []
    for key, label in QUARTERLY_PARTS:
        summ = doc["parts"][key]["summary"]
        if summ:
            out.append(f"<h2>{esc(label)}</h2><p>{esc(summ)}</p>")
    return "".join(out) + quarterly_stats(doc)

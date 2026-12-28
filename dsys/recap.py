"""Recaps: the week's research updates in a few themes, and a small, highly curated monthly recap.

Weekly (Saturday run): `reading updates --week W` lists the research updates of the seven days
before the run (Saturday to Friday), and `reading themes --week W --json f` writes 3 to 5 themes
into that week's Papers of the week file (`updates_week`). Themes name update ids; the links are
taken from those updates, so a theme can never carry a made-up URL.

Monthly (1st, before planning): `recap draft --month M` prints a cheap shortlist built from what
was already filtered (Papers of the week, the weekly themes, each day's best-ranked items, the
month's weekly and monthly content). `recap add --month M --json picks.json` takes refs and one
"why" line per pick, resolves titles and links from the content, and writes
content/recap/<YYYY>/<YYYY-MM>.json. Caps are maximums, never targets.
"""
from __future__ import annotations

import datetime as dt

from . import overview, render
from .core import Repo, load_json, month_bounds, week_bounds, write_json

SECTIONS = [  # (key, label, max, what earns a place)
    ("papers", "Papers", 5, "makes you a better AI researcher, judged with a month of hindsight"),
    ("updates", "Research updates", 3, "what actually shifted in the field this month"),
    ("world", "The world", 3, "stories that changed how things work, not daily churn"),
    ("worth_your_time", "Worth your time", 3, "the best podcast, video or read of the month, still worth it now"),
    ("idea", "One idea", 1, "a curiosity, question or concept worth carrying around"),
    ("returning", "From your weeks and month", 2, "the study topic, deep dive or challenge most worth returning to"),
]
CAPS = {k: n for k, _, n, _ in SECTIONS}
THEMES_MAX = 5
PER_DAY = 3  # best-ranked items per day that reach the monthly shortlist


def now_utc() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _days(start: dt.date, end: dt.date):
    d = start
    while d <= end:
        yield d.isoformat()
        d += dt.timedelta(days=1)


def _daily(repo: Repo, stream: str, date: str) -> dict:
    p = repo.daily_path(stream, date)
    return load_json(p) if p.exists() else {}


# --- weekly: research updates this week ---------------------------------------
def updates_window(week: str) -> tuple[dt.date, dt.date]:
    """Saturday before the week's Monday to its Friday: the days the Saturday run has seen."""
    start, _ = week_bounds(week)
    return start - dt.timedelta(days=2), start + dt.timedelta(days=4)


def _updates_between(repo: Repo, start: dt.date, end: dt.date) -> dict[str, tuple[str, dict]]:
    out = {}
    for d in _days(start, end):
        for u in overview.rank(_daily(repo, "research_updates", d).get("items", [])):
            out[u["id"]] = (d, u)
    return out


def week_updates(repo: Repo, week: str) -> dict:
    """Compact view of the window's updates, for writing the themes."""
    s, e = updates_window(week)
    ups = _updates_between(repo, s, e)
    return {"week": week, "from": s.isoformat(), "to": e.isoformat(), "count": len(ups),
            "how": f"Group into 1 to {THEMES_MAX} themes (fewer is fine). Each theme: title, text (two plain lines, "
                   "at most 320 characters), refs (1 to 4 update ids). Then: reading themes --week W --json f",
            "updates": [f"{uid} | {d} | {u['kind']} | {u['title']} | {u['what_happened'][:160]}"
                        for uid, (d, u) in ups.items()]}


def _theme(t: dict, ups: dict, where: str) -> dict:
    refs = t.get("refs") or []
    if not 1 <= len(refs) <= 4:
        raise SystemExit(f"{where}: give 1 to 4 refs (update ids)")
    missing = [r for r in refs if r not in ups]
    if missing:
        raise SystemExit(f"{where}: unknown update ids {missing}")
    text = (t.get("text") or "").strip()
    if not t.get("title") or not text or len(text) > 320:
        raise SystemExit(f"{where}: needs a title and a text of at most 320 characters")
    return {"title": t["title"].strip(), "text": text, "refs": refs,
            "links": [{"title": ups[r][1]["title"], "url": ups[r][1]["source"]["url"]} for r in refs]}


def set_week_themes(repo: Repo, week: str, themes: list[dict]) -> dict:
    if not 1 <= len(themes) <= THEMES_MAX:
        raise SystemExit(f"give 1 to {THEMES_MAX} themes")
    s, e = updates_window(week)
    ups = _updates_between(repo, s, e)
    block = {"start_date": s.isoformat(), "end_date": e.isoformat(),
             "themes": [_theme(t, ups, f"theme {i + 1}") for i, t in enumerate(themes)]}
    path = repo.reading_path(week)
    ws, we = week_bounds(week)
    doc = load_json(path) if path.exists() else {"schema": "reading", "week": week, "start_date": ws.isoformat(),
                                                 "end_date": we.isoformat(), "papers": []}
    doc["updates_week"] = block
    doc["generated_at"] = now_utc()
    write_json(path, doc)
    return block


# --- monthly recap: the index of what a pick may point at -----------------------
def _weeks_in(start: dt.date, end: dt.date) -> list[str]:
    """ISO weeks whose Monday falls in the month: each week belongs to exactly one recap."""
    from .core import iso_week
    out, d = [], start
    while d <= end:
        if d.weekday() == 0:
            out.append(iso_week(d))
        d += dt.timedelta(days=1)
    return out


def index(repo: Repo, month: str) -> dict[str, dict[str, dict]]:
    """Every item the month's recap may pick, by section: ref -> {title, url, date, label, rank}."""
    site = repo.config("site")["base_url"]
    start, end = month_bounds(month)
    idx: dict[str, dict[str, dict]] = {k: {} for k in CAPS}
    for d in _days(start, end):
        for i, p in enumerate(overview.rank(_daily(repo, "arxiv", d).get("items", []))):
            idx["papers"][p["id"]] = {"title": p["title"], "url": render.paper_link(p["url"]), "date": d,
                                      "label": p.get("research_area") or "", "rank": i, "arxiv_id": p.get("arxiv_id")}
        for i, w in enumerate(overview.rank(_daily(repo, "world", d).get("items", []))):
            idx["world"][w["id"]] = {"title": w["title"], "url": f"{site}/daily/{d}/news.html", "date": d,
                                     "label": w.get("section") or "", "rank": i}
        for i, x in enumerate(overview.rank(_daily(repo, "discovery", d).get("items", []))):
            row = {"title": x["title"], "url": x["url"], "date": d, "label": x.get("type") or "", "rank": i}
            idx["worth_your_time"][x["id"]] = row
            idx["idea"][x["id"]] = row
    # Papers of the week: their own entries, so trending and lab papers outside the radar count too
    by_arxiv = {v["arxiv_id"]: k for k, v in idx["papers"].items() if v.get("arxiv_id")}
    weeks = _weeks_in(start, end)
    for wk in weeks:
        rp = repo.reading_path(wk)
        if not rp.exists():
            continue
        for pp in load_json(rp)["papers"]:
            key = by_arxiv.get(pp.get("arxiv_id"))
            if key:
                idx["papers"][key]["week_pick"] = wk
            else:
                idx["papers"][pp["id"]] = {"title": pp["title"], "url": render.paper_link(pp["url"]), "date": pp["added"],
                                           "label": pp.get("kind", "for_you"), "rank": 0, "week_pick": wk}
    for wk in weeks:
        wp = repo.weekly_path(wk)
        if not wp.exists():
            continue
        for it in load_json(wp)["items"]:
            part = render.weekly_part(it)
            row = {"title": it["title"], "url": f"{site}/weekly/{wk}/{part}.html", "date": wk,
                   "label": f"weekly {render.weekly_section(it).replace('_', ' ')}", "rank": 0}
            idx["returning"][it["id"]] = row
            if render.weekly_section(it) == "curiosities":
                idx["idea"][it["id"]] = row
    mp = repo.monthly_path(month)
    if mp.exists():
        m = load_json(mp)
        for pj in m["items"]:
            idx["returning"][pj["id"]] = {"title": pj["title"], "url": f"{site}/monthly/{month}/{render.monthly_part(pj)}.html",
                                          "date": month, "label": "monthly deep dive", "rank": 0}
        for c in m.get("challenges", []):
            idx["returning"][c["id"]] = {"title": c["title"], "url": f"{site}/monthly/{month}/knowledge.html#challenges",
                                         "date": month, "label": f"challenge, {c['subject']}", "rank": 0}
    return idx


def draft(repo: Repo, month: str) -> dict:
    """The shortlist the recap is picked from. Only already-filtered items, so it stays small."""
    start, end = month_bounds(month)
    idx = index(repo, month)

    def line(ref, v):
        return f"{ref} | {v['date']} | {v['label']} | {v['title']}"
    papers = [line(k, v) + (f" | Papers of the week {v['week_pick']}" if v.get("week_pick") else "")
              for k, v in sorted(idx["papers"].items(), key=lambda kv: (not kv[1].get("week_pick"), kv[1]["rank"], kv[1]["date"]))
              if v.get("week_pick") or v["rank"] < PER_DAY]
    themes = []
    for wk in _weeks_in(start, end):
        rp = repo.reading_path(wk)
        for t in (load_json(rp).get("updates_week", {}).get("themes", []) if rp.exists() else []):
            themes.append({"week": wk, "title": t["title"], "text": t["text"], "refs": t["refs"]})
    ups = _updates_between(repo, start, end)
    seen: dict[str, int] = {}
    best_updates = []
    for uid, (d, u) in ups.items():
        seen[d] = seen.get(d, 0) + 1
        if seen[d] <= PER_DAY:
            best_updates.append(f"{uid} | {d} | {u['kind']} | {u['title']}")
    return {
        "month": month, "from": start.isoformat(), "to": end.isoformat(),
        "test": "Would I be glad to know this a year from now? Caps are maximums, not targets: a quiet section "
                "shrinks or is left empty. One 'why' line per pick (at most 220 characters). No backlog framing.",
        "sections": {k: f"at most {n}: {about}" for k, _, n, about in SECTIONS},
        "papers": papers,
        "updates_weekly_themes": themes,
        "updates_best_per_day": best_updates,
        "world": [line(k, v) for k, v in idx["world"].items() if v["rank"] < PER_DAY],
        "worth_your_time": [line(k, v) for k, v in idx["worth_your_time"].items() if v["rank"] < PER_DAY],
        "idea": "any discovery item above, or a weekly curiosity from 'returning'",
        "returning": [line(k, v) for k, v in idx["returning"].items()],
        "write": "picks.json: {intro, papers:[{ref, why}], updates:[{title, text, refs:[update ids]}], world:[...], "
                 "worth_your_time:[...], idea:[...], returning:[...]}, then: recap add --month M --json picks.json",
    }


def add(repo: Repo, month: str, picks: dict) -> dict:
    """Resolve picks against the month's content and write the recap file."""
    start, end = month_bounds(month)
    idx = index(repo, month)
    ups = _updates_between(repo, start - dt.timedelta(days=2), end)  # the first week's themes start on a Saturday
    doc = {"schema": "recap", "month": month, "from": start.isoformat(), "to": end.isoformat(),
           "generated_at": now_utc(), "intro": (picks.get("intro") or "").strip()}
    if not doc["intro"] or len(doc["intro"]) > 300:
        raise SystemExit("intro: one or two plain lines, at most 300 characters")
    for key, _, cap, _ in SECTIONS:
        got = picks.get(key) or []
        if len(got) > cap:
            raise SystemExit(f"{key}: at most {cap}, got {len(got)}")
        if key == "updates":
            doc[key] = [_theme(t, ups, f"updates {i + 1}") for i, t in enumerate(got)]
            continue
        rows, used = [], set()
        for p in got:
            ref, why = p.get("ref"), (p.get("why") or "").strip()
            if ref not in idx[key]:
                raise SystemExit(f"{key}: {ref!r} is not in this month's {key}")
            if ref in used:
                raise SystemExit(f"{key}: {ref!r} picked twice")
            if not why or len(why) > 220:
                raise SystemExit(f"{key} {ref}: one 'why' line of at most 220 characters")
            used.add(ref)
            v = idx[key][ref]
            rows.append({"ref": ref, "title": v["title"], "url": v["url"], "why": why, "when": v["date"], "label": v["label"]})
        doc[key] = rows
    if not any(doc[k] for k in CAPS):
        raise SystemExit("a recap needs at least one pick")
    write_json(path_for(repo, month), doc)
    return {"written": str(path_for(repo, month).relative_to(repo.root)), "counts": {k: len(doc[k]) for k in CAPS}}


def path_for(repo: Repo, month: str):
    return repo.p("content", "recap", month[:4], f"{month}.json")


def errors(repo: Repo, doc: dict) -> list[str]:
    """Picks must still point at this month's content (the CLI checks this when writing)."""
    try:
        idx = index(repo, doc["month"])
    except Exception as e:  # noqa: BLE001
        return [str(e)]
    out = []
    for key in CAPS:
        if key == "updates":
            continue
        for p in doc.get(key, []):
            if p["ref"] not in idx[key]:
                out.append(f"{key}: {p['ref']!r} is not in {doc['month']}'s content")
    return out

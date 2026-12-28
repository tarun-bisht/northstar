"""Research updates this week (on Papers of the week) and the monthly recap."""
import copy
import xml.etree.ElementTree as ET

import pytest

from conftest import daily, example, monthly, paper, reading
from dsys import recap
from dsys.core import load_json
from dsys.rss import build_feed
from dsys.validate import validate_repo

D = "2026-12-09"  # in 2026-W50, whose update window is Sat 5 Dec to Fri 11 Dec
NS = "{http://purl.org/rss/1.0/modules/content/}encoded"


def _updates(repo, date=D, n=3):
    base = example("u", "research_updates")["items"][0]
    ups = []
    for i in range(n):
        u = copy.deepcopy(base)
        u.update(id=f"ru-{date}-u{i}", title=f"Update {i}", published=date)
        u["source"] = {**u["source"], "url": f"https://example.org/update/{i}"}
        ups.append(u)
    daily(repo, "research_updates", date, ups)
    return ups


def _month(repo):
    _updates(repo)
    daily(repo, "arxiv", D, [paper(f"2612.000{i:02d}", id=f"arxiv-2612.000{i:02d}", title=f"Paper {i}") for i in range(8)])
    w = example("w", "world")["items"][0]
    daily(repo, "world", D, [{**w, "id": "world-2026-12-09-a", "title": "A story"}],
          briefs=example("w", "world").get("briefs", []))
    disc = example("d", "discovery")["items"]
    daily(repo, "discovery", D, [{**x, "id": f"disc-2026-12-09-{i}"} for i, x in enumerate(disc)])
    reading(repo, "2026-W50")
    return monthly(repo, "2026-12")


def test_week_themes_take_links_from_the_updates_and_show_on_page_and_feed(repo):
    from dsys import render
    _updates(repo)
    _updates(repo, "2026-12-12", 1)  # Saturday: belongs to next week's window
    view = recap.week_updates(repo, "2026-W50")
    assert (view["from"], view["to"], view["count"]) == ("2026-12-05", "2026-12-11", 3)
    block = recap.set_week_themes(repo, "2026-W50", [{"title": "Evals get stricter", "text": "Two labs tightened evals.",
                                                      "refs": [f"ru-{D}-u0", f"ru-{D}-u2"]}])
    assert [l["url"] for l in block["themes"][0]["links"]] == ["https://example.org/update/0", "https://example.org/update/2"]
    with pytest.raises(SystemExit):
        recap.set_week_themes(repo, "2026-W50", [{"title": "t", "text": "x", "refs": ["ru-2026-12-12-u0"]}])
    with pytest.raises(SystemExit):
        recap.set_week_themes(repo, "2026-W50", [{"title": "t", "text": "x", "refs": [f"ru-{D}-u0"]}] * 6)
    doc = load_json(repo.reading_path("2026-W50"))
    html = render.weekly_package({}, "papers", doc)
    assert html.index("Research updates this week") < html.index("Papers of the week")
    items = ET.fromstring(build_feed(repo, "reading")).findall("channel/item")
    first = items[0]
    assert first.findtext("title").startswith("Research updates this week, 5 Dec to 11 Dec: Evals get stricter")
    assert "https://example.org/update/2" in first.find(NS).text


def test_recap_draft_is_a_shortlist_and_add_resolves_refs_with_caps(repo):
    _month(repo)
    d = recap.draft(repo, "2026-12")
    assert len([p for p in d["papers"] if p.startswith("arxiv-")]) == recap.PER_DAY  # best three of the day
    assert any(p.startswith("rl-2026-w50-") for p in d["papers"])  # Papers of the week count too
    assert d["world"] and d["worth_your_time"] and d["returning"]
    picks = {"intro": "A month of stricter evals.",
             "papers": [{"ref": "arxiv-2612.00000", "why": "Changes how to read eval numbers."}],
             "updates": [{"title": "Evals", "text": "Labs tightened evals.", "refs": [f"ru-{D}-u1"]}],
             "world": [{"ref": "world-2026-12-09-a", "why": "Explains a system that matters."}],
             "worth_your_time": [{"ref": "disc-2026-12-09-0", "why": "Still the clearest talk on it."}],
             "idea": [], "returning": [{"ref": d["returning"][0].split(" | ")[0], "why": "Worth a second pass."}]}
    out = recap.add(repo, "2026-12", picks)
    assert out["counts"]["papers"] == 1 and out["counts"]["idea"] == 0
    doc = load_json(recap.path_for(repo, "2026-12"))
    assert doc["papers"][0]["url"] == "https://www.alphaxiv.org/abs/2612.00000"  # taken from the content, never typed
    assert doc["world"][0]["url"].endswith("/daily/2026-12-09/news.html")
    for bad in ({**picks, "papers": [{"ref": f"arxiv-2612.000{i:02d}", "why": "w"} for i in range(6)]},  # over the cap
                {**picks, "papers": [{"ref": "arxiv-9999.99999", "why": "w"}]},  # not in the month
                {**picks, "papers": [{"ref": "arxiv-2612.00000", "why": ""}]}):  # no reason
        with pytest.raises(SystemExit):
            recap.add(repo, "2026-12", bad)
    assert not [e for e in validate_repo(repo).errors if "recap" in e]


def test_recap_page_and_feed(repo, tmp_path):
    from dsys.site import build_site
    _month(repo)
    recap.add(repo, "2026-12", {"intro": "A quiet month.", "papers": [{"ref": "arxiv-2612.00003", "why": "A clean result."}]})
    root = ET.fromstring(build_feed(repo, "recap"))
    (item,) = root.findall("channel/item")
    assert item.findtext("title") == "December 2026 recap: 1 thing worth knowing"
    html = item.find(NS).text
    assert "Paper 3" in html and "The world" not in html  # empty sections are left out
    out = build_site(repo, tmp_path / "site")
    page = (out / "monthly" / "2026-12" / "recap.html").read_text()
    assert "A clean result." in page
    assert "recap.html" in (out / "monthly" / "2026-12" / "index.html").read_text()


def test_every_page_has_the_theme_toggle_and_css_follows_system_unless_chosen(repo, tmp_path):
    from dsys.site import CSS, build_site, dimension_css
    out = build_site(repo, tmp_path / "site")
    for f in ("index.html", "feeds.html") if (out / "feeds.html").exists() else ("index.html",):
        html = (out / f).read_text()
        assert 'class="theme"' in html and "localStorage.getItem('theme')" in html
        assert html.index("localStorage.getItem('theme')") < html.index("<style>")  # set before paint: no flash
    for css in (CSS, dimension_css()):
        assert ":root[data-theme=dark]" in css and ":root:not([data-theme=light])" in css

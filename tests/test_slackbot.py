"""Slack bot: Markdown to mrkdwn, connector fallback, and the send flow through the workflow."""
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

from dsys import slackbot
from dsys.core import write_json

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("slack_post", ROOT / "scripts" / "slack_post.py")
slack_post = importlib.util.module_from_spec(spec)
spec.loader.exec_module(slack_post)


def test_markdown_becomes_slack_mrkdwn():
    md = "☀️ **Northstar · Wed 30 Dec is ready**\n🔬 **Research** · [open](https://x.org/a?b=1) · [A | B](https://x.org/c)"
    assert slack_post.mrkdwn(md) == ("☀️ *Northstar · Wed 30 Dec is ready*\n"
                                     "🔬 *Research* · <https://x.org/a?b=1|open> · <https://x.org/c|A ¦ B>")


def test_post_sends_mrkdwn_without_unfurls_and_reports_errors():
    seen = {}

    class R:
        def __init__(self, body): self.body = body
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return json.dumps(self.body).encode()

    def ok(req, timeout):
        seen.update(json.loads(req.data), auth=req.headers["Authorization"])
        return R({"ok": True, "ts": "1.2"})
    assert slack_post.post("xoxb-t", "C1", "**hi**", "9.9", opener=ok)["ts"] == "1.2"
    assert (seen["text"], seen["unfurl_links"], seen["thread_ts"], seen["auth"]) == ("*hi*", False, "9.9", "Bearer xoxb-t")
    with pytest.raises(SystemExit, match="not_in_channel"):
        slack_post.post("t", "C1", "x", opener=lambda req, timeout: R({"ok": False, "error": "not_in_channel"}))


def _notif(repo, via):
    p = repo.p("config", "notifications.json")
    d = json.loads(p.read_text())
    d["via"] = via
    write_json(p, d)


def test_connector_mode_posts_nothing_and_says_so(repo):
    _notif(repo, "connector")
    out = slackbot.send(repo, "daily", "daily-2026-12-30", "**hi**", run=lambda c: pytest.fail("no commands"))
    assert out["via"] == "connector" and out["channel_id"]
    with pytest.raises(SystemExit):
        slackbot.send(repo, "nowhere", "k", "x")
    with pytest.raises(SystemExit):
        slackbot.send(repo, "daily", "Bad Key", "x")


def test_bot_mode_dispatches_waits_and_reads_the_ts(repo):
    _notif(repo, "bot")
    calls = []
    state = repo.p("state", "slack", "daily-2026-12-30.json")

    def run(cmd):
        calls.append(cmd)
        out = ""
        if cmd[:2] == ["git", "pull"] and any("dispatches" in " ".join(c) for c in calls):
            state.parent.mkdir(parents=True, exist_ok=True)
            state.write_text(json.dumps({"key": "daily-2026-12-30", "channel": "C1", "ts": "123.456"}))
        if cmd[:2] == ["git", "remote"]:
            out = "https://github.com/me/fork.git"
        if cmd[:2] == ["gh", "api"] and "runs?" in cmd[-1]:
            out = json.dumps({"workflow_runs": [{"id": 7, "created_at": "2999-01-01T00:00:00Z",
                                                 "status": "completed", "conclusion": "success"}]})
        return subprocess.CompletedProcess(cmd, 0, out, "")
    got = slackbot.send(repo, "daily", "daily-2026-12-30", "**hi** [x](https://e.org)", run=run, sleep=lambda s: None)
    assert got["ts"] == "123.456"
    disp = next(c for c in calls if "dispatches" in " ".join(c))
    assert "repos/me/fork/actions/workflows/slack-send.yml/dispatches" in disp
    assert "inputs[text]=**hi** [x](https://e.org)" in disp
    calls.clear()
    again = slackbot.send(repo, "daily", "daily-2026-12-30", "**hi**", run=run, sleep=lambda s: None)
    assert again["already_sent"] and not any("dispatches" in " ".join(c) for c in calls)  # posted once per key

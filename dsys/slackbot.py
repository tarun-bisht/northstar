"""Send a Slack message as the Northstar bot, through the slack-send workflow.

`dsys.py slack send --channel daily --key daily-<date> --file msg.md` starts
.github/workflows/slack-send.yml, waits for it, pulls, and prints the posted message's ts
(from state/slack/<key>.json). A key is posted once: sending it again prints the saved ts.

When config/notifications.json has `"via": "connector"` (no bot token yet), it posts nothing
and says so: the run then posts with the Slack connector, as before.
"""
from __future__ import annotations

import datetime as dt
import json
import time

from . import ensure
from .core import Repo, load_json

WORKFLOW = "slack-send.yml"
MAX_TEXT = 39000  # Slack's limit is 40,000 characters


def via(repo: Repo) -> str:
    return load_json(repo.p("config", "notifications.json")).get("via", "connector")


def _state(repo: Repo, key: str):
    return repo.p("state", "slack", f"{key}.json")


def send(repo: Repo, channel: str, key: str, text: str, thread_ts: str = "", timeout: int = 420, pause: int = 10,
         run=None, sleep=time.sleep, clock=time.monotonic) -> dict:
    import re
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,80}", key):
        raise SystemExit(f"bad key {key!r}: lowercase letters, digits, dot, dash, underscore")
    slack = load_json(repo.p("config", "notifications.json"))["slack"]
    if channel not in slack:
        raise SystemExit(f"unknown channel {channel!r}: one of {sorted(slack)}")
    if not text.strip() or len(text) > MAX_TEXT:
        raise SystemExit(f"message must be 1 to {MAX_TEXT} characters")
    if via(repo) != "bot":
        return {"via": "connector", "channel_id": slack[channel]["id"],
                "do": "No bot token yet: post this message with slack_send_message instead."}
    run = run or ensure._run
    path = _state(repo, key)
    ensure.pull(run)
    if path.exists():
        return {"via": "bot", "already_sent": True, **load_json(path)}
    started = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
    slug = ensure.repo_slug(run)
    cmd = ["gh", "api", "-X", "POST", f"repos/{slug}/actions/workflows/{WORKFLOW}/dispatches", "-f", "ref=main",
           "-f", f"inputs[channel]={channel}", "-f", f"inputs[key]={key}", "-f", f"inputs[text]={text}",
           "-f", f"inputs[thread_ts]={thread_ts}"]
    r = run(cmd)
    if r.returncode != 0:
        raise SystemExit(f"could not start {WORKFLOW}: {(r.stderr or r.stdout)[-300:]}")
    deadline = clock() + timeout
    run_id, status = None, None
    while clock() < deadline:
        sleep(pause)
        q = run(["gh", "api", f"repos/{slug}/actions/workflows/{WORKFLOW}/runs?per_page=10&event=workflow_dispatch"])
        if q.returncode != 0:
            continue
        mine = [x for x in json.loads(q.stdout or "{}").get("workflow_runs", []) if x.get("created_at", "") >= started]
        if mine:
            x = sorted(mine, key=lambda x: x["created_at"])[0]
            run_id, status = x["id"], x.get("status")
            if status == "completed":
                if x.get("conclusion") != "success":
                    raise SystemExit(f"{WORKFLOW} run {run_id} ended {x.get('conclusion')}: see "
                                     f"https://github.com/{slug}/actions/runs/{run_id}. Post with the connector instead.")
                break
    else:
        raise SystemExit(f"{WORKFLOW} did not finish in {timeout}s (run {run_id}, {status}). Run this again with the same key.")
    for _ in range(6):  # the workflow pushes the ts right after posting
        ensure.pull(run)
        if path.exists():
            return {"via": "bot", **load_json(path)}
        sleep(pause)
    raise SystemExit(f"posted, but state/slack/{key}.json has not arrived yet: pull and read it")

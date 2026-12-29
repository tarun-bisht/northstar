"""Post one message to Slack as the Northstar bot. Run by .github/workflows/slack-send.yml.

Reads CHANNEL, KEY, TEXT and THREAD_TS from the environment and the bot token from
SLACK_BOT_TOKEN (a GitHub Actions secret). Posts once per KEY: the message's ts is saved to
state/slack/<KEY>.json, and a KEY that already has a file is not posted again.
Messages are written in Markdown (**bold**, [text](url)) and converted to Slack's mrkdwn here.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def mrkdwn(text: str) -> str:
    """Markdown as the runs write it -> Slack mrkdwn."""
    out = []
    for line in text.splitlines():
        line = re.sub(r"\[([^\]\n]+)\]\(<?(https?://[^)\s>]+)>?\)", lambda m: f"<{m.group(2)}|{m.group(1).replace('|', '¦')}>", line)
        line = re.sub(r"\*\*(.+?)\*\*", r"*\1*", line)
        line = re.sub(r"^#{1,6}\s+(.*)$", r"*\1*", line)
        out.append(line)
    return "\n".join(out)


def key_path(key: str) -> Path:
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,80}", key):
        raise SystemExit(f"bad key {key!r}: lowercase letters, digits, dot, dash, underscore")
    return ROOT / "state" / "slack" / f"{key}.json"


def channel_id(name: str) -> str:
    slack = json.loads((ROOT / "config" / "notifications.json").read_text())["slack"]
    if name in slack:
        return slack[name]["id"]
    if re.fullmatch(r"[CG][A-Z0-9]{6,}", name):
        return name
    raise SystemExit(f"unknown channel {name!r}: use one of {sorted(k for k in slack if not k.startswith('_'))}")


def post(token: str, channel: str, text: str, thread_ts: str | None = None, opener=urllib.request.urlopen) -> dict:
    body = {"channel": channel, "text": mrkdwn(text), "mrkdwn": True, "unfurl_links": False, "unfurl_media": False}
    if thread_ts:
        body["thread_ts"] = thread_ts
    req = urllib.request.Request("https://slack.com/api/chat.postMessage", data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=utf-8"})
    with opener(req, timeout=30) as r:
        got = json.loads(r.read().decode())
    if not got.get("ok"):
        raise SystemExit(f"Slack refused: {got.get('error')}")
    return got


def main() -> int:
    token = os.environ.get("SLACK_BOT_TOKEN", "").strip()
    if not token:
        raise SystemExit("SLACK_BOT_TOKEN secret is not set (see docs/scheduled_tasks_setup.md, Slack bot)")
    key, text = os.environ["KEY"].strip(), os.environ["TEXT"]
    path = key_path(key)
    if path.exists():
        print(f"already posted: {path.read_text().strip()}")
        return 0
    if not text.strip():
        raise SystemExit("empty message")
    ch = channel_id(os.environ["CHANNEL"].strip())
    got = post(token, ch, text, os.environ.get("THREAD_TS", "").strip() or None)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"key": key, "channel": ch, "ts": got["ts"],
                                "posted_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}) + "\n")
    print(f"posted {key} to {ch}: ts {got['ts']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

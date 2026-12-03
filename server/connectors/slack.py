"""Slack connector: posts a templated risk to the Leadership_Channel.
With no SLACK_BOT_TOKEN it runs in demo mode and returns the message without sending."""
import json
import urllib.request
from server import config


def score_label(s):
    return "Critical" if s >= 15 else "High" if s >= 9 else "Moderate" if s >= 5 else "Low"


def build_message(r, flagged_by="Risk Matrix Dashboard"):
    score = r["impact"] * r["probability"]
    label = score_label(score)
    emoji = {"Critical": ":rotating_light:", "High": ":warning:", "Moderate": ":large_yellow_circle:", "Low": ":large_green_circle:"}[label]
    fields = [
        ("Owner", r["owner"]), ("Due date", r["due"]),
        ("Impact / Probability", f'{r["impact"]} / {r["probability"]}  (score {score}, {label})'),
        ("Milestone impacted", r["milestone"]), ("Release impacted", r["release"]),
    ]
    blocks = [
        {"type": "header", "text": {"type": "plain_text", "text": f'{r["id"]} flagged to leadership'}},
        {"type": "section", "text": {"type": "mrkdwn", "text": f'{emoji} *{label} risk*\n{r["description"]}'}},
        {"type": "section", "fields": [{"type": "mrkdwn", "text": f"*{k}*\n{v or '—'}"} for k, v in fields]},
        {"type": "section", "text": {"type": "mrkdwn", "text": f'*Mitigating action*\n{r["mitigation"] or "_None recorded_"}'}},
        {"type": "context", "elements": [{"type": "mrkdwn", "text": f"Flagged via {flagged_by}"}]},
    ]
    return {"text": f'{label} risk {r["id"]}: {r["description"]}', "blocks": blocks}


def post(r):
    channel = config.get("SLACK_CHANNEL", "Leadership_Channel")
    msg = build_message(r)
    token = config.get("SLACK_BOT_TOKEN")
    if not token:
        return {"sent": False, "demo": True, "channel": channel, "message": msg}
    # Slack channel names are lowercase.
    payload = dict(msg, channel=channel.lower().lstrip("#"))
    req = urllib.request.Request(
        "https://slack.com/api/chat.postMessage", data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=utf-8"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        out = json.load(resp)
    if not out.get("ok"):
        raise RuntimeError(f'Slack error: {out.get("error")}')
    return {"sent": True, "demo": False, "channel": channel, "message": msg}

"""Finds today's topic.

1. Searches YouTube for Christian videos on the channel's themes and keeps those with 400k+ views
   (proof that people want the subject right now).
2. Gemini picks ONE Bible story for today that answers what those viewers are looking for, preached to "you",
   never a copy of someone's video and never a repeat of a story + lesson this channel already covered.
"""
from __future__ import annotations

import datetime as dt

from .gemini import ask

PROMPT = """You are the head of content for the Christian YouTube channel "{channel}".
Every morning the channel posts one warm, preaching-style devotional video (hand-drawn stick-figure illustrations,
big captions, one British narrator) that takes a story from the Bible and speaks it straight into the viewer's life,
to encourage them, teach them about God, and remind them that whatever they are going through, God is still in control.

Story pillars (keep the channel balanced across them):
{pillars}

How often each pillar was used in the last 14 videos: {pillar_counts}

Videos this channel already made (never repeat the same story with the same lesson; a story may come back only
with a clearly different lesson, and not within the last 20 videos):
{done}

Christian videos from OTHER channels that are doing very well (400k+ views, last {days} days). Use them only as
evidence of what believers are searching for and the pain they bring to God. Never copy a title, script or structure:
{popular}

Pick ONE topic for today's ~{minutes}-minute video. It must:
- be built on ONE real Bible story or passage (name the book and chapter), told faithfully to Scripture,
- answer a real need proven by the popular videos above (waiting, betrayal, fear, loss, money worries, loneliness,
  feeling forgotten, unanswered prayer, a broken family, needing a breakthrough...),
- speak to the viewer like a preacher speaking to one person ("you"), with hope at the end,
- stay away from denominational arguments, politics, prosperity-gospel promises and anything not in the Bible.

Return JSON:
{{"topic": "...", "story": "the Bible story, with book and chapter", "angle": "the single message the video preaches, 1-2 sentences",
  "pillar": "the pillar, short name", "working_title": "...", "audience_question": "what the hurting viewer is asking God",
  "inspired_by": ["video id", "..."], "why_now": "..."}}
"""

PILLAR_SHORT = ["Joseph", "David", "Job", "Daniel", "Moses", "Jesus", "Women of faith", "Psalms & promises"]


_PILLAR_WORDS = [("Joseph", ["joseph", "pit", "potiphar", "pharaoh"]),
                 ("David", ["david", "goliath", "saul", "giant"]),
                 ("Job", ["job"]),
                 ("Daniel", ["daniel", "lion", "furnace", "shadrach", "hebrew"]),
                 ("Moses", ["moses", "exodus", "red sea", "wilderness", "manna"]),
                 ("Women of faith", ["ruth", "esther", "hannah", "mary", "woman", "women", "naomi"]),
                 ("Jesus", ["jesus", "miracle", "parable", "prodigal", "storm", "lazarus", "peter"]),
                 ("Psalms & promises", ["psalm", "promise", "anxiety", "fear", "waiting", "timing", "trust"])]


def pillar_name(raw: str) -> str:
    """Gemini's pillar text -> one of the 7 fixed names (keeps playlists and balance counts clean)."""
    r = str(raw or "").strip()
    for p in PILLAR_SHORT:
        if r.lower() == p.lower():
            return p
    low = r.lower()
    for name, words in _PILLAR_WORDS:
        if any(w in low for w in words):
            return name
    return "Psalms & promises"


def gather(yt, cfg: dict, run_n: int) -> list[dict]:
    tc = cfg["topics"]
    qs = tc["queries"]
    k = int(tc.get("searches_per_run", 4))
    start = (run_n * k) % len(qs)
    picks = [qs[(start + i) % len(qs)] for i in range(k)]
    after = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=int(tc.get("lookback_days", 120)))
             ).strftime("%Y-%m-%dT%H:%M:%SZ")
    seen, out = set(), []
    for q in picks:
        try:
            for v in yt.search_popular(q, after, 50):
                if v["id"] not in seen:
                    seen.add(v["id"])
                    v["query"] = q
                    out.append(v)
        except Exception as e:
            print(f"[topics] search '{q}' failed: {str(e)[:160]}")
    lo, hi = int(tc.get("min_views", 400000) or 0), int(tc.get("max_views", 0) or 0)   # hi 0 = no upper limit
    ok = lambda n: n >= lo and (not hi or n <= hi)
    inside = [v for v in out if ok(v["views"])]
    print(f"[topics] {len(inside)} of {len(out)} videos have {lo:,}+{f' to {hi:,}' if hi else ''} views "
          f"({len(picks)} searches: {picks})")
    if len(inside) < 5:                      # too few in range: use the closest ones instead
        inside = sorted(out, key=lambda v: 0 if ok(v["views"]) else
                        (lo - v["views"] if v["views"] < lo else v["views"] - hi))[:20]
    inside.sort(key=lambda v: v["views"], reverse=True)
    return inside[:45]


def choose(cfg: dict, history: list[dict], popular: list[dict], model: str) -> dict:
    ch = cfg["channel"]
    recent = history[-14:]
    counts = {p: sum(1 for h in recent if h.get("pillar") == p) for p in PILLAR_SHORT}
    done = "\n".join(f'- {h.get("title", "")} ({h.get("topic", "")})' for h in history[-120:]) or "- nothing yet"
    pop = "\n".join(f'- id={v["id"]} | {v["views"]:,} views | "{v["title"]}" ({v["channel"]}, {v["published"]})'
                    for v in popular) or "- (search unavailable today: rely on what you know is in demand)"
    pillars = "\n".join(f"- {PILLAR_SHORT[i] if i < len(PILLAR_SHORT) else 'Other'}: {p}" for i, p in enumerate(ch["pillars"]))
    out = None
    for attempt in range(3):                       # Gemini can be busy or answer in the wrong shape: ask again
        out = ask(PROMPT.format(channel=ch["name"], pillars=pillars, pillar_counts=counts, done=done, popular=pop,
                            days=cfg["topics"].get("lookback_days", 365), minutes=cfg["schedule"]["minutes"]),
              model, temperature=1.0)
        if isinstance(out, list):                  # the 'lite' fallback model sometimes wraps the answer in a list
            out = next((x for x in out if isinstance(x, dict) and x.get("topic")), None)
        if isinstance(out, dict) and not out.get("topic"):       # ...or inside one extra key
            out = next((v for v in out.values() if isinstance(v, dict) and v.get("topic")), out)
        if isinstance(out, dict) and out.get("topic"):
            break
        print(f"[topics] no usable topic from Gemini (try {attempt + 1} of 3) - asking again")
    if not isinstance(out, dict) or not out.get("topic"):
        raise RuntimeError("Gemini did not choose a topic")
    out["pillar"] = pillar_name(out.get("pillar"))
    out["popular_examples"] = [{"title": v["title"], "views": v["views"], "id": v["id"]}
                               for v in popular if v["id"] in set(out.get("inspired_by") or [])][:5]
    print(f"[topics] today: {out['topic']} ({out.get('story', '')})  [{out.get('pillar')}]")
    return out

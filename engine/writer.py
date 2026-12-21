"""Writes the daily devotion: narration split into illustrated scenes, plus the Short, thumbnail and YouTube texts."""
from __future__ import annotations

import re

from .draw import SCENE_HELP, SCENES
from . import plain
from .gemini import ask

PROMPT = """You write the daily devotional video for the Christian YouTube channel "{channel}".
Style: one warm, wise narrator speaking to ONE person - like a pastor sitting across the table from
someone who is hurting. Simple hand-drawn stick-figure illustrations on cream paper, and ONE big caption on screen per
scene (a short line from what he is saying, with 1-3 key words underlined in red).

TODAY'S STORY: {story}
TOPIC: {topic}
THE MESSAGE: {angle}
WHAT THE VIEWER IS ASKING GOD: {question}
Popular videos that prove the need (inspiration only, never copy them): {examples}

Write a ~{minutes}-minute video: {words_lo}-{words_hi} words of narration in total, split into {scenes_lo}-{scenes_hi} scenes.

{structure}

{plain_rule}

RULES
- Speak to "you". Short sentences. Warm, hopeful, never harsh. American English spelling.
- Be faithful to the Bible: tell only what Scripture says; if you add how someone might have felt, say it as
  imagination ("I imagine...", "he must have felt..."). Never invent events, names, numbers or verses.
- Quote at most 4 short verses, only ones you are certain of, from the World English Bible (modern English,
  public domain), word for word, and say the reference ("Genesis 50, verse 20"). Right after each verse, say in one
  simple sentence what it means for the listener. If unsure of the exact wording, paraphrase in plain words and say
  "the Bible tells us". Never use King James / old English words (thee, thou, unto, behold).
- No denominational arguments, no politics, no prosperity promises ("God will make you rich"), no medical or money advice.
  Never say that a person's suffering is their fault.
- Original writing only. Never reuse another creator's title, phrasing or structure.
- Never say or imply the video was made with AI.
- Each scene: 1-3 sentences of narration (8-40 words).
- caption: a short line the viewer READS (3-12 words), usually the key sentence of that scene, word for word or tightened.
- underline: 1-3 consecutive words copied exactly from the caption (the key words), or "" for none.
- kind: the drawing for the scene, from this list ONLY. Pick the drawing that SHOWS what is being said - Bible
  drawings while telling the story, everyday drawings (worried_bed, walking, thinking...) when speaking about the
  viewer's life today. Use at least 14 different kinds; don't use the same kind twice in a row:
{kinds}
- params: usually {{}}. For "crossroads" give {{"labels": ["TWO", "WORDS"]}} (max 8 letters each).
  For "calendar" you may give {{"tired": true}}.
- move: true for about 1 in 4 scenes, where motion adds meaning (walking, the Red Sea crossing, the sun rising, waves).
- layout: "split" (drawing left, caption right) for most scenes; "top" (caption above the drawing) for about 1 in 6;
  "center" (big caption only, no drawing; kind = "") for 3-5 key moments (a verse, the main message, a line of the prayer).

ALSO WRITE
- title: max 65 characters, the kind a hurting believer would click: emotional, hopeful and honest
  (e.g. a question, "If you feel forgotten, watch this", "God is preparing you for..."). No ALL CAPS words except GOD.
- Never use emoji or the characters < and > anywhere (the font can't draw emoji; YouTube rejects < >).
- thumbnail: 2-5 huge words (different from the title), the word(s) to underline, and the best kind.
- short: a stand-alone 40-55 second vertical Short with the same message (95-125 words in 5-8 scenes), its own hook
  in the first sentence, ending with a line that makes people want the full video. Same scene fields (layout ignored).
  Its title: max 70 characters.
- youtube.description: 3 short paragraphs. Line 1 = a hook that repeats the main search phrase naturally (it shows in
  search). Then the Bible story and what the viewer will receive, then an invitation to share a prayer request.
  Include the main Bible reference. No links.
- youtube.hashtags: 3-5 hashtags people follow (e.g. #faith #biblestory #godisincontrol #jesus #prayer), strictly about this video.

- voice: the narrator for THIS video, one of: {voices}. Use the main voice (am_echo) unless another clearly
  suits this video better.

Return JSON:
{{"title": "...", "voice": "am_echo", "sections": [{{"heading": "...", "scenes": [{{"narration": "...", "caption": "...", "underline": "...",
   "kind": "...", "params": {{}}, "move": false, "layout": "split"}}]}}],
  "thumbnail": {{"text": "...", "underline": "...", "kind": "..."}},
  "short": {{"title": "...", "scenes": [{{"narration": "...", "caption": "...", "underline": "...", "kind": "...", "params": {{}}, "move": false}}]}},
  "youtube": {{"description": "...", "hashtags": ["#..."]}}}}
"""


RULES_VERSION = 2          # raise when the writing rules change: older saved drafts are written again

# OWNER RULE: two styles of video, alternating (main.plan_video picks one per day).
STYLE_STORY = """STYLE OF THIS VIDEO: BIBLE STORY (the story leads, connected to what people face today)
STRUCTURE
1. Hook (first 3-4 scenes, under 25 seconds): speak straight to the viewer's pain or question ("Maybe you're watching
   this and you feel forgotten..."). No "welcome to the channel", no "in this video". Promise what God wants them to see today.
2. Tell the Bible story vividly, step by step, faithful to Scripture (what happened, how it must have felt), in 4-6
   sections with short headings (these become YouTube chapters). Keep it easy to follow: one clear thread, remind the
   listener where we are in the story when a new part starts ("So Joseph is now in prison...").
3. After each part of the story, turn to the viewer: "And maybe that's where you are right now..." Show how the same
   God is working in their situation. Repeat the heart of the message: no matter what you are going through, God is
   still in control, and He has not forgotten you.
4. Once around the middle, invite viewers to type "Amen" or share a prayer request in the comments.
5. END BY PREACHING THROUGH THE STORY: bring the whole story together and preach its lesson boldly and lovingly into
   the viewer's life - what God did then, He can do now; call them to trust Him today. Finish with a one-sentence
   blessing over the viewer ("May the God of Joseph..."), then one gentle line inviting them to subscribe and come back
   tomorrow morning."""

STYLE_SERMON = """STYLE OF THIS VIDEO: PREACHING (the message leads; the story is only a short starting point)
The goal is to TOUCH THE VIEWER'S HEART: speak like a pastor who is talking straight to one person in the room,
with passion, tenderness and faith. Use "you" all the time.
STRUCTURE
1. Hook (first 3-4 scenes, under 25 seconds): a direct, personal word ("I don't know who needs to hear this today,
   but God has not forgotten you."). No "welcome to the channel", no "in this video".
2. Use today's Bible story only briefly - about 1-2 minutes in total, at the start - as the foundation of the message.
   Never a long retelling.
3. Then PREACH for most of the video, in 3-5 sections with short headings (these become YouTube chapters): one clear
   message, built step by step; speak to real situations people live (bills, sickness, loneliness, a broken family,
   fear, waiting, feeling far from God); short Scripture verses as anchors; repeat the key line like a preacher does;
   build in energy toward the end. Rhetorical questions, pauses ("Listen to me..."), declarations of faith.
4. Once around the middle, invite viewers to type "Amen" or share a prayer request in the comments.
5. END WITH A PERSONAL PRAYER (the last section, headed "Let Me Pray for You", about 2-3 minutes, 300-420 words of
   the total): the narrator says something like "Before you go, God has put it on my heart to pray for someone who is
   watching right now..." and then speaks to the viewers by need, one by one: "if you are dealing with sickness in your
   body...", "if you need deliverance...", "if your marriage or family is broken...", "if you are struggling with money
   and bills...", "if anxiety and fear keep you awake...", "if you are grieving someone you lost...", "if you are
   fighting an addiction...", "if you feel alone...", "if you have been waiting for a breakthrough..." (name 6-9 of
   these, the ones that fit today's message, in plain words). Then he prays over them out loud ("Father, right now I
   lift up the one who..."), warm and full of faith, trusting God's will and love - never promising a guaranteed
   outcome, never telling anyone to stop medical treatment. Include ONE gentle caring line for anyone in deep despair
   or danger: they are loved, and they should reach out to someone they trust today, or call or text 988 if they are
   in the US. End with "In Jesus' name, Amen." Use kneel_pray, dove_light, sunrise_hope, gods_hand, jesus_comforts or
   worship_cross drawings and 2-3 "center" scenes for key lines of the prayer. Then one gentle line inviting them to
   type "Amen" if they received this prayer, and to come back tomorrow morning."""


# The prayers the channel rotates through when a video ends with a prayer (main.plan_video picks one).
PRAYERS = [
    "a prayer for deliverance, for someone who feels trapped, bound or under attack",
    "a prayer for healing, for someone who is sick or watching a loved one suffer",
    "a prayer for someone who has lost all hope",
    "a prayer for peace, for someone overwhelmed by anxiety and fear",
    "a prayer for provision, for someone struggling with money and bills",
    "a prayer for a broken family and broken relationships",
    "a prayer for someone who is grieving a loss",
    "a prayer for a breakthrough, for someone who has been waiting a long time",
    "a prayer for protection over the viewer and their family",
    "a prayer for strength, for someone who is tired and wants to give up",
]


_EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D]")


def txt(v, limit: int | None = None) -> str:
    """Plain, safe text: no emoji (the font can't draw them), no < > (YouTube rejects them), no stray spaces."""
    t = _EMOJI.sub("", str(v or ""))
    t = re.sub(r"</?[A-Za-z][^<>]*>", "", t)              # stray HTML tags: drop them
    t = re.sub(r"\s*>\s*", " over ", t)                  # "Freedom > Money" -> "Freedom over Money"
    t = re.sub(r"\s*<\s*", " under ", t)
    t = re.sub(r"[\x00-\x08\x0b-\x1f]", "", t)
    t = re.sub(r"[ \t]+", " ", t).strip()
    return t[:limit].strip() if limit else t


def hashtag(h) -> str:
    """'#future of work' -> '#futureofwork' (YouTube hashtags can't hold spaces or symbols)."""
    core = re.sub(r"[^0-9A-Za-z]", "", str(h or ""))
    return "#" + core if core and not core.isdigit() else ""


def _params(kind: str, p) -> dict:
    p = p if isinstance(p, dict) else {}
    out = {}
    if kind == "crossroads":
        labels = p.get("labels")
        if isinstance(labels, str):
            labels = re.split(r"[,/|]+", labels)
        labels = [re.sub(r"[^A-Za-z0-9 $%-]", "", str(x)).strip().upper()[:8] for x in (labels or [])]
        labels = [x for x in labels if x][:2]
        out["labels"] = labels if len(labels) == 2 else ["NEW", "OLD"]
    if kind == "calendar":
        out["tired"] = bool(p.get("tired"))
    return out


def _clean_scene(s: dict, prev_kind: str | None, vertical: bool = False) -> dict:
    kind = str(s.get("kind") or "").strip().lower().replace(" ", "_").replace("-", "_")
    layout = str(s.get("layout") or "split").lower()
    if layout not in ("split", "top", "center"):
        layout = "split"
    if layout == "center" and not vertical:
        kind = ""
    elif kind not in SCENES:
        kind = "kneel_pray" if prev_kind != "kneel_pray" else "thinking"
    cap = txt(re.sub(r"\s+", " ", str(s.get("caption") or "")))
    narr = txt(re.sub(r"\s+", " ", str(s.get("narration") or "")))
    if not cap:
        cap = " ".join(narr.split()[:9])
    if len(cap.split()) > 14:
        cap = " ".join(cap.split()[:14])
    ul = txt(s.get("underline"))
    if ul and ul.lower() not in cap.lower():
        ul = ""
    params = _params(kind, s.get("params"))
    return {"narration": narr, "caption": cap, "underline": ul, "kind": kind, "params": params,
            "move": bool(s.get("move")), "layout": layout}


def normalise(script: dict) -> dict:
    prev = None
    secs = []
    for sec in script.get("sections") or []:
        scenes = []
        for s in sec.get("scenes") or []:
            if not isinstance(s, dict) or not str(s.get("narration") or "").strip():
                continue
            c = _clean_scene(s, prev)
            prev = c["kind"]
            scenes.append(c)
        if scenes:
            secs.append({"heading": txt(sec.get("heading"), 60) or "Part", "scenes": scenes})
    script["sections"] = secs
    sh = script.get("short") or {}
    sscenes, prev = [], None
    for s in sh.get("scenes") or []:
        if isinstance(s, dict) and str(s.get("narration") or "").strip():
            c = _clean_scene(s, prev, vertical=True)
            if not c["kind"]:
                c["kind"] = "sunrise_hope"
            prev = c["kind"]
            sscenes.append(c)
    script["short"] = {"title": txt(sh.get("title") or script.get("title", ""), 88), "scenes": sscenes}
    th = script.get("thumbnail") or {}
    tk = str(th.get("kind") or "").strip()
    script["thumbnail"] = {"text": txt(th.get("text") or script.get("title", ""), 40),
                           "underline": txt(th.get("underline")),
                           "kind": tk if tk in SCENES else "cross_on_hill"}
    yt = script.get("youtube") or {}
    script["youtube"] = {"description": txt(yt.get("description"), 3500),
                         "hashtags": [h for h in (hashtag(x) for x in (yt.get("hashtags") or [])) if h][:5],
                         "tags": []}          # OWNER RULE: the bot writes no tags (the owner set them in Studio)
    script["voice"] = txt(script.get("voice"), 20)
    script["title"] = txt(script.get("title"), 100) or "God Is Still in Control"
    return script


def scenes_count(script: dict) -> int:
    return sum(len(sec["scenes"]) for sec in script["sections"])


def words(script: dict) -> int:
    return sum(len(s["narration"].split()) for sec in script["sections"] for s in sec["scenes"])


def write(topic: dict, cfg: dict, model: str, plan: dict | None = None) -> dict:
    plan = plan or {}
    minutes = int(plan.get("minutes") or cfg["schedule"]["minutes"])
    structure = STYLE_SERMON if plan.get("style") == "sermon" else STYLE_STORY
    wpm = 132          # slower read (speed 0.90) plus longer pauses, so the video stays 10-15 minutes
    kinds = "\n".join(f"  - {k}: {v}" for k, v in SCENE_HELP.items())
    ex = "; ".join(f'"{e["title"]}" ({e["views"]:,} views)' for e in topic.get("popular_examples", [])) or "n/a"
    prompt = PROMPT.format(voices="; ".join(f"{k} = {v}" for k, v in (cfg.get("voices") or {cfg.get("voice", "am_echo"): "main"}).items()),
                           plain_rule=plain.RULE, channel=cfg["channel"]["name"], story=topic.get("story", ""), topic=topic["topic"],
                           angle=topic.get("angle", ""), question=topic.get("audience_question", ""), examples=ex,
                           minutes=minutes, words_lo=int(minutes * wpm * 1.0), words_hi=int(minutes * wpm * 1.12),
                           scenes_lo=int(minutes * 6), scenes_hi=int(minutes * 7.5), kinds=kinds,
                           structure=structure)
    recent = cfg.get("recent_kinds") or []
    if recent:                                     # OWNER RULE: different drawings from the last videos
        prompt += ("\nDRAWINGS USED IN THE LAST 2 VIDEOS - pick OTHER kinds whenever another one also shows what is "
                   "being said (only reuse one of these when nothing else fits): " + ", ".join(recent))
    best = None
    for attempt in range(3):
        out = ask(prompt, model, temperature=0.9)
        if isinstance(out, list):                  # the 'lite' fallback model sometimes wraps the answer in a list
            out = next((x for x in out if isinstance(x, dict) and x.get("sections")), None)
        if not isinstance(out, dict) or not out.get("sections"):
            continue
        sc = normalise(out)
        n = words(sc)
        print(f"[writer] draft {attempt + 1}: \"{sc['title']}\" - {n} words, "
              f"{sum(len(s['scenes']) for s in sc['sections'])} scenes, short {len(sc['short']['scenes'])} scenes")
        if scenes_count(sc) < 40:                      # too thin to be a real 10-15 minute video
            continue
        if best is None or abs(n - minutes * wpm) < abs(words(best) - minutes * wpm):
            best = sc
        if minutes * wpm * 0.88 <= n <= minutes * wpm * 1.3 and len(sc["short"]["scenes"]) >= 3:
            break
    if not best:
        raise RuntimeError("Gemini did not write a usable script (3 tries)")
    best["topic"] = topic
    best["plan"] = {"minutes": minutes, "style": plan.get("style", "story"), "ending": plan.get("ending", "preach"),
                    "prayer_for": plan.get("prayer_for", "")}
    best["rules_v"] = RULES_VERSION
    best["words"] = words(best)
    return best


def make_plain(script: dict, cfg: dict, model: str) -> None:
    """OWNER RULE (all channels): easy to understand - same quality, simpler words (see engine/plain.py).
    Rewrites only the lines that read too hard, before the voice is recorded. Never raises."""
    ch = cfg["channel"]["name"]
    scenes = [s for sec in script.get("sections", []) for s in sec.get("scenes", [])]
    plain.simplify(scenes, ask, model, ch, label="main video")
    short = script.get("short") if isinstance(script.get("short"), dict) else {}
    if short.get("scenes"):
        plain.simplify(short["scenes"], ask, model, ch, label="Short")
    yt = script.get("youtube") if isinstance(script.get("youtube"), dict) else {}
    if yt.get("description"):
        yt["description"] = plain.simplify_text(yt["description"], ask, model, ch, label="description")
    script["words"] = words(script)

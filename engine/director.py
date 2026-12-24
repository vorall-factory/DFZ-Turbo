"""Gives every picture its moment, and repairs what is wrong or missing, so a small mistake never stops a video (the views are in studio/stage.js)."""
from __future__ import annotations

import re

from .show import path

_read = lambda f: open(path("studio", f), encoding="utf-8").read()
_stage, _folk = _read("stage.js"), _read("folk.js")
VIEWS = tuple(dict.fromkeys(re.findall(r"(\w+): \{ (?:from:|mood:)", _stage.split("const VIEW = {")[1].split("export const VIEWS")[0])))
THINGS = tuple(re.findall(r"^  (\w+)\(g\) \{", _read("props.js"), re.M)) + ("car",)
DOES = tuple(dict.fromkeys(re.findall(r"(\w+): \((?:t)?\) =>", _folk.split("export const DO = {")[1].split("\n};")[0])))
FACES = tuple(re.findall(r"(\w+): \{ e:", _folk.split("export const FACE = {")[1].split("\n};")[0]))
CAST = tuple(re.findall(r"^  (\w+): \{ skin", _folk, re.M))
PLACES = ("street", "square", "home", "school")
FX = ("grow", "shrink", "shake", "pop", "boom", "freeze", "zap", "flip")
TIMES = ("day", "sunset", "night", "morning")
FEELS = ("fun", "calm", "night", "sad", "scary", "rush", "hush", "big")
MOVES = ("still", "bounce", "float", "spin", "shake", "dance", "fall", "walk", "chase", "pop")
THING_FACES = ("calm", "happy", "star", "flat", "huge", "dizzy", "evil", "dot", "shut")
NEEDS = ("thing", "huge", "many")
MORE = {"street": "close", "close": "street", "power": "close", "float": "crowd", "up": "close", "crowd": "close", "run": "crowd", "thing": "street", "huge": "crowd", "many": "close", "empty": "crowd", "sky": "close", "roof": "close", "door": "close",
        "sleep": "close", "tiny": "tiny", "sign": "close", "car": "close", "poster": "close"}


def pick(x, allowed, other=""):
    x = re.sub(r"[^\w]", "", str(x or "").strip().lower())
    return x if x in allowed else other


def _who(asked, cast: dict) -> list[str]:
    out = []
    for q in asked if isinstance(asked, list) else [asked] if asked else []:
        name, does, face = (str(q).lower().split(":") + ["", ""])[:3]
        name = re.sub(r"[^a-z0-9]", "", name)
        if name in cast or name in CAST or re.fullmatch(r"x\d+", name):
            out.append(":".join([name, pick(does, DOES, "stand")] + ([pick(face, FACES)] if pick(face, FACES) else [])))
    return out[:4]


def shot(asked: dict, story: dict, line: int) -> dict:
    s: dict = {"on": line, "view": pick(asked.get("view"), VIEWS, "street"), "who": _who(asked.get("who"), story["cast"])}
    s["place"] = pick(asked.get("place"), PLACES, "street")
    if s["view"] in ("sky", "roof", "door"):                     # these are only on the street
        s["place"] = "street"
    if s["view"] == "car" and s["place"] in ("home", "school"):
        s["view"] = "street"
    if s["view"] == "sleep":
        s["place"] = "home"
    if s["view"] == "power" and not any(w.split(":")[1] in ("power", "powers") for w in s["who"]):
        s["who"] = ["kenny:power:cool"] + [w for w in s["who"] if not w.startswith("kenny")][:3]
    if s["view"] == "sign" and not asked.get("sign"):
        s["view"] = "street"
    if not s["who"] and s["view"] not in ("empty", "huge", "many", "thing", "crowd", "run", "float") and not (s["view"] == "poster" and asked.get("thing")):
        s["who"] = ["kenny:stand"]
    if thing := pick(asked.get("thing"), THINGS, story.get("thing", "") if s["view"] in NEEDS else ""):
        s["thing"] = thing
    elif s["view"] in NEEDS:
        s["view"] = "street"
    for key, allowed in (("fx", FX), ("time", TIMES), ("feel", FEELS), ("tmove", MOVES), ("tface", THING_FACES), ("do", DOES), ("face", FACES)):
        if q := pick(asked.get(key), allowed):
            s[key] = q
    for key in ("size", "tsize", "count", *story["cast"], *CAST):
        if isinstance(asked.get(key), (int, float)) and asked[key] > 0:
            s[key] = min(asked[key], 60)
    for key in ("sign", "sfx", "say", "grows", "word"):
        if asked.get(key):
            s[key] = str(asked[key])
    return s


def weirdest(story: dict) -> dict:
    """OWNER RULE: the thumbnail is the weirdest character on the screen: a thing with a face before any normal person."""
    shots = [q for l in story.get("lines") or [] for q in l.get("shots") or [] if isinstance(q, dict)]
    faces = [q for q in shots if q.get("thing") in THINGS and q.get("tface")]
    if faces:
        best = max({q["thing"] for q in faces}, key=lambda n: sum((q["thing"] == n) * (3 if q["view"] == "huge" else 1) for q in faces))
        return {"view": "poster", "thing": best, "tface": next((q["tface"] for q in faces if q["thing"] == best and q["tface"] in ("huge", "dizzy", "evil", "star")), "dizzy")}
    return {"view": "poster", "who": ["santa:hands:dizzy" if any("santa" in str(q.get("who")) for q in shots) else "frank:hands:dizzy"]}


def build(story: dict, lines: list[dict]) -> dict:
    """The film: one picture after another. lines = the recorded voice with its times."""
    story = story | {"cast": story.get("cast") or {}}
    shots: list[dict] = []
    time, place = story.get("time", "day"), pick(story.get("place"), PLACES, "street")
    for i, l in enumerate(lines):
        asked = [a for a in story["lines"][i].get("shots") or [] if isinstance(a, dict)] or [{}]
        end = lines[i + 1]["start"] if i + 1 < len(lines) else l["end"] + 2.6
        length = end - l["start"]
        for a in asked:                                            # the place stays until it changes
            place = a["place"] = pick(a.get("place"), PLACES, place)
        some = [shot(a, story, i) for a in asked[:max(1, int(length / .8))]]
        if len(some) == 1 and length > 3.9 and not some[0].get("fx") and i + 1 < len(lines):
            some.append({**{k: v for k, v in some[0].items() if k in ("who", "thing", "time", "place", "tface")}, "view": MORE[some[0]["view"]], "on": i})
        at, words = l["start"], [(re.sub(r"[^a-z0-9']", "", w.lower()), t) for w, t in l["words"]]
        for k, s in enumerate(some):
            word = re.sub(r"[^a-z0-9']", "", s.pop("word", "").lower())
            if k:
                left = len(some) - k
                even = at + (end - at) / (left + 1)
                when = next((t - .06 for w, t in words if w == word and t > at + .5), even)
                at = min(max(when, at + .55), end - .5 * left)
                s["at"] = round(at - l["start"], 3)
            time = s.setdefault("time", time)
            shots.append(s)
    return {"cast": story["cast"], "seed": story.get("n", 1), "shots": shots}

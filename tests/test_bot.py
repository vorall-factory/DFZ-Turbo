"""The whole bot, with pretend Drive, YouTube, GitHub and Gemini: it plans, never posts twice and survives failures."""
import datetime as dt
import json

import pytest

import re

from engine import bot, director, season, stories, writer
from engine.show import CONFIG, out

REAL = writer.write
FILES, STARTED, POSTED, MAIL = {}, [], [], []


class Drive:
    def ensure_folder(self, name, parent): return name
    def list_files(self, f): return [{"name": n, "id": n} for n in FILES]
    def download(self, i, p): open(p, "w").close()
    def read_json(self, f, n, d): return json.loads(FILES[n]) if n in FILES else d
    def write_json(self, f, n, o): FILES[n] = json.dumps(o)
    def upload_file(self, f, p, n, m): FILES[n] = '"file"'
    def delete(self, i): FILES.pop(i)


class YouTube:
    full = False
    def __init__(self, env): pass
    def video_at(self, when, minutes=5): return next((v for v in POSTED if v["at"] == when), None)
    def upload(self, file, meta, when, **k):
        if YouTube.full:
            raise bot.google_io.NoRoom("full")
        POSTED.append({"id": f"v{len(POSTED)}", "title": meta["title"], "at": dt.datetime.fromisoformat(when.replace("Z", "+00:00"))})
        return POSTED[-1]["id"]
    def thumbnail(self, v, f): return True
    def move(self, vid, when): pass


@pytest.fixture(autouse=True)
def pretend(monkeypatch):
    for x in (FILES, STARTED, POSTED, MAIL):
        x.clear()
    YouTube.full = False
    monkeypatch.setitem(CONFIG, "posting", CONFIG["posting"] | {"active": True, "from": dt.date(2026, 12, 25)})
    monkeypatch.setitem(CONFIG, "short", CONFIG["short"] | {"a_day": 10})        # these tests try the machine with a full day of ten
    monkeypatch.setitem(CONFIG, "post_times", CONFIG["post_times"] | {"short": ["07:00", "11:30", "13:00", "15:00", "16:00", "17:00", "18:00", "19:00", "20:00", "21:00"]})
    monkeypatch.setattr(bot.guard, "SHORTS", 10)
    monkeypatch.setattr(bot.guard, "TIMES", CONFIG["post_times"]["short"])
    monkeypatch.setattr(bot, "now", lambda: dt.datetime(2026, 12, 24, 20, 0, tzinfo=bot.NY))
    monkeypatch.setattr(bot.google_io, "Drive", Drive)
    monkeypatch.setattr(bot.google_io, "YouTube", YouTube)
    monkeypatch.setattr(bot.google_io, "send_email", lambda *a: MAIL.append(a))
    monkeypatch.setattr(bot, "working", lambda: [])
    monkeypatch.setattr(bot, "github", lambda m, w, b=None: STARTED.append((b["inputs"]["day"], int(b["inputs"]["place"]))) or {})
    monkeypatch.setattr(bot.review, "problems", lambda *a: [])
    calls = []
    monkeypatch.setattr(writer, "write", lambda seconds, done, seed, now: calls.append((seed, seconds)) or {"title": f"Its Own {seed} 😱", "idea": "x", "lines": [], "seconds": seconds})
    return calls


def finished(day, place):
    bot.fetch(day, place)
    json.dump([{"end": 92.0}], open(out(f"{day}_{place}_lines.json"), "w"))
    return bot.finish(day, place)


def test_a_day_is_written_one_story_each(pretend):
    bot.plan()
    assert STARTED == [("261225", p) for p in (1, 2, 3)], "3 at a time"
    told = json.loads(FILES["told.json"])
    assert len({t["title"] for t in told}) == 10 and 1 in [t["story"] for t in told]
    for t in told:                                          # a story that is already written goes where its length fits
        one = json.loads(FILES[f"story_261225_{t['place']:02d}.json"])
        assert one["seconds"] == bot.short_lengths(dt.date(2026, 12, 25))[t["place"] - 1]
    before = len(pretend)
    bot.plan()
    assert len(pretend) == before, "nothing is written twice"


def test_nothing_happens_while_posting_is_off(monkeypatch):
    monkeypatch.setitem(CONFIG, "posting", CONFIG["posting"] | {"active": False})
    bot.plan()
    assert not STARTED and not FILES


def test_posts_once_and_on_time():
    bot.plan()
    finished("261225", 5)
    finished("261225", 5)
    assert len(POSTED) == 1 and POSTED[0]["at"].astimezone(bot.NY) == dt.datetime(2026, 12, 25, 16, 0, tzinfo=bot.NY)
    assert POSTED[0]["title"] == json.loads(FILES["story_261225_05.json"])["title"]


def test_youtube_is_full_and_the_video_waits():
    bot.plan()
    YouTube.full = True
    finished("261225", 5)
    assert "waiting_261225_05.mp4" in FILES and "done_261225_05.json" not in FILES
    YouTube.full = False
    FILES.pop("full.json")
    bot.plan()
    assert "done_261225_05.json" in FILES and len(POSTED) == 1


def test_gemini_is_out_of_room(monkeypatch):
    def no(*a, **k): raise RuntimeError("Gemini did not answer")
    monkeypatch.setattr(writer, "write", no)
    monkeypatch.setattr(stories, "next_one", lambda used, seconds, season="": 0)
    assert bot.plan() == 0 and not STARTED, "it stops quietly and the next run tries again"


def test_owner_hears_when_it_is_late(monkeypatch):
    monkeypatch.setattr(bot, "now", lambda: dt.datetime(2026, 12, 25, 14, 0, tzinfo=bot.NY))
    bot.watch()
    bot.watch()
    assert len(MAIL) == 1


def test_every_written_story_fits_the_studio():
    flat = lambda x: re.sub(r"[^a-z0-9']", "", x.lower())
    for s in stories.STORIES:
        assert s["seconds"] in (95, 170) and s["title"] and s["idea"] and s["thumb"], s["file"]
        assert s["lines"][0]["say"].startswith("In this world,") and "kenny" in " ".join(l["say"] for l in s["lines"]).lower(), s["file"]
        for l in s["lines"]:
            assert 1 <= len(l["shots"]) <= 2
            for q in l["shots"]:
                assert q["view"] in director.VIEWS and q.get("thing", "duck") in director.THINGS, (s["file"], q)
                for w in q.get("who", []):
                    name, does, face = (w.split(":") + ["stand", "calm"][len(w.split(":")) - 1:])[:3]
                    assert (name in director.CAST or name in s["cast"] or name[0] == "x") and does in director.DOES and face in director.FACES, (s["file"], w)
                for key, allowed in (("fx", director.FX), ("time", director.TIMES), ("feel", director.FEELS), ("tmove", director.MOVES), ("tface", director.THING_FACES), ("place", director.PLACES)):
                    assert key not in q or q[key] in allowed, (s["file"], key, q[key])
                assert "word" not in q or flat(q["word"]) in [flat(w) for w in l["say"].split()], (s["file"], q["word"])


def test_bad_pictures_are_repaired():
    """Whatever Gemini writes, every picture is one the studio can draw."""
    said = [{"say": f"Line {i} is said here now.", "shots": q} for i, q in enumerate([
        [{"view": "street", "who": ["nobody:fly"]}], [{"view": "dragon"}, {"view": "huge"}], [], [{"view": "up", "who": ["maya:point"]}], "x", [{"view": "thing", "thing": "spaceship", "who": "mayor:hold", "time": "night"}], [{"view": "close"}]])]
    lines = [{"start": i * 4.0, "end": i * 4 + 3.0, "words": [["Line", i * 4.0], ["here", i * 4 + 2.0]]} for i in range(len(said))]
    film = director.build({"title": "x", "cast": {}, "lines": said}, lines)
    for a, b in zip(film["shots"], film["shots"][1:]):
        assert a["on"] * 4 + a.get("at", 0) < b["on"] * 4 + b.get("at", 0)
    for s in film["shots"]:
        assert s["view"] in director.VIEWS and all(w.split(":")[0] in director.CAST and w.split(":")[1] in director.DOES for w in s["who"])
        assert s["view"] not in director.NEEDS or s["thing"] in director.THINGS
    assert film["shots"][-1]["time"] == "night"


def test_the_words_are_checked():
    good = ["In this world, nobody whispers."] + [f"Kenny walks past house number {i}." for i in range(40)]
    assert not writer.problems(good, writer.count(good))
    assert writer.problems(["Once upon a time."], 300) and writer.problems(good + ["The gun is here."], 240)
    assert writer.title('"The Big. Quiet" thing') == "The Big Quiet thing 🏙️"


def test_its_own_story_from_start_to_end(monkeypatch):
    said = ["In this world, nobody whispers."] + [f"Kenny walks past house number {i}." for i in range(48)]
    monkeypatch.setattr(writer.gemini, "ask", lambda prompt, *a, **k: {"shots": ["street maya:talk ; close kenny:cry:sob word=house"] * 49, "thumb": "maya:up:scream"} if "THE STUDIO CAN SHOW" in prompt else {"title": "A Rule 🎄", "idea": "x", "lines": said})
    monkeypatch.setattr(writer.gemini, "last_was_lite", lambda: False)
    one = REAL(95, [], 5, season.of(dt.date(2026, 12, 25)))
    assert one["title"] == "A Rule 🎄" and one["thumb"]["who"] == ["maya:up:scream"] and one["lines"][3]["shots"][1]["word"] == "house"


def test_the_stories_follow_the_holidays():
    """OWNER RULE: the big holidays, never the season. Between them: regular days."""
    of = lambda *d: season.of(dt.date(*d))
    want = {(2026, 12, 25): "Christmas", (2026, 12, 26): "New Year", (2027, 1, 3): "New Year", (2027, 1, 4): season.REGULAR, (2027, 2, 14): "Valentine's Day", (2027, 2, 20): season.REGULAR, (2027, 3, 28): "Easter",
            (2027, 5, 9): season.REGULAR, (2027, 7, 4): "the Fourth of July", (2027, 8, 20): season.REGULAR, (2027, 10, 31): "Halloween", (2027, 11, 1): season.REGULAR, (2027, 11, 25): "Thanksgiving", (2027, 11, 26): season.REGULAR}
    assert {d: of(*d)["name"] for d in want} == want
    assert [of(2027, m, 20)["look"] for m in (2, 4, 7, 9)] == ["winter", "spring", "summer", "fall"], "the season is only the scene"
    regular = of(2027, 2, 20)
    assert season.fresh(regular, 1)["about"] != season.fresh(regular, 2)["about"] and season.fresh(of(2027, 7, 4), 1) == of(2027, 7, 4)
    assert any("Halloween" in b or "halloween" in b for b in writer.problems(["In this world, it is Halloween. Kenny."], 6, regular))
    for i in range(800):
        assert season.of(dt.date(2026, 12, 1) + dt.timedelta(days=i))["look"] in season.LOOKS
    names = {season.of(dt.date(2027, 1, 1) + dt.timedelta(days=i))["name"] for i in range(365)}
    assert all(s.get("season", "Christmas") in names for s in stories.STORIES)
    assert stories.next_one([], 95, "Christmas") and not stories.next_one([], 95, "summer")
    bot.plan()
    assert json.loads(FILES["story_261225_01.json"])["look"] == "christmas"


def test_drive_stays_small_and_nothing_is_forgotten():
    FILES["thumb_261201_01.jpg"] = FILES["thumb_261225_01.jpg"] = FILES["waiting_261224_09.mp4"] = '"file"'
    FILES["story_261224_09.json"] = json.dumps({"title": "Late One 😱", "idea": "x", "made": "waiting_261224_09.mp4", "waiting": True, "lasts": 95, "fixed": True})
    bot.tidy(bot.Memory())
    assert "thumb_261201_01.jpg" not in FILES and "thumb_261225_01.jpg" in FILES
    assert [p["title"] for p in POSTED] == ["Late One 😱"] and "waiting_261224_09.mp4" not in FILES and "done_261224_09.json" in FILES
    bot.tidy(bot.Memory())
    assert len(POSTED) == 1


def test_a_long_story_gets_its_full_length(monkeypatch):
    """The light writer always stops too early (or never stops): the words still fit the video."""
    for each in (4, 40):
        n = [0]
        def ask(prompt, *a, **k):
            if '"steps"' in prompt:
                return {"title": "x", "idea": "x", "steps": [f"step {i}" for i in range(16)]}
            n[0] += 1
            return {"lines": [f"Call {n[0]} says line {i} and some more little words here." for i in range(each)]}
        monkeypatch.setattr(writer, "_ask", ask)
        monkeypatch.setattr(writer, "examples", lambda *a: "")
        words = writer.count(writer.in_steps(170, [], 1, 540, {"name": "x", "about": "y"})["lines"])
        assert (400 if each == 4 else 460) < words < 640, (each, words)


def test_christmas_is_over_on_december_26(monkeypatch):
    """OWNER RULE: Dec 25 is the last day of Christmas. Then New Year."""
    said = ["In this world, nobody whispers."] + [f"Kenny walks past house number {i}." for i in range(48)]
    now_ = season.of(dt.date(2026, 12, 26))
    assert now_["name"] == "New Year" and now_["look"] == "winter"
    goal = writer.count(said + ["Santa is here."])
    assert any("not that holiday" in b for b in writer.problems(said + ["Santa is here."], goal, now_)) and not writer.problems(said + ["Santa is here."], goal, season.of(dt.date(2026, 12, 25)))
    assert not writer.problems(said + ["He does it himself."], goal, now_)
    monkeypatch.setattr(writer.gemini, "ask", lambda prompt, *a, **k: {"shots": ["street santa:talk elf:cry ; thing kenny:cry thing=reindeer"] * 49, "thumb": "santa:hands:dizzy"} if "THE STUDIO CAN SHOW" in prompt else {"title": "A Rule 🎆", "idea": "x", "lines": said})
    monkeypatch.setattr(writer.gemini, "last_was_lite", lambda: False)
    one = json.dumps(REAL(95, [], 5, now_))
    assert not re.search("santa|reindeer|elf", one)
    FILES["story_261225_01.json"] = json.dumps({"title": "Old", "season": "summer", "seconds": 95})
    bot.plan()
    assert json.loads(FILES["story_261225_01.json"])["season"] == "Christmas", "a story of another season that is not made yet is written again"


def test_a_title_never_stops_in_the_middle():
    assert writer.title("Kenny Made the Countdown Stop at Midnight ⏰") == "Kenny Made the Countdown Stop at Midnight ⏰"
    assert writer.title("Kenny Made the Whole Countdown Stop at Midnight ⏰") == "Kenny Made the Whole Countdown Stop ⏰"
    assert writer.title("What Is It For ⏰") == "What Is It ⏰" and writer.title("The Gravity Is Off ⏰") == "The Gravity Is Off ⏰"


def test_the_thumbnail_is_about_its_story():
    """OWNER RULE: Kenny and the crazy one of this story, never the same for all."""
    a = lambda title, **k: director.cover({"title": title, "season": "Christmas", "n": 1000, "lines": [], **k})
    assert a("Kenny Made the Elves Too Big 🧝")["who"][1].startswith("elf") and a("Kenny Made the Reindeer Too Big 🦌")["thing"] == "reindeer"
    assert a("Kenny Made the Turkey Float Away 🦃")["lay"] == 1 and a("Kenny Made the Countdown Stop ⏰", season="New Year")["thing"] == "clock"
    assert "santa" not in json.dumps(a("Santa Is Back", season="New Year"))
    assert len({json.dumps(a("Clock", n=1000 + i)) for i in range(8)}) >= 5
    for s in stories.STORIES:
        c = director.cover(s)
        assert c["who"][0].startswith("kenny") and (c.get("thing") in director.THINGS or c["who"][1].split(":")[0] in director.CAST)


def test_three_a_day(pretend, monkeypatch):
    """OWNER RULE (Dec 26, 2026): 3 Shorts a day, and nothing more is written, made or planned."""
    monkeypatch.setitem(CONFIG, "short", CONFIG["short"] | {"a_day": 3})
    monkeypatch.setitem(CONFIG, "post_times", CONFIG["post_times"] | {"short": ["07:00", "13:00", "18:00"]})
    monkeypatch.setattr(bot.guard, "SHORTS", 3)
    monkeypatch.setattr(bot.guard, "TIMES", ["07:00", "13:00", "18:00"])
    for _ in range(3):
        bot.plan()
    day = "261225"
    assert {n for n in FILES if n.startswith("story_" + day)} == {f"story_{day}_{p:02d}.json" for p in (1, 2, 3)}
    assert all(p <= 3 for _, p in STARTED) and len(POSTED) <= 3
    assert [f"{s[2]:%H:%M}" for s in bot.slots(dt.datetime(2026, 12, 27, tzinfo=bot.NY), dt.datetime(2026, 12, 27, 23, 59, tzinfo=bot.NY))] == ["07:00", "13:00", "18:00"]

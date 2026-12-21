"""Devotions Zone engine (DFZ-Turbo): one run = today's devotion found, written, drawn, voiced and scheduled.

python -m engine.main                        # normal run: makes the video for the next open slot
python -m engine.main --dry-run --seconds 60 # test: render the first 60 s + the Short, no upload (files in out/)
python -m engine.main --publish-now          # schedule ~20 min after upload instead of the next slot
python -m engine.main --check                # check every login
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import tempfile
import time
import traceback
from zoneinfo import ZoneInfo

import yaml

from . import google_io, topics, video, writer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
YT_SECRET = "YT_REFRESH_TOKEN"
CATEGORY = "27"          # Education



# OWNER RULE (all channels): a new video EVERY DAY, 7 days a week, at 5:00 AM New York time.
# Enforced here every time the settings are loaded, so an edited, missing or blank setting
# can never change the posting days or time.
OWNER_DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
OWNER_TIME = "05:00"
OWNER_TZ = "America/New_York"


def load_cfg() -> dict:
    cfg = yaml.safe_load(open(os.path.join(ROOT, "config.yaml")))
    s = cfg.setdefault("schedule", {})
    if (s.get("days"), s.get("publish_time"), s.get("timezone")) != (OWNER_DAYS, OWNER_TIME, OWNER_TZ):
        print("[schedule] config.yaml differs from the owner rule - using every day at 5:00 AM New York")
    s.update(days=list(OWNER_DAYS), publish_time=OWNER_TIME, timezone=OWNER_TZ)
    return cfg


def next_slot(cfg: dict, taken: set[str], now: dt.datetime) -> dt.datetime:
    s = cfg["schedule"]
    tz = ZoneInfo(s["timezone"])
    hh, mm = map(int, s["publish_time"].split(":"))
    earliest = now.astimezone(tz) + dt.timedelta(hours=s.get("min_review_hours", 0.5)) + dt.timedelta(minutes=60)
    day = earliest.date()
    for _ in range(21):
        if DAYS[day.weekday()] in s["days"]:
            t = dt.datetime(day.year, day.month, day.day, hh, mm, tzinfo=tz)
            if t >= earliest and t.date().isoformat() not in taken:
                return t
        day += dt.timedelta(days=1)
    raise RuntimeError("no publish slot found")


def plan_video(cfg: dict, history: list[dict], day: str) -> dict:
    """OWNER RULES: each video is 10-15 minutes (varies day to day), and the channel mixes two styles, MORE preaching
    (2 preaching videos, then 1 story video):
    "story"  - the Bible story leads and is connected to what people face today; ends preaching + a blessing.
    "sermon" - preaching leads, the story is only a short starting point; ends with a personal prayer over the
               viewers by need (healing, deliverance, family, money, fear, grief...).
    Same day -> same plan (retries match)."""
    import random
    s = cfg["schedule"]
    lo, hi = int(s.get("minutes_min", 10)), int(s.get("minutes_max", 15))
    lo, hi = max(10, min(lo, 15)), max(10, min(max(hi, lo), 15))
    rng = random.Random(day)
    minutes = rng.randint(lo, hi)
    styles = [h.get("style") or ("sermon" if h.get("ending") == "prayer" else "story")
              for h in history if h.get("style") or h.get("ending")]
    # OWNER RULE: more preaching videos - 2 preaching videos, then 1 Bible-story video (never 3 preaching in a row)
    style = "story" if styles[-2:] == ["sermon", "sermon"] else "sermon"
    print(f"[plan] {minutes} min, style: {style}")
    return {"minutes": minutes, "style": style, "ending": "prayer" if style == "sermon" else "preach"}


def pick_voice(cfg: dict, wanted, history: list) -> str:
    """OWNER RULE (all channels except Nurse Marie Pierre): am_echo is the main narrator here (Devotions Zone); Gemini may choose am_liam
    or af_heart when that voice clearly suits the video better. Never 3 videos in a row without the main voice."""
    # OWNER RULE (Devotions Zone, Dec 21 2026): am_echo only - every video, no switching.
    return "am_echo"
    pool = cfg.get("voices") or {}
    main_v = cfg.get("voice", "am_echo")
    if not wanted or wanted not in pool or wanted == main_v:
        return main_v
    last = [h.get("voice", main_v) for h in history[-2:]]
    if len(last) == 2 and all(v != main_v for v in last):
        return main_v
    return wanted


def description(script: dict, cfg: dict, built: dict) -> str:
    yt = script["youtube"]
    parts = [yt["description"].strip()]
    if len(built.get("chapters", [])) >= 3:
        parts.append("Chapters\n" + "\n".join(f"{video.fmt_time(t)} {h}" for t, h in built["chapters"]))
    parts.append("🙏 A new devotion every morning. Subscribe and start each day with God.\n"
                 "💬 Leave your prayer request in the comments. We are praying with you.")
    tags = [h for h in yt["hashtags"] if h.lower() != cfg["channel"]["hashtag"].lower()][:4] + [cfg["channel"]["hashtag"]]
    parts.append(" ".join(tags))
    text = "\n\n".join(p for p in parts if p).replace("<", "").replace(">", "")
    if len(text) > 4900:                       # keep the hashtags line: trim the AI's paragraphs instead
        text = text[: 4900 - len(parts[-1]) - 2].rsplit("\n", 1)[0] + "\n\n" + parts[-1]
    return text


def yt_tags(cfg: dict) -> list[str]:
    """OWNER RULE: the bot writes no tags. Only the owner's own list in config.yaml (channel.tags) is sent, if any."""
    out = []
    for t in cfg.get("channel", {}).get("tags") or []:
        t = str(t).replace("<", "").replace(">", "").replace("#", "").replace(",", " ").strip()
        if t and t.lower() not in {x.lower() for x in out}:
            out.append(t)
    return out


def check(cfg: dict, model: str) -> int:
    """Tests every connection for real and says exactly what to fix."""
    results = []

    def step(name, fn):
        try:
            msg = fn()
            results.append((True, name, msg))
            print(f"[check] OK    {name}: {msg}")
        except Exception as e:
            results.append((False, name, str(e)[:300]))
            print(f"[check] FAIL  {name}: {str(e)[:300]}")

    for env in ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET", "DRIVE_REFRESH_TOKEN", YT_SECRET, "GEMINI_API_KEY"):
        v = os.environ.get(env, "").strip()
        print(f"[check] secret {env}: {'set, length ' + str(len(v)) if v else 'MISSING'}")

    def yt():
        ch = google_io.YouTube(YT_SECRET).channel()["snippet"]["title"]
        if ch.strip().lower() != cfg["channel"]["name"].lower():
            raise RuntimeError(f"the token opens the channel '{ch}', not '{cfg['channel']['name']}'. "
                               "Make YT_REFRESH_TOKEN again with Devotions Zone selected.")
        return f"channel '{ch}'"

    def yt_search():
        yt_ = google_io.YouTube(YT_SECRET)
        after = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=60)).strftime("%Y-%m-%dT%H:%M:%SZ")
        vids = yt_.search_popular("story of joseph bible", after, 5)
        return f"topic search works ({len(vids)} videos, top one {vids[0]['views']:,} views)" if vids else "search works (no results)"

    def drive():
        d = google_io.Drive()
        folder = d.ensure_folder(cfg["drive_folder"], "root")
        d.write_json(folder, "connection_check.json", {"checked": dt.datetime.now(dt.timezone.utc).isoformat()})
        return f"folder '{cfg['drive_folder']}' ready in My Drive and writable"

    def gemini():
        from .gemini import ask
        out = ask('Reply with JSON {"ok": true}', model, temperature=0)
        if not (isinstance(out, dict) and out.get("ok")):
            raise RuntimeError("no answer from Gemini (check GEMINI_API_KEY)")
        return "answering"

    step("YouTube login", yt)
    step("YouTube topic search", yt_search)
    step("Google Drive", drive)

    def playlist():
        d = google_io.Drive()
        folder = d.ensure_folder(cfg["drive_folder"], "root")
        state = d.read_json(folder, "state.json", {"history": []})
        olds = [v for k, v in state.items() if k.startswith("playlist::")] + ([state["playlist"]] if state.get("playlist") else [])
        pl, leftover = google_io.YouTube(YT_SECRET).channel_playlist(olds)
        for k in [k for k in state if k.startswith("playlist::")]:
            state.pop(k)
        state["playlist"] = pl
        d.write_json(folder, "state.json", state)
        return f"playlist named after the channel ready" + (f" (older ones still there: {leftover})" if leftover else "")

    step("Channel playlist", playlist)
    step("Gemini", gemini)
    ok = all(r[0] for r in results)

    def email():
        rows = "".join(f"<li>{'✅' if g else '❌'} <b>{n}</b>: {m}</li>" for g, n, m in results)
        google_io.send_email(cfg["alert_email"], "Devotions Zone: connection check "
                             + ("passed" if ok else "found problems"), f"<ul>{rows}</ul>")
        return f"test email sent to {cfg['alert_email']}"
    step("Email reports", email)
    ok = all(r[0] for r in results)
    print("[check] " + ("ALL CONNECTED - the bot is ready." if ok else "Fix the FAIL lines above, then run check again."))
    return 0 if ok else 1


def run(args) -> int:
    cfg = load_cfg()
    model = cfg.get("gemini_model", "gemini-flash-latest")
    now = dt.datetime.now(dt.timezone.utc)
    tz = ZoneInfo(cfg["schedule"]["timezone"])
    if args.check:
        return check(cfg, model)

    drive = google_io.Drive() if os.environ.get("DRIVE_REFRESH_TOKEN") else None
    folder = drive.ensure_folder(cfg["drive_folder"], "root") if drive else None
    local = os.path.join(ROOT, "out")
    os.makedirs(local, exist_ok=True)
    read = (lambda n, d: drive.read_json(folder, n, d)) if drive else (
        lambda n, d: json.load(open(os.path.join(local, n))) if os.path.exists(os.path.join(local, n)) else d)
    write = (lambda n, o: drive.write_json(folder, n, o)) if drive else (
        lambda n, o: json.dump(o, open(os.path.join(local, n), "w"), indent=1))
    state = read("state.json", {"history": []})
    history = state["history"]

    taken = {h["slot_day"] for h in history}
    slot = now + dt.timedelta(minutes=20) if args.publish_now else next_slot(cfg, taken, now)
    # WORK 2 DAYS AHEAD: videos are uploaded scheduled up to 2 days before their 5 AM slot, so one bad night never
    # means a missed day - the next video is already waiting on YouTube.
    if not args.publish_now and not args.dry_run and slot - now > dt.timedelta(hours=44):
        print(f"[engine] next slot is {slot.astimezone(tz):%a %b %d} - too early to make it, nothing to do")
        return 0
    day = slot.astimezone(tz).date().isoformat()
    print(f"[engine] video for {slot.astimezone(tz):%a %b %d %I:%M %p}")

    script = None if args.rewrite else read(f"draft_{day}.json", None)
    if isinstance(script, dict) and script.get("sections") and script.get("rules_v") != writer.RULES_VERSION:
        print("[engine] saved draft was written under older rules - writing it again")
        script = None
    if not (isinstance(script, dict) and script.get("sections")):
        yt_search = google_io.YouTube(YT_SECRET) if os.environ.get(YT_SECRET) else None
        popular = topics.gather(yt_search, cfg, len(history)) if yt_search else []
        plan = plan_video(cfg, history, day)
        cfg["schedule"]["minutes"] = plan["minutes"]
        topic = topics.choose(cfg, history, popular, model)
        # OWNER RULE: don't lean on the same drawings video after video
        cfg["recent_kinds"] = sorted({k for h in history[-2:] for k in (h.get("kinds") or [])})
        script = writer.write(topic, cfg, model, plan)
        write(f"draft_{day}.json", script)        # saved: a retry or the real run reuses this exact video
    else:
        topic = script.get("topic")
        script = writer.normalise(script)       # re-check drafts saved by older versions of the bot
        script["topic"] = topic or {}
        print(f"[engine] using the saved draft: \"{script['title']}\"")
    if not script.get("plain_checked"):          # OWNER RULE: easy to understand for everyone (engine/plain.py)
        writer.make_plain(script, cfg, model)
        script["plain_checked"] = True
        write(f"draft_{day}.json", script)

    cfg["voice"] = pick_voice(cfg, script.get("voice"), history)     # OWNER RULE: am_echo only, no switching
    print(f"[voice] {cfg['voice']}")
    work = tempfile.mkdtemp(prefix="dz_")
    try:
        wav, mp4, jpg = (os.path.join(work, x) for x in ("v.wav", "v.mp4", "thumb.jpg"))
        built = video.build_main(script, cfg, wav, mp4, seconds=args.seconds)
        video.thumbnail(script, jpg)
        swav, smp4 = os.path.join(work, "s.wav"), os.path.join(work, "short.mp4")
        short_err = None
        if cfg["schedule"].get("short"):
            try:
                video.build_short(script, cfg, swav, smp4)
            except Exception as e:
                short_err = e
                print("[engine] Short failed:", e)
        else:
            short_err = "Shorts are turned off (schedule.short in config.yaml)"
        title = script["title"][:100]
        meta = {"title": title, "description": description(script, cfg, built), "tags": yt_tags(cfg)}
        if args.dry_run:
            for src, name in ((mp4, f"video_{day}.mp4"), (jpg, f"thumbnail_{day}.jpg"), (smp4, f"short_{day}.mp4")):
                if os.path.exists(src):
                    shutil.copy(src, os.path.join(local, name))
            json.dump(script, open(os.path.join(local, f"script_{day}.json"), "w"), indent=1, ensure_ascii=False)
            open(os.path.join(local, f"youtube_{day}.txt"), "w").write(
                f"TITLE: {meta['title']}\n\nDESCRIPTION:\n{meta['description']}\n\nTAGS: {', '.join(meta['tags'])}\n\n"
                f"SHORT: {script['short']['title']}\n")
            print(f"[engine] dry run done: out/video_{day}.mp4 ({built['duration'] / 60:.1f} min)")
            return 0

        yt = google_io.YouTube(YT_SECRET)
        ready = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=20)
        if args.publish_now or slot < ready:
            slot = ready
        pub = slot.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            vid = yt.upload(mp4, meta, pub, category_id=CATEGORY)
        except Exception as e:
            if "quota" in str(e).lower():
                raise RuntimeError("YouTube's daily upload quota is used up (it is shared by every bot on the same "
                                   "Google Cloud project). The video was made but not uploaded; the retry run or "
                                   "tomorrow's run will try again with the same saved draft.") from e
            raise
        topic = script.get("topic", {})
        history.append({"voice": cfg["voice"], "slot_day": day, "video_id": vid, "title": title, "topic": topic.get("topic", ""),
                        "kinds": sorted({s.get("kind") for sec in script.get("sections", []) for s in sec.get("scenes", [])
                                         if s.get("kind")}),
                        "pillar": topic.get("pillar", ""), "story": topic.get("story", ""),
                        "ending": script.get("plan", {}).get("ending", ""),
                        "style": script.get("plan", {}).get("style", ""),
                        "prayer_for": script.get("plan", {}).get("prayer_for", ""),
                        "publish_at": slot.isoformat(), "made": now.isoformat()})
        write("state.json", state)                 # saved first: a later error can never cause a double upload
        report = [f"<p>✅ <b>{title}</b> scheduled for {slot.astimezone(tz):%A %b %d, %I:%M %p} "
                  f"({built['duration'] / 60:.1f} min) — <a href='https://studio.youtube.com/video/{vid}/edit'>review in Studio</a></p>",
                  f"<p>Topic: {topic.get('topic', '')} - {topic.get('story', '')} [{topic.get('pillar', '')}]<br>"
                  f"Style: {'preaching + personal prayer' if script.get('plan', {}).get('style') == 'sermon' else 'Bible story + blessing'}</p>"]
        try:
            yt.set_thumbnail(vid, jpg)
        except Exception as e:
            report.append(f"<p>⚠️ Thumbnail not set ({e}). Phone-verify the channel in YouTube Studio to allow custom thumbnails.</p>")
        try:
            olds = [v for k, v in state.items() if k.startswith("playlist::")]
            pl, leftover = yt.channel_playlist(olds + ([state["playlist"]] if state.get("playlist") else []))
            for k in [k for k in state if k.startswith("playlist::")]:
                state.pop(k)
            state["playlist"] = pl
            yt.add_to_playlist(vid, pl)
            write("state.json", state)
            if leftover:
                report.append(f"<p>ℹ️ Older playlists the bot made are still on the channel: {', '.join(leftover)}. "
                              "New videos now go only into the playlist named after the channel.</p>")
        except Exception as e:
            report.append(f"<p>⚠️ Playlist step skipped ({e}).</p>")
        if short_err is None and os.path.exists(smp4):
            try:
                spub = (slot + dt.timedelta(hours=cfg["schedule"].get("short_delay_hours", 2))).astimezone(dt.timezone.utc)
                tags = " ".join((script["youtube"]["hashtags"] or [])[:2])
                smeta = {"title": f"{script['short']['title']}"[:92] + " #shorts",
                         "description": f"▶️ Full video: https://youtu.be/{vid}\n\n{tags} {cfg['channel']['hashtag']} #shorts",
                         "tags": meta["tags"]}
                sid = yt.upload(smp4, smeta, spub.strftime("%Y-%m-%dT%H:%M:%SZ"), category_id=CATEGORY, notify=False)
                history[-1]["short_id"] = sid
                write("state.json", state)
                report.append(f"<p>📱 Short scheduled for {spub.astimezone(tz):%a %I:%M %p}.</p>")
            except Exception as e:
                report.append(f"<p>⚠️ Short not posted ({e}).</p>")
        elif cfg["schedule"].get("short"):
            report.append(f"<p>⚠️ No Short today ({short_err}).</p>")
        try:
            google_io.send_email(cfg["alert_email"], f"Devotions Zone: \"{title}\" scheduled", "".join(report))
        except Exception as e:
            print("[engine] email failed:", e)
        print(f"[engine] uploaded {vid}, public at {slot.astimezone(tz):%a %b %d %I:%M %p}")
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--publish-now", action="store_true")
    p.add_argument("--check", action="store_true")
    p.add_argument("--seconds", type=float)
    p.add_argument("--rewrite", action="store_true", help="ignore the saved draft and write today's video again")
    args = p.parse_args()
    # Safety: if the run crashes before the video is uploaded, try again (up to 3 times; the last
    # time with a freshly written script). Never retried once the video is on YouTube - no double posts.
    uploaded = {"main": False}
    real_upload = google_io.YouTube.upload

    def guarded_upload(self, *a, **k):
        vid = real_upload(self, *a, **k)
        uploaded["main"] = True
        return vid
    google_io.YouTube.upload = guarded_upload
    err = ""
    for attempt in range(1, 4):
        try:
            raise SystemExit(run(args))
        except SystemExit:
            raise
        except Exception:
            err = traceback.format_exc()
            print(err)
            if uploaded["main"] or args.dry_run or attempt == 3:
                break
            print(f"[safety] attempt {attempt} crashed before upload - trying again"
                  + (" with a fresh script" if attempt == 2 else ""))
            if attempt == 2:
                args.rewrite = True
            time.sleep(60)
    if err:
        try:
            cfg = load_cfg()
            if os.environ.get("DRIVE_REFRESH_TOKEN") and not args.dry_run:
                google_io.send_email(cfg["alert_email"], "Devotions Zone: today's run FAILED",
                                     f"<p>No video was scheduled.</p><pre>{err[-3000:]}</pre>")
        except Exception:
            pass
        raise SystemExit(1)


if __name__ == "__main__":
    main()

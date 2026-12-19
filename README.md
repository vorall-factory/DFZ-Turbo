# Devotions Zone engine (DFZ-Turbo)

A Christian YouTube channel that runs itself: one 10-15 minute devotional video every morning at **5 AM New York**,
7 days a week, plus comment replies **Mon, Wed and Fri (max 15 per run)**. It runs on GitHub Actions (free) and uses
the **DFZ-Turbo** Google Cloud project, so its YouTube quota is separate from the DFZ Engine bots.

## What one daily run does
1. **Finds the topic.** Searches YouTube for what Christians are watching (story of Joseph, God is in control,
   when God is silent, morning prayer...) and keeps only videos with **400k+ views** as proof of demand.
   Gemini picks ONE Bible story that answers that need (Joseph, David, Job, Daniel, Moses, Jesus, women of faith,
   Psalms), balanced across the pillars, never repeating a story with the same lesson. Nothing is copied.
2. **Writes the devotion.** 10-15 minutes (varies day to day): a hook that speaks to the viewer's pain,
   the Bible story told faithfully, and after each part the narrator preaches it into "your" life - God is still
   in control. A prayer request invitation in the middle. Endings alternate: some videos end with a 1-2 minute
   prayer for one need (deliverance, the sick, someone with no hope, peace, provision, grief, family, breakthrough,
   protection, strength - never the same one twice in a row), others preach through the story to a strong close
   and a short blessing. Never more than 2 of the same ending in a row.
   At most 4 short King James Version verses (public domain), only ones it is sure of, with the reference.
3. **Draws it in code.** Hand-drawn stick figures on cream paper with golden light: Joseph in the pit and his coat
   of many colours, the prison, the throne, David and Goliath, Daniel and the lions, the Red Sea, Jesus calming the
   storm, the empty tomb, the cross on the hill and more (`engine/bible.py`), plus everyday scenes for today's viewer.
4. **Narrates it** with Kokoro's British voice **George** (`bm_george`).
5. **Uploads** it scheduled for 5 AM with chapters, the thumbnail and hashtags in the description, adds it to the
   channel playlist and emails you a report.

## Owner rules (locked in the code)
- New video every day, 5:00 AM New York, 10-15 minutes long (`engine/main.py`).
- Comment replies Mon/Wed/Fri only, max 15 per run (`engine/comments.py`).
- Topics come from videos with 400k+ views (`config.yaml` → `topics.min_views`).
- **No tags from the bot.** Only hashtags in the description. If you want fixed tags on every video, list them in
  `config.yaml` → `channel.tags` (YouTube's Upload defaults only apply to videos uploaded in the browser).
- The bot never touches ads or mid-rolls. Shorts are off (`schedule.short: true` turns them on).

## Comment replies
Normal comments get a warm reply; prayer requests get a short prayer; anyone in crisis, business offers,
complaints or doctrine arguments are never answered and are emailed to you instead.

## Secrets (repo → Settings → Secrets and variables → Actions)
| Secret | What |
|---|---|
| `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` | from the DFZ-Turbo login client JSON |
| `DRIVE_REFRESH_TOKEN` | OAuth Playground token, signed in as jimmy@voralltech.com (Drive + Gmail) |
| `YT_REFRESH_TOKEN` | OAuth Playground token, signed in with the Devotions Zone channel selected |
| `GEMINI_API_KEY` | the channel's own Gemini key |

## Run it by hand
Actions → "Devotions Zone daily video" → Run workflow →
`check` (tests every connection and emails you), `test` (preview in the run's Artifacts, no upload),
`publish_now`, or `normal`.

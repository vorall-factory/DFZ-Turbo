# Kenny

Crazy, silly block-style stories for the YouTube channel @KennysGang. Kenny has superpowers, and the stories follow the big holidays, with regular silly days in between. The bot does
everything by itself: it writes the story, records the narrator, films it in a 3D neighborhood that is drawn by code, adds music and sounds, makes the
thumbnail and posts it at its time.

- `SHOW_GUIDE.md` - the owner's rules
- `config.yaml` - how many videos, how long, when, and if posting is on
- `engine/season.py` - which holiday is around on every day of the year, and how the town looks
- `scripts/` - stories written by hand; the bot writes its own after them
- `studio/` - the neighborhood, the people, the things and the cameras
- `engine/` - the bot

**Buttons (Actions):** "Make a Short by itself" with day `sample` and a story number saves a video in Drive to watch, and never posts it. "Check the keys" tests every login.

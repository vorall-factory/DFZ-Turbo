# Kenny

Crazy, silly block-style stories for the YouTube channel @KennysGang. Kenny has superpowers, and every story is about the season we are in. The bot does
everything by itself: it writes the story, records the narrator, films it in a 3D neighborhood that is drawn by code, adds music and sounds, makes the
thumbnail and posts it at its time.

- `SHOW_GUIDE.md` - the owner's rules
- `config.yaml` - how many videos, how long, when, and if posting is on
- `engine/season.py` - which season it is on every day of the year
- `scripts/` - stories written by hand; the bot writes its own after them
- `studio/` - the neighborhood, the people, the things and the cameras
- `engine/` - the bot

**Buttons (Actions):** "Make a Short by itself" with day `sample` and a story number saves a video in Drive to watch, and never posts it. "Check the keys" tests every login.

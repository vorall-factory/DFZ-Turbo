"""OWNER RULE (Jimmy, Dec 25, 2026): the stories follow the big HOLIDAYS, never the season. No big holiday around: regular silly stories in Kenny's town.
The season only decides how the town looks. It changes by itself, every year."""
import datetime as dt
import random

LOOKS = ("christmas", "winter", "spring", "summer", "fall", "halloween")

ONLY_CHRISTMAS = {"santa", "elf", "reindeer", "xmastree", "gingerbread"}         # people and things the studio shows only then
WORDS = {                                                                       # what gives a holiday away: only allowed when it is that holiday
    "Christmas": r"\b(christmas|xmas|santa|elf|elves|reindeer|gingerbread|naughty list|sleigh)",
    "New Year": r"\b(new year|resolution)", "Valentine's Day": r"\bvalentine", "Easter": r"\beaster", "the Fourth of July": r"\b(fourth of july|independence day)",
    "Halloween": r"\b(halloween|trick or treat)", "Thanksgiving": r"\bthanksgiving"}
REGULAR = "a regular day"
TOPICS = """pizza that grows; a dog as big as a bus; the school bus that will not stop; a sandwich that talks back; homework that fights; a toilet that flies; the elevator to the wrong place; a sneeze that moves houses;
a phone that calls the wrong planet; a haircut that never ends; the town pool turns into slime; a cat that becomes the mayor; lunch that escapes; a lost sock with a plan; the supermarket where everything is alive; a giant hamster on the roads;
the bank that gives out bananas; a remote that works on people; a duck that follows him; a vending machine that wants friends; Granny's race car; Frank's lawn that eats things; Tim's new pet, much too big; the teacher who cannot come down from the ceiling;
a birthday cake as big as a house; a bed that drives; the moon comes too close; the whole town shrinks; everybody has the same face; the traffic light that is angry; a balloon that lifts the school; gum that sticks the town together;
a robot that cleans too much; the museum statue that wants a job; a whale in the swimming pool; the day everything was upside down; the invisible house; a shoe that kicks by itself; the ice cream truck that is hungry; the town where nobody can stop dancing;
a shark in the bathtub; a cow on the roof; the lost key that opens everything; a potato that wins every contest; the TV that pulls people in; a cloud that lives in the kitchen; the world's loudest burp; a door that opens to yesterday; a spider that knits houses; the mayor's crown that is alive"""
TOPICS = " ".join(TOPICS.split()).split("; ")


def others(name: str) -> str:
    """The words of all the holidays it is not."""
    return "|".join(w for k, w in WORDS.items() if k != name)


def fresh(now: dict, seed: int) -> dict:
    """On a regular day every story starts from other ideas."""
    if now["name"] != REGULAR:
        return now
    return now | {"about": "a normal, regular day in Kenny's own town, at home, on the street, on the square or at school, and one silly, crazy thing. It has nothing to do with a holiday, a season or the weather. Ideas to start from (take one, or invent something just as silly): " + "; ".join(random.Random(seed).sample(TOPICS, 6))}


def easter(y: int) -> dt.date:
    a, b, c = y % 19, y // 100, y % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    q = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * q) // 451
    return dt.date(y, (h + q - 7 * m + 114) // 31, (h + q - 7 * m + 114) % 31 + 1)


def look(day: dt.date) -> str:
    """How the town looks: this is only the scene."""
    k = (day.month, day.day)
    return "christmas" if (12, 1) <= k <= (12, 25) else "halloween" if day.month == 10 else "winter" if k >= (12, 26) or k <= (3, 5) else "spring" if day.month <= 5 else "summer" if day.month <= 8 else "fall"


def of(day: dt.date) -> dict:
    """{"look": how the town looks, "name": the holiday, or a regular day, "about": what the stories are about}"""
    k, e = (day.month, day.day), easter(day.year)
    thanks = dt.date(day.year, 11, 22 + (3 - dt.date(day.year, 11, 1).weekday()) % 7)
    name, about = REGULAR, "a regular day in Kenny's town"
    if (12, 1) <= k <= (12, 25):                                   # Dec 25 is the last day of Christmas
        name, about = "Christmas", "Christmas: Santa, elves, reindeer, the naughty list, gifts nobody wanted, trees, lights, snowmen, gingerbread, cookies, carols, ugly sweaters, chimneys, family visits"
    elif k >= (12, 26) or k <= (1, 3):
        name, about = "New Year", "New Year: the countdown that goes wrong, midnight, resolutions that come true too well, the last minute of the year that will not end, a new calendar, the old year that does not want to leave, tomorrow comes too early, staying awake, the big shiny ball on the square, party hats, noise makers, confetti that never stops, a wish for the new year, everybody starts something new, the first day of the year, clocks"
    elif (2, 5) <= k <= (2, 14):
        name, about = "Valentine's Day", "Valentine's Day, only silly: hearts, chocolate, cards for the wrong person, everybody likes the wrong thing (no real romance)"
    elif e - dt.timedelta(days=9) <= day <= e:
        name, about = "Easter", "Easter: eggs hidden in impossible places, giant bunnies, chocolate, the egg hunt that goes wrong (nothing religious)"
    elif (6, 28) <= k <= (7, 4):
        name, about = "the Fourth of July", "the Fourth of July: barbecue, parades, big colorful lights in the sky, watermelon (nobody handles fireworks)"
    elif day.month == 10:
        name, about = "Halloween", "Halloween: costumes that become real, pumpkins, candy, silly ghosts, a haunted house, a skeleton who lost something (funny scary, nothing cruel)"
    elif thanks - dt.timedelta(days=13) <= day <= thanks:
        name, about = "Thanksgiving", "Thanksgiving: a turkey who refuses, family at one table, pie, leftovers that never end, football"
    return {"look": look(day), "name": name, "about": about}

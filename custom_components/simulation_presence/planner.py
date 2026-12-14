"""Pure daily schedule. No network or Home Assistant dependency."""
from datetime import timedelta
from random import Random

DEFAULTS = dict(
    detectors="Désactivés", detector_delay="10",
    fermer_alarme=False, alerte=False, restaurer=True, duree_on='1', duree_off='1',
    simulation_presence=False, auto_absence=False, avant_crepuscule=False, onglet="Éclairage",
    sem_debut="07:00", sem_fin="08:30", sem_volets="07:00",
    we_debut="08:00", we_fin="09:30", we_volets="08:30",
    debut="18:00", repas="19:00", apres="20:30", fin="23:00", fin_weekend="23:00",
    fermeture="21:00", we_fermeture="21:00", intervalle="15", marge="15",
    chambres_matin="30", chambres_soir="30", chambres_pas="5",
)

def valid(s):
    return all(
        s[d+"debut"] < s[d+"fin"] < "12:00" and s[d+"volets"] < "12:00"
        for d in ("we_", "sem_")
    ) and ("12:00" <= s["debut"] <= s["repas"] < s["apres"]
           and all(s["apres"] <= s[k] or s[k] < min(s["sem_debut"], s["we_debut"])
                   for k in ("fin", "fin_weekend"))
           and min(s["fermeture"], s["we_fermeture"]) >= "12:00")

def schedule(s, now, dark, seed):
    t = now.hour * 60 + now.minute
    today = now.date()
    opened, lights, rooms, active = _day(s, today, t, dark, seed)
    if t < 720:
        # Keep the original evening's draw and interval across midnight.
        _, late, _, ongoing = _day(s, today - timedelta(days=1), t + 1440, dark, seed)
        lights.update(late)
        active = active or ongoing
    return opened, lights, rooms, active


def _day(s, day, t, dark, seed):
    def minute(key):
        hour, mins = map(int, s[key].split(":"))
        return 60 * hour + mins

    base = f"{seed}:{day}:"
    rng = Random(base)
    margin = int(s["marge"])
    def shift(key, early=False):
        return minute(key) + rng.randint(-margin if early else 0, margin)

    weekend = day.weekday() >= 5
    prefix = "we_" if weekend else "sem_"
    start = max(0, min(shift(prefix+"debut", True), minute(prefix+"fin")-1))
    stop = min(719, max(start+1, shift(prefix+"fin", True)))
    opening = min(719, shift(prefix+"volets"))
    closing = min(1439, shift("we_fermeture" if weekend else "fermeture"))
    evening = min(shift("debut"), minute("repas"))
    key = "fin_weekend" if weekend else "fin"
    end = max(minute("apres"), shift(key, True) + (1440 if minute(key) < 720 else 0))
    meal = max(evening, minute("repas") - rng.randint(0, margin))
    after = min(end, shift("apres"))
    active = evening <= t < end and (dark or s["avant_crepuscule"])
    slot = (t-evening) // int(s["intervalle"])
    mask = Random(base+f"main:{slot}").randrange(4) if active else 0
    lights = set()
    if start <= t < stop or meal <= t < after or mask & 1:
        lights.add("cuisine")
    if mask & 2:
        lights.add("bureau")
    if active and not lights:
        lights.add("couloir")

    opened = opening <= t < closing
    limit = min(closing, end)
    morning = opening <= t < opening + int(s["chambres_matin"])
    night = 720 <= t < limit and (active or t >= meal or t >= limit-int(s["chambres_soir"]))
    rooms = set()
    if opened and (morning or night):
        origin = opening if morning else 720
        stream = Random(base + ("am" if morning else "pm"))
        choice = stream.randrange(7)
        for _ in range((t-origin)//int(s["chambres_pas"])):
            choice = (choice + stream.randint(1,6)) % 7
        rooms = {f"chambre_{i+1}" for i in range(3) if choice & (1 << i)}
    return opened, lights, rooms, active

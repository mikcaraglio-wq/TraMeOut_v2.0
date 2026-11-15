from collections import Counter
from datetime import date

from garminconnect import Garmin
from app.providers.garmin import SPORT_MAP, token_dir_for

client = Garmin()
client.login(tokenstore=str(token_dir_for(1)))

# 1) Every type Garmin knows (if this library version has the method)
if hasattr(client, "get_activity_types"):
    types = client.get_activity_types()
    keys = sorted(t.get("typeKey", "?") for t in types)
    print(len(keys), "types known to Garmin:")
    print(keys)
else:
    print("This library version has no get_activity_types()")

# 2) The types really present in this athlete's history
activities = client.get_activities_by_date("2000-01-01", date.today().isoformat())
counts = Counter(a.get("activityType", {}).get("typeKey", "?") for a in activities)
print()
for key, n in counts.most_common():
    print(f"{n:5d}  {key:40s} -> {SPORT_MAP.get(key, 'other')}")

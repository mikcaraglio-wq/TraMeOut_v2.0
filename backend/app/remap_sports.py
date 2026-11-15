"""Re-applies the sport mapping to activities already in the database,
using the ORIGINAL Garmin type stored in Activity.source_sport.
Nothing is downloaded: use it after editing sports.py / garmin_sports.py.

    python -m app.remap_sports           show what WOULD change (changes nothing)
    python -m app.remap_sports --apply   write the changes

Activities downloaded before `source_sport` existed have no original type
and are skipped (the script counts them).
"""
import sys
from collections import Counter

from sqlalchemy import select

from . import models
from .database import SessionLocal
from .providers.garmin_sports import SPORT_MAP, sport_for


def main():
    apply = "--apply" in sys.argv
    changes: Counter = Counter()
    unmapped: Counter = Counter()

    with SessionLocal() as db:
        garmin = db.scalars(
            select(models.Activity).where(models.Activity.source == "garmin")
        ).all()
        with_type = [a for a in garmin if a.source_sport is not None]

        for activity in with_type:
            if activity.source_sport not in SPORT_MAP:
                unmapped[activity.source_sport] += 1
            new_sport = sport_for(activity.source_sport)
            if new_sport != activity.sport:
                changes[(activity.source_sport, activity.sport, new_sport)] += 1
                activity.sport = new_sport

        print(f"{len(garmin)} Garmin activities; {len(garmin) - len(with_type)} "
              "without original type (skipped).")

        print("\nChanges:")
        for (key, old, new), n in sorted(changes.items()):
            print(f"  {n:5d}  {key:38s} {old} -> {new}")
        if not changes:
            print("  none")

        print("\nTypes in your data that are NOT in the map (they become 'other'):")
        for key, n in unmapped.most_common():
            print(f"  {n:5d}  {key}")
        if not unmapped:
            print("  none")

        if apply:
            db.commit()
            print("\nApplied.")
        else:
            db.rollback()
            print("\nDry run: nothing was written. Use --apply to write.")


if __name__ == "__main__":
    main()

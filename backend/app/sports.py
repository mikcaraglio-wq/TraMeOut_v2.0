"""OUR sport vocabulary: the only sport names the rest of the app may see.

Providers translate their own sport names into these. A statistic like
"running time" relies on exactly these strings, so they live in ONE place.
Edit this list for your own interests, then update the groups in
providers/garmin_sports.py (a test tells you what doesn't match).
"""
SPORTS = (
    "running",
    "cycling",
    "strength",
    "flexibility",
    "climbing",
    "backcountry_skiing",
    "cross_country_skiing",
    "other",
)

from fitparse import FitFile

fitfile = FitFile("25078677094_ACTIVITY.fit")

# Iterate through messages and stop after 15
for i, record in enumerate(fitfile.get_messages()):
    if i >= 50:
        break
    print(f"--- Message {i + 1}: {record.name} ---")
    for data in record:
        print(f"  {data.name}: {data.value} {data.units or ''}")

import csv

INPUT_FILE = "Convex Holiday Party.csv"
OUTPUT_FILE = "ConvexHolidayPartyNamesHeadlines.csv"

with open(INPUT_FILE, 'r', encoding='utf-8') as infile:
    reader = csv.DictReader(infile)
    rows = []
    for row in reader:
        name = row.get("Name", "").strip()
        headline = row.get("Headline", "").strip()
        if name:  # Skip empty names
            rows.append({"name": name, "headline": headline})

with open(OUTPUT_FILE, 'w', newline='', encoding='utf-8') as outfile:
    writer = csv.DictWriter(outfile, fieldnames=["name", "headline"])
    writer.writeheader()
    writer.writerows(rows)

print(f"Wrote {len(rows)} rows to {OUTPUT_FILE}")

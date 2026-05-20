"""
Fix curated_candidates.json - add missing mentions
"""
import json
import os

curated_path = "backend/resources/entity_linking_model/curated_candidates.json"

# Load existing
with open(curated_path, 'r', encoding='utf-8') as f:
    curated = json.load(f)

# Add missing mentions
new_entries = {
    "microsoft": ["Microsoft", "Microsoft_Corporation"],
    "azure": ["Microsoft_Azure", "Azure_(color)"],
    "satya nadella": ["Satya_Nadella"],
    "seattle": ["Seattle", "Seattle,_Washington"]
}

print("Adding missing mentions to curated_candidates.json...")
for key, values in new_entries.items():
    if key not in curated:
        curated[key] = values
        print(f"✓ Added: {key} → {values}")
    else:
        print(f"⊙ Already exists: {key}")

# Save
with open(curated_path, 'w', encoding='utf-8') as f:
    json.dump(curated, f, indent=2, ensure_ascii=False)

print(f"\n✅ Updated {curated_path}")
print(f"Total entries: {len(curated)}")

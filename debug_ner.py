"""
Debug NER detection
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.model_service import entity_linking_service

print("Loading models...")
entity_linking_service.load_all()
resources = entity_linking_service.get_models_and_resources()

test_text = "Apple introduced the new iPhone after Tim Cook spoke in California. Microsoft CEO Satya Nadella announced Azure updates in Seattle."

print("\n" + "="*80)
print("TEST TEXT:")
print(test_text)
print("="*80)

print("\n=== NER PIPELINE RAW OUTPUT ===")
ner_results = resources['ner_pipeline'](test_text)
for i, entity in enumerate(ner_results):
    print(f"{i+1}. {entity}")

print(f"\nTotal NER results: {len(ner_results)}")

print("\n=== CURATED CANDIDATES ===")
curated = resources['curated_candidates']
print(f"Total curated entries: {len(curated)}")
print("Sample keys:", list(curated.keys())[:20])

# Check if our test mentions are in curated
test_mentions = ["Apple", "iPhone", "Tim Cook", "California", "Microsoft", "Satya Nadella", "Azure", "Seattle"]
print("\n=== CHECKING TEST MENTIONS IN CURATED ===")
for mention in test_mentions:
    in_curated = mention.lower() in curated or mention in curated
    print(f"{mention}: {'✓ IN CURATED' if in_curated else '✗ NOT IN CURATED'}")

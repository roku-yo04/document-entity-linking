"""
Quick test for entity linking - FIXED VERSION
Tests with updated curated_candidates.json
"""
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.model_service import entity_linking_service
from backend.pipeline_core import run_pipeline, format_results_for_api

# Load models
print("Loading models...")
entity_linking_service.load_all()
print("Models loaded!\n")

# Test text
test_text = "Apple introduced the new iPhone after Tim Cook spoke in California. Microsoft CEO Satya Nadella announced Azure updates in Seattle."

print("=" * 80)
print("TEST TEXT:")
print(test_text)
print("="  * 80)

# Get resources
resources = entity_linking_service.get_models_and_resources()

# Check curated candidates
print(f"\n📋 Curated candidates loaded: {len(resources['curated_candidates'])} entries")
test_keys = ["apple", "iphone", "tim cook", "california", "microsoft", "satya nadella", "azure", "seattle"]
print("Checking test mentions in curated:")
for key in test_keys:
    exists = key in resources['curated_candidates']
    print(f"  {key}: {'✓' if exists else '✗'}")

# Run pipeline
print("\n🔄 Running pipeline...")
mentions_with_candidates = run_pipeline(
    text=test_text,
    method="biencoder_global",
    ner_pipeline=resources["ner_pipeline"],
    biencoder_model=resources["biencoder_model"],
    alias_dict=resources["alias_dict"],
    entity_list=resources["entity_list"],
    bm25_index=resources["bm25_index"],
    curated_candidates=resources["curated_candidates"],
    entity_descriptions=resources["entity_descriptions"],
    entity_aliases=resources["entity_aliases"],
    config=resources["config"]
)

# Format results
results = format_results_for_api(mentions_with_candidates)

print(f"\n✅ FOUND {len(results)} ENTITIES:\n")

for i, result in enumerate(results, 1):
    print(f"{i}. Mention: '{result['mention']}'")
    print(f"   Type: {result['type']}")
    print(f"   Entity: {result['predicted_entity']}")
    print(f"   Score: {result['final_score']}")
    print(f"   Coherence: {result['coherence']}")
    print(f"   Top 3: {result['top_3_candidates']}")
    print()

print("=" * 80)
print(f"TOTAL: {len(results)} entities detected")
print("=" * 80)

# Expected mentions
expected = ["Apple", "iPhone", "Tim Cook", "California", "Microsoft", "Satya Nadella", "Azure", "Seattle"]
print(f"\nExpected mentions: {expected}")
print(f"Expected count: {len(expected)}")

found_mentions = [r['mention'] for r in results]
print(f"\nFound mentions: {found_mentions}")
print(f"Found count: {len(results)}")

if len(results) >= len(expected):
    print("\n✅ SUCCESS: Found enough mentions!")
else:
    print(f"\n⚠️ WARNING: Only found {len(results)}/{len(expected)} mentions")
    
    missing = set(expected) - set(found_mentions)
    if missing:
        print(f"Missing: {missing}")

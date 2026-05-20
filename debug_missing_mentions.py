"""
Debug: Tìm mentions bị mất trong Heuristic
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.model_service import entity_linking_service
from backend.pipeline_core import detect_mentions, generate_candidates, rank_candidates_heuristic, rank_candidates_biencoder

print("Loading models...")
entity_linking_service.load_all()
resources = entity_linking_service.get_models_and_resources()
print("Models loaded!\n")

test_text = "Apple introduced the new iPhone after Tim Cook spoke in California. Microsoft CEO Satya Nadella announced Azure updates in Seattle."

print("="*80)
print("TEST TEXT:")
print(test_text)
print("="*80)

# Step 1: Detect mentions
print("\n📍 STEP 1: DETECT MENTIONS")
mentions = detect_mentions(test_text, resources['ner_pipeline'], resources['curated_candidates'])
print(f"Detected {len(mentions)} mentions:")
for i, m in enumerate(mentions, 1):
    print(f"  {i}. {m['text']} (type: {m['type']}, source: {m['source']})")

# Step 2: Generate candidates for each mention
print("\n📍 STEP 2: GENERATE CANDIDATES")
for mention in mentions:
    mention_text = mention['text']
    mention_type = mention['type']
    
    start = max(0, mention['start'] - 50)
    end = min(len(test_text), mention['end'] + 50)
    context = test_text[start:end]
    
    candidates_with_scores = generate_candidates(
        mention_text,
        mention_type,
        resources['alias_dict'],
        resources['curated_candidates'],
        resources['bm25_index'],
        resources['entity_list'],
        top_k=30
    )
    
    print(f"\n  Mention: '{mention_text}'")
    print(f"  Candidates: {len(candidates_with_scores)}")
    
    if len(candidates_with_scores) == 0:
        print(f"  ⚠️ WARNING: No candidates found!")
    else:
        print(f"  Top 3: {[c['entity'] for c in candidates_with_scores[:3]]}")
    
    # Step 3: Rank with Heuristic
    ranked_heuristic = rank_candidates_heuristic(
        mention_text,
        context,
        candidates_with_scores,
        resources['entity_descriptions'],
        resources['entity_aliases']
    )
    
    print(f"  Heuristic ranked: {len(ranked_heuristic)}")
    if len(ranked_heuristic) == 0:
        print(f"  🚨 ERROR: Heuristic returned EMPTY!")
    else:
        print(f"  Top 1: {ranked_heuristic[0][0]} (score: {ranked_heuristic[0][1]:.4f})")
    
    # Step 4: Rank with Biencoder
    ranked_biencoder = rank_candidates_biencoder(
        mention_text,
        context,
        candidates_with_scores,
        resources['biencoder_model'],
        resources['entity_descriptions'],
        resources['entity_aliases']
    )
    
    print(f"  Biencoder ranked: {len(ranked_biencoder)}")
    if len(ranked_biencoder) == 0:
        print(f"  🚨 ERROR: Biencoder returned EMPTY!")
    else:
        print(f"  Top 1: {ranked_biencoder[0][0]} (score: {ranked_biencoder[0][1]:.4f})")

print("\n" + "="*80)

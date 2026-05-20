"""
Debug: So sánh số lượng mentions giữa Heuristic và Biencoder
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.model_service import entity_linking_service
from backend.pipeline_core import run_pipeline, format_results_for_api, detect_mentions

print("Loading models...")
entity_linking_service.load_all()
resources = entity_linking_service.get_models_and_resources()
print("Models loaded!\n")

test_text = "Apple introduced the new iPhone after Tim Cook spoke in California. Microsoft CEO Satya Nadella announced Azure updates in Seattle."

print("="*80)
print("TEST TEXT:")
print(test_text)
print("="*80)

# Step 1: Detect mentions (CHUNG cho cả 2 method)
print("\n📍 STEP 1: DETECT MENTIONS (chung cho cả 2 method)")
mentions = detect_mentions(test_text, resources['ner_pipeline'], resources['curated_candidates'])
print(f"Detected {len(mentions)} mentions:")
for i, m in enumerate(mentions, 1):
    print(f"  {i}. {m['text']} (type: {m['type']}, source: {m['source']})")

# Step 2: Run Heuristic
print("\n" + "="*80)
print("🔹 HEURISTIC METHOD")
print("="*80)
result_heuristic = run_pipeline(
    text=test_text,
    method="heuristic_global",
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

formatted_heuristic = format_results_for_api(result_heuristic)
print(f"\nHeuristic output: {len(formatted_heuristic)} entities")
for i, r in enumerate(formatted_heuristic, 1):
    print(f"  {i}. {r['mention']} → {r['predicted_entity']} (score: {r['final_score']})")

# Step 3: Run Biencoder
print("\n" + "="*80)
print("🔹 BIENCODER METHOD")
print("="*80)
result_biencoder = run_pipeline(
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

formatted_biencoder = format_results_for_api(result_biencoder)
print(f"\nBiencoder output: {len(formatted_biencoder)} entities")
for i, r in enumerate(formatted_biencoder, 1):
    print(f"  {i}. {r['mention']} → {r['predicted_entity']} (score: {r['final_score']})")

# Step 4: Compare
print("\n" + "="*80)
print("📊 COMPARISON")
print("="*80)
print(f"Initial mentions detected: {len(mentions)}")
print(f"Heuristic final output: {len(formatted_heuristic)}")
print(f"Biencoder final output: {len(formatted_biencoder)}")

if len(formatted_heuristic) == len(formatted_biencoder) == len(mentions):
    print("\n✅ PASS: Cả 2 method đều giữ nguyên số lượng mentions!")
elif len(formatted_heuristic) == len(formatted_biencoder):
    print(f"\n⚠️ WARNING: Cả 2 method đều mất {len(mentions) - len(formatted_heuristic)} mentions!")
    print("Có thể do: không tìm được candidates hoặc bị filter trong coherence")
else:
    print("\n🚨 ERROR: 2 method cho kết quả KHÁC NHAU!")
    print("Đây là BUG nghiêm trọng!")
    
    heuristic_mentions = set([r['mention'] for r in formatted_heuristic])
    biencoder_mentions = set([r['mention'] for r in formatted_biencoder])
    
    only_heuristic = heuristic_mentions - biencoder_mentions
    only_biencoder = biencoder_mentions - heuristic_mentions
    
    if only_heuristic:
        print(f"\nChỉ có trong Heuristic: {only_heuristic}")
    if only_biencoder:
        print(f"Chỉ có trong Biencoder: {only_biencoder}")

print("\n" + "="*80)

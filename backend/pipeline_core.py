"""
Entity Linking Pipeline Core Logic
Extracted from notebook_reference/test.ipynb
"""

import re
import numpy as np
from typing import List, Dict, Tuple, Any
import pandas as pd
import random

# Set random seeds for reproducibility
random.seed(42)
np.random.seed(42)


def normalize_text(text: str) -> str:
    """Normalize text for processing"""
    text = text.strip()
    text = re.sub(r'\s+', ' ', text)
    return text


def clean_entity_name(entity: str) -> str:
    """Clean entity name by removing underscores and special characters"""
    if not entity:
        return ""
    # Replace underscores with spaces
    cleaned = entity.replace('_', ' ')
    # Remove parentheses content (disambiguation)
    cleaned = re.sub(r'\s*\([^)]*\)', '', cleaned)
    return cleaned.strip()


def entity_text_for_biencoder(entity_name: str, entity_descriptions: Dict, entity_aliases: Dict) -> str:
    """
    Create text representation of entity for bi-encoder
    Combines entity name, description, and aliases
    """
    parts = [entity_name.replace('_', ' ')]
    
    # Add description if available
    if entity_name in entity_descriptions:
        desc = entity_descriptions[entity_name]
        if desc:
            parts.append(desc[:200])  # Limit description length
    
    # Add aliases if available
    if entity_name in entity_aliases:
        aliases = entity_aliases[entity_name]
        if aliases:
            parts.append(' '.join(aliases[:3]))  # Add top 3 aliases
    
    return ' '.join(parts)


def get_embedding(text: str, model) -> np.ndarray:
    """Get embedding from sentence transformer model"""
    return model.encode(text, convert_to_numpy=True)


def detect_mentions(text: str, ner_pipeline, curated_candidates: Dict = None) -> List[Dict[str, Any]]:
    """
    Detect named entity mentions using NER model + curated candidates
    Uses same deduplication logic as Colab notebook
    """
    ner_results = ner_pipeline(text)
    
    mentions = []
    
    # 1. NER model results
    for entity in ner_results:
        word = entity.get("word", "").replace("##", "").strip()
        start = entity.get("start", 0)
        end = entity.get("end", 0)
        
        if word:
            mentions.append({
                "text": word,
                "type": entity.get("entity_group", ""),
                "start": start,
                "end": end,
                "score": entity.get("score", 0.0),
                "source": "ner"
            })
    
    # 2. Curated mention matching (like Colab)
    if curated_candidates:
        curated_keys = list(curated_candidates.keys())
        # Sort by length descending to prioritize longer phrases
        curated_keys = sorted(curated_keys, key=lambda x: len(str(x)), reverse=True)
        
        for key in curated_keys:
            key_text = str(key).strip()
            if not key_text:
                continue
            
            pattern = r'\b' + re.escape(key_text) + r'\b'
            
            for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                mentions.append({
                    "text": text[match.start():match.end()],
                    "type": "CURATED",
                    "start": match.start(),
                    "end": match.end(),
                    "score": 1.0,
                    "source": "curated"
                })
    
    # 3. Deduplicate using (mention_lowercase, start, end) as key (like Colab)
    dedup = {}
    for m in mentions:
        mention_norm = m["text"].lower()
        key = (mention_norm, m.get("start"), m.get("end"))
        
        # Prioritize NER over curated if same position
        if key not in dedup:
            dedup[key] = m
        else:
            # Keep NER source if available
            if dedup[key].get("source") != "ner" and m.get("source") == "ner":
                dedup[key] = m
    
    final_mentions = list(dedup.values())
    
    # Sort by position
    final_mentions.sort(key=lambda x: x["start"] if x.get("start") is not None else 10**9)
    
    return final_mentions


def generate_candidates(
    mention: str,
    mention_type: str,
    alias_dict: Dict,
    curated_candidates: Dict,
    bm25_index,
    entity_list: List[str],
    top_k: int = 30
) -> List[Dict]:
    """
    Generate candidate entities for a mention using multiple strategies:
    1. Alias dictionary lookup (with frequency scores)
    2. Curated candidates (if available)
    3. BM25 retrieval (with exact/contains bonus)
    """
    merged = {}
    mention_lower = mention.lower()
    
    # Strategy 1: Alias dictionary with scores
    if mention_lower in alias_dict:
        alias_entries = alias_dict[mention_lower]
        for entry in alias_entries[:10]:
            if isinstance(entry, dict):
                entity = entry.get('entity', '')
                alias_score = float(entry.get('alias_score', 0))
            else:
                entity = entry
                alias_score = 1.0
            
            if entity not in merged:
                merged[entity] = {'alias_score': 0.0, 'bm25_score': 0.0, 'curated': 0.0}
            merged[entity]['alias_score'] = max(merged[entity]['alias_score'], alias_score)
    
    # Strategy 2: Curated candidates
    if mention_lower in curated_candidates:
        for entity in curated_candidates[mention_lower][:10]:
            if entity not in merged:
                merged[entity] = {'alias_score': 0.0, 'bm25_score': 0.0, 'curated': 0.0}
            merged[entity]['curated'] = 1.0
    
    # Strategy 3: BM25 retrieval with bonuses
    if bm25_index is not None:
        tokenized_query = mention_lower.split()
        bm25_scores = bm25_index.get_scores(tokenized_query)
        top_indices = np.argsort(bm25_scores)[-top_k:][::-1]
        
        for i in top_indices:
            if bm25_scores[i] > 0:
                entity = entity_list[i]
                entity_clean = clean_entity_name(entity).lower()
                
                # Exact match bonus
                exact_bonus = 100.0 if mention_lower == entity_clean else 0.0
                # Contains match bonus
                contains_bonus = 20.0 if (mention_lower in entity_clean or entity_clean in mention_lower) else 0.0
                
                bm25_score = float(bm25_scores[i]) + exact_bonus + contains_bonus
                
                if entity not in merged:
                    merged[entity] = {'alias_score': 0.0, 'bm25_score': 0.0, 'curated': 0.0}
                merged[entity]['bm25_score'] = max(merged[entity]['bm25_score'], bm25_score)
    
    # Normalize and compute candidate_gen_score
    candidates_list = []
    max_alias = max([v['alias_score'] for v in merged.values()] + [1.0])
    max_bm25 = max([v['bm25_score'] for v in merged.values()] + [1.0])
    
    for entity, scores in merged.items():
        # Log normalization
        alias_norm = np.log1p(scores['alias_score']) / np.log1p(max_alias) if max_alias > 0 else 0.0
        bm25_norm = np.log1p(scores['bm25_score']) / np.log1p(max_bm25) if max_bm25 > 0 else 0.0
        
        entity_clean = clean_entity_name(entity).lower()
        exact_match = 1.0 if mention_lower == entity_clean else 0.0
        contains_match = 1.0 if (mention_lower in entity_clean or entity_clean in mention_lower) else 0.0
        
        # Weighted score (same as Colab)
        candidate_gen_score = (
            1.50 * scores['curated'] +
            0.70 * alias_norm +
            0.50 * bm25_norm +
            0.30 * exact_match +
            0.10 * contains_match
        )
        
        candidates_list.append({
            "entity": entity,
            "entity_clean": entity_clean,
            "alias_score": scores['alias_score'],
            "bm25_score": scores['bm25_score'],
            "curated_score": scores['curated'],
            "alias_norm": alias_norm,
            "bm25_norm": bm25_norm,
            "exact_match": exact_match,
            "contains_match": contains_match,
            "candidate_gen_score": candidate_gen_score
        })
    
    # Sort by score and return top_k
    candidates_list.sort(key=lambda x: x['candidate_gen_score'], reverse=True)
    return candidates_list[:top_k]


def context_keyword_overlap(context: str, entity: str, entity_descriptions: Dict, entity_aliases: Dict) -> float:
    """Context keyword overlap with entity aliases/description"""
    context_norm = normalize_text(context)
    words = set(re.findall(r"[a-z0-9]+", context_norm))
    
    aliases = []
    aliases.extend(entity_aliases.get(entity, []))
    aliases.extend(entity_descriptions.get(entity, "").split())
    
    alias_words = set()
    for a in aliases:
        alias_words.update(re.findall(r"[a-z0-9]+", normalize_text(a)))
    
    if not alias_words:
        return 0.0
    return len(words & alias_words) / max(1, min(len(alias_words), 8))


def rank_candidates_heuristic(
    mention: str,
    context: str,
    candidates_with_scores: List[Dict],
    entity_descriptions: Dict,
    entity_aliases: Dict
) -> List[Tuple[str, float]]:
    """
    Rank candidates using heuristic scoring (Colab logic)
    """
    mention_norm = normalize_text(mention)
    scored = []
    
    for cand in candidates_with_scores:
        ent = cand["entity"]
        ent_clean = cand["entity_clean"]
        
        # String similarity
        string_sim = 1.0 if mention_norm == ent_clean else (0.6 if mention_norm in ent_clean or ent_clean in mention_norm else 0.0)
        
        # Context overlap
        overlap = context_keyword_overlap(context, ent, entity_descriptions, entity_aliases)
        
        # Final score
        final_score = (
            1.00 * cand.get("candidate_gen_score", 0.0) +
            0.70 * string_sim +
            0.60 * overlap
        )
        
        scored.append((ent, final_score))
    
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored


def rank_candidates_biencoder(
    mention: str,
    context: str,
    candidates_with_scores: List[Dict],
    biencoder_model,
    entity_descriptions: Dict,
    entity_aliases: Dict
) -> List[Tuple[str, float]]:
    """
    Rank candidates using bi-encoder semantic similarity (Colab logic)
    """
    mention_text = f"Mention: {mention}. Context: {context}"
    mention_emb = get_embedding(mention_text, biencoder_model)
    
    scored = []
    for cand in candidates_with_scores:
        ent = cand["entity"]
        ent_text = entity_text_for_biencoder(ent, entity_descriptions, entity_aliases)
        ent_emb = get_embedding(ent_text, biencoder_model)
        
        # Cosine similarity
        sem = float(np.dot(mention_emb, ent_emb) / (np.linalg.norm(mention_emb) * np.linalg.norm(ent_emb)))
        sem = (sem + 1.0) / 2.0  # Normalize to [0, 1]
        
        # Context overlap
        overlap = context_keyword_overlap(context, ent, entity_descriptions, entity_aliases)
        
        # Final score
        final_score = (
            2.20 * sem +
            0.80 * overlap +
            0.50 * cand.get("candidate_gen_score", 0.0) +
            0.50 * cand.get("curated_score", 0.0)
        )
        
        scored.append((ent, final_score))
    
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored


def pairwise_coherence(
    entity1: str,
    entity2: str,
    biencoder_model,
    entity_descriptions: Dict,
    entity_aliases: Dict,
    entity_emb_cache: Dict = None
) -> float:
    """
    Compute pairwise coherence between two entities using bi-encoder
    """
    if entity_emb_cache is None:
        entity_emb_cache = {}
    
    # Cache entity embeddings
    if entity1 not in entity_emb_cache:
        text1 = entity_text_for_biencoder(entity1, entity_descriptions, entity_aliases)
        entity_emb_cache[entity1] = get_embedding(text1, biencoder_model)
    
    if entity2 not in entity_emb_cache:
        text2 = entity_text_for_biencoder(entity2, entity_descriptions, entity_aliases)
        entity_emb_cache[entity2] = get_embedding(text2, biencoder_model)
    
    emb1 = entity_emb_cache[entity1]
    emb2 = entity_emb_cache[entity2]
    
    # Cosine similarity
    similarity = np.dot(emb1, emb2) / (np.linalg.norm(emb1) * np.linalg.norm(emb2))
    return float(similarity)


def apply_document_coherence(
    mentions_with_candidates: List[Dict],
    biencoder_model,
    entity_descriptions: Dict,
    entity_aliases: Dict,
    lambda_coh: float = 0.8,
    top_m: int = 5,
    max_iter: int = 3
) -> List[Dict]:
    """
    Apply document-level coherence (Colab iterative logic)
    """
    n = len(mentions_with_candidates)
    
    # Create entity embedding cache for speed
    entity_emb_cache = {}
    
    if n <= 1:
        for mention_data in mentions_with_candidates:
            if mention_data['ranked_candidates']:
                top_entity, top_score = mention_data['ranked_candidates'][0]
                mention_data['final_entity'] = top_entity
                mention_data['final_score'] = top_score
                mention_data['coherence'] = 0.0
        return mentions_with_candidates
    
    # Keep top_m candidates per mention
    working = []
    for item in mentions_with_candidates:
        ranked = item['ranked_candidates'][:top_m]
        working.append({
            'mention': item['mention'],
            'type': item['type'],
            'start': item['start'],
            'end': item['end'],
            'candidates': ranked
        })
    
    # Initialize current best (entity, score)
    current_best = []
    for w in working:
        if w['candidates']:
            entity, score = w['candidates'][0]
            current_best.append((entity, score))
        else:
            current_best.append(None)
    
    # Iterative coherence
    for _ in range(max_iter):
        changed = False
        new_best = []
        
        for i, item in enumerate(working):
            candidates = item['candidates']
            
            if not candidates:
                new_best.append(None)
                continue
            
            # Get other entities
            others = []
            for j in range(len(current_best)):
                if j != i and current_best[j] is not None:
                    others.append(current_best[j])
            
            best_cand = None
            best_score = -1e18
            
            for cand_entity, cand_score in candidates:
                if others:
                    coh_scores = []
                    for other_entity, _ in others:
                        coh = pairwise_coherence(
                            cand_entity, other_entity,
                            biencoder_model,
                            entity_descriptions,
                            entity_aliases,
                            entity_emb_cache
                        )
                        coh_scores.append(coh)
                    avg_coh = float(np.mean(coh_scores))
                else:
                    avg_coh = 0.0
                
                global_score = cand_score + lambda_coh * avg_coh
                
                if global_score > best_score:
                    best_score = global_score
                    best_cand = (cand_entity, cand_score, avg_coh, global_score)
            
            new_best.append(best_cand[:2] if best_cand else None)  # Keep (entity, score)
            
            old_entity = current_best[i][0] if current_best[i] else None
            new_entity = best_cand[0] if best_cand else None
            
            if old_entity != new_entity:
                changed = True
        
        current_best = new_best
        
        if not changed:
            break
    
    # Final rescoring
    final_output = []
    
    for i, item in enumerate(working):
        candidates = item['candidates']
        rescored = []
        
        others = []
        for j in range(len(current_best)):
            if j != i and current_best[j] is not None:
                others.append(current_best[j])
        
        for cand_entity, cand_score in candidates:
            if others:
                coh_scores = []
                for other_entity, _ in others:
                    coh = pairwise_coherence(
                        cand_entity, other_entity,
                        biencoder_model,
                        entity_descriptions,
                        entity_aliases,
                        entity_emb_cache
                    )
                    coh_scores.append(coh)
                avg_coh = float(np.mean(coh_scores))
            else:
                avg_coh = 0.0
            
            global_score = cand_score + lambda_coh * avg_coh
            rescored.append((cand_entity, global_score, avg_coh))
        
        rescored.sort(key=lambda x: x[1], reverse=True)
        
        predicted_entity = rescored[0][0] if rescored else None
        final_score = rescored[0][1] if rescored else 0.0
        coherence = rescored[0][2] if rescored else 0.0
        
        final_output.append({
            'mention': item['mention'],
            'type': item['type'],
            'start': item['start'],
            'end': item['end'],
            'final_entity': predicted_entity,
            'final_score': final_score,
            'coherence': coherence,
            'ranked_candidates': [(e, s) for e, s, _ in rescored]
        })
    
    return final_output


def run_pipeline(
    text: str,
    method: str,
    ner_pipeline,
    biencoder_model,
    alias_dict: Dict,
    entity_list: List[str],
    bm25_index,
    curated_candidates: Dict,
    entity_descriptions: Dict,
    entity_aliases: Dict,
    config: Dict
) -> List[Dict]:
    """
    Main pipeline execution
    """
    # Step 1: Normalize text
    text = normalize_text(text)
    
    # Step 2: Detect mentions
    mentions = detect_mentions(text, ner_pipeline, curated_candidates)
    
    if not mentions:
        return []
    
    # Step 3: Generate and rank candidates for each mention
    mentions_with_candidates = []
    
    for mention in mentions:
        mention_text = mention['text']
        mention_type = mention['type']
        
        # Get context window around mention
        start = max(0, mention['start'] - 50)
        end = min(len(text), mention['end'] + 50)
        context = text[start:end]
        
        # Generate candidates (returns list of dicts with scores)
        candidates_with_scores = generate_candidates(
            mention_text,
            mention_type,
            alias_dict,
            curated_candidates,
            bm25_index,
            entity_list,
            top_k=30
        )
        
        # Rank candidates
        if method == "heuristic_global":
            ranked = rank_candidates_heuristic(
                mention_text,
                context,
                candidates_with_scores,
                entity_descriptions,
                entity_aliases
            )
        else:  # biencoder_global
            ranked = rank_candidates_biencoder(
                mention_text,
                context,
                candidates_with_scores,
                biencoder_model,
                entity_descriptions,
                entity_aliases
            )
        
        mentions_with_candidates.append({
            'mention': mention_text,
            'type': mention_type,
            'start': mention['start'],
            'end': mention['end'],
            'candidates': [c['entity'] for c in candidates_with_scores],
            'ranked_candidates': ranked
        })
    
    # Step 4: Apply document-level coherence
    lambda_coh = config.get('lambda_coh', config.get('lambda_coherence', 0.8))
    max_iter = 3  # Iterative coherence (Colab default)
    
    # Apply coherence for both methods
    mentions_with_candidates = apply_document_coherence(
        mentions_with_candidates,
        biencoder_model,
        entity_descriptions,
        entity_aliases,
        lambda_coh,
        top_m=5,
        max_iter=max_iter
    )
    
    return mentions_with_candidates


def format_results_for_api(mentions_with_candidates: List[Dict]) -> List[Dict]:
    """
    Format pipeline results for API response
    """
    results = []
    
    for mention_data in mentions_with_candidates:
        # Get top 3 candidates for display
        top_3 = mention_data['ranked_candidates'][:3]
        top_3_str = " | ".join([
            f"{cand} ({score:.3f})" for cand, score in top_3
        ])
        
        result = {
            "mention": mention_data['mention'],
            "type": mention_data['type'],
            "predicted_entity": mention_data.get('final_entity', 'N/A'),
            "final_score": round(mention_data.get('final_score', 0.0), 4),
            "coherence": round(mention_data.get('coherence', 0.0), 4),
            "top_3_candidates": top_3_str
        }
        results.append(result)
    
    return results

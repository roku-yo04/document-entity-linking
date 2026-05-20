"""
Entity Linking Model Service
Handles loading and caching of models and resources
"""

import os
import json
import pickle
from pathlib import Path
from typing import Dict, List, Optional, Any
import logging

from transformers import pipeline
from sentence_transformers import SentenceTransformer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EntityLinkingService:
    """
    Singleton service for Entity Linking
    Loads models and resources once and caches them
    """
    
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            self.base_path = Path(__file__).parent / "resources" / "entity_linking_model"
            
            # Models
            self.ner_pipeline = None
            self.biencoder_model = None
            
            # Resources
            self.alias_dict: Dict = {}
            self.entity_list: List[str] = []
            self.bm25_index = None
            self.curated_candidates: Dict = {}
            self.entity_descriptions: Dict = {}
            self.entity_aliases: Dict = {}
            self.config: Dict = {}
            
            self._initialized = True
    
    def load_all(self):
        """Load all models and resources"""
        logger.info("Starting to load Entity Linking models and resources...")
        
        try:
            # Load NER model
            self._load_ner_model()
            
            # Load bi-encoder model
            self._load_biencoder_model()
            
            # Load resources
            self._load_resources()
            
            logger.info("✓ All models and resources loaded successfully!")
            
        except Exception as e:
            logger.error(f"Error loading models/resources: {e}")
            raise
    
    def _load_ner_model(self):
        """Load NER model from local path"""
        ner_path = self.base_path / "ner_model"
        
        if not ner_path.exists():
            logger.warning(f"NER model not found at {ner_path}")
            logger.info("Using default NER model as fallback...")
            # Fallback to a default model
            self.ner_pipeline = pipeline(
                "ner",
                model="dslim/bert-base-NER",
                aggregation_strategy="max"
            )
        else:
            logger.info(f"Loading NER model from {ner_path}")
            self.ner_pipeline = pipeline(
                "ner",
                model=str(ner_path),
                aggregation_strategy="max"
            )
        
        logger.info("✓ NER model loaded")
    
    def _load_biencoder_model(self):
        """Load bi-encoder model from local path"""
        biencoder_path = self.base_path / "biencoder_model"
        
        if not biencoder_path.exists():
            logger.warning(f"Bi-encoder model not found at {biencoder_path}")
            logger.info("Using default sentence-transformer model as fallback...")
            # Use same model as Colab
            self.biencoder_model = SentenceTransformer('sentence-transformers/all-mpnet-base-v2')
        else:
            logger.info(f"Loading bi-encoder model from {biencoder_path}")
            self.biencoder_model = SentenceTransformer(str(biencoder_path))
        
        logger.info("✓ Bi-encoder model loaded")
    
    def _load_resources(self):
        """Load all pickle and JSON resources"""
        
        # Load alias_dict.pkl
        alias_path = self.base_path / "alias_dict.pkl"
        if alias_path.exists():
            with open(alias_path, 'rb') as f:
                self.alias_dict = pickle.load(f)
            logger.info(f"✓ Loaded alias_dict: {len(self.alias_dict)} entries")
        else:
            logger.warning(f"alias_dict.pkl not found at {alias_path}")
            self.alias_dict = {}
        
        # Load entity_list.pkl
        entity_list_path = self.base_path / "entity_list.pkl"
        if entity_list_path.exists():
            with open(entity_list_path, 'rb') as f:
                self.entity_list = pickle.load(f)
            logger.info(f"✓ Loaded entity_list: {len(self.entity_list)} entities")
        else:
            logger.warning(f"entity_list.pkl not found at {entity_list_path}")
            self.entity_list = []
        
        # Load bm25_index.pkl
        bm25_path = self.base_path / "bm25_index.pkl"
        if bm25_path.exists():
            with open(bm25_path, 'rb') as f:
                self.bm25_index = pickle.load(f)
            logger.info("✓ Loaded BM25 index")
        else:
            logger.warning(f"bm25_index.pkl not found at {bm25_path}")
            self.bm25_index = None
        
        # Load curated_candidates.json
        curated_path = self.base_path / "curated_candidates.json"
        if curated_path.exists():
            with open(curated_path, 'r', encoding='utf-8') as f:
                self.curated_candidates = json.load(f)
            logger.info(f"✓ Loaded curated_candidates: {len(self.curated_candidates)} entries")
        else:
            logger.warning(f"curated_candidates.json not found at {curated_path}")
            self.curated_candidates = {}
        
        # Load entity_descriptions.json
        desc_path = self.base_path / "entity_descriptions.json"
        if desc_path.exists():
            with open(desc_path, 'r', encoding='utf-8') as f:
                self.entity_descriptions = json.load(f)
            logger.info(f"✓ Loaded entity_descriptions: {len(self.entity_descriptions)} entries")
        else:
            logger.warning(f"entity_descriptions.json not found at {desc_path}")
            self.entity_descriptions = {}
        
        # Load entity_aliases.json
        aliases_path = self.base_path / "entity_aliases.json"
        if aliases_path.exists():
            with open(aliases_path, 'r', encoding='utf-8') as f:
                self.entity_aliases = json.load(f)
            logger.info(f"✓ Loaded entity_aliases: {len(self.entity_aliases)} entries")
        else:
            logger.warning(f"entity_aliases.json not found at {aliases_path}")
            self.entity_aliases = {}
        
        # Load config.json
        config_path = self.base_path / "config.json"
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                self.config = json.load(f)
            logger.info(f"✓ Loaded config: {self.config}")
        else:
            logger.warning(f"config.json not found at {config_path}")
            self.config = {
                "lambda_coherence": 0.3,
                "top_k_candidates": 30
            }
    
    def is_ready(self) -> bool:
        """Check if service is ready"""
        return (
            self.ner_pipeline is not None and
            self.biencoder_model is not None
        )
    
    def get_models_and_resources(self) -> Dict[str, Any]:
        """Get all models and resources for pipeline"""
        return {
            "ner_pipeline": self.ner_pipeline,
            "biencoder_model": self.biencoder_model,
            "alias_dict": self.alias_dict,
            "entity_list": self.entity_list,
            "bm25_index": self.bm25_index,
            "curated_candidates": self.curated_candidates,
            "entity_descriptions": self.entity_descriptions,
            "entity_aliases": self.entity_aliases,
            "config": self.config
        }


# Global service instance
entity_linking_service = EntityLinkingService()

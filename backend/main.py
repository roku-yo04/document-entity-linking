"""
FastAPI Backend for Entity Linking Demo
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import logging

from schemas import EntityLinkRequest, EntityLinkResponse, HealthResponse, EntityResult
from model_service import entity_linking_service
from pipeline_core import run_pipeline, format_results_for_api

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Entity Linking API",
    description="Document-level Entity Linking Demo API",
    version="1.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event():
    """Load models on startup"""
    logger.info("Starting Entity Linking API...")
    try:
        entity_linking_service.load_all()
        logger.info("✓ API ready to serve requests")
    except Exception as e:
        logger.error(f"Failed to load models: {e}")
        logger.warning("API will attempt to load models on first request")


@app.get("/", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return {"message": "Entity Linking API is running"}


@app.post("/api/link", response_model=EntityLinkResponse)
async def link_entities(request: EntityLinkRequest):
    """
    Main entity linking endpoint
    
    Args:
        request: EntityLinkRequest with text and method
        
    Returns:
        EntityLinkResponse with linked entities
    """
    try:
        # Ensure models are loaded
        if not entity_linking_service.is_ready():
            logger.info("Models not loaded yet, loading now...")
            entity_linking_service.load_all()
        
        # Validate input
        if not request.text or len(request.text.strip()) == 0:
            raise HTTPException(status_code=400, detail="Text cannot be empty")
        
        if len(request.text) > 10000:
            raise HTTPException(status_code=400, detail="Text too long (max 10000 characters)")
        
        # Get models and resources
        resources = entity_linking_service.get_models_and_resources()
        
        # Run pipeline
        logger.info(f"Processing text with method: {request.method}")
        mentions_with_candidates = run_pipeline(
            text=request.text,
            method=request.method,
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
        
        logger.info(f"✓ Found {len(results)} entities")
        
        return EntityLinkResponse(
            text=request.text,
            method=request.method,
            results=[EntityResult(**r) for r in results]
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing request: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@app.get("/api/health")
async def detailed_health():
    """Detailed health check with model status"""
    is_ready = entity_linking_service.is_ready()
    
    return {
        "status": "ready" if is_ready else "not_ready",
        "models_loaded": is_ready,
        "message": "All models loaded" if is_ready else "Models not loaded yet"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

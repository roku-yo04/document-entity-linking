"""
Simple script to test the Entity Linking API
"""

import requests
import json

API_BASE_URL = "http://localhost:8000"

def test_health():
    """Test health check endpoint"""
    print("Testing health check...")
    response = requests.get(f"{API_BASE_URL}/")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    print()

def test_entity_linking(text, method="biencoder_global"):
    """Test entity linking endpoint"""
    print(f"Testing entity linking with method: {method}")
    print(f"Text: {text}")
    print()
    
    payload = {
        "text": text,
        "method": method
    }
    
    response = requests.post(
        f"{API_BASE_URL}/api/link",
        json=payload,
        headers={"Content-Type": "application/json"}
    )
    
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"Method: {result['method']}")
        print(f"Entities found: {len(result['results'])}")
        print()
        
        for entity in result['results']:
            print(f"  Mention: {entity['mention']}")
            print(f"  Type: {entity['type']}")
            print(f"  Predicted: {entity['predicted_entity']}")
            print(f"  Score: {entity['final_score']:.4f}")
            print(f"  Coherence: {entity['coherence']:.4f}")
            print(f"  Top 3: {entity['top_3_candidates']}")
            print()
    else:
        print(f"Error: {response.text}")
    print("-" * 80)

if __name__ == "__main__":
    # Test health
    test_health()
    
    # Test examples
    examples = [
        "Apple introduced the new iPhone after Tim Cook spoke in California.",
        "Microsoft CEO Satya Nadella announced Azure updates in Seattle.",
        "Barack Obama was born in Hawaii and served as President in Washington.",
    ]
    
    for text in examples:
        # Test with heuristic
        test_entity_linking(text, method="heuristic_global")
        
        # Test with biencoder
        test_entity_linking(text, method="biencoder_global")

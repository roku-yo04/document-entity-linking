"""
Simple Gradio App for Entity Linking Demo
Chỉ cần chạy: python app_gradio.py
"""

import gradio as gr
import sys
import os
import random
import numpy as np
import torch

# Set random seeds for reproducibility
random.seed(42)
np.random.seed(42)
torch.manual_seed(42)
if torch.cuda.is_available():
    torch.cuda.manual_seed_all(42)
import random

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.model_service import entity_linking_service
from backend.pipeline_core import run_pipeline, format_results_for_api
import pandas as pd

# Load models khi start
print("🚀 Loading models... (chỉ lần đầu, mất 30-60s)")
entity_linking_service.load_all()
print("✅ Models loaded! Ready to go!")

# Example texts
EXAMPLES = [
    "Apple introduced the new iPhone after Tim Cook spoke in California. Microsoft CEO Satya Nadella announced Azure updates in Seattle.",
    "Barack Obama was born in Hawaii and served as President in Washington. He met with Angela Merkel in Berlin to discuss climate change.",
    "Lionel Messi played for Barcelona before moving to Paris Saint-Germain. Cristiano Ronaldo scored goals for Manchester United and Real Madrid.",
    "Albert Einstein developed the theory of relativity at Princeton University. Marie Curie won Nobel Prizes in Physics and Chemistry in Paris.",
    "Steven Spielberg directed Jurassic Park for Universal Pictures. Tom Hanks starred in Forrest Gump, which won Academy Awards in Los Angeles.",
    "Elon Musk founded Tesla and SpaceX in California. Jeff Bezos started Amazon in Seattle and launched Blue Origin.",
    "Google was founded by Larry Page and Sergey Brin at Stanford University in California. The company is now part of Alphabet Inc.",
    "Michael Jordan is a professor at UC Berkeley and works on machine learning. Michael Jordan won multiple NBA championships as a basketball player.",
]

def analyze_text(text, method):
    """Analyze text and return results"""
    if not text or len(text.strip()) == 0:
        return pd.DataFrame(), "⚠️ Vui lòng nhập văn bản!"
    
    try:
        # Get models and resources
        resources = entity_linking_service.get_models_and_resources()
        
        # Run pipeline
        mentions_with_candidates = run_pipeline(
            text=text,
            method=method,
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
        
        if not results:
            return pd.DataFrame(), "ℹ️ Không tìm thấy entities trong văn bản."
        
        # Convert to DataFrame
        df = pd.DataFrame(results)
        
        # Rename columns
        df = df.rename(columns={
            'mention': 'Mention',
            'type': 'Type',
            'predicted_entity': 'Entity',
            'final_score': 'Score',
            'coherence': 'Coherence',
            'top_3_candidates': 'Top 3'
        })
        
        status = f"✅ Found {len(results)} entities"
        return df, status
        
    except Exception as e:
        return pd.DataFrame(), f"❌ Error: {str(e)}"

def random_example():
    """Return random example text"""
    return random.choice(EXAMPLES)

def load_file(file):
    """Load text from uploaded file"""
    if file is None:
        return ""
    try:
        with open(file, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        return f"Error reading file: {str(e)}"

# Create Gradio interface - CLEAN & SIMPLE
with gr.Blocks(title="Entity Linking Demo") as demo:
    
    gr.Markdown("# 🔗 Entity Linking Demo")
    
    with gr.Row():
        with gr.Column(scale=2):
            text_input = gr.Textbox(
                label="Input Text",
                placeholder="Enter English text or upload a .txt file...",
                lines=6,
                value=EXAMPLES[0]
            )
        with gr.Column(scale=1):
            file_upload = gr.File(
                label="Upload .txt file",
                file_types=[".txt"]
            )
            method_dropdown = gr.Radio(
                label="Method",
                choices=["heuristic_global", "biencoder_global"],
                value="biencoder_global"
            )
    
    with gr.Row():
        analyze_btn = gr.Button("🚀 Analyze", variant="primary")
        random_btn = gr.Button("🎲 Random")
        clear_btn = gr.Button("🗑️ Clear")
    
    status_text = gr.Textbox(show_label=False, interactive=False)
    
    results_table = gr.Dataframe(
        label="Results",
        wrap=True
    )
    
    gr.Markdown("**Pipeline:** Input → NER → Candidate Gen → Ranking → Coherence → Output")
    
    # Event handlers
    analyze_btn.click(
        fn=analyze_text,
        inputs=[text_input, method_dropdown],
        outputs=[results_table, status_text]
    )
    
    random_btn.click(
        fn=random_example,
        inputs=[],
        outputs=[text_input]
    )
    
    clear_btn.click(
        fn=lambda: ("", pd.DataFrame(), ""),
        inputs=[],
        outputs=[text_input, results_table, status_text]
    )
    
    file_upload.change(
        fn=load_file,
        inputs=[file_upload],
        outputs=[text_input]
    )

# Launch
if __name__ == "__main__":
    print("\n" + "="*60)
    print("🎉 Entity Linking Demo - Gradio Version")
    print("="*60)
    print("\n📝 Đang khởi động server...")
    print("🌐 Browser sẽ tự động mở sau vài giây...")
    print("\n💡 Tip: Lần đầu analyze mất 30-60s, lần sau nhanh hơn!")
    print("="*60 + "\n")
    
    demo.launch(
        server_name="127.0.0.1",
        server_port=7860,
        share=False,
        inbrowser=True  # Tự động mở browser
    )

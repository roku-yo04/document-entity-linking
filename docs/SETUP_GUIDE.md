# Setup Guide - Entity Linking Demo

## Quick Start

### 1. Clone Repository
```bash
git clone https://github.com/your-username/document-entity-linking.git
cd document-entity-linking
```

### 2. Create Virtual Environment
```bash
python -m venv venv
venv\Scripts\activate  # Windows
```

### 3. Install Dependencies
```bash
pip install -r requirements_gradio.txt
```

### 4. Copy Model Files
⚠️ **IMPORTANT:** Model files are NOT in Git (too large)

Copy `backend/resources/` folder from original machine or download from shared drive.

### 5. Run Application
```bash
RUN_GRADIO.bat
```

Open browser: http://127.0.0.1:7860

## Troubleshooting

### Error: "Model files not found"
- Ensure `backend/resources/entity_linking_model/` exists
- Copy from original machine

### Error: "No module named 'transformers'"
```bash
pip install transformers sentence-transformers
```

### Error: Output shows "null" values
- Models not loaded correctly
- Re-copy model files
- Restart server

# Entity Linking Web Demo

A web-based entity linking system that identifies and links named entities in text to a knowledge base.

## Features

- **Named Entity Recognition (NER)**: Detect mentions in text
- **Entity Linking**: Link mentions to knowledge base entities
- **Two Ranking Methods**:
  - Heuristic (rule-based, fast)
  - Biencoder (semantic similarity, accurate)
- **Document-level Coherence**: Improve accuracy using context
- **Web Interface**: Easy-to-use Gradio interface

## Quick Start

```bash
# 1. Clone repository
git clone https://github.com/your-username/document-entity-linking.git
cd document-entity-linking

# 2. Setup environment
python -m venv venv
venv\Scripts\activate
pip install -r requirements_gradio.txt

# 3. Copy model files (see docs/SETUP_GUIDE.md)

# 4. Run application
RUN_GRADIO.bat
```

Open browser: http://127.0.0.1:7860

## Documentation

- [Setup Guide](docs/SETUP_GUIDE.md) - Detailed setup instructions
- [How to Run](HOW_TO_RUN.md) - Running the application

## Project Structure

```
├── backend/
│   ├── resources/          # Model files (not in Git)
│   ├── main.py            # FastAPI backend
│   ├── model_service.py   # Model loading
│   └── pipeline_core.py   # Entity linking pipeline
├── docs/                  # Documentation
├── app_gradio.py          # Gradio web interface
├── requirements_gradio.txt
└── RUN_GRADIO.bat
```

## Requirements

- Python 3.8+
- 4GB+ RAM
- Model files (see Setup Guide)

## License

See [LICENSE](LICENSE) file.

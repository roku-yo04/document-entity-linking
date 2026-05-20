# Entity Linking Backend API

## Mục tiêu

Backend API cho hệ thống Entity Linking ở cấp độ document. API nhận văn bản tiếng Anh, phát hiện các named entities và liên kết chúng với các thực thể trong knowledge base (Wikipedia).

## Cấu trúc thư mục

```
backend/
├── main.py                 # FastAPI application chính
├── schemas.py              # Pydantic models cho request/response
├── model_service.py        # Service quản lý models và resources
├── pipeline_core.py        # Logic pipeline Entity Linking
├── requirements.txt        # Python dependencies
├── README.md              # File này
├── resources/
│   └── entity_linking_model/
│       ├── ner_model/              # Model NER đã train
│       ├── biencoder_model/        # Model bi-encoder đã train
│       ├── alias_dict.pkl          # Dictionary ánh xạ alias -> entities
│       ├── entity_list.pkl         # Danh sách tất cả entities
│       ├── bm25_index.pkl          # BM25 index cho retrieval
│       ├── curated_candidates.json # Candidates được chọn thủ công
│       ├── entity_descriptions.json # Mô tả các entities
│       ├── entity_aliases.json     # Aliases của entities
│       ├── config.json             # Cấu hình pipeline
│       └── manifest.json           # Metadata
└── notebook_reference/
    └── test.ipynb          # Notebook tham khảo
```

## Cài đặt và chạy Backend

### Bước 1: Tạo virtual environment

```bash
cd backend
python -m venv venv
```

### Bước 2: Kích hoạt virtual environment

**Windows:**
```bash
venv\Scripts\activate
```

**Linux/Mac:**
```bash
source venv/bin/activate
```

### Bước 3: Cài đặt dependencies

```bash
pip install -r requirements.txt
```

**Lưu ý:** Quá trình cài đặt có thể mất vài phút do cần tải PyTorch và transformers.

### Bước 4: Đảm bảo có models và resources

Đảm bảo folder `backend/resources/entity_linking_model/` chứa đầy đủ:
- `ner_model/` - Model NER
- `biencoder_model/` - Model bi-encoder
- Các file `.pkl` và `.json`

Nếu chưa có, bạn cần train hoặc copy từ nơi khác vào.

### Bước 5: Chạy server

```bash
uvicorn main:app --reload
```

Server sẽ chạy tại: **http://localhost:8000**

API docs tự động: **http://localhost:8000/docs**

## API Endpoints

### 1. Health Check

**GET /**

Response:
```json
{
  "message": "Entity Linking API is running"
}
```

### 2. Entity Linking

**POST /api/link**

Request body:
```json
{
  "text": "Apple introduced the new iPhone after Tim Cook spoke in California.",
  "method": "biencoder_global"
}
```

Parameters:
- `text` (string, required): Văn bản cần phân tích
- `method` (string, required): Phương pháp ranking
  - `"heuristic_global"`: Sử dụng heuristic scoring
  - `"biencoder_global"`: Sử dụng bi-encoder semantic similarity

Response:
```json
{
  "text": "Apple introduced the new iPhone after Tim Cook spoke in California.",
  "method": "biencoder_global",
  "results": [
    {
      "mention": "Apple",
      "type": "ORG",
      "predicted_entity": "Apple_Inc.",
      "final_score": 4.1026,
      "coherence": 0.6809,
      "top_3_candidates": "Apple_Inc. (4.103) | Apple_(symbolism) (3.555) | Apple_A4 (3.200)"
    },
    {
      "mention": "iPhone",
      "type": "PRODUCT",
      "predicted_entity": "IPhone",
      "final_score": 3.8521,
      "coherence": 0.7123,
      "top_3_candidates": "IPhone (3.852) | IPhone_6 (3.201) | IPhone_X (2.987)"
    }
  ]
}
```

### 3. Detailed Health Check

**GET /api/health**

Response:
```json
{
  "status": "ready",
  "models_loaded": true,
  "message": "All models loaded"
}
```

## Pipeline Entity Linking

### 1. NER (Named Entity Recognition)

Phát hiện các mentions trong văn bản và phân loại chúng (PER, ORG, LOC, MISC).

**Model:** Transformers NER pipeline (BERT-based)

### 2. Candidate Generation

Tạo danh sách các entity candidates cho mỗi mention sử dụng 3 chiến lược:

1. **Alias Dictionary Lookup**: Tra cứu trong dictionary ánh xạ alias → entities
2. **Curated Candidates**: Sử dụng candidates được chọn thủ công (nếu có)
3. **BM25 Retrieval**: Tìm kiếm entities tương tự bằng BM25

### 3. Candidate Ranking

#### 3.1. Heuristic Ranking (`heuristic_global`)

Tính điểm dựa trên:
- Exact match với mention
- Partial match
- Có trong alias dictionary
- Có description
- String similarity

#### 3.2. Bi-encoder Ranking (`biencoder_global`)

Sử dụng SentenceTransformer để:
- Encode mention + context
- Encode entity (name + description + aliases)
- Tính cosine similarity

### 4. Document-level Coherence

Điều chỉnh điểm của entities dựa trên coherence với các entities khác trong document:

```
global_score = local_score + λ_coherence × avg_coherence
```

- `local_score`: Điểm từ ranking
- `avg_coherence`: Coherence trung bình với các entities khác
- `λ_coherence`: Hệ số (mặc định 0.3)

Coherence được tính bằng cosine similarity giữa entity embeddings.

## Cấu hình

File `config.json` trong `resources/entity_linking_model/`:

```json
{
  "lambda_coherence": 0.3,
  "top_k_candidates": 30
}
```

- `lambda_coherence`: Trọng số cho document coherence
- `top_k_candidates`: Số lượng candidates tối đa cho mỗi mention

## Lưu ý quan trọng

### Load models lần đầu

Khi server khởi động lần đầu, việc load models có thể mất **30-60 giây**. Sau đó, models được cache và các request tiếp theo sẽ nhanh hơn.

### Fallback models

Nếu không tìm thấy models local, hệ thống sẽ tự động tải models mặc định:
- NER: `dslim/bert-base-NER`
- Bi-encoder: `all-MiniLM-L6-v2`

### Không commit models lên Git

Models và resources rất nặng (có thể vài GB). **KHÔNG** commit folder `backend/resources/entity_linking_model/` lên GitHub.

Thêm vào `.gitignore`:
```
backend/resources/entity_linking_model/
```

### Memory requirements

- Minimum RAM: 4GB
- Recommended RAM: 8GB+
- Models sẽ sử dụng ~2-3GB RAM khi loaded

## Troubleshooting

### Lỗi: Models not found

Đảm bảo folder `backend/resources/entity_linking_model/` tồn tại và chứa đầy đủ files.

### Lỗi: CORS

Nếu frontend không gọi được API, kiểm tra CORS settings trong `main.py`. Mặc định cho phép:
- http://localhost:5173
- http://localhost:3000

### Lỗi: Out of memory

Giảm `top_k_candidates` trong `config.json` hoặc tăng RAM.

### Server chậm

- Lần đầu load models sẽ chậm
- Các request sau sẽ nhanh hơn
- Nếu vẫn chậm, kiểm tra CPU/RAM usage

## Development

### Chạy với auto-reload

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Test API với curl

```bash
curl -X POST "http://localhost:8000/api/link" \
  -H "Content-Type: application/json" \
  -d '{"text": "Apple CEO Tim Cook announced new products.", "method": "biencoder_global"}'
```

### Xem logs

Logs sẽ hiển thị trong terminal khi chạy server. Level mặc định: INFO.

## Tech Stack

- **FastAPI**: Web framework
- **Transformers**: NER models
- **Sentence-Transformers**: Bi-encoder models
- **rank_bm25**: BM25 retrieval
- **Pandas/Numpy**: Data processing
- **Pydantic**: Data validation
- **Uvicorn**: ASGI server

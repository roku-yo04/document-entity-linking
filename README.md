# 🔗 Entity Linking Web Demo (Gradio)

> **✅ Status**: Fixed & Working (2026-05-20)  
> **🎯 Latest Fix**: Mention detection now matches Colab results 100%  
> **📖 See**: [CHANGELOG.md](CHANGELOG.md) for details

Demo web local cho hệ thống **Document-level Entity Linking** - phát hiện và liên kết các named entities trong văn bản tiếng Anh với knowledge base (Wikipedia).

## 📋 Mục tiêu Project

Xây dựng ứng dụng web demo với Gradio để:
- Nhập văn bản tiếng Anh hoặc upload file `.txt`
- Phát hiện các named entities (người, tổ chức, địa điểm, v.v.)
- Liên kết entities với các thực thể trong knowledge base
- So sánh 2 phương pháp ranking: **Heuristic** và **Bi-encoder**
- Áp dụng **document-level coherence** để cải thiện độ chính xác

**Lưu ý:** Đây là project demo báo cáo với giảng viên, không cần database, authentication, hay deployment.

## 🏗️ Cấu trúc thư mục

```
entity-linking-web-demo/
│
├── backend/                          # Backend logic
│   ├── model_service.py              # Service quản lý models
│   ├── pipeline_core.py              # Logic pipeline Entity Linking
│   ├── requirements.txt              # Python dependencies
│   ├── README.md                     # Hướng dẫn backend
│   │
│   ├── resources/
│   │   └── entity_linking_model/    # Models và resources (KHÔNG commit lên Git)
│   │       ├── ner_model/            # Model NER đã train
│   │       ├── biencoder_model/      # Model bi-encoder đã train
│   │       ├── alias_dict.pkl        # Dictionary ánh xạ alias → entities
│   │       ├── entity_list.pkl       # Danh sách entities
│   │       ├── bm25_index.pkl        # BM25 index
│   │       ├── curated_candidates.json
│   │       ├── entity_descriptions.json
│   │       ├── entity_aliases.json
│   │       ├── config.json
│   │       └── manifest.json
│   │
│   └── notebook_reference/
│       └── test.ipynb                # Notebook tham khảo
│
├── app_gradio.py                     # Gradio UI application
├── requirements_gradio.txt           # Gradio dependencies
├── RUN_GRADIO.bat                    # Script chạy Gradio
├── .gitignore
└── README.md                         # File này
```

## 📦 Cài đặt Models và Resources

### Bước 1: Chuẩn bị folder entity_linking_model

Bạn cần có folder `backend/resources/entity_linking_model/` chứa:

```
entity_linking_model/
├── ner_model/              # Model NER (transformers)
├── biencoder_model/        # Model bi-encoder (sentence-transformers)
├── alias_dict.pkl          # Dictionary ánh xạ alias → entities
├── entity_list.pkl         # Danh sách tất cả entities
├── bm25_index.pkl          # BM25 index cho retrieval
├── curated_candidates.json # Candidates được chọn thủ công
├── entity_descriptions.json # Mô tả các entities
├── entity_aliases.json     # Aliases của entities
├── config.json             # Cấu hình pipeline
└── manifest.json           # Metadata
```

### Bước 2: Copy models vào đúng vị trí

```bash
# Copy folder entity_linking_model vào backend/resources/
cp -r /path/to/your/entity_linking_model backend/resources/
```

**Lưu ý quan trọng:**
- Folder này có thể rất nặng (vài GB)
- **KHÔNG** commit lên Git (đã có trong `.gitignore`)
- Nếu không có models, backend sẽ tự động tải models mặc định từ HuggingFace

## 🚀 Chạy ứng dụng Gradio

### Bước 1: Cài đặt dependencies

```bash
pip install -r requirements_gradio.txt
```

**Lưu ý:** Quá trình cài đặt có thể mất 5-10 phút do cần tải PyTorch và transformers.

### Bước 2: Chạy ứng dụng

**Windows:**
```bash
RUN_GRADIO.bat
```

**Linux/Mac:**
```bash
python app_gradio.py
```

Ứng dụng sẽ chạy tại: **http://localhost:7860**

**Lưu ý:** Lần đầu tiên load models có thể mất **30-60 giây**. Các request sau sẽ nhanh hơn.

## 🎨 Sử dụng Gradio UI

### Giao diện

Gradio cung cấp giao diện web đơn giản với:
- **Text Input:** Nhập văn bản hoặc upload file `.txt`
- **Method Selection:** Chọn phương pháp ranking
  - `Heuristic Global`: Heuristic scoring
  - `Bi-encoder Global`: Bi-encoder semantic similarity
- **Analyze Button:** Phân tích văn bản
- **Results Table:** Hiển thị kết quả dạng bảng

### Kết quả

Kết quả hiển thị các cột:
- **Mention:** Mention được phát hiện
- **Type:** Loại entity (PER, ORG, LOC, MISC)
- **Predicted Entity:** Entity được dự đoán
- **Final Score:** Điểm cuối cùng
- **Coherence:** Điểm coherence
- **Top 3 Candidates:** 3 candidates hàng đầu

## 🧠 Giải thích Pipeline

### 1. NER (Named Entity Recognition)

Phát hiện các mentions trong văn bản và phân loại:
- **PER**: Person (người)
- **ORG**: Organization (tổ chức)
- **LOC**: Location (địa điểm)
- **MISC**: Miscellaneous (khác)

**Model:** Transformers NER pipeline (BERT-based)

### 2. Candidate Generation

Tạo danh sách entity candidates cho mỗi mention bằng 3 chiến lược:

1. **Alias Dictionary Lookup**: Tra cứu trong dictionary ánh xạ alias → entities
2. **Curated Candidates**: Sử dụng candidates được chọn thủ công
3. **BM25 Retrieval**: Tìm kiếm entities tương tự bằng BM25

### 3. Candidate Ranking

#### 3.1. Heuristic Ranking

Tính điểm dựa trên:
- ✅ Exact match với mention
- ✅ Partial match
- ✅ Có trong alias dictionary
- ✅ Có description
- ✅ String similarity

#### 3.2. Bi-encoder Ranking

Sử dụng **SentenceTransformer** để:
- Encode mention + context
- Encode entity (name + description + aliases)
- Tính **cosine similarity**

### 4. Document-level Coherence

Điều chỉnh điểm của entities dựa trên coherence với các entities khác trong document:

```
global_score = local_score + λ_coherence × avg_coherence
```

- `local_score`: Điểm từ ranking
- `avg_coherence`: Coherence trung bình với các entities khác
- `λ_coherence`: Hệ số (mặc định 0.3)

**Coherence** được tính bằng cosine similarity giữa entity embeddings.

## ⚙️ Cấu hình

File `backend/resources/entity_linking_model/config.json`:

```json
{
  "lambda_coherence": 0.3,
  "top_k_candidates": 30
}
```

- `lambda_coherence`: Trọng số cho document coherence
- `top_k_candidates`: Số lượng candidates tối đa cho mỗi mention

## 📝 Lưu ý quan trọng

### Load models lần đầu

⏱️ Khi server khởi động lần đầu, việc load models có thể mất **30-60 giây**. Sau đó, models được cache và các request tiếp theo sẽ nhanh hơn.

### Fallback models

Nếu không tìm thấy models local, hệ thống sẽ tự động tải models mặc định:
- **NER:** `dslim/bert-base-NER`
- **Bi-encoder:** `all-MiniLM-L6-v2`

### Không commit models lên Git

⚠️ Models và resources rất nặng (có thể vài GB). **KHÔNG** commit folder `backend/resources/entity_linking_model/` lên GitHub.

Đã được thêm vào `.gitignore`:
```
backend/resources/entity_linking_model/
backend/venv/
frontend/node_modules/
```

### Memory requirements

- **Minimum RAM:** 4GB
- **Recommended RAM:** 8GB+
- Models sẽ sử dụng ~2-3GB RAM khi loaded

## 🛠️ Tech Stack

- **Gradio**: Web UI framework
- **Transformers**: NER models
- **Sentence-Transformers**: Bi-encoder models
- **rank_bm25**: BM25 retrieval
- **Pandas/Numpy**: Data processing
- **PyTorch**: Deep learning framework

## 🐛 Troubleshooting

### Ứng dụng không chạy được

**Lỗi: Models not found**
- Đảm bảo folder `backend/resources/entity_linking_model/` tồn tại
- Hoặc để tự động tải models mặc định

**Lỗi: Out of memory**
- Giảm `top_k_candidates` trong `config.json`
- Tăng RAM
- Đóng các ứng dụng khác

**Lỗi: Port already in use**
- Đổi port trong `app_gradio.py`: `demo.launch(server_port=7861)`

### Ứng dụng chậm

- Lần đầu load models sẽ chậm (30-60s)
- Các request sau sẽ nhanh hơn
- Nếu vẫn chậm, kiểm tra CPU/RAM usage

## 📚 Tài liệu tham khảo

- [Gradio Documentation](https://www.gradio.app/docs/)
- [Transformers Documentation](https://huggingface.co/docs/transformers)
- [Sentence-Transformers Documentation](https://www.sbert.net/)

## 👨‍💻 Development

### Chạy với share link (public)

```python
# Trong app_gradio.py
demo.launch(share=True)
```

Gradio sẽ tạo public URL để chia sẻ.

## 📄 License

Project này dành cho mục đích học tập và demo.

---

**Chúc bạn demo thành công! 🎉**

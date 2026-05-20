# 🚀 Hướng dẫn chạy Entity Linking Demo

## ⚡ Cách nhanh nhất (Khuyến nghị)

### Bước 1: Double-click file này
```
RUN_GRADIO.bat
```

### Bước 2: Đợi load models (30-60s lần đầu)
```
Loading models...
✓ NER model loaded
✓ Bi-encoder model loaded
✓ All models and resources loaded successfully!
```

### Bước 3: Trình duyệt tự động mở
```
🌐 Browser sẽ tự động mở: http://localhost:7860
```

### Bước 4: Test thử!
- Nhập text hoặc upload file `.txt`
- Click **🚀 Analyze**
- Xem kết quả!

---

## 🔧 Cách chạy thủ công (Nếu .bat không hoạt động)

### Windows:
```bash
cd backend
venv\Scripts\activate
cd ..
python app_gradio.py
```

### Mac/Linux:
```bash
cd backend
source venv/bin/activate
cd ..
python app_gradio.py
```

---

## 📝 Test nhanh (Không cần UI)

```bash
python test_quick.py
```

Kết quả sẽ hiển thị trong terminal:
```
✅ FOUND 8 ENTITIES:

1. Mention: 'Apple'
   Entity: Apple_Inc.
   Score: 3.8512
   ...
```

---

## 🎯 Test case mẫu

### Input:
```
Apple introduced the new iPhone after Tim Cook spoke in California. 
Microsoft CEO Satya Nadella announced Azure updates in Seattle.
```

### Expected Output (8 entities):
1. Apple → Apple_Inc.
2. iPhone → IPhone
3. Tim Cook → Tim_Cook
4. California → California
5. Microsoft → Microsoft
6. Satya Nadella → Satya_Nadella
7. Azure → Microsoft_Azure
8. Seattle → Seattle

---

## ❓ Troubleshooting

### Lỗi: "No module named 'transformers'"
```bash
pip install -r requirements_gradio.txt
```

### Lỗi: "venv not found"
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
cd ..
```

### Lỗi: "Port 7860 already in use"
- Đóng terminal cũ đang chạy Gradio
- Hoặc sửa port trong `app_gradio.py`: `server_port=7861`

### Lỗi: "Models not found"
- Kiểm tra folder `backend/resources/entity_linking_model/` có đầy đủ files không
- Cần có: `ner_model/`, `biencoder_model/`, `*.pkl`, `*.json`

---

## 🛑 Dừng ứng dụng

Nhấn `Ctrl + C` trong terminal

---

## 📚 Tài liệu thêm

- **CHANGELOG.md**: Chi tiết các fix và cập nhật
- **QUICK_START.md**: Hướng dẫn siêu ngắn gọn
- **README.md**: Tổng quan project
- **backend/README.md**: Chi tiết backend

---

## ✅ Checklist trước khi chạy

- [ ] Đã cài Python 3.8+
- [ ] Đã có folder `backend/resources/entity_linking_model/`
- [ ] Đã cài dependencies: `pip install -r requirements_gradio.txt`
- [ ] Đã tạo venv trong `backend/venv/`

Nếu tất cả đều OK → Chạy `RUN_GRADIO.bat` 🎉

---

**Last Updated**: 2026-05-20  
**Status**: ✅ Working perfectly!

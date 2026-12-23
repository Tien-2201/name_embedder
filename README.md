# Name Embedder

Ứng dụng Flask so sánh tên bằng embedding đa ngôn ngữ, cosine similarity và PCA.

## Chạy trên Windows

Trong thư mục dự án, dùng Python 3.10 trở lên:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Mở http://127.0.0.1:5000. Lần đầu cần Internet để tải mô hình
`paraphrase-multilingual-MiniLM-L12-v2`. Mô hình được lưu trong bộ nhớ đệm của Hugging Face.

## Thao tác

1. Nhập tên của bạn ở ô đầu tiên và tên 3 người khác vào các ô còn lại.
2. Bấm Phân tích để xem vector, cosine, người gần nhất và PCA 3D, 2D.
3. Chuyển giữa "So sánh với tên mốc" và "So sánh giữa các tên với nhau".
4. Bấm "Phóng to" ở hình 3D để xem toàn cửa sổ; nhấn Esc để thu nhỏ.
5. Tải vector (JSON) hoặc báo cáo HTML.

Cosine được tính trên embedding gốc đã chuẩn hóa. PCA phục vụ trực quan hóa và có thể làm mất thông tin. Với dưới 4 tên, các trục PCA còn thiếu được đặt bằng 0. Embedding của tên riêng có thể không phản ánh tốt sự giống nhau về chính tả.

## Cấu trúc

- `app.py` — máy chủ và API.
- `analysis.py` — chuẩn hóa, embedding, cosine, PCA và xếp hạng.
- `charts.py` — biểu đồ và báo cáo HTML.
- `templates/`, `static/` — giao diện.
- `tests/` — kiểm thử với vector cố định.

## Kiểm thử

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Các bài kiểm thử dùng vector cố định nên không tải mô hình.

# Kiến trúc

```mermaid
flowchart LR
    C[Case và mong đợi] --> E[Bộ chấm theo lượt]
    T[Trace JSONL] --> P[Kiểm schema và nhóm theo ID]
    P --> E
    E --> B[So nhãn gold và baseline]
    E --> H[Áp dụng review]
    B --> R[HTML và JSON]
    H --> R
```

`io.py` kiểm ranh giới và giữ số dòng. `core.py` chỉ nhận case và sự kiện đã quan sát. `report.py` tổng hợp kết quả, hiển thị mong đợi cạnh trace và tạo liên kết đến từng dòng. CLI lắp các phần này và giữ bản nhận diện đầu vào bằng SHA-256.

Thí nghiệm NLU dùng unigram và bigram từ vựng, trọng số TF-IDF tính trên train. Router chuẩn hóa vector, lấy tâm từng lớp rồi chọn cosine cao nhất. Nếu không có đặc trưng chung, router trả unknown. `cascade.py` đưa câu chuẩn và ASR vào cùng router để tìm lượt đổi kết quả intent. Hành động thực thi vẫn lấy từ trace của hệ thống được kiểm thử.

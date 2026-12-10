# Kết quả đã đo · 10/12/2026

Chạy evaluator, bộ kiểm thử tự động và thí nghiệm router trên máy Windows. Bộ demo có 22 lượt, trong đó 12 FAIL, 7 PASS và 3 REVIEW. Baseline đọc màn hình bắt 2/12 lỗi. Evaluator theo trace bắt 12/12. Báo cáo lưu [HTML](../demo-report/report.html) và [JSON có ma trận nhầm lẫn](../demo-report/results.json).

Router đúng 14/18 câu giữ riêng, macro-F1 0,806. Trong các lỗi thực tế của lần chạy này, “cho gió to lên” bị xếp vào chỉnh nhiệt độ, “đây là ca khúc nào” trả unknown. Cả train và test đều nhỏ, tự soạn và cân bằng theo intent. Trên 20 cặp transcript mô phỏng của bộ trace, router đúng intent 20/20 ở cả hai đầu vào. Nhiều lượt dùng lại cùng câu. V11 cho thấy intent đúng vẫn có thể che lỗi đảo hành động.

Đã cấu hình workflow chạy test trên Windows và Linux, sau đó chạy gate so gold. Kết quả hiện có là chạy local. Bản demo chỉ có nguồn sự kiện mô phỏng. Chưa đo WER từ audio, độ trễ, điều khiển trên xe, đánh giá độc lập hay tác động vận hành.

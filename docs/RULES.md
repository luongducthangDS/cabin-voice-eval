# Quy tắc chấm

| Bằng chứng | Quyết định |
|---|---|
| Sai intent, đảo từ hành động/phủ định, sai/thừa hành động hoặc sai lời đã quan sát | FAIL, kể cả khi trace bị cắt |
| Thu đủ lượt nhưng thiếu sự kiện bắt buộc | FAIL |
| Trace thiếu đầu hoặc cuối, chưa có bằng chứng lỗi | REVIEW |
| WER từng câu trên 0,5, các kiểm tra khác đạt | REVIEW |
| Đủ bằng chứng và mọi kiểm tra đạt | PASS |

So lời sau chuẩn hóa Unicode NFC, chữ thường và tách từ theo khoảng trắng/dấu câu. Giữ dấu tiếng Việt. Cả hai kênh phản hồi phải thuộc danh sách cho phép. Danh sách theo từng case phải bao phủ các cách diễn đạt hợp lệ. Hành động so đúng giá trị, thứ tự và số lần. Kiểm tra ASR ưu tiên từ phủ định và từ chỉ hành động. Với câu ngắn, đổi một từ có thể đảo nghĩa dù WER thấp.

WER toàn tập bằng tổng số lần chèn, xóa, thay chia cho tổng số đơn vị trong các câu tham chiếu có ASR. Báo riêng số lượt thiếu ASR. Phép tách đơn giản có thể đếm hai tiếng của một từ ghép tiếng Việt thành hai đơn vị.

Gold độc lập với trường dự đoán của evaluator và chỉ dùng sau khi chấm. Human review có thể đặt PASS, FAIL hoặc N/A và có quyền quyết định kết quả cuối. Kết quả tự động vẫn được lưu để đo regression.

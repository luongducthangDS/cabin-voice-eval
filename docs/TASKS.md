# Phần phát triển tiếp

1. Tự thu âm các câu demo trên thiết bị cá nhân, ghi điều kiện micro, tiếng ồn và tốc độ nói. Giữ riêng người nói giữa tập phát triển và tập kiểm tra.
2. Chạy một ASR trên bộ audio đó và chuyển bản chép lời sang trace v1. Đo lại WER, coverage và độ nhạy của intent với lỗi ASR.
3. Nhờ người thứ hai gán nhãn mù cho một tập mới có paraphrase, yêu cầu phủ định, mất tín hiệu và hội thoại nhiều lượt. Báo cáo nhầm lẫn PASS/FAIL/REVIEW trên tập đó.

# Thu và chấm một đợt kiểm tra trong cabin

## Chuẩn bị audio · KAN-7

Để thu qua micro Windows, mở `Thu-am-cabin.cmd`. Bộ 18 câu × 2 điều kiện, cách nghe lại và lệnh so hai model nằm trong [phiếu thu KAN-7](THU_AM_KAN7.md). Với bản thu có sẵn, có thể nhập kế hoạch thủ công như dưới đây.

Sao chép `examples/cabin/plan.template.jsonl` vào một thư mục riêng trong `runs/`. Mẫu có bốn lượt và hai mã người nói. Trước khi thu, chốt người nào thuộc dev hay test. Khi thu, ghi mỗi lượt thành một WAV PCM16 mono 16 kHz, điền vị trí micro và tiếng ồn quan sát được vào hai trường đang để trống. Sửa câu tham chiếu theo lời thực sự nghe được. Đặt đường dẫn WAV tương đối với kế hoạch. Dùng mã ẩn danh cho người nói.

```powershell
python -m cabin_eval.cabin_manifest --plan runs/session/plan.jsonl --split dev --out runs/session/dev.jsonl
python -m cabin_eval.cabin_manifest --plan runs/session/plan.jsonl --split test --out runs/session/test.jsonl
```

Mỗi lệnh kiểm cả kế hoạch, đối chiếu hash đã khai báo nếu có, bắt WAV trống hoặc bị cắt, bản sao trùng hash và người nói trùng giữa hai tập. Tệp đầu ra chứa SHA-256 cho từng clip và dùng trực tiếp được với `cabin_eval.transcribe --manifest`. Chỉ dùng dev để điều chỉnh router. Chạy hai model trên cùng manifest test đã chốt theo [quy trình ASR](AUDIO.md).

## Bằng chứng theo lượt · KAN-8

Bộ mẫu `examples/cabin/bench-observations.jsonl` mô phỏng bốn lượt. Khi chạy với thiết bị, xuất từng quan sát vào một dòng JSON có `turn_id`, `event` và `value` cho sự kiện mang giá trị. Lưu bản xuất gốc. Các giá trị `action.applied` đến từ trạng thái đã thực thi, `display.observed` từ chữ nhìn thấy trên màn hình và `speaker.observed` từ lời nghe ở loa. Bản ghi ý định, lời nhắc TTS và lệnh gửi tới bộ điều khiển chỉ chứng minh hệ thống đã yêu cầu hành động. Dùng `turn.closed` khi việc thu các kênh hoàn tất. Khi mất kết nối, giữ lượt mở để bộ chấm nhận ra phần bằng chứng thiếu.

Chạy từ gốc repo, với thư mục `runs/` đã tạo và các đường dẫn đầu ra mới.

```powershell
python -m cabin_eval.evidence --cases examples/cabin/cases.jsonl --observations examples/cabin/bench-observations.jsonl --out runs/bench.trace.jsonl
python -m cabin_eval --cases examples/cabin/cases.jsonl --trace runs/bench.trace.jsonl --out runs/bench-report
```

Mở `runs/bench-report/report.html`. Số dòng trong kết luận trùng số dòng của bản xuất quan sát, kể cả khi nguồn có dòng trống. Lượt C03 yêu cầu 23 độ và cả màn hình lẫn loa đều báo 23, nhưng trạng thái thực thi ghi 25. Lượt C04 dừng sau khi nhận intent, nên còn thiếu bằng chứng để kết luận.

## Gán nhãn mù · KAN-9

Dùng bộ câu mới ở `examples/cabin/cases.jsonl` để chạy thử quy trình. Có cách nói khác của “tạm dừng nhạc”, câu phủ định tiếp nối lượt trước và lệnh nhiệt độ phụ thuộc ngữ cảnh. Với tập thực địa, thay cả `--cases` lẫn `--trace` bằng dữ liệu của phiên tương ứng.

```powershell
python -m cabin_eval.blind_review packet --cases examples/cabin/cases.jsonl --trace runs/bench.trace.jsonl --out runs/ratings-a.jsonl
Copy-Item runs/ratings-a.jsonl runs/ratings-b.jsonl
```

Mỗi người nhận một bản trắng, đọc yêu cầu và quan sát rồi điền mã riêng vào `reviewer`, kết luận vào `gold` và lý do vào `reason`. Dùng PASS khi đủ bằng chứng cho mọi tiêu chí, FAIL khi có bằng chứng sai hoặc thiếu sự kiện bắt buộc trong lượt đã thu trọn, REVIEW khi dữ liệu chưa đủ để kết luận. Hai người chốt phiếu trước khi mở báo cáo của bộ chấm hoặc xem phiếu của nhau.

```powershell
python -m cabin_eval.blind_review compare --cases examples/cabin/cases.jsonl --trace runs/bench.trace.jsonl --first runs/ratings-a.jsonl --second runs/ratings-b.jsonl --out runs/agreement.json
```

Báo cáo ghi tổng số lượt, số đồng thuận, ID và nhãn của từng bất đồng. Ma trận trong `agreed_scores.confusion` dùng hàng cho nhãn người chấm đã thống nhất và cột cho dự đoán phần mềm. Hai phiếu phải bao phủ đủ ID, có mã người chấm khác nhau, và khớp hash của cùng phiên.

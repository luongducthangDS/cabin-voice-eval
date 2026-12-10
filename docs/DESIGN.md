# Hợp đồng đầu vào v1

Tất cả file đầu vào là UTF-8 JSONL, mỗi dòng chứa một object. ID định danh một lượt duy nhất. Có thể xen kẽ sự kiện của nhiều ID trong cùng trace. Bộ đọc bảo toàn số dòng gốc kể cả khi có dòng trống.

**cases.jsonl** quy định một câu tham chiếu, một intent, danh sách hành động đã thực thi theo thứ tự và các cách phản hồi chấp nhận được. Danh sách hành động rỗng nghĩa là yêu cầu không có tác dụng phụ.

```json
{"id":"T1","command":"Tắt nhạc","intent":"media.pause","actions":["media=paused"],"replies":["Đã dừng nhạc."]}
```

**trace.jsonl** ghi sự kiện quan sát. Mỗi lượt có tối đa một `start`, `asr`, `intent`, `end`. `action`, `display`, `playback` có thể lặp. `playback` là lời gắn với tín hiệu hệ thống phát âm thanh. Để xác minh loa thực sự phát đúng cần thu âm riêng. `action` là xác nhận thực thi từ nguồn sự kiện. Adapter cho thiết bị phải phân biệt gửi yêu cầu và xác nhận thực thi.

```jsonl
{"id":"T1","kind":"start"}
{"id":"T1","kind":"asr","value":"tắt nhạc"}
{"id":"T1","kind":"intent","value":"media.pause"}
{"id":"T1","kind":"action","value":"media=paused"}
{"id":"T1","kind":"display","value":"Đã dừng nhạc."}
{"id":"T1","kind":"playback","value":"Đã dừng nhạc."}
{"id":"T1","kind":"end"}
```

Quy ước `end` sau `start` xác nhận đã thu trọn cửa sổ quan sát của lượt. Nếu nguồn bị ngắt hoặc nghi mất sự kiện giữa lượt, adapter phải bỏ mốc `end`. Lượt vắng toàn bộ sự kiện vẫn có mặt trong kết quả.

**gold.jsonl** là đầu vào tùy chọn để đo bộ chấm. Ví dụ một dòng là `{"id":"T1","gold":"PASS"}`. Gold bao phủ đúng tập ID trong cases. Tệp review tùy chọn chỉ chứa các lượt đã duyệt. Mỗi quyết định có người chịu trách nhiệm và lý do. [Ví dụ review](../examples/review.sample.jsonl).

```sh
python -m cabin_eval --cases examples/cases.jsonl --trace examples/trace.jsonl --gold examples/gold.jsonl --reviews examples/review.sample.jsonl --out runs/review-demo
```

Thư mục sau `--out` phải mới. Mã thoát 0 khi thực thi thành công, 1 khi bật `--check-gold` và kết quả tự động lệch gold, 2 khi đầu vào hoặc đường dẫn không hợp lệ. Một ca FAIL được bắt đúng là thành công của bài hồi quy bộ chấm.

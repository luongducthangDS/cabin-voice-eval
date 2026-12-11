# Phiếu thu cabin · KAN-7

## Mở trong cabin

Trên laptop Windows, giải nén cả thư mục dự án rồi mở **Thu-am-cabin.cmd**. Máy hiện tại đã có Python, whisper.cpp và cả hai model. Trên laptop khác, phần thu chỉ cần Windows và Python 3.11 trở lên. Có thể dùng micro tích hợp hoặc micro USB. Với máy đang dùng, mục **Microphone Array** là đầu vào tích hợp.

1. Đỗ xe, đặt micro cố định. Nhập mã người nói (ví dụ S01), vị trí micro và khoảng cách đến miệng. Dùng một thư mục phiên riêng cho mỗi người. Phiên mặc định nằm ở `runs/cabin-01/`.
2. Chọn hai điều kiện có thể lặp lại và ghi đúng thực tế, ví dụ **A** — đóng kính, tắt quạt và **B** — đóng kính, bật quạt mức 3. Đọc đủ 18 câu ở A, sau đó đổi sang B và đọc lại. Tool đảo thứ tự ở lượt B. Giữ cùng thiết bị, vị trí và giọng nói tự nhiên.
3. Nhấn **Enter**, đợi dòng **ĐANG THU**, đọc đúng câu trên màn hình trong cửa sổ 5 giây. Với số nhiệt độ, đọc chữ như phiếu. Nhấn **L** để nghe lại, **S** để lưu, **R** để thu lại nếu đọc nhầm, mất đầu câu hoặc bị vỡ tiếng. Nên nghe clip đầu của mỗi điều kiện. **Q** để nghỉ. Lần mở tiếp theo bắt đầu ở câu chưa lưu.
4. Sau clip thứ 36, nhấn **Enter** để chạy Whisper Base và PhoWhisper Small. Nếu muốn chạy về sau, nhấn **Q**. Mang toàn bộ thư mục phiên gồm `plan.jsonl` và `wav/` về máy có model.

## Phiếu đọc

| Mã | Đọc thành tiếng | Intent tham chiếu |
|---|---|---|
| P01 | Mở điều hòa giúp mình | `climate.power` |
| P02 | Chỉnh nhiệt độ về hai mươi hai độ | `climate.temperature` |
| P03 | Tăng quạt thêm một nấc | `fan.adjust` |
| P04 | Tắt nhạc | `media.pause` |
| P05 | Đừng tắt nhạc | `media.cancel` |
| P06 | Bài đang phát tên là gì | `media.title` |
| P07 | Tắt điều hòa nhé | `climate.power` |
| P08 | Đặt máy lạnh ở hai mươi lăm độ | `climate.temperature` |
| P09 | Hạ quạt xuống một mức | `fan.adjust` |
| P10 | Dừng bài hát này lại | `media.pause` |
| P11 | Khoan, đừng bật nhạc lên | `media.cancel` |
| P12 | Cho tôi biết tựa bài này | `media.title` |
| P13 | Bật máy lạnh trong xe | `climate.power` |
| P14 | Cho tôi mức hai mươi ba độ | `climate.temperature` |
| P15 | Cho quạt lên mức ba | `fan.adjust` |
| P16 | Tắt nhạc đang phát giúp tôi | `media.pause` |
| P17 | Hủy lệnh tắt nhạc | `media.cancel` |
| P18 | Đây là bài hát gì vậy | `media.title` |

Bộ này kiểm 6 intent, mỗi intent có 3 cách nói. Một người đọc cả hai lượt tạo được 36 clip, toàn bộ dành cho test. Có thể so hai model trên người nói và hai điều kiện này. Để đánh giá thêm người nói, tạo phiên mới với `--session`. Khi cần tinh chỉnh router, dùng người nói khác cho dev.

## Chạy trên máy có model

Mở PowerShell tại thư mục gốc dự án. Nếu đã thu trên máy khác, chép nguyên phiên vào `runs/cabin-01` hoặc chỉ định thư mục vừa chép bằng `--session`.

```powershell
.\Thu-am-cabin.cmd compare --session runs/cabin-01
```

Kiểm hoặc chọn thiết bị cho một phiên khác bằng các lệnh sau.

```powershell
.\Thu-am-cabin.cmd devices
.\Thu-am-cabin.cmd record --session runs/cabin-S02
```

Chương trình chốt `test.jsonl` sau khi kiểm đủ toàn bộ WAV trong kế hoạch. Cả hai nhánh dùng cùng manifest, hash audio và router. Phiên giữ `base/` và `pho-small/` với cài đặt, transcript, raw output. Báo cáo `comparison.json` cho biết WER toàn bộ (tính trên tổng số từ tham chiếu), số đúng intent, ma trận PASS/FAIL/REVIEW đầu vào và kết quả từng clip. Các ID bắt đầu bằng B1 và B2 tương ứng hai điều kiện. Khi decoder dừng giữa chừng, chạy lại cùng lệnh để tiếp tục.

Máy hiện tại đã có bộ giải mã và trọng số trong `runs/audio-input/`. Trên máy khác, có thể copy thư mục `whisper/Release/` cùng hai tệp `base.bin` và `ggml-phowhisper-small-q5_1.bin` theo đúng cấu trúc này, hoặc truyền `--assets` trỏ tới thư mục chứa chúng. Công cụ kiểm SHA-256 theo benchmark trước khi chạy. [Cấu hình ASR đã dùng](../benchmarks/vkyc-phowhisper-small/REPLAY.md)

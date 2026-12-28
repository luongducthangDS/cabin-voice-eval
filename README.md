# Cabin Voice Eval

Bộ kiểm thử offline cho trợ lý giọng nói tiếng Việt trong khoang xe. Nếu người dùng yêu cầu 23 độ, màn hình hiện “Đã đặt 23 độ” nhưng bộ điều khiển nhận 32 độ, một bài test chỉ so câu trả lời sẽ cho qua. Mở ca **V08** trong [báo cáo demo](demo-report/report.html) để xem lệnh thực thi và dòng trace làm căn cứ đánh trượt.

Dự án portfolio độc lập, viết mới bằng Python. Bộ hồi quy 22 lượt dùng trace tự tạo. Thí nghiệm audio riêng chạy Whisper tiếng Việt trên bản ghi công khai của 12 người nói.

## Benchmark audio thật

Trên 36 bản ghi của ba lệnh ngắn, Whisper Base đạt WER 80,2%. Khi thay câu chuẩn bằng transcript ASR, router sau bản sửa “tắt nhạc” đúng intent 36/36 với câu chuẩn và 9/36 với transcript (trước sửa lần lượt 24 và 8). Kiểm thử đầu vào trên transcript có 4 PASS, 30 FAIL và 2 REVIEW. Ví dụ “tắt điều hòa” bị nghe thành “tắc điều hòa”, giữ đúng intent nhưng mất từ hành động. [Báo cáo và clip cụ thể](benchmarks/vkyc-base/REPORT.md) · [Chạy lại từ WAV](docs/AUDIO.md)

PhoWhisper Small trên cùng 36 WAV đưa WER xuống 30,2%, nhận đúng 26 intent và chuyển 16/30 ca FAIL cũ sang PASS. Một ca PASS cũ chuyển sang FAIL. [So sánh theo clip và lệnh tái lập](benchmarks/vkyc-phowhisper-small/REPORT.md)

## Chạy demo

Từ thư mục dự án, dùng Python 3.11 trở lên. Chỉ cần thư viện chuẩn. Trên Windows có thể dùng `py -3` thay cho `python` nếu máy đã cài Python Launcher và interpreter.

```sh
python -m cabin_eval --check-gold
python -m unittest discover -s tests -v
python -m cabin_eval.nlu
python -m cabin_eval.nlu --predict "quạt nhẹ đi một nấc"
python -m cabin_eval.cascade
```

Lệnh đầu in đường dẫn HTML trong một thư mục mới dưới `runs/`. Mở bằng trình duyệt, chọn V08 rồi nhấn số dòng ở bước `action`. File `results.json` cùng thư mục lưu các phép kiểm, nguồn bằng chứng, quyết định của người duyệt nếu có và SHA-256 của đầu vào. [Xem hợp đồng dữ liệu và cách thay trace](docs/DESIGN.md).

## Kết quả tái lập

| Phép đo | Kết quả | Ý nghĩa |
|---|---:|---|
| Chỉ đối chiếu màn hình | Bắt 2/12 ca lỗi | Cho PASS nhầm 10 ca có nhãn FAIL |
| Kiểm tra trace theo lượt | Bắt 12/12 ca lỗi | Trên cả 22 ca, khớp 7 PASS, 12 FAIL, 3 REVIEW |
| WER trên transcript mô phỏng có mặt | 4/89 = 4,49% | 20/22 lượt có ASR. Khoảng trắng là ranh giới đơn vị đếm |
| Router intent TF-IDF | 14/18 đúng, macro-F1 0,806 | 24 câu huấn luyện, 18 câu giữ riêng, 6 intent. Baseline lớp phổ biến đạt 3/18 |

22 ca là các fixture hồi quy có chủ đích, dùng lại 7 câu lệnh để cô lập từng lỗi. 18 câu test của router là một tập khác. Bộ chấm và các fixture được phát triển trong cùng dự án. Khi trích kết quả, hãy giữ nguyên phạm vi dữ liệu tổng hợp này.

## Ba ca nên xem

- **V08** cho thấy màn hình, giọng trả lời và hành động có thể mâu thuẫn.
- **V17** dừng sau khi có intent. Kết luận REVIEW phản ánh thiếu bằng chứng cho phần còn lại của lượt.
- **V19** cũng bị cắt nhưng đã ghi được hành động sai. Tool giữ FAIL và trỏ đến dòng đã quan sát.
  
Trong lệnh `cascade`, cùng một router nhận hai đầu vào cho mỗi lượt có ASR, lần lượt là câu chuẩn và bản chép lời. Ở V11, “bật” bị nghe thành “tắt” nhưng cả hai đều thuộc `climate.power`. Router có thể đúng intent trong khi phép kiểm từ hành động vẫn phát hiện lỗi.

## Tài liệu

- [Thu WAV trong cabin, kiểm bằng chứng và chấm mù](docs/CABIN.md)

- [Mục tiêu và phạm vi](docs/PRD.md) · [Kiến trúc](docs/ARCHITECTURE.md) · [Schema và ví dụ](docs/DESIGN.md)
- [Quy tắc chấm](docs/RULES.md) · [Kết quả và giới hạn](docs/PROGRESS.md) · [Bước phát triển tiếp](docs/TASKS.md)

## Nguồn dữ liệu và model

- Bản ghi và nhãn lệnh lấy từ [VKYC](https://github.com/nmnhut/vkyc-data) (MPL-2.0). Repo không kèm file âm thanh, chỉ lưu manifest, mã người nói ẩn danh của bộ dữ liệu và transcript do model sinh ra.
- Nhận dạng giọng nói chạy bằng [whisper.cpp](https://github.com/ggml-org/whisper.cpp) với Whisper Base và [PhoWhisper Small](https://huggingface.co/vinai/PhoWhisper-small).

## Giấy phép

Code phát hành theo [MIT](LICENSE). Mã bản ghi và nhãn lệnh lấy từ VKYC trong `benchmarks/` giữ giấy phép MPL-2.0 của bộ dữ liệu gốc.

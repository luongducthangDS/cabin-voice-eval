# Chạy ASR tiếng Việt và đo ảnh hưởng đến kiểm thử

Thí nghiệm gồm 36 WAV tiếng người thật, lấy từ ba thư mục **recordings** của VKYC. Mỗi người trong 12 người nói đọc cả ba lệnh. Nhãn văn bản là tên lệnh do tác giả bộ dữ liệu cung cấp. Ánh xạ sang hai intent của Cabin Voice Eval được định nghĩa trong `scripts/prepare_vkyc.py`. Điều kiện micro, tiếng ồn, vùng giọng và trạng thái xe chưa được kiểm soát. [Dữ liệu VKYC và quy ước nhãn](https://github.com/nmnhut/vkyc-data)

## Xem kết quả hoặc chấm lại offline

[Báo cáo theo clip](../benchmarks/vkyc-base/REPORT.md) · [Kết quả máy đọc](../benchmarks/vkyc-base/router-fix/impact.json) · [Transcript Whisper](../benchmarks/vkyc-base/hypotheses.jsonl)

Từ thư mục dự án, lệnh sau chỉ dùng Python 3.11+ và các tệp đã lưu. Đối chiếu với `benchmarks/vkyc-base/router-fix/impact.json`. Để tái lập bản trước sửa, thêm `--tfidf-only` vào lệnh đầu và chọn thư mục đầu ra mới, rồi đối chiếu với `benchmarks/vkyc-base/result/impact.json`.

```sh
python -m cabin_eval.audio_eval --manifest benchmarks/vkyc-base/manifest.jsonl --hypotheses benchmarks/vkyc-base/hypotheses.jsonl --out runs/replay-audio
python -m cabin_eval --cases benchmarks/vkyc-base/manifest.jsonl --trace runs/replay-audio/asr.trace.jsonl
```

Nhánh A đưa câu tham chiếu vào router. Nhánh B đưa transcript Whisper vào cùng router. Hai nhánh dùng cùng intent đích và cùng quy tắc trong `core.evaluate`. Mỗi clip có đúng một cặp. WER tính trên tổng số tiếng phân tách bằng khoảng trắng/dấu câu, sau chuẩn hóa Unicode NFC và chữ thường. Transcript rỗng được tính toàn bộ là phép xóa. Nếu thiếu kết quả decoder hoặc sai hash WAV, phép đo dừng để tránh bỏ sót ca khó.

**Kết quả test đầu vào** chấm từ hành động/phủ định, tỷ lệ lệch từ và intent. Đổi từ hành động hoặc sai intent dẫn tới FAIL. Nếu chỉ lệch hơn nửa số tiếng, kết quả là REVIEW. **Kết quả toàn trace** còn đòi bằng chứng thực thi, hiển thị và phát loa. Thí nghiệm chỉ quan sát ASR và chạy router, nên những lượt chưa phát hiện lỗi sẽ là REVIEW ở cấp toàn trace. Hai file trace xuất ra dùng được với CLI chính. Độ đúng của nhãn intent tổng quát và việc giữ được lệnh bật/tắt là hai phép kiểm riêng.

## Chạy lại từ WAV trên Windows x64

Lệnh PowerShell sau tải ba kho bản ghi, CLI CPU và model đa ngôn ngữ Base Q5_1. Dung lượng tải khoảng 170 MB. Script chọn clip so khớp ba Git blob ID của archive. Bước chọn lấy giao các speaker ID, xếp theo SHA-256 của chuỗi cố định và lấy 12 ID đầu. Với mỗi speaker và lệnh, lấy một tên file theo cùng quy tắc. Việc chọn mẫu độc lập với đầu ra Whisper. [CLI whisper.cpp v1.8.2](https://github.com/ggml-org/whisper.cpp/releases/tag/v1.8.2) · [Model và mã SHA-256](https://huggingface.co/ggerganov/whisper.cpp/blob/main/ggml-base-q5_1.bin)

```powershell
$asset = 'runs/audio-input'
New-Item -ItemType Directory -Force $asset | Out-Null
foreach ($name in 'mo_dieu_hoa','tat_dieu_hoa','tat_nhac') {
    curl.exe -fL "https://raw.githubusercontent.com/nmnhut/vkyc-data/main/recordings/$name.zip" -o "$asset/$name.zip"
    if ($LASTEXITCODE) { throw "Download failed for $name" }
}
curl.exe -fL https://github.com/ggml-org/whisper.cpp/releases/download/v1.8.2/whisper-bin-x64.zip -o "$asset/cli.zip"
curl.exe -fL https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base-q5_1.bin -o "$asset/base.bin"
if ((Get-FileHash "$asset/cli.zip").Hash -ne 'b1514ebc099765e39fa37eb780b92a140a94c86bb0b3b3d98226b38825979732') { throw 'CLI hash mismatch' }
if ((Get-FileHash "$asset/base.bin").Hash -ne '422f1ae452ade6f30a004d7e5c6a43195e4433bc370bf23fac9cc591f01a8898') { throw 'Model hash mismatch' }
Expand-Archive "$asset/cli.zip" "$asset/whisper"
python scripts/prepare_vkyc.py --archives $asset --out runs/vkyc-36
python -m cabin_eval.transcribe --manifest runs/vkyc-36/manifest.jsonl --cli "$asset/whisper/Release/whisper-cli.exe" --model "$asset/base.bin" --out runs/asr-base-36
python -m cabin_eval.audio_eval --manifest runs/vkyc-36/manifest.jsonl --hypotheses runs/asr-base-36/hypotheses.jsonl --out runs/audio-impact
```

ASR chạy từng clip trên CPU 4 luồng, ép ngôn ngữ `vi`, không truyền prompt hay câu đáp án. Khi bị gián đoạn, chạy lại riêng lệnh `transcribe` với cùng tham số để tiếp tục. Mỗi transcript lưu SHA-256 của WAV và file JSON gốc từ Whisper. Giữ model, WAV và các JSON gốc trong `runs/` trên máy.

Để dùng bản thu cá nhân, chuẩn bị WAV PCM 16-bit mono 16 kHz và manifest theo [ví dụ](../benchmarks/vkyc-base/manifest.jsonl). Trường `wav` tính từ thư mục manifest, `sha256` là hash của toàn bộ tệp WAV. Gán trước `command`, `intent`, `actions` và `replies` theo ca kiểm thử. Sau đó chạy hai lệnh `transcribe` và `audio_eval` với manifest mới.

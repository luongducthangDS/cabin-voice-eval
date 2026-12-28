# Chạy lại phép so PhoWhisper Small và Whisper Base

Chạy từ thư mục gốc của Cabin Voice Eval. Bộ so sánh ghép theo ID và kiểm tra hash WAV ở cả hai bộ transcript. Nó tính lại hai nhánh bằng cùng router và cùng quy tắc chấm. Cột FAIL → PASS dùng kết quả test **đầu vào** của Whisper Base sau bản sửa router ở commit `d6322ef`. File JSON xuất ra chứa cả 36 dòng để tra lời nghe được và quyết định trước, sau.

## Chấm lại offline

```sh
python -m cabin_eval.compare_asr --manifest benchmarks/vkyc-base/manifest.jsonl --baseline benchmarks/vkyc-base/hypotheses.jsonl --candidate benchmarks/vkyc-phowhisper-small/hypotheses.jsonl --out runs/compare-phowhisper.json
```

Tạo thư mục `runs/` nếu chạy trên checkout mới. Chọn tên tệp đầu ra mới cho mỗi lần chạy.

## Nhận dạng lại từ WAV

Chuẩn bị 36 WAV, whisper.cpp CPU v1.8.2 và thư mục `runs/audio-input` theo [hướng dẫn audio](../../docs/AUDIO.md). Tải bản chuyển đổi GGML Q5_1 của PhoWhisper Small từ Byteview vào thư mục đó. Bản so dùng trọng số tinh chỉnh tiếng Việt của VinAI và truyền `-nt` theo hướng dẫn của bên chuyển đổi. [Model gốc](https://huggingface.co/vinai/PhoWhisper-small) · [Bản chuyển đổi và SHA-256](https://huggingface.co/byteview-co/zizi-models)

```powershell
$asset = 'runs/audio-input'
$model = "$asset/ggml-phowhisper-small-q5_1.bin"
curl.exe -fL https://huggingface.co/byteview-co/zizi-models/resolve/main/ggml-phowhisper-small-q5_1.bin -o $model
if ($LASTEXITCODE) { throw 'Download failed' }
if ((Get-FileHash $model).Hash -ne 'c93fb04f6f586de4eb9b82501f371d4b0bdd033e266264a5ab4f787dea25343e') { throw 'Model hash mismatch' }
python -m cabin_eval.transcribe --manifest runs/vkyc-36/manifest.jsonl --cli "$asset/whisper/Release/whisper-cli.exe" --model $model --no-timestamps --out runs/asr-phowhisper-small-36
python -m cabin_eval.compare_asr --manifest runs/vkyc-36/manifest.jsonl --baseline benchmarks/vkyc-base/hypotheses.jsonl --candidate runs/asr-phowhisper-small-36/hypotheses.jsonl --out runs/compare-from-wav.json
```

Cả hai model dùng CLI có cùng SHA-256, ngôn ngữ `vi`, CPU 4 luồng, mỗi lượt một file, không truyền câu chuẩn hay danh sách lệnh cho decoder. Baseline dùng chế độ timestamp mặc định ở lần chạy gốc. Kết quả so sánh bao gồm khác biệt trọng số, kích thước model và chế độ timestamp.

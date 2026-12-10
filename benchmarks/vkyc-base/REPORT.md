# Audio thật làm thay đổi kết quả Cabin Voice Eval thế nào?

## Sau khi sửa router cho lệnh “tắt nhạc”

Chấm lại theo ID trên cùng manifest, transcript Whisper và tiêu chí QC. Router mới nhận diện lệnh trực tiếp “tắt nhạc” và các biến thể lịch sự là `media.pause`, còn “đừng tắt nhạc” và “hủy lệnh tắt nhạc” là `media.cancel`. Các đầu vào khác đi qua router TF-IDF cũ. Bản sửa được thiết kế sau khi thấy lỗi ở bộ này. 12 lượt câu chuẩn “tắt nhạc” cùng dùng một câu của 12 người nói.

| Phép đo trên 36 clip | Trước | Sau |
|---|---:|---:|
| Đúng intent với câu chuẩn | 24 | 36 |
| Đúng intent với transcript ASR | 8 | 9 |
| PASS / FAIL / REVIEW đầu vào sau ASR | 3 / 31 / 2 | 4 / 30 / 2 |

Chỉ clip `tat_nhac-073` đổi quyết định với transcript thực tế, từ FAIL sang PASS. Whisper ghi đúng “Tắt nhạc”. 11 clip “tắt nhạc” còn lại vẫn FAIL. Kết quả hai nhóm điều hòa giữ nguyên ở từng clip.

Cả 36 ca PASS đầu vào khi dùng câu chuẩn. Khi thay bằng transcript Whisper, **30 ca FAIL** gồm 27 ca sai intent và 3 ca vẫn đúng intent nhưng mất từ “tắt” (`tat_dieu_hoa-096`, `-041`, `-094`). Hai ca khác chuyển sang REVIEW vì lệch hơn nửa số tiếng. WER vẫn là 77/96. Phép so này đo tác động của transcript trong router và bộ chấm hiện tại. [Kết quả 36 cặp sau sửa](router-fix/impact.json)

## Số đo ban đầu với router TF-IDF

Whisper Base Q5_1 đã nhận dạng **36/36 WAV** với tổng thời lượng 74,91 giây. Trên cùng 36 lượt, router đúng intent **24/36 khi đọc câu chuẩn** và **8/36 khi đọc transcript ASR**. Có 16 lượt chuyển từ đúng sang sai, 0 lượt từ sai sang đúng. Trong 24 lượt vượt qua bài test đầu vào với câu chuẩn, ASR làm **19 lượt chuyển sang FAIL** và **2 lượt chuyển sang REVIEW**.

## Kết quả theo câu

| Câu tham chiếu | Clip | Lỗi ASR / số tiếng chuẩn | Đúng intent với câu chuẩn | Đúng intent sau ASR | Test đầu vào sau ASR |
|---|---:|---:|---:|---:|---|
| mở điều hòa | 12 | 29/36 | 12 | 3 | 2 PASS, 9 FAIL, 1 REVIEW |
| tắt điều hòa | 12 | 28/36 | 12 | 5 | 1 PASS, 10 FAIL, 1 REVIEW |
| tắt nhạc | 12 | 20/24 | 0 | 0 | 12 FAIL |
| **Tổng** | **36** | **77/96** | **24** | **8** | **3 PASS, 31 FAIL, 2 REVIEW** |

WER toàn bộ là **80,2%**, có 3/36 transcript khớp hoàn toàn sau chuẩn hóa. Router đổi nhãn ở 25 lượt. Trong đó 16 lượt mất intent đúng, 9 lượt đổi từ một nhãn sai sang nhãn sai khác. Cả ba mẫu câu đều rất ngắn. Mẫu “mở điều hòa” có nguyên văn trong tập train của router. Bộ này dùng để so hai cách đưa đầu vào cho cùng router, không dùng để ước lượng khả năng tổng quát trên câu lệnh mới.

## Bốn clip giải thích các con số

| Clip | Từ câu chuẩn đến transcript | Tác động |
|---|---|---|
| `mo_dieu_hoa-096` | “mở điều hòa” → “Má đều hoài!” | Mất từ “mở”. Router đi từ `climate.power` đến `unknown`. PASS → FAIL. |
| `tat_dieu_hoa-094` | “tắt điều hòa” → “tắc điều hòa” | Vẫn đúng `climate.power` nhưng mất từ hành động “tắt”. PASS → FAIL. Hai clip khác cũng mất từ hành động trong khi giữ đúng intent. |
| `mo_dieu_hoa-180` | “mở điều hòa” → “Mở đi ngoài.” | “Mở” còn nguyên và intent đúng nhưng 2/3 tiếng sai. PASS → REVIEW. |
| `tat_nhac-073` | “tắt nhạc” → “Tắt nhạc” | ASR nghe đúng. Router vẫn chọn `media.cancel` trong khi ca yêu cầu `media.pause`. FAIL → FAIL. |

Đối với **toàn bộ lượt trợ lý**, CLI chính phát lại trace và cho **24 REVIEW, 12 FAIL** ở nhánh câu chuẩn, **5 REVIEW, 31 FAIL** ở nhánh ASR. Không thu được hành động thực thi, màn hình hoặc loa trong thí nghiệm này. Vì vậy các lượt vượt qua kiểm tra đầu vào vẫn cần bổ sung bằng chứng trước khi kết luận toàn luồng.

## Cách kiểm lại

- [Kết quả chi tiết của cả 36 cặp](result/impact.json) ghi từng transcript, intent đích, hai dự đoán và kết quả từng phép kiểm.
- [Manifest](manifest.jsonl) lưu người nói, đường dẫn WAV trong archive và SHA-256. [Đầu ra decoder](hypotheses.jsonl) lưu transcript, thời lượng và hash từng kết quả thô. [Cấu hình suy luận](settings.json) xác định model và CLI đã chạy.
- [Hướng dẫn chạy từ WAV hoặc chấm lại offline](../../docs/AUDIO.md). 12 người nói được chọn trước theo quy tắc cố định trong cả ba nhóm. Nguồn nhãn câu là thư mục lệnh của bộ dữ liệu. Đây là bản thu lệnh công khai, chưa đo trong cabin. [Nguồn VKYC](https://github.com/nmnhut/vkyc-data)

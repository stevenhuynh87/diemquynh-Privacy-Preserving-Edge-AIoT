# RF-Genesis trên Colab — thử nghiệm chuyển động HDM05

Thời điểm ghi log: 2026-12-24T06:14:25.887812+00:00. Mã RF-Genesis: `3393af632d3c720949442d7b2e9edb026150a999`.
GPU Tesla T4; Python 3.10.22; PyTorch 2.5.1+cu121; CUDA theo PyTorch 12.1; Mitsuba 3.5.2.
Cấu hình mẫu TI1843: 77 GHz, 3 TX, 4 RX, 128 chirp/frame, 256 mẫu ADC/chirp. Chưa xác minh chirp IWR6843 của Taramasco/MM-Fi.

## Phạm vi

Một đoạn HDM05 mm 04-01_01, frame 9783–10023 (từ 1), lấy mỗi 4 frame ở 120 Hz, khoảng thời gian 2 s. Không gán nhãn ngã cho đoạn này.
Tích hợp do trợ lý đề xuất: cập nhật đỉnh SMPL+H trực tiếp, không DMPL; quay (x,y,z) thành (x,z,−y), không hiệu chỉnh sàn.
Đọc khoảng cách ở kênh 0, cường độ ở kênh 1. Chuyển điểm về hệ sensor, nội suy tuyến tính ở pixel hợp lệ chung giữa hai frame. Pixel cùng vị trí chưa chắc là cùng điểm vật chất. Nguồn sáng và tâm sensor khác vị trí.

| Công đoạn | Frame | Hz | Tổng (s) | Trung vị (ms/frame) |
|---|---:|---:|---:|---:|
| Cập nhật mesh và ray tracing | 61 | 30 | 0.816300 | 12.390 |
| Sinh tín hiệu MIMO | 20 | 10 | 38.536953 | 1808.817 |

Điểm phản xạ/frame mesh (min / trung vị / max): 150 / 160 / 179.
MIMO: 1 frame khởi động, một lượt đo; trung bình 1926.848 ms/frame, P95 2415.311 ms/frame.
Riêng MIMO mất 19.27 lần thời lượng đoạn, không gồm ray tracing, chuẩn bị đầu vào, chuyển về CPU và ghi file.
Đỉnh bộ nhớ PyTorch cấp phát trong bước MIMO: 18.979 MiB; chưa đo toàn bộ VRAM. Dung lượng 20 file NPY: 125831680 byte, gồm header.

## Diễn giải

Giữ L2 cho pilot NTU theo Plan B của S02; dùng L1 cho thử nghiệm nhỏ. Đây là đề xuất tạm thời dựa trên chi phí MIMO của một đoạn. Chưa so sánh L1/L2 cùng 5 clip × 1 cảnh E0; không suy ra hệ số nhanh/chậm giữa hai mức.
Chưa xác thực Doppler, độ chính xác vật lý hay độ trễ toàn hệ thống. Cảnh báo Dr.Jit khi thoát tiến trình chưa được điều tra.

## Bằng chứng

Sinh bằng `python sprint1_tools/report_rfgen_hdm05.py`. Kiểm tra file tín hiệu trên Colab: 20 file, 20 SHA-256 khác nhau. Script local chỉ đối chiếu JSON và tính lại thống kê, không đọc lại tín hiệu.

- [benchmark.json](rfgen_hdm05_mimo_20261224T061344868292Z/benchmark.json) — SHA-256: `1e77d47bcd081ee5ebc6452b35716013fb9edaab7e0b94bd8d6a9609da37e963`
- [metadata.json](rfgen_hdm05_trace_20261224T061225029334Z/metadata.json) — SHA-256: `c18430f889379871f12443beb8adf22926e8bcc27112709e07e4d70093940f10`
- [rfgen_output_audit_20261224T061532045327Z.json](rfgen_output_audit_20261224T061532045327Z.json) — SHA-256: `8c999b988f8bdaf8855899cdfe15a9f921207fb6f5af5ddd46630b49c99bd244`

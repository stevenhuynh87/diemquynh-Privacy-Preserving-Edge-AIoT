# E0 — Chi phí radar trên 5 clip NTU

Thử nghiệm do trợ lý đề xuất: so chi phí hai cách tạo dữ liệu trên cùng chuyển động và hình học.
NTU 30 Hz giả định, giữ khớp inferred. Lưới mở từ 240 điểm L2/frame, 320 tam giác, bán kính 0,05 m.
Tâm cảm biến tại gốc, chiều sâu +Z. L1 dùng RF-Genesis đã điều chỉnh, TI1843 mẫu 77 GHz, không SMPL.

| Clip | Frame NTU | Frame MIMO | Trace (s) | MIMO (s) | L2 CPU trung vị (s) |
|---|---:|---:|---:|---:|---:|
| S001C001P001R001A043 | 85 | 28 | 0.774525 | 55.205329 | 0.005831 |
| S001C001P008R001A043 | 63 | 20 | 0.586050 | 39.748550 | 0.004011 |
| S001C001P008R001A006 | 83 | 27 | 0.767974 | 53.608645 | 0.005664 |
| S001C001P008R001A008 | 85 | 28 | 0.783358 | 55.073607 | 0.005671 |
| S001C001P008R001A009 | 63 | 20 | 0.579802 | 39.301834 | 0.004351 |

## Kết quả

- L1 Tesla T4: trace 3.491710 s / 379 frame, MIMO 242.937964 s / 123 frame radar.
- Tổng hai bước 246.429674 s. MIMO 10 Hz chỉ lấy cửa sổ trọn vẹn: 12.3 s trong 12.4667 s chuyển động. Riêng MIMO: 19.751 s tính/s chuyển động.
- Đỉnh cấp phát PyTorch MIMO 20.689 MiB. Đỉnh lấy mẫu toàn GPU (200 ms, có cả tiến trình khác): trace 155, MIMO 209 MiB.
- L2 CPU Intel64 Family 6 Model 166 Stepping 1, GenuineIntel: trung vị tổng ba lượt 0.026247 s / 379 frame, 0.069254 ms/frame nguồn, 0.002105 s tính/s chuyển động.
- Dung lượng: L1 773864832 byte NPY gồm header; L2 1455360 byte mảng radar chưa nén, không header.

## Phạm vi

L1 một lượt sau khởi động, không tính tạo lưới, lưu file và chuyển tín hiệu MIMO về CPU. Trace có chuyển sang NumPy. Cảnh báo Dr.Jit lúc thoát chưa được điều tra.
L2 đo riêng simulate bằng perf_counter_ns sau một lượt làm nóng, loại đọc, kiểm tra, thermal và ghi nén. Cả 5 đầu ra khớp run_01. Trung vị tổng tính theo lượt.
Máy, đầu ra, tần số, phạm vi tính giờ và số lượt khác nhau. Không suy ra hệ số tăng tốc cùng phần cứng, độ chính xác RF, Doppler, độ trễ phát hiện hay hiệu quả nhận diện ngã.
Đề xuất tạm giữ L2 cho pilot lớn, L1 cho đối chiếu nhỏ. Cấu hình IWR6843 của Taramasco/MM-Fi chưa xác minh.

RF-Genesis: `3393af632d3c720949442d7b2e9edb026150a999`. ZIP SHA-256: `276748b90b51b5eb51aac12239a4ea40322ec05f29b73fd5fbf4141c7b8d2513`.
Đã kiểm tra log và thống kê. Các NPY tín hiệu không nằm trong ZIP, chưa đọc lại trên máy local.

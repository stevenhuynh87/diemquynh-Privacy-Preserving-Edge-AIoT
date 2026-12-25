# E0 — L2 bổ sung trên Colab

5 clip NTU, 379 frame, 30 Hz giả định. Giữ khớp inferred. Mỗi frame có 240 điểm XYZ và vận tốc hướng tâm.
CPU: Intel(R) Xeon(R) CPU @ 2.00GHz. GPU: Tesla T4. PyTorch 2.14.1+cu130; NumPy 2.4.6.

| Phép đo | Tổng thời gian (s) | ms/frame nguồn | Đỉnh PyTorch (MiB) |
|---|---:|---:|---:|
| L1 RF-Genesis điều chỉnh, T4, lần trước (1 lượt) | 246.429674 | — | — |
| L2 NumPy laptop, lần trước | 0.026247 | 0.069254 | — |
| L2 NumPy CPU Colab | 0.024244 | 0.063969 | — |
| L2 PyTorch CUDA Colab | 0.048355 | 0.127584 | 2.962 |

Bổ sung do trợ lý đề xuất, không thay kết quả trước. L2: 1 lượt làm nóng, 3 lượt đo, trung vị tổng 5 clip. Không tính đọc, kiểm tra, truyền pose/kết quả giữa máy chủ và GPU, thermal và ghi file. CUDA đồng bộ trước và sau mỗi clip. Đỉnh cấp phát PyTorch gồm đầu vào đã nạp, không phải toàn VRAM.
Sai lệch tối đa cho phép so với L2 laptop: 1e-5 m mỗi tọa độ, 1e-4 m/s vận tốc (đề xuất kiểm tra số học, không phải sai số cảm biến). Dung lượng mảng mỗi bản L2: 1455360 byte.
L1 lần trước gồm trace 379 frame và MIMO 123 frame ở 10 Hz, chưa tính tạo lưới. Không giả định cùng phiên máy. Khác đầu ra và phạm vi tính giờ; không suy ra hệ số tăng tốc thuần phần cứng hay độ chính xác RF.

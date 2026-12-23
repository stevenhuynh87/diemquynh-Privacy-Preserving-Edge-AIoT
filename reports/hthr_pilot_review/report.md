# Kiểm tra ngưỡng chiều cao chuẩn hóa — pilot

Lệnh: `python sprint1_tools/audit_hthr_pilot.py`. Đơn vị: h/h_stand (không thứ nguyên).
Theo hướng dẫn của cố vấn: đối chiếu nằm HDM05 với tư thế không nằm NTU.
Quy tắc thăm dò do trợ lý đề xuất sau khi xem thống kê: lấy trung điểm giữa max nằm HDM05 và min không nằm ADL 17/17 nếu có khoảng trống. Nhạy với cực trị.
Chỉ S001/C001 P001–P004, ADL A006/A008/A009. A043 là clip ngã, chỉ đối chiếu riêng; không dùng để chọn ngưỡng. P005–P008 không tham gia.
Nhãn do người thực hiện rà RGB hoặc hình chiếu skeleton, có trợ lý hỗ trợ diễn giải một số ảnh. Không coi là xác nhận độc lập.
Loại nhãn chưa chắc khỏi thống kê: {'NTU ADL 17/17': 24, 'NTU A043': 177, 'HDM05': 128}.

Max nằm: 0.15574369; min ADL: 0.61610079.
Ngưỡng thử: 0.38592224; lề min ngồi ADL trừ ngưỡng: 0.23017855.

| Nguồn | Nhãn | Người | Frame | Min/P05/Median/P95/Max | Inferred min/median/max | h < 0 | Dưới ngưỡng |
|---|---|---:|---:|---|---|---:|---:|
| HDM05 | nằm | 2 | 734 | 0.051621 / 0.052315 / 0.082970 / 0.132862 / 0.155744 | — | 0 | 734 |
| NTU A043 | cúi | 2 | 51 | 0.285118 / 0.291744 / 0.440790 / 0.713649 / 0.824466 | [1.0, 8.0, 12.0] | 0 | 18 |
| NTU A043 | ngồi | 2 | 18 | -0.184856 / -0.028949 / 0.088995 / 0.245989 / 0.987340 | [1.0, 9.5, 13.0] | 2 | 17 |
| NTU A043 | quỳ | 4 | 103 | -0.076535 / 0.026575 / 0.296333 / 0.349258 / 0.390579 | [4.0, 10.0, 14.0] | 2 | 102 |
| NTU A043 | đứng | 4 | 286 | 0.878191 / 0.957650 / 1.010459 / 1.039096 / 1.044585 | [0.0, 0.0, 4.0] | 0 | 0 |
| NTU ADL 17/17 | cúi | 4 | 30 | 0.757732 / 0.800953 / 0.917425 / 0.973648 / 0.986930 | [0.0, 0.0, 0.0] | 0 | 0 |
| NTU ADL 17/17 | ngồi | 3 | 40 | 0.616101 / 0.628778 / 0.645789 / 0.667449 / 0.676015 | [0.0, 0.0, 0.0] | 0 | 0 |
| NTU ADL 17/17 | đứng | 4 | 389 | 0.868927 / 0.967776 / 1.000821 / 1.042066 / 1.045708 | [0.0, 0.0, 0.0] | 0 | 0 |

Đếm theo frame với h/h_stand < ngưỡng thử, giữ cả giá trị âm. Giá trị âm là COM dưới sàn ước lượng, chưa xác định nguyên nhân.
Thiếu nhóm quỳ đủ 17/17 trong ADL.
HDM05 dùng các đoạn đã sàng lọc, gộp trùng theo người và frame. Z-up giả định, sàn và ánh xạ khớp xấp xỉ. Hai nguồn khác hệ đo.
Frame liên tiếp không độc lập. Đây là số đếm trên dữ liệu hiệu chuẩn, chưa đánh giá độc lập, không phải báo động giả/24 giờ. Không đổi ngưỡng theo mét trong extractor.
SHA-256 và số liệu đầy đủ: `summary.json`.

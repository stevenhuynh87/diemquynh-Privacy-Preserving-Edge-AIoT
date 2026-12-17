# Kiểm tra mặt phẳng gộp NTU S001/C001

Nguồn: s001_c001_adl_tracked_feet.csv
SHA-256 của CSV nguồn: c4b1c17c1e088bd15b6903a4d23768b68457315c6c1045f6bb1d65c00ee35f61
Tham số mặt phẳng: ntu_s001_c001_floor_candidate.json
Đối chiếu RGB chân phải P007: ntu_s001_c001_foot_review.json

Giữ nguyên mặt phẳng. Với mỗi cặp clip–bàn chân, lấy trung vị từng tọa độ
của khớp có tracking state 2, rồi tính khoảng cách tuyệt đối đến mặt phẳng.
Hai cột cuối tóm tắt 12 khoảng cách của từng subject, đơn vị mm.

| Subject | Phương án | Số cặp | Trung vị (mm) | P95 (mm) |
|---|---|---:|---:|---:|
| P001 | Tất cả | 12 | 13,36 | 26,10 |
| P002 | Tất cả | 12 | 12,48 | 26,14 |
| P003 | Tất cả | 12 | 12,77 | 26,82 |
| P004 | Tất cả | 12 | 10,73 | 34,52 |
| P005 | Tất cả | 12 | 11,86 | 24,32 |
| P006 | Tất cả | 12 | 19,09 | 47,40 |
| P007 | Tất cả | 12 | 13,14 | 31,39 |
| P007 | Bỏ 5 mẫu đã đối chiếu RGB | 12 | 13,14 | 31,39 |
| P008 | Tất cả | 12 | 19,24 | 29,96 |

Đã tìm thấy đủ frame 62–66 của FootRight (ID 20), clip S001C001P007R002A006.
Bỏ riêng năm mẫu này không làm đổi hai thống kê P007 ở độ chính xác hiển thị.
Dữ liệu gốc không thay đổi.

Các khoảng cách trên đo độ lệch của khớp chân so với mặt phẳng ứng viên.
Chưa có phép đo sàn độc lập; chưa chọn h_thr.
### Kiểm tra tập dùng để ước lượng mặt phẳng

Từ CSV nguồn đã đối chiếu SHA-256, chỉ dùng P001–P004, hai khớp chân
(ID 16, 20) có tracking state 2: 3.468 mẫu, 48 trung vị clip–bàn chân.
Fit lại theo phương pháp ghi trong JSON tái tạo được pháp tuyến và offset
đã lưu (rtol=0, atol=1e-9). P005–P008 không cần dùng để tái tạo mặt
phẳng; nhóm này đã được xem trong bước thăm dò. Phép kiểm tra xác nhận
khả năng tái tạo, chưa xác nhận độ chính xác so với sàn vật lý.

### Nguồn gốc kết quả chuẩn hóa COM

Kết quả 64 clip, 4.857 frame được tạo trước khi thay giao diện dòng lệnh.
SHA-256 script trong metadata của lần chạy: `03a67633871942925b2bc5f5828957a8329f848ab039396825a6657f6741da4d`.
SHA-256 script đo trên máy sau khi thay: `dfcfd604a9ce2ddd64aae73c560e46153ab00d4c746221a9b11c55868d0024de`.
Trước lần tái chạy ngày 17/12/2026, bản mới chỉ được kiểm tra bằng --help
Chưa chọn h_thr.

Ngày 17/12/2026, đã chạy lại sprint1_tools/normalize_ntu_com.py trên 64 clip S001/C001 (4.857 frame), ghi vào thư mục riêng reports/ntu_s001_c001_normalized_com_recheck/. SHA-256 của frames.csv và clip_summary.csv lần lượt trùng với hai file tương ứng của lần chạy trước. Kết quả này xác nhận khả năng tái tạo hai CSV; chưa xác nhận độ chính xác của mặt sàn hay ngưỡng h_thr.
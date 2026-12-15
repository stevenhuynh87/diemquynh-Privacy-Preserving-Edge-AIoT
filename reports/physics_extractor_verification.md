# Sprint 2 — kiểm chứng lại PhysicsExtractor (03/12/2026)

Nguồn: nhận xét của thầy trong issue S02; công thức theo Planning Mục 7.2
và mô hình COM xấp xỉ ghi trong `docs/physics_formulation.md`.
Các tham số test và cửa sổ thời gian dưới đây là lựa chọn triển khai thử,
chưa phải cấu hình cảm biến hoặc đặc trưng đã được nghiệm thu.

## Kết quả tái lập trên bản code này

Chạy từ gốc repo: `python -m pytest -q tests/test_physics_extractor.py tests/test_ntu_quality.py`.
Kết quả: **22 passed** (18 trường hợp trong file Phần 1, 4 test chất lượng
tracking); các trường hợp parametrized được pytest tính riêng. Trước
bổ sung, file Phần 1 có **10 test pass** khi thầy chạy lại. Đây là các
phạm vi kiểm thử khác nhau, không cộng số của lần chạy cũ vào lần chạy mới.

Chạy `python -m pytest -q tests/` ở môi trường hiện tại: **46 passed,
1 failed, 4 errors**. Năm trường hợp còn lại cần thư mục Taramasco
`data/Taramasco/dataset` chưa có trong bản clone này. Lệnh `python -m
pytest -q` còn thu thập `sprint1_tools/evaluate_thermal_test.py` và lỗi
do môi trường này không cài `torch`. Số 38 pass / 5 lỗi là kết quả thầy nêu trong nhận xét. Đây là số liệu được trích từ nhận xét, không phải kết quả tái chạy để kiểm chứng phiên bản code hiện tại.

## Test động học: dữ liệu tổng hợp, seed 2026

Quỹ đạo rơi tự do: 30 mẫu, 30 fps, h=5−0,5·9,81·t²; SG bậc 2.
Nhiễu, nếu bật, là Gaussian cộng vào h với độ lệch chuẩn 0,001 m.
Sai số tối đa với −gt và −g, và đỉnh `max |a_z|`:

| Nhiễu | SG frame | Sai số v (m/s) | Sai số a (m/s²) | a_peak (m/s²) |
|---|---:|---:|---:|---:|
| Không | 5 | 6,62e−14 | 1,99e−12 | 9,810 |
| Không | 7 | 1,12e−13 | 1,32e−12 | 9,810 |
| Có | 5 | 0,0164 | 0,874 | 10,684 |
| Có | 7 | 0,0188 | 0,308 | 10,118 |

Test đặt atol = 1e−8 (không nhiễu); có nhiễu đặt atol = 0,12 m/s
cho v và 2,5 m/s² cho a. Đây là giới hạn test rộng hơn sai số quan sát
trên seed này, không phải cam kết áp dụng trên dữ liệu NTU.

Va chạm tổng hợp: cùng 30 mẫu/30 fps, rơi theo quỹ đạo trên đến frame
16 (chỉ số Python 15), sau đó h giữ nguyên tức thì. Chỗ nối có đạo hàm
gián đoạn, nên không so gia tốc đúng bằng −g tại va chạm.

| Nhiễu | SG 5 | SG 7 | SG 9 | Giảm 5→7 |
|---|---:|---:|---:|---:|
| Không | 58,159 | 37,138 | 26,946 | 36,14% |
| Có (seed 2026) | 58,467 | 37,185 | 26,921 | 36,40% |

Trên A043 NTU, thầy ghi 15,0 / 6,6 / 4,5 m/s² cho SG 5 / 7 / 9;
đây là số do thầy cung cấp, không tái tính từ clip trong repo. Vì vậy
`a_peak` chưa dùng làm đặc trưng để huấn luyện/đánh giá; cần xử lý
tracking, fps và lựa chọn cửa sổ trên nhóm subject độc lập trước.

## Giao diện và giới hạn

`PhysicsExtractor(joints, fps, tracking_state=None, sg_window_s=0.25,
peak_window_s=0.5, ...)` vẫn nhận hai tham số bắt buộc ban đầu. Mặc định
SG tính theo giây, đổi thành cửa sổ frame lẻ gần nhất (không vượt số
frame sẵn có); `window_length` tường minh tiếp tục được hỗ trợ. Metadata
trả cửa sổ SG hiệu dụng. `a_z` và `a_peak_t` là chuỗi theo frame;
`a_peak_t[i]` lấy max tuyệt đối trong cửa sổ **nhân quả** gồm frame i và
các frame trước, độ dài `ceil(peak_window_s*fps)`; các frame đầu dùng
phần lịch sử có sẵn. `a_peak` vô hướng toàn clip chỉ để tương thích cũ.

`tracking_state` theo mã NTU 0=untracked, 1=inferred, 2=tracked;
`tracking_quality` cho biết COM có đủ 17 khớp tracked, có inferred,
untracked, tọa độ hữu hạn, và chất lượng khớp thân từng frame.
Không nội suy/loại frame; đạo hàm tại frame có khớp inferred vẫn có
thể bị ảnh hưởng. Nếu không đưa tracking state, giá trị là `None`.
Không tự đổi hệ camera hoặc hiệu chỉnh mốc sàn.

## h_thr và công việc đầu Sprint 3

| Giá trị | Nguồn | Trục / mốc sàn | Trạng thái |
|---|---|---|---|
| 0,35 m | Pose nằm tổng hợp v2 local | z-up do người tạo, sàn giả định | Chưa có NPZ trên main; không dùng cho NTU |
| 0,275 m | HDM05 04-01, báo cáo `physics_hthr_amass_pilot.md` | COM từ SMPL+H→NTU xấp xỉ, sàn proxy mesh frame đứng | Ngưỡng thử; lề ngồi ~0,005 m, chưa cross-subject |
| 0,25 m | NTU S001, báo cáo `ntu_com_tracking/threshold_pilot.md` | Camera Y trừ mốc chân theo clip, chưa hiệu chuẩn sàn | Mức thử độ nhạy, không phải h_thr |

Đầu Sprint 3: xác định trục đứng/mặt sàn dùng chung cho setup S001
bằng hàm ngoài extractor; loại/đánh dấu clip có mốc chân không ổn định;
chuẩn hóa `h/h_stand` theo đoạn đứng đủ tracking của mỗi người. Chọn
ngưỡng trên một tập subject, khóa ngưỡng rồi kiểm trên subject khác,
báo false positives ở ngồi/nhặt đồ/nằm chủ động và số frame bị inferred.
Hiện chưa có dữ liệu hiệu chuẩn cần thiết trong repo để làm bước này.

## Phần 2–3: việc tiếp theo

`0,937 ms/frame` là một lượt proxy đường khớp có ghi NPZ, không phải
renderer mesh. Khi có năm NPZ local: chạy ít nhất ba lượt độc lập,
warm-up trước đo, ghi CPU/RAM, phiên bản môi trường và commit; không
suy ra thời gian 500 clip từ số cũ. Thử L1 riêng trên GPU trường và ghi
GPU/driver/CUDA/thời gian/VRAM; giữ L1 là *chưa thử* đến khi có log.
Thông số chirp của MM-Fi/Taramasco vẫn `TBD` nếu không có nguồn gốc.
Lit matrix có 30 dòng theo thầy; bổ sung 10 bài có nguồn và hồ sơ search
trước khi trình gate Research & Novelty, không tự điền bài chưa đọc.

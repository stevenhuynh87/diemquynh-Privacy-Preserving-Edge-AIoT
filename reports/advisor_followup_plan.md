# Theo dõi nhận xét của thầy — 07/12/2026

**[Cấu hình radar · 25/12/2026](chirp_review.md)** — Cả hai bộ dùng IWR6843AOP. MM-Fi đồng bộ 10 Hz; Taramasco báo cáo 8,3 Hz. Thông số chirp gốc vẫn là TBD.

<!-- e0-radar-sync-20261225 -->
**Cập nhật radar · 25/12/2026.** Theo thông tin sinh viên cung cấp ngày 25/12/2026, trường hiện không cấp GPU cho sinh viên. Dự án sử dụng Google Colab hoặc dịch vụ tương tự khi cần GPU. Toàn bộ số đo GPU trong báo cáo này được thực hiện trên Tesla T4 của Google Colab.

Đã chạy L1 RF-Genesis điều chỉnh trên HDM05 và 5 clip NTU. Trên NTU, trace 379 frame và sinh 123 frame MIMO mất 246,429674 s. L2 NumPy laptop: 0,069254 ms/frame; NumPy CPU Colab: 0,063969; PyTorch CUDA Colab: 0,127584. Đề xuất dùng L2 CPU cho pilot, L1 cho tập nhỏ. [Báo cáo và bằng chứng](../pilot_benchmark.md).

## Phạm vi và căn cứ

Đối chiếu trực tiếp main tại `9587035`, nhận xét mới nhất do sinh viên
cung cấp và Planning Mục 5.5, 7.1–7.3, 11, Sprint 2–3.
Ưu tiên phân công mới nhất của thầy: mục 1–3 và 5 sửa trong Sprint 2;
mục 4, 6, 7, 8 lập kế hoạch ngay và làm tiếp đầu Sprint 3.
Không thêm huấn luyện KD, sinh 500 clip hoặc confounder vào đợt sửa này.
Báo cáo này không thay thế xác nhận nghiệm thu của thầy.

## Trạng thái có bằng chứng

| Mục | Đã có mã hoặc bằng chứng | Còn thiếu |
|---|---|---|
| 1 | Các báo cáo phân biệt 10 test cũ với 18 trường hợp physics + 4 tracking mới; ghi kết quả toàn suite theo từng môi trường. Các tham chiếu file local thầy nêu đã được bỏ hoặc ghi giới hạn/lệnh tái tạo. | Không coi các file local là bằng chứng đã có trên GitHub; kết quả benchmark local cần đối chiếu nguồn gốc mã. |
| 2 | Test 30 mẫu, SG 5/7; rơi rồi dừng; có/không nhiễu seed 2026. Bảng độ giảm đỉnh trong physics_extractor_verification.md. | Chưa kết luận a_peak đủ ổn định làm đặc trưng. |
| 3 | a_z, a_peak_t theo frame, SG theo giây; giữ scalar cũ để tương thích. | Cấu hình mặc định là thử nghiệm, chưa hiệu chuẩn. |
| 4 | Bảng 0,35 / 0,275 / 0,25 m và hệ tọa độ/mốc sàn đã có trong physics_extractor_verification.md. | h/h_stand, chọn ngưỡng trên nhóm subject và kiểm nhóm khác chưa thực hiện. |
| 5 | tracking_state tùy chọn, tracking_quality theo frame; không nội suy. | Cờ chất lượng không sửa được khớp inferred hoặc gia tốc nhiễu. |
| 6 | physics/ntu_floor_geometry.py::camera_to_floor_z_up tách khỏi extractor; có tests/test_ntu_floor_geometry.py. | Hàm nhận mặt phẳng từ ngoài; chưa ước lượng/kiểm định mặt sàn gộp S001. |
| 7 | Đã đo L2 hình trụ trên 029ead1, L1 Colab trên HDM05 và NTU, L2 trên laptop và Colab CPU/CUDA. Đã kiểm tra đầu ra 5 clip. | Chirp IWR6843 vẫn TBD. |
| 8 | Workbook docs/lit_matrix.xlsx có các bài đã ghi. | Đếm bản 9587035: 29 dòng có ID và tên bài (hàng 3–31); hàng 1 là tiêu đề, hàng 2 là tên cột. Cần ít nhất 11 bài hợp lệ để đạt 40, sau kiểm tra trùng lặp. |

Số 30 bài trong nhận xét là số thầy báo ở lần kiểm tra trước, không tự
sửa lịch sử thành 29. Kiểm kê trên đây là của bản main vừa đọc.
Kết quả 22 test physics/tracking và 4 test latency do người thực hiện
đã gửi log; không cộng hai số thành số test toàn repo. Phiên kiểm tra
07/12 này chưa chạy lại pytest vì môi trường kiểm tra thiếu pytest.

## Kế hoạch thực hiện phần còn thiếu

Các yêu cầu trong cột giữa là của thầy. Tên manifest, cách lưu evidence
và thứ tự thao tác cụ thể dưới đây là đề xuất tổ chức của trợ lý,
không phải yêu cầu bổ sung hay cấu hình khoa học đã được thầy duyệt.

| Thứ tự | Yêu cầu của thầy | Bước thực hiện và bằng chứng cần có |
|---|---|---|
| 1 | Mục 7: số đo gắn CPU/RAM/commit | Đã đọc diff: bản local là proxy bề mặt trụ, không phải mesh SMPL. Đóng băng mã, ghi cấu hình/đầu vào và chạy warm-up + 3 lần trên cùng phiên bản. Lưu JSON tổng hợp cùng báo cáo; giữ các lần cũ là lịch sử. |
| 2 | Mục 6: mặt sàn gộp theo setup | Kiểm kê clip S001, camera, tracking và bằng chứng sàn; xác minh các clip dùng chung hệ camera trước khi gộp. Dùng hàm chuyển đổi riêng đang có. Ghi mặt phẳng, hướng trục, đơn vị, clip tham gia, clip bị loại và lý do. Chưa chọn thuật toán fit hoặc ngưỡng loại khi chưa xem dữ liệu. |
| 3 | Mục 4: h/h_stand và tách subject | Sau bước sàn, xác định đoạn đứng và tư thế nằm có bằng chứng; ghi h_stand từng subject trong cùng hệ z-up/mốc sàn. Lập danh sách subject chọn ngưỡng và subject kiểm tra không trùng nhau trước khi chọn ngưỡng. Khóa ngưỡng rồi kiểm nhóm còn lại; báo trường hợp thiếu tracking/đoạn đứng. Chưa đặt giá trị ngưỡng mới. |
| 4 | Mục 7: L1 trên Colab T4 — đã đo | Đã ghi thời gian, bộ nhớ và dung lượng. Ghi lại thiết bị khi đổi môi trường. |
| 5 | Mục 7: chirp Taramasco/MM-Fi | Đã rà bài gốc, phụ lục MM-Fi và file local; đã soạn hai thư, chưa gửi. Cần cấu hình thu gốc. |
| 6 | Mục 8: ít nhất 40 bài | Dùng truy vấn/tiêu chí Planning 5.5; ghi truy vấn, ngày tìm, số kết quả/sàng lọc, lý do include/exclude. Đọc nguồn gốc và bổ sung số bài còn thiếu sau khử trùng. Ghi đúng trạng thái đã đọc; không điền kết quả hoặc novelty chỉ từ tiêu đề. |

Mục 4 phụ thuộc bước sàn và dữ liệu local. Mục 7 đã có số đo trên Colab.
Mục 8 và tra chirp có thể tiến hành trong lúc chờ hai điều kiện này.
Chưa ấn định hạn mới thay thầy; báo rõ phần chưa xong sau hạn 06/12.

## Phân biệt lựa chọn triển khai với yêu cầu

Theo thầy: chuỗi 30 mẫu, cửa sổ SG 5/7, có/không nhiễu và seed cố định;
a_peak(t) trượt, SG theo giây; tracking tùy chọn và chưa nội suy.
Do trợ lý đề xuất trong mã hiện tại: seed 2026, nhiễu Gaussian 0,001 m,
atol 0,12 m/s và 2,5 m/s² khi có nhiễu, SG mặc định 0,25 s,
cửa sổ peak 0,5 s, cửa sổ peak lùi và quy tắc làm tròn frame.
Các giá trị này chỉ phục vụ triển khai/test, không phải tham số NTU đã
xác thực. SG đang dùng cửa sổ giữa; chỉ phép max trượt là lùi theo thời
gian, không được mô tả toàn bộ pipeline là suy luận nhân quả trực tuyến.

## Nguồn và quyền sử dụng

Đợt này không đưa ra kết luận mới về license và không tải/chia sẻ lại
dataset hoặc body model. Khi cập nhật quyền sử dụng, phải dẫn trang
license chính thức của đúng tài nguyên hoặc phản hồi tác giả có thể
đối chiếu. License bài báo không mặc nhiên là license dataset/model.
Trạng thái chưa xác minh giữ nguyên, không suy đoán được phép sử dụng.

Các nguồn nội bộ đã đọc: Planning; physics/extractor.py;
physics/ntu_quality.py; physics/ntu_floor_geometry.py;
tests/test_physics_extractor.py; reports/physics_extractor_verification.md;
pilot_benchmark.md; sensor_params.yaml; docs/lit_matrix.xlsx.

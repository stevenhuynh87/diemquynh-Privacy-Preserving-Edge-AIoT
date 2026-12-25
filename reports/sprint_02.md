# Sprint 2 — báo cáo tiến độ (bản nháp, 28/11/2026)

**[Cấu hình radar · 25/12/2026](chirp_review.md)** — Cả hai bộ dùng IWR6843AOP. MM-Fi đồng bộ 10 Hz; Taramasco báo cáo 8,3 Hz. Thông số chirp gốc vẫn là TBD.

Theo yêu cầu cập nhật của thầy ngày 22/11/2026, sprint chưa huấn luyện KD.
Mã extractor, các kết quả E0 và báo cáo thử ngưỡng HDM05 đã được người
thực hiện push lên `main` (báo cáo ngưỡng: commit `3f98f16`).

## 1. PhysicsExtractor — đã có mã và ngưỡng thử; chờ thầy xem

`physics/extractor.py::PhysicsExtractor(joints, fps)` đã có COM theo 14 đoạn
Winter ánh xạ xấp xỉ sang NTU, vận tốc/gia tốc Savitzky–Golay, góc thân và
thời gian dưới ngưỡng. Test rơi tự do lý tưởng với 5 mẫu, 10 fps,
SG cửa sổ 5 frame, đa thức bậc 2, so sánh `v_z=-gt`, `a_z=-g` và
`a_peak=g` với `rtol=0`, `atol=1e-8`. Trước bổ sung, 10 test
trong `tests/test_physics_extractor.py` đạt khi thầy chạy lại;
thầy báo toàn thư mục 38 pass, 5 lỗi do cần dữ liệu local.
Sau bổ sung, kết quả test có lệnh chạy ở
`reports/physics_extractor_verification.md`; không đồng nhất
số lượng test Phần 1 với số lượng test toàn repo.
Đa thức bậc hai lý tưởng không kiểm tra mức hạ đỉnh gia tốc do làm trơn
trên dữ liệu ngã có nhiễu. `docs/physics_formulation.md`
ghi hệ số, giả định và giới hạn. Đã chọn **ngưỡng thử 0,275 m** từ COM
ở các tư thế nằm dự kiến của ba clip HDM05 04-01. Sau khi cố định ngưỡng,
kiểm tra hai chuỗi nằm/ngồi 241 frame và hai chuỗi chuyển tư thế: đứng→ngồi
0/515 frame dưới ngưỡng; đứng→nằm chủ động vượt tại frame 9650 và duy trì
đến cuối (374/772 frame, `T_ground` cuối 3,108 s). Chi tiết cách chọn và
giới hạn nằm trong `reports/physics_hthr_amass_pilot.md` trên GitHub.

HDM05 04-01 không phải clip ngã có nhãn. Ánh xạ SMPL+H→25 khớp NTU và
mốc sàn từ một frame đứng là phép xấp xỉ do trợ lý đề xuất; chưa xác thực
ngưỡng này trên skeleton NTU đã hiệu chuẩn sàn. `h_thr` trong hàm cần
truyền tường minh; không áp dụng 0,275 m cho Camera Y gốc. Báo ngưỡng
pilot để thầy xem sớm, không tuyên bố độ chính xác phát hiện ngã.

Cập nhật sau nhận xét của thầy ngày 03/12: đã bổ sung test rơi 30 mẫu
và va chạm với/không nhiễu; `a_z(t)`, `a_peak_t` theo cửa sổ trượt
nhân quả và `tracking_quality` tùy chọn. Chi tiết giá trị đo, giới hạn
và lệnh chạy ghi trong `reports/physics_extractor_verification.md`.
`a_peak` chưa dùng để huấn luyện; `h_thr` chưa nghiệm thu.

## 2. Pilot E0 — đã đo L1 và L2

<!-- e0-radar-sync-20261225 -->
**Cập nhật radar · 25/12/2026.** Theo thông tin sinh viên cung cấp ngày 25/12/2026, trường hiện không cấp GPU cho sinh viên. Dự án sử dụng Google Colab hoặc dịch vụ tương tự khi cần GPU. Toàn bộ số đo GPU trong báo cáo này được thực hiện trên Tesla T4 của Google Colab.

Đã chạy L1 RF-Genesis điều chỉnh trên HDM05 và 5 clip NTU. Trên NTU, trace 379 frame và sinh 123 frame MIMO mất 246,429674 s. L2 NumPy laptop: 0,069254 ms/frame; NumPy CPU Colab: 0,063969; PyTorch CUDA Colab: 0,127584. Đề xuất dùng L2 CPU cho pilot, L1 cho tập nhỏ. [Báo cáo và bằng chứng](../pilot_benchmark.md).

### Các lần đo gộp trên laptop

Lần đo ban đầu trên laptop với năm clip NTU RGB+D 120, một cảnh: 2 ngã A043 và 3 ADL A006/A008/A009.
`sim/thermal_render.py` tạo ảnh 24×32 từ đường khớp; `sim/radar_sim.py`
lấy điểm trên đường khớp và tính Doppler hướng tâm. Đây là proxy hình học,
chưa lấy điểm bề mặt và chưa mô phỏng sóng RF. Đã kiểm tra kích thước và
giá trị hữu hạn của cả năm NPZ: 379 frame, tổng 1.143.899 byte.
`eval/latency.py::benchmark` đo một lượt lạnh trên CPU, gồm thermal + L2
+ ghi NPZ, trung bình có trọng số 0,937 ms/frame. Không tính đọc đầu vào.
Không có CUDA trên máy này nên VRAM không áp dụng. Theo Plan B của thầy,
L2 là mức chính cho pilot máy hiện tại; L1 đã được đo riêng trên Colab T4.
Chi tiết năm clip và ảnh xem nhanh nằm trong `pilot_benchmark.md`.
Theo nhận xét mới nhất của thầy, đã chạy thêm một lượt warm-up và ba lượt
đo L2: 1,044 / 1,014 / 1,030 ms/frame, trung vị 1,030 ms/frame;
RAM đỉnh tiến trình từ lúc khởi chạy khoảng 197,8 MiB. Đây là số terminal
người thực hiện cung cấp, chưa đọc JSON local; không dùng để dự toán
renderer mesh hay khẳng định tốc độ L1. Diff local gửi sau đó cho thấy L2 lấy điểm trên các vòng trụ quanh
đoạn khớp, bán kính giả định 0,05 m; chưa có snapshot mã tại thời điểm
đo nên không xác nhận tuyệt đối biến thể đã chạy. Chi tiết tại
`pilot_benchmark.md`.

Sau đó đã chạy lại trên commit mã `029ead1` với nhãn hình trụ đúng:
1,314 / 1,410 / 1,380 ms/frame, trung vị 1,380 ms/frame; mỗi lượt
379 frame, năm NPZ tổng 2.252.522 byte. Đây là phép đo gồm thermal, L2 và ghi nén; config có SHA-256 và kiểm tra JSON/NPZ ghi chi tiết
trong `pilot_benchmark.md`. Kết quả L1 được báo riêng ở đầu mục 2.

`docs/e0_scenario_catalog.md` là danh mục **đề xuất** 8 kiểu ngã, 10 ADL,
5 confounder. E0 mới có 5 clip thật và chưa cài confounder (để Sprint 3).
Danh mục chưa chứng minh mọi kịch bản đều có dữ liệu hay đã chạy mô phỏng.

## 3. Thông số cảm biến — bản nháp có nguồn

`sensor_params.yaml` ghi các lựa chọn FOV, NETD và refresh của MLX90640,
băng tần IWR6843, và tốc độ Taramasco báo cáo. Chirp cụ thể của Taramasco
và MM-Fi ghi `TBD` vì chưa xác nhận từ nguồn. Không gán thông số phần cứng
cho lần chạy E0 proxy; FPS 30 của NTU chỉ giả định từ metadata RGB.

## Việc kế tiếp để xin thầy nghiệm thu

1. Gửi thầy `PhysicsExtractor`, test rơi tự do và báo cáo ngưỡng để xem sớm.
   Không cần tiếp tục thử HDM05 để điều chỉnh ngưỡng pilot.
2. Kiểm tra độ nhạy trên nhiều cảnh/người, thời gian lặp lại, và giới hạn
   mô hình L2; dùng L1 Colab đối chiếu trên tập nhỏ. Không suy ra độ trễ
   báo động 1,5 s từ thời gian render mỗi frame.
3. Đối chiếu chirp với cấu hình gốc nếu nhận được; giữ `TBD` khi chưa có.
4. Kiểm kê lit matrix ≥40 bài và các bài thầy chỉ định; chuẩn bị demo
   30 phút sau khi phần 1–3 đủ bằng chứng. Sprint 1 còn các việc trong
   issue S01 trước khi qua gate Research & Novelty.

Kế hoạch theo từng mục nhận xét mới nhất của thầy và bằng chứng trên
main: `reports/advisor_followup_plan.md`. Mục 4 đã có bảng nguồn/ngưỡng;
mục 6 đã có hàm chuyển tọa độ riêng nhưng chưa ước lượng sàn theo setup.
Không đánh dấu hai mục này hoàn thành. Kiểm kê workbook trên main
`9587035` có 29 dòng bài (hàng 3–31), khác số 30 thầy ghi ở lần nhận xét;
cần bổ sung ít nhất 11 bài hợp lệ nếu dùng chính bản này làm mốc.

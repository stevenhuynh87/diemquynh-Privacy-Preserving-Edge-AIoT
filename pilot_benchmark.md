# E0 pilot benchmark — proxy L2

Trạng thái: **đã chạy thermal bản thô và RadarSimL2 trên 5 clip × 1 cảnh**.
**Chọn L2 làm mức radar chính của pilot trên máy hiện tại; L1 chưa chạy, GPU/VRAM không áp dụng.**

## Phạm vi và nguồn

- Số liệu dưới đây do người thực hiện chạy `python -m sprint1_tools.run_e0_pilot` trên máy local và cung cấp output terminal; bản báo cáo này chưa trực tiếp đọc các NPZ/CSV trên máy đó.
- Đầu vào: năm NPZ skeleton NTU RGB+D 120 từ cùng archive `nturgbd_skeletons_s001_to_s017.zip`. Hai clip A043 (ngã), ba ADL A006 (nhặt đồ), A008 (ngồi xuống), A009 (đứng dậy).
- Thermal: lưới `(24,32)`, phép chiếu trực giao Camera X/Y lên các đoạn khớp, nền/người/nhiễu giả lập; không phải nhiệt độ hoặc FOV đã hiệu chuẩn theo MLX90640.
- Radar L2: lấy điểm trên **đường nối các khớp**, tính vận tốc hướng tâm so với cảm biến ở Camera XYZ `(0,0,0)`; chưa phải điểm bề mặt người, phản xạ RF hoặc cấu hình chirp IWR6843.
- Cùng một bounds cảnh được tính từ năm pose cộng lề 0,2 m: Camera X `[−1,1196665; 0,8069512] m`, Camera Y `[−1,138991; 1,0440115] m`; cảm biến giả định tại camera `(0,0,0)`. `config.json` của lần chạy là file local chưa push; lệnh tái tạo ghi dưới đây. FPS=30 chỉ là giả định từ metadata RGB, chưa có timestamp skeleton độc lập.
- Python 3.11.7, NumPy 2.4.6 theo thông tin người thực hiện cung cấp. Probe sau lần chạy: không có `conda` hoặc `nvidia-smi` trong PATH; PyTorch đã cài nhưng `torch.cuda.is_available()` là `False`. Commit Git được báo là `36bdf12` (`docs: record RGB review and hthr pilot limitations`); **chưa xác nhận** đây là commit chứa các module mô phỏng dùng cho run, nên không gọi đó là mã nguồn được đóng băng cho benchmark. CPU/RAM chưa được ghi nhận.
- Mỗi clip chạy lạnh một lượt; số đo tách thời gian tạo thermal, L2, ghi NPZ nén. Không tính thời gian đọc NPZ. Chưa warm-up hay lặp để báo biến thiên.
- Theo [README chính thức của RF-Genesis](https://github.com/Asixa/RF-Genesis/blob/main/README.md), phần mềm tác giả thử trên Ubuntu 20.04.5, Python 3.10, conda và GPU CUDA; mô hình radar mẫu dùng AWR1843 3TX/4RX. Máy chạy pilot hiện báo Windows/Python 3.11.7 và PyTorch không thấy CUDA. Đây là đánh giá điều kiện chạy ban đầu, **không phải log đã thử và thất bại với L1**, cũng không phải cấu hình IWR6843 của Taramasco/MM-Fi.

## Số đo lần chạy 1

| Clip | Vai trò | Frame | Thermal ms/frame | L2 ms/frame | Ghi file ms/frame | NPZ bytes |
|---|---|---:|---:|---:|---:|---:|
| S001C001P001R001A043 | Ngã | 85 | 0,589 | 0,014 | 0,279 | 255687 |
| S001C001P008R001A043 | Ngã | 63 | 0,577 | 0,015 | 0,284 | 190739 |
| S001C001P008R001A006 | Nhặt đồ | 83 | 0,586 | 0,013 | 0,282 | 250471 |
| S001C001P008R001A008 | Ngồi xuống | 85 | 0,611 | 0,012 | 0,277 | 256541 |
| S001C001P008R001A009 | Đứng dậy | 63 | 0,587 | 0,013 | 0,273 | 190461 |

Tổng: **379 frame**, **1.143.899 bytes** đầu ra NPZ của năm clip. Trung bình có trọng số theo frame, **tính lại từ số terminal đã làm tròn ba chữ số**: thermal ~0,591 ms/frame, L2 ~0,013 ms/frame, ghi file ~0,279 ms/frame. Các tổng này không bao gồm CSV/JSON và không phải VRAM.

## Kiểm tra đầu ra và ảnh xem nhanh

Người thực hiện đã đọc lại năm NPZ local và xác nhận các mảng có kích thước lần lượt theo thứ tự bảng: thermal `(85,24,32)`, `(63,24,32)`, `(83,24,32)`, `(85,24,32)`, `(63,24,32)`; radar tương ứng `(85,60,4)`, `(63,60,4)`, `(83,60,4)`, `(85,60,4)`, `(63,60,4)`. Ảnh ghép xem mười frame trước đây là file local **chưa có trên main**; nhận xét hình ảnh chưa tái kiểm được từ repo. Đường viền góc cạnh phản ánh mô phỏng đường khớp trên lưới 24×32, không phải đặc tính được xác thực của cảm biến nhiệt.

## Quyết định mức radar trong pilot

Dùng **RadarSimL2 làm mức chính trên máy hiện tại**, theo Plan B trong yêu cầu Sprint 2: đã tạo được đầu ra và đo thời gian cho đúng năm clip; probe không thấy GPU CUDA mà RF-Genesis bản chính thức yêu cầu. **L1 chưa được benchmark, không có bằng chứng L1 chậm hơn L2.** Quyết định này chỉ áp dụng cho pilot trên máy hiện tại, không khẳng định L2 tương đương L1 về độ trung thực RF.

## Giới hạn và việc phải làm để kết luận E0

1. `measurements.csv` của lần đo này chưa có trên main. Với năm file đầu vào NTU `joints_camera_m` và `tracking_state` trong một thư mục local, từ gốc repo chạy `python -m sprint1_tools.run_e0_pilot --input-dir PATH_TO_PHYSICS_SAMPLES --output-dir reports/e0_pilot_l2_run1`. Thư mục output phải rỗng/chưa tồn tại; lệnh sẽ tạo `measurements.csv`, `config.json` và năm NPZ. Số đo timing khi chạy lại sẽ khác máy và không xác thực các số của lần cũ. Cần ghi CPU/RAM, commit, cách tạo NPZ đầu vào và trạng thái tracking.
2. Kiểm tra toàn bộ frame để định lượng cắt biên và các điểm radar ngoài vùng hợp lệ; ảnh ghép mới kiểm tra hai frame mỗi clip, chưa xem trực quan radar. Chưa xác thực giá trị cảm biến hoặc hành vi Doppler bằng dữ liệu radar thật.
3. RadarSimL1 (RF-Genesis) chưa thử trên một máy CUDA tương thích. Probe máy hiện tại cho thấy PyTorch CUDA `False`, thiếu conda và không có lệnh `nvidia-smi`; theo điều kiện chạy do tác giả nêu, **chọn RadarSimL2 làm mức chính cho pilot máy hiện tại (Plan B)**. Khi có máy CUDA, thử L1 riêng rồi mới so sánh tốc độ/VRAM; **không điền số đo L1 hoặc VRAM khi chưa đo**.
4. Bổ sung `sensor_params.yaml` với nguồn/đơn vị và `TBD` cho số chưa chắc; khi đổi thông số cảnh phải chạy benchmark mới, không gán ngược cấu hình mới cho lần chạy này.

Đây là **benchmark hiệu năng mô phỏng thô**, không chứng minh chất lượng phát hiện ngã, độ trung thực ảnh nhiệt/radar hoặc mục tiêu độ trễ báo động 1,5 s.

### Quy trình đo lặp theo nhận xét của thầy

Sau khi có thư mục chứa năm NPZ đầu vào và `config.json` của lần pilot,
chạy từ gốc repo trên đúng máy cần báo cáo:

```powershell
python -m sprint1_tools.benchmark_e0_repeated `
  --input-dir $dataset `
  --scene-config .\reports\e0_pilot_l2_run1\config.json `
  --output-dir .\reports\e0_pilot_l2_repeated
```

Lệnh thực hiện một lượt warm-up không tính số đo rồi ba lượt độc lập,
mỗi lượt gồm đúng năm clip và một cảnh; lưu năm NPZ cùng `benchmark.json`
trong `run_01` đến `run_03` và bảng `repeated_benchmark.json`.
Thời gian wall ms/frame từ `eval.latency.benchmark` gồm render và ghi NPZ,
không gồm đọc đầu vào; CPU time của mỗi lượt có gồm đọc đầu vào.
RAM là **đỉnh working set của tiến trình kể từ khi khởi chạy** trên Windows,
bao gồm warm-up và cộng dồn qua các lượt; không phải RAM riêng từng clip.
Bảng còn ghi commit, Python, hệ điều hành, tên CPU nếu hệ điều hành cung cấp,
và trạng thái CUDA; không đo công suất CPU hoặc chi phí renderer mesh.
Không dùng số từ dữ liệu test tổng hợp để báo cáo kết quả năm clip NTU.

## Lần đo 2 — eval.latency.benchmark

Cùng năm clip và cảnh của lần 1. Đọc NPZ đầu vào trước khi tính giờ; mỗi clip đo một lượt lạnh. Thời gian dưới đây gộp tạo thermal, RadarSimL2 và ghi NPZ nén.

| Clip | Frame | Tổng ms/frame gồm ghi file | NPZ bytes |
|---|---:|---:|---:|
| S001C001P001R001A043 | 85 | 1,147 | 255687 |
| S001C001P008R001A043 | 63 | 0,916 | 190739 |
| S001C001P008R001A006 | 83 | 0,866 | 250471 |
| S001C001P008R001A008 | 85 | 0,859 | 256541 |
| S001C001P008R001A009 | 63 | 0,873 | 190461 |

Tổng 379 frame; trung bình có trọng số do benchmark báo cáo: 0,937 ms/frame. Năm NPZ cộng 1.143.899 bytes, trùng dung lượng lần 1. CUDA không khả dụng nên peak CUDA VRAM là null (không đo được), không phải 0 MiB. Không suy ra độ biến thiên, độ trung thực cảm biến hoặc độ trễ báo động từ một lượt đo.

## Lần đo lặp — một warm-up, ba lượt trên năm clip NTU

Người thực hiện chạy `sprint1_tools.benchmark_e0_repeated` trên máy Windows
với năm NPZ NTU và cùng `config.json` của E0, sau đó cung cấp output
terminal ngày 07/12/2026. Bảng dưới đây chép từ output đó; chưa trực tiếp
đọc `reports/e0_pilot_l2_repeated_run2/repeated_benchmark.json` trên máy
người thực hiện. Lần chạy trước (`run1`) cho thời gian trung vị 1,011
ms/frame nhưng đo RAM thất bại (`None`), vì vậy chỉ dùng `run2` để báo RAM.

| Lượt đo | Wall ms/frame, gồm ghi NPZ | CPU time toàn lượt (s) | RAM đỉnh tiến trình từ lúc khởi chạy (MiB) |
|---|---:|---:|---:|
| 1 | 1,044 | 0,406 | 197,797 |
| 2 | 1,014 | 0,391 | 197,813 |
| 3 | 1,030 | 0,391 | 197,836 |

Trung vị wall time do chương trình báo: **1,029932982 ms/frame** (làm
tròn **1,030 ms/frame**). Thời gian wall của `eval.latency.benchmark`
không tính đọc đầu vào; CPU time của wrapper có tính đọc đầu vào. RAM là
**peak working set của cả tiến trình**, bao gồm warm-up và mọi lượt đã
chạy, nên không thể lấy chênh lệch giữa các hàng để kết luận RAM từng
lượt. Lần đo dùng mã local chưa được đóng băng đầy đủ (xem dưới);
chưa xác nhận biến thể L2 được chạy. **Không** dùng 1,030 ms/frame
làm dự toán cho 500 clip mesh của Sprint 3.

Theo trường `commit` và `python` người thực hiện đọc từ JSON local,
phép đo dùng commit `649c5c032b181ecbd8f0fa2964d3fb3bb7a3f6e0`
và Python 3.11.7. JSON local báo `platform=Windows-10-10.0.26300-SP0`
và `cpu_model=Intel64 Family 6 Model 166 Stepping 1, GenuineIntel`;
chuỗi này chưa xác định tên thương mại của CPU. Commit trên là commit
**trước khi** đưa script benchmark và báo cáo đo lặp lên `main`;
script đang là thay đổi local khi đo. Kích thước NPZ từng lượt chưa được
đối chiếu với JSON. Không gán cấu hình GPU hoặc số VRAM; L1 (RF-Genesis)
chưa có phép thử trên GPU trường.

### Bổ sung đối chiếu mã nguồn ngày 07/12/2026

Sau commit `9587035`, git status người thực hiện gửi vẫn có thay đổi local
ở `sim/radar_sim.py`, `sprint1_tools/benchmark_e0_latency.py`,
`tests/test_radar_sim.py` và `requirements.txt`. Diff `sim/radar_sim.py` và `sprint1_tools/benchmark_e0_latency.py`
người thực hiện gửi cho thấy bản local tạo vòng điểm trên bề mặt trụ
quanh các đoạn khớp (mặc định bán kính **0,05 m**, 3 điểm dọc đoạn,
4 điểm mỗi vòng) rồi tính vận tốc Doppler hướng tâm; script gọi
benchmark mô tả là `L2 cylindrical surface`. Bán kính, số điểm và
biểu diễn trụ là **giả định pilot do trợ lý đề xuất**, không phải bề
mặt mesh SMPL, kích thước giải phẫu được xác thực hay mô phỏng RF.
Không có snapshot diff tại thời điểm chạy, nên chưa thể xác nhận
chính xác commit `649c5c0` cộng những sửa đổi local nào đã tạo ra
số 1,030 ms/frame. JSON gắn commit HEAD nhưng không ghi diff local.

Số đo terminal ở trên được giữ như kết quả local. Việc còn thiếu theo
mục 7 của thầy: lưu cấu hình, diff local và JSON số đo, rồi chạy lại
trên phiên bản mã đã xác định để gắn kết quả
với commit tái lập được. Không commit hàng loạt dữ liệu hoặc thay đổi
local chưa xem. Đây là bước kiểm chứng nguồn gốc số đo, không phải
một yêu cầu mô hình mới.

## Lần đo L2 hình trụ — commit mã đã xác định

Ngày 07/12/2026, người thực hiện chạy một warm-up và ba lượt đo mới
trên mã `029ead1424b6bee91f0e4a51866519205b8c1262`. Trước khi chạy,
đã kiểm tra `git diff` rỗng đối với ba file mã mô phỏng/benchmark; JSON
sau khi chạy ghi đúng commit đó và `scope` là L2 surface trụ giả định
bán kính 0,05 m. Test `tests/test_latency.py` và `tests/test_radar_sim.py`
đạt **8 passed**. Đây là proxy điểm trên vòng trụ quanh đoạn khớp,
không phải mesh SMPL, cấu hình radar IWR6843 hoặc sóng RF.

Input: cùng thư mục năm `joints_camera_m` NTU dùng cho E0 và
`reports/e0_pilot_l2_run1/config.json` local. SHA-256 của config theo
lệnh `Get-FileHash` trên máy chạy:
`A774D8A787F66DE9670D22F43E8907F6D0FF6739C15B13A72E9DA270E243BD5C`.
Config và NPZ nguồn chưa được lưu trên main; hash chỉ nhận diện file
config đã dùng, chưa chứng minh nội dung/config hoặc hash dữ liệu đầu vào.
Thư mục kết quả local:
`reports/e0_pilot_l2_cylinder_029ead1_run1/`.

| Lượt | Wall ms/frame gồm ghi NPZ | CPU toàn lượt (s) | Peak process RAM từ khi mở tiến trình (MiB) | Frame | Tổng 5 NPZ (byte) |
|---|---:|---:|---:|---:|---:|
| 1 | 1,314 | 0,500 | 197,887 | 379 | 2.252.522 |
| 2 | 1,410 | 0,547 | 197,902 | 379 | 2.252.522 |
| 3 | 1,380 | 0,516 | 197,926 | 379 | 2.252.522 |

JSON local báo trung vị chính xác `1.3804556728195703` ms/frame,
làm tròn **1,380 ms/frame**. Người thực hiện dùng PowerShell kiểm tra
`commit` khớp HEAD, `scope` chứa `cylindrical surface`; trong cả ba
thư mục `run_01`–`run_03` đều có đúng năm NPZ, tổng byte trên đĩa khớp
`total_output_bytes`, `total_frames=379`. Đây là xác nhận cấu trúc và
kích thước output; bản báo cáo này chưa đọc trực tiếp giá trị pixel
hoặc tọa độ điểm trong từng NPZ trên máy người chạy.

Wall time dùng `perf_counter` bao gồm render và ghi nén, loại thời gian
đọc đầu vào; CPU time tính cả đọc input. RAM là đỉnh working set cộng
dồn của tiến trình, bao gồm warm-up; không diễn giải ba giá trị là RAM
riêng từng lượt. Trên máy này CUDA không khả dụng theo probe E0 trước;
không có số VRAM GPU trường hoặc kết quả L1. Lần chạy cũ 1,030 ms/frame
mang mã radar local chưa được đóng băng, giữ là lịch sử; **không so sánh
hai lần như thí nghiệm kiểm soát chỉ một biến**. Số mới cũng chưa dùng để
ngoại suy 500 clip mesh.

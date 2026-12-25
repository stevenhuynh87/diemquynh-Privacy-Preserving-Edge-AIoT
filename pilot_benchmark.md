# E0 — Đo chi phí mô phỏng radar L1 và L2

<!-- e0-ntu-colab-20261225 -->
<!-- e0-radar-sync-20261225 -->
**Cập nhật 25/12/2026. Đã chạy L1 và L2 trên cùng 5 clip NTU, 1 cảnh, 379 frame nguồn.**
Đề xuất theo Plan B của Sprint 2: dùng **L2 NumPy trên CPU** cho pilot, giữ **L1 RF-Genesis** cho các đối chiếu nhỏ.
Riêng bước MIMO mất 242,938 giây để sinh 12,3 giây tín hiệu. L2 tạo đám mây điểm có vận tốc hướng tâm, không thay thế tín hiệu FMCW phức khi cần phân tích RF.

**Điều kiện tính toán.** Theo thông tin sinh viên cung cấp ngày 25/12/2026, trường hiện không cấp GPU cho sinh viên. Dự án sử dụng Google Colab hoặc dịch vụ tương tự khi cần GPU. Toàn bộ số đo GPU trong báo cáo này được thực hiện trên Tesla T4 của Google Colab.

## 1. Kết quả radar NTU

| Phép đo | Tổng 5 clip (s) | ms/frame nguồn L2 | Đỉnh PyTorch (MiB) |
|---|---:|---:|---:|
| L1 RF-Genesis điều chỉnh · Colab Tesla T4 | 246,429674 | — | 20,689 (MIMO) |
| L2 NumPy · CPU laptop | 0,026247 | 0,069254 | — |
| L2 NumPy · CPU Colab | 0,024244 | 0,063969 | — |
| L2 PyTorch CUDA · Colab Tesla T4 | 0,048355 | 0,127584 | 2,962 |

L1 là tổng hai công đoạn trong một lượt sau khởi động. L2 là trung vị tổng ba lượt sau một lượt khởi động, chỉ đo mô phỏng radar.
Các lần đo loại thời gian đọc đầu vào và ghi kết quả. L1 không tính chuẩn bị lưới; MIMO không tính chuyển tín hiệu về CPU.
Đỉnh PyTorch là lượng bộ nhớ do PyTorch cấp phát. Dấu — nghĩa là không áp dụng cho cột đó.

### L1 · RF-Genesis trên Colab, 24/12/2026

| Công đoạn | Frame | Tổng (s) | Trung bình (ms/frame) | Trung vị | P95 |
|---|---:|---:|---:|---:|---:|
| Cập nhật lưới và ray tracing | 379 | 3,491710 | 9,213 | 9,094 | 10,484 |
| Sinh FMCW MIMO | 123 | 242,937964 | 1975,105 | 1862,541 | 2424,730 |

| Clip NTU | Hoạt động | Frame nguồn | Điểm phản xạ min / trung vị / max | Frame MIMO |
|---|---|---:|---:|---:|
| S001C001P001R001A043 | Ngã | 85 | 132 / 231 / 269 | 28 |
| S001C001P008R001A043 | Ngã | 63 | 229 / 279 / 346 | 20 |
| S001C001P008R001A006 | Nhặt đồ | 83 | 173 / 255 / 303 | 27 |
| S001C001P008R001A008 | Ngồi xuống | 85 | 181 / 257 / 377 | 28 |
| S001C001P008R001A009 | Đứng dậy | 63 | 197 / 275 / 352 | 20 |

- Môi trường: Tesla T4, driver 580.82.07, Python 3.10.22, PyTorch 2.5.1+cu121, Mitsuba 3.5.2, Dr.Jit 0.4.6. RF-Genesis tại commit `3393af632d3c720949442d7b2e9edb026150a999`.
- Dùng 30 Hz theo metadata RGB, chưa xác minh timestamp skeleton. Ở 10 Hz chỉ lấy cửa sổ trọn 100 ms trong từng clip, không ngoại suy đoạn cuối. Vì vậy 123 frame radar không tương ứng một-một với 379 frame nguồn.
- Mô phỏng theo cấu hình mẫu TI1843: 77 GHz, 3 TX, 4 RX, 128 chirp/frame, 256 mẫu ADC/chirp. Mỗi mảng MIMO có dạng (3, 4, 128, 256), complex128.
- Colab kiểm tra đầu ra hữu hạn, khác không và đọc lại NPY. Tổng 773.864.832 byte gồm header. Kiểm tra local xác nhận log có 123 mã SHA-256 khác nhau; ZIP bằng chứng không chứa các NPY.
- Đỉnh bộ nhớ toàn GPU lấy mẫu cách 200 ms: 155 MiB khi trace, 209 MiB khi sinh MIMO. Có thể gồm tiến trình khác và bỏ sót đỉnh giữa hai mẫu. Dr.Jit báo còn tham chiếu khi thoát; chưa điều tra nguyên nhân.

### Hình học chung và kiểm tra đầu vào

Phương án đối chiếu do trợ lý đề xuất: nối các vòng điểm L2 quanh 20 đoạn xương, bán kính giả định 0,05 m, mỗi đoạn 3 vòng × 4 điểm. Lưới mở có 240 đỉnh và 320 tam giác/frame. Cả 379 frame đều nằm trong trường nhìn 60° và qua kiểm tra tam giác. Camera và nguồn phát tại gốc, hướng +Z. Nội suy tuyến tính trên pixel hợp lệ chung giữa hai frame; cùng pixel không đảm bảo cùng điểm vật chất.

Giữ cả khớp inferred để khớp đầu vào L2. Trong 379 frame, 91 frame có đủ 25 khớp tracked. Thử khớp SMPL+H trên P001 A043 dừng ở giới hạn 400 vòng; sai lệch gối trái tại frame 66 đạt 206,9 mm so với khớp tracked. Vì vậy phép đo NTU dùng lưới từ L2. Không diễn giải lưới này như hình thể giải phẫu đã xác thực.

### L2 · Đối chiếu CPU và CUDA, 24–25/12/2026

- Laptop: ba lượt đo riêng radar đạt 0,068325 / 0,069254 / 0,073707 ms/frame nguồn. Cả năm đầu ra khớp mảng radar tham chiếu của lần đo hình trụ `029ead1`, `run_01`.
- Hai phép đo Colab bổ sung do trợ lý đề xuất: CPU Intel Xeon 2,00 GHz, GPU Tesla T4, NumPy 2.4.6, PyTorch 2.14.1+cu130. CUDA đồng bộ trước và sau từng clip, không tính truyền dữ liệu vào/ra GPU. Tổng mảng radar mỗi bản L2: 1.455.360 byte, chưa nén, không header.
- Sai lệch tuyệt đối lớn nhất ghi nhận so với L2 laptop: **0 m mỗi tọa độ và 0 m/s vận tốc hướng tâm** cho cả hai bản Colab. Ngưỡng kiểm tra số học đề xuất lần lượt là 1e-5 m và 1e-4 m/s. Đây là kiểm tra nhất quán triển khai trên 5 clip.
- Trong cùng phiên Colab, L2 PyTorch CUDA mất 1,99 lần thời gian L2 NumPy CPU. Cả thiết bị và thư viện đều thay đổi; chưa xác định riêng nguyên nhân. L1 và L2 khác đầu ra, tần số, số lượt và phạm vi đo, nên không báo hệ số tăng tốc thuần phần cứng giữa hai mức.

## 2. Kiểm tra L1 riêng trên HDM05 · 24/12/2026

Trên Tesla T4, đoạn `mm 04-01_01` từ frame 9783 đến 10023, lấy cách 4 frame ở 120 Hz, cho 61 lưới SMPL+H trong 2 giây. Đây là thử nghiệm kỹ thuật riêng, không gán nhãn ngã và không gộp vào NTU.

| Công đoạn | Frame | Tổng (s) | Trung vị (ms/frame) |
|---|---:|---:|---:|
| Ray tracing | 61 | 0,816300 | 12,390 |
| MIMO | 20 | 38,536953 | 1.808,817 |

Đỉnh cấp phát PyTorch của bước MIMO: 18,979 MiB. Tổng 20 NPY: 125.831.680 byte. Dùng đỉnh SMPL+H trực tiếp, không DMPL, không hiệu chỉnh sàn.

## 3. Bằng chứng và phạm vi kết luận

**[Cấu hình radar · 25/12/2026](reports/chirp_review.md)** — Cả hai bộ dùng IWR6843AOP. MM-Fi đồng bộ 10 Hz; Taramasco báo cáo 8,3 Hz. Thông số chirp gốc vẫn là TBD.

- [Kiểm tra hình học chung](reports/e0_shared_surface/20261224T064342543670Z/audit.json)
- [L1 NTU và L2 laptop](reports/e0_ntu_radar_compare/20261224T071104948461Z/report.md) · [Số liệu](reports/e0_ntu_radar_compare/20261224T071104948461Z/summary.json)
- [L2 Colab](reports/e0_l2_colab_extra/20261225T023429591185Z/colab_result/report.md) · [Ba lượt đo và sai lệch](reports/e0_l2_colab_extra/20261225T023429591185Z/colab_result/summary.json)
- [L1 HDM05](reports/rfgen_gpu_review/hdm05_run_01/report.md) · [Kiểm kê cấu hình radar](reports/chirp_local_audit.md)

Đã đo chi phí mô phỏng radar. Phần nhiệt 24 × 32 và các lần đo gộp trên laptop nằm ở phụ lục.
Chirp IWR6843 của Taramasco/MM-Fi vẫn là TBD. Chưa xác thực Doppler và độ trung thực RF bằng radar thật. Các số trên không đo hiệu năng phát hiện ngã, thời gian huấn luyện student 5 epoch hoặc độ trễ suy luận batch 1 theo Planning mục 11.

## Phụ lục — Các lần đo thermal và L2 trên laptop

Các phép đo gộp thermal, radar và ghi NPZ có phạm vi khác bảng radar ở mục 1. Bản L2 đầu tiên lấy điểm trên đường khớp; bản hình trụ được ghi riêng theo commit.

### Phạm vi và nguồn

- Số liệu dưới đây do người thực hiện chạy `python -m sprint1_tools.run_e0_pilot` trên máy local và cung cấp output terminal; bản báo cáo này chưa trực tiếp đọc các NPZ/CSV trên máy đó.
- Đầu vào: năm NPZ skeleton NTU RGB+D 120 từ cùng archive `nturgbd_skeletons_s001_to_s017.zip`. Hai clip A043 (ngã), ba ADL A006 (nhặt đồ), A008 (ngồi xuống), A009 (đứng dậy).
- Thermal: lưới `(24,32)`, phép chiếu trực giao Camera X/Y lên các đoạn khớp, nền/người/nhiễu giả lập; không phải nhiệt độ hoặc FOV đã hiệu chuẩn theo MLX90640.
- Radar L2: lấy điểm trên **đường nối các khớp**, tính vận tốc hướng tâm so với cảm biến ở Camera XYZ `(0,0,0)`; chưa phải điểm bề mặt người, phản xạ RF hoặc cấu hình chirp IWR6843.
- Cùng một bounds cảnh được tính từ năm pose cộng lề 0,2 m: Camera X `[−1,1196665; 0,8069512] m`, Camera Y `[−1,138991; 1,0440115] m`; cảm biến giả định tại camera `(0,0,0)`. `config.json` của lần chạy được lưu trong reports/e0_pilot_l2_run1/; lệnh tái tạo ghi dưới đây. FPS=30 chỉ là giả định từ metadata RGB, chưa có timestamp skeleton độc lập.
- Python 3.11.7, NumPy 2.4.6 theo thông tin người thực hiện cung cấp. Probe sau lần chạy: không có `conda` hoặc `nvidia-smi` trong PATH; PyTorch đã cài nhưng `torch.cuda.is_available()` là `False`. Commit Git được báo là `36bdf12` (`docs: record RGB review and hthr pilot limitations`); **chưa xác nhận** đây là commit chứa các module mô phỏng dùng cho run, nên không gọi đó là mã nguồn được đóng băng cho benchmark. CPU/RAM chưa được ghi nhận.
- Mỗi clip chạy lạnh một lượt; số đo tách thời gian tạo thermal, L2, ghi NPZ nén. Không tính thời gian đọc NPZ. Chưa warm-up hay lặp để báo biến thiên.
- Laptop dùng CPU; xem mục 1 và 2 cho kết quả Colab.

### Số đo lần chạy 1

| Clip | Vai trò | Frame | Thermal ms/frame | L2 ms/frame | Ghi file ms/frame | NPZ bytes |
|---|---|---:|---:|---:|---:|---:|
| S001C001P001R001A043 | Ngã | 85 | 0,589 | 0,014 | 0,279 | 255687 |
| S001C001P008R001A043 | Ngã | 63 | 0,577 | 0,015 | 0,284 | 190739 |
| S001C001P008R001A006 | Nhặt đồ | 83 | 0,586 | 0,013 | 0,282 | 250471 |
| S001C001P008R001A008 | Ngồi xuống | 85 | 0,611 | 0,012 | 0,277 | 256541 |
| S001C001P008R001A009 | Đứng dậy | 63 | 0,587 | 0,013 | 0,273 | 190461 |

Tổng: **379 frame**, **1.143.899 bytes** đầu ra NPZ của năm clip. Trung bình có trọng số theo frame, **tính lại từ số terminal đã làm tròn ba chữ số**: thermal ~0,591 ms/frame, L2 ~0,013 ms/frame, ghi file ~0,279 ms/frame. Các tổng này không bao gồm CSV/JSON và không phải VRAM.

### Kiểm tra đầu ra và ảnh xem nhanh

Người thực hiện đã đọc lại năm NPZ local và xác nhận các mảng có kích thước lần lượt theo thứ tự bảng: thermal `(85,24,32)`, `(63,24,32)`, `(83,24,32)`, `(85,24,32)`, `(63,24,32)`; radar tương ứng `(85,60,4)`, `(63,60,4)`, `(83,60,4)`, `(85,60,4)`, `(63,60,4)`. Ảnh ghép xem mười frame trước đây là file local **chưa có trên main**; nhận xét hình ảnh chưa tái kiểm được từ repo. Đường viền góc cạnh phản ánh mô phỏng đường khớp trên lưới 24×32, không phải đặc tính được xác thực của cảm biến nhiệt.

#### Tái lập phép đo ban đầu

Chạy `python -m sprint1_tools.run_e0_pilot --input-dir PATH_TO_PHYSICS_SAMPLES --output-dir NEW_EMPTY_DIR` vào thư mục trống. Thông số cảm biến có trong [sensor_params.yaml](sensor_params.yaml).

#### Quy trình đo lặp theo nhận xét của thầy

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

### Lần đo 2 — eval.latency.benchmark

Cùng năm clip và cảnh của lần 1. Đọc NPZ đầu vào trước khi tính giờ; mỗi clip đo một lượt lạnh. Thời gian dưới đây gộp tạo thermal, RadarSimL2 và ghi NPZ nén.

| Clip | Frame | Tổng ms/frame gồm ghi file | NPZ bytes |
|---|---:|---:|---:|
| S001C001P001R001A043 | 85 | 1,147 | 255687 |
| S001C001P008R001A043 | 63 | 0,916 | 190739 |
| S001C001P008R001A006 | 83 | 0,866 | 250471 |
| S001C001P008R001A008 | 85 | 0,859 | 256541 |
| S001C001P008R001A009 | 63 | 0,873 | 190461 |

Tổng 379 frame; trung bình có trọng số do benchmark báo cáo: 0,937 ms/frame. Năm NPZ cộng 1.143.899 bytes, trùng dung lượng lần 1. CUDA không khả dụng nên peak CUDA VRAM là null (không đo được), không phải 0 MiB. Không suy ra độ biến thiên, độ trung thực cảm biến hoặc độ trễ báo động từ một lượt đo.

### Lần đo lặp — một warm-up, ba lượt trên năm clip NTU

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
đối chiếu với JSON. Lượt này dùng CPU laptop.

#### Bổ sung đối chiếu mã nguồn ngày 07/12/2026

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

Đã đo lại với mã xác định theo mục 7, xem bảng sau.

### Lần đo L2 hình trụ — commit mã đã xác định

Ngày 07/12/2026, người thực hiện chạy một warm-up và ba lượt đo mới
trên mã `029ead1424b6bee91f0e4a51866519205b8c1262`. Trước khi chạy,
đã kiểm tra `git diff` rỗng đối với ba file mã mô phỏng/benchmark; JSON
sau khi chạy ghi đúng commit đó và `scope` là L2 surface trụ giả định
bán kính 0,05 m. Test `tests/test_latency.py` và `tests/test_radar_sim.py`
đạt **8 passed**. Đây là proxy điểm trên vòng trụ quanh đoạn khớp,
không phải mesh SMPL, cấu hình radar IWR6843 hoặc sóng RF.

Input: cùng thư mục năm `joints_camera_m` NTU dùng cho E0 và
`reports/e0_pilot_l2_run1/config.json` đã lưu trên main. SHA-256 của config theo
lệnh `Get-FileHash` trên máy chạy:
`A774D8A787F66DE9670D22F43E8907F6D0FF6739C15B13A72E9DA270E243BD5C`.
Mã SHA-256 từng NPZ đã được ghi trong audit.json ở mục 3.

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
`total_output_bytes`, `total_frames=379`. Ngày 24/12 đã đối chiếu thêm: các mảng radar của cả 5 clip run_01 khớp L2 tính lại.

Wall time dùng `perf_counter` bao gồm render và ghi nén, loại thời gian
đọc đầu vào; CPU time tính cả đọc input. RAM là đỉnh working set cộng
dồn của tiến trình, bao gồm warm-up; không diễn giải ba giá trị là RAM
riêng từng lượt. Đây là số đo gộp trên CPU laptop.

Lần chạy cũ 1,030 ms/frame
mang mã radar local chưa được đóng băng, giữ là lịch sử; **không so sánh
hai lần như thí nghiệm kiểm soát chỉ một biến**. Số mới cũng chưa dùng để
ngoại suy 500 clip mesh.

# Mục 7 · Cấu hình radar Taramasco và MM-Fi — 25/12/2026

**Đã xác định model ở cả hai bộ dữ liệu. Chưa xác minh được cấu hình chirp của từng lần thu.** Planning mục 7.1 yêu cầu khớp băng thông, số chirp và tần số khung khi hiệu chỉnh ở Sprint 3. Bảng dưới tách thông tin phần cứng, cách xuất dữ liệu và thiết lập phát sóng.

| Dữ liệu | Bằng chứng trực tiếp | Cách dùng |
|---|---|---|
| Taramasco | [PeerJ e19004, tr. 5–6 và 9](https://peerj.com/articles/19004.pdf): IWR6843AOP, 60–64 GHz, 8,3 Hz (120 ms); CSV chứa tọa độ, Doppler, SNR, nhiễu và ID theo dõi. | Ghi chu kỳ báo cáo. Cần xác nhận 120 ms có phải chu kỳ phần cứng hay không. |
| MM-Fi | [Phụ lục A.10, đoạn mmWave radar](https://proceedings.neurips.cc/paper_files/paper/2023/file/3baf7a39d07e9f4f1e258a412df94521-Supplemental-Datasets_and_Benchmarks.pdf): IWR6843AOP, 3 TX, 4 RX, 60–64 GHz, tối đa 30 FPS. | Cụ thể hóa tên IWR6843 trong bài chính. Chưa biết lịch kích hoạt TX, số anten bật và tốc độ khung gốc. |
| MM-Fi | [Bài chính, mục 3.1–3.2](https://proceedings.nips.cc/paper_files/paper/2023/file/3baf7a39d07e9f4f1e258a412df94521-Paper-Datasets_and_Benchmarks.pdf): gộp các khung lân cận trong 0,5 s để đạt khoảng 128 điểm; chọn mẫu gần nhất theo mốc chung 10 Hz. | 128 là số điểm sau gộp. 10 Hz là nhịp đồng bộ. Không dùng hai con số này để đặt số chirp hoặc tốc độ khung radar gốc. |

## Đối chiếu với cấu hình mô phỏng

| Tham số lần thu | Taramasco | MM-Fi | Thông tin cần đối chiếu |
|---|---|---|---|
| Tần số bắt đầu, độ dốc, thời gian ramp | TBD | TBD | profileCfg hoặc giá trị kèm đơn vị |
| Băng thông quét thực tế | TBD | TBD | Xác nhận băng thông và khoảng quét; dải chip 60–64 GHz không xác định băng thông đã dùng |
| Số mẫu ADC/chirp, tốc độ lấy mẫu | TBD | TBD | profileCfg |
| Chirp/khung, số vòng lặp, lịch TX | TBD | TBD | chirpCfg, frameCfg hoặc cấu hình tương đương |
| Chu kỳ khung phần cứng | TBD | TBD | Phân biệt với nhịp ghi và đồng bộ |

Đây là tiêu chí đối chiếu do trợ lý đề xuất. Không chuyển thông số TI1843 77 GHz của [benchmark E0](../pilot_benchmark.md) sang IWR6843AOP. Kết quả thời gian L1/L2 vẫn có giá trị trong phạm vi thử nghiệm đã mô tả.

## Phạm vi tìm kiếm và việc còn lại

- [OSF YJGDV](https://osf.io/yjgdv/) hiển thị dataset.zip trong phần xem trước. [Kiểm kê local](chirp_local_audit.md) đã xét 45 tệp Taramasco, 262.297 mục tệp filtered_mmwave.zip và 2.246.400 mục tệp MMFi_Dataset.zip; không có ứng viên theo bộ lọc. Chưa đối chiếu từng byte bản local với ZIP hiện tại trên OSF.
- [Toolbox MM-Fi](https://github.com/ybhbingo/MMFi_dataset) mô tả cách đọc dữ liệu. [Issue 13](https://github.com/ybhbingo/MMFi_dataset/issues/13) cũng hỏi cấu hình; nội dung xem được chưa cung cấp thông số. Không kết luận tác giả không lưu cấu hình.
- Đã soạn hai thư riêng cho tác giả liên hệ, chưa gửi. Khi có phản hồi, ghi nguồn, ngày, phiên bản firmware và phạm vi clip áp dụng trước khi sửa từng giá trị trong sensor_params.yaml. Giữ TBD cho trường chưa có bằng chứng.

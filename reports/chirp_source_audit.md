# Kiểm tra nguồn cấu hình radar — 07/12/2026

**[Cấu hình radar · 25/12/2026](chirp_review.md)** — Cả hai bộ dùng IWR6843AOP. MM-Fi đồng bộ 10 Hz; Taramasco báo cáo 8,3 Hz. Thông số chirp gốc vẫn là TBD.

Phạm vi: mục 7 trong nhận xét của thầy và Planning Mục 7.1.
Mục tiêu là tìm cấu hình đã dùng khi thu Taramasco và MM-Fi, không lấy
cấu hình của một dự án khác chỉ vì dùng cùng dòng chip.

| Dataset | Nguồn gốc đã kiểm tra | Xác nhận được | Chưa xác minh |
|---|---|---|---|
| Taramasco | Bài gốc: https://peerj.com/articles/19004/ | IWR6843AOP, 60–64 GHz; bài nêu 8,3 Hz (120 ms). | Chưa tìm thấy profileCfg/chirpCfg, slope, ramp, ADC samples hoặc chirps/frame trong bài đã đọc. |
| MM-Fi | Bài gốc: https://papers.nips.cc/paper_files/paper/2023/file/3baf7a39d07e9f4f1e258a412df94521-Paper-Datasets_and_Benchmarks.pdf ; toolbox tác giả: https://github.com/ybhbingo/MMFi_dataset | TI IWR6843, 60–64 GHz; toolbox xử lý dữ liệu đã thu. | Chưa tìm thấy file CLI profileCfg/chirpCfg của lần thu MM-Fi trong các phần đã đọc. |

Đã tìm các chuỗi "chirp" và "profileCfg" trong hai bài và README
toolbox. Kết quả âm tính chỉ giới hạn ở các nguồn/phần đã kiểm tra;
không chứng minh tác giả không có file cấu hình ở nơi khác.
Các trường chirp trong sensor_params.yaml tiếp tục là TBD.
Băng 60–64 GHz không xác định được start frequency hoặc bandwidth
của chirp thực tế.

Kế hoạch tại thời điểm 07/12/2026: kiểm tra phụ lục hoặc file cấu hình
gốc đi kèm dataset; nếu không có, hỏi tác giả về profileCfg, chirpCfg
và frameCfg đã dùng. Chưa gửi câu hỏi trong lần kiểm kê này.

Báo cáo này không kết luận về license dataset. Quyền đối với bài báo
không tự động là quyền tái sử dụng dữ liệu; tình trạng Taramasco được
theo dõi riêng trong docs/data_card.md.

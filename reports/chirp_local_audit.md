# Bổ sung kiểm tra nguồn chirp — Planning 7.1

Bổ sung cho [báo cáo trước](chirp_source_audit.md).
Lệnh từ gốc dự án: `python sprint1_tools/audit_radar_sources.py --mmfi <thư_mục_chứa_hai_ZIP>`.

## Kiểm kê tự động

Chỉ tìm theo đường dẫn tương đối hoặc tên thành viên ZIP, không phân biệt hoa thường.
Không đọc nội dung CSV/BIN, không mở ZIP lồng nhau, không quét thư mục MM-Fi đã giải nén.
Bộ lọc do trợ lý đề xuất: `\.(cfg|ini|yaml|yml|json|xml|txt|pdf|conf|config|cli|lua)$|chirp|profilecfg|framecfg|mmwaveconfig`.
Đuôi file Taramasco: {'.csv': 45}

| Nguồn | Số file | Khớp bộ lọc |
|---|---:|---:|
| data/Taramasco | 45 | 0 |
| filtered_mmwave.zip | 262297 | 0 |
| MMFi_Dataset.zip | 2246400 | 0 |


Tên file không xác nhận hay loại trừ việc có cấu hình thu.

## Đối chiếu tài liệu (trợ lý tra cứu, script không tự tải tài liệu)

- [Taramasco, Materials and Methods](https://peerj.com/articles/19004/): IWR6843AOP, 8,3 Hz (120 ms).
- [MM-Fi, phụ lục tr. 7](https://papers.nips.cc/paper_files/paper/2023/file/3baf7a39d07e9f4f1e258a412df94521-Supplemental-Datasets_and_Benchmarks.pdf): IWR6843AOP, 3 TX/4 RX, 60–64 GHz, tối đa 30 FPS. Không xác nhận số antenna kích hoạt.
- [MM-Fi, bài chính tr. 5](https://papers.nips.cc/paper_files/paper/2023/file/3baf7a39d07e9f4f1e258a412df94521-Paper-Datasets_and_Benchmarks.pdf): mốc đồng bộ 10 Hz không xác định tốc độ chirp.

Chưa xác minh được cấu hình thu cụ thể từ các phần đã đọc. Không suy ra băng thông quét từ băng chip. Giữ TBD cho các tham số chirp chưa xác minh.
Cần đối chiếu profileCfg, chirpCfg, frameCfg của lần thu hoặc xác nhận tương đương từ tác giả.

Script SHA-256: `70ef9ed617fb3e17ee7a2bff76237819dc0ccb46a27a60e51dedec49ccc87fae`.

# Mục 4 — rà RGB các frame đủ tracking trong nhóm hiệu chuẩn

Nguồn: danh sách frame S001/C001 do người thực hiện xuất từ kết quả tracking và ảnh RGB tương ứng của tám clip NTU A043. Chỉ xét P001–P004, hai lượt mỗi người. Frame đánh số từ 1; hai đầu mỗi khoảng đều được tính. Chọn frame theo điều kiện cả 17 khớp COM có tracking state 2; xem tư thế trên RGB, không dùng độ cao COM để gán nhãn.

| Clip | Frame đã xem trên RGB | Số frame | Xác nhận nằm |
|---|---|---:|---:|
| S001C001P001R001A043 | 1-6, 10-17, 31-33 | 17 | 0 |
| S001C001P001R002A043 | 12-15, 18-23, 25 | 11 | 0 |
| S001C001P002R001A043 | 14-20, 25-35, 38-40 | 21 | 0 |
| S001C001P002R002A043 | 1-4, 6-7, 9-18 | 16 | 0 |
| S001C001P003R001A043 | 1, 3-14, 16-36, 38-40 | 37 | 0 |
| S001C001P003R002A043 | 1-12, 14-29, 32-33, 35-38 | 34 | 0 |
| S001C001P004R001A043 | 3-4, 7-8, 10-19, 21-23, 34-42, 44 | 27 | 0 |
| S001C001P004R002A043 | 1-39, 41-46, 50-51, 54 | 48 | 0 |

**Kết quả: 0/211 frame được xác nhận nằm.** Ví dụ, ở S001C001P004R002A043 frame 54, người khuỵu gối và nghiêng thân về trước; chưa thấy tư thế nằm. Kết quả không mô tả những frame thiếu tracking và không phải tỷ lệ ngã hay độ chính xác của bộ phát hiện.

**Quyết định:** nhóm hiệu chuẩn này chưa cung cấp mẫu nằm đáp ứng đồng thời hai điều kiện. Chưa chọn h_thr. Giữ P005–P008 dành cho đánh giá, không dùng để chỉnh ngưỡng. Việc rà tư thế này cũng không kiểm chứng độ chính xác vật lý của mặt sàn (mục 6).

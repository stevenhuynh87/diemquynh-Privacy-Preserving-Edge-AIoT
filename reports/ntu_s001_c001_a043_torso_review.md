# S001/C001 A043 — rà RGB nhóm hiệu chuẩn

Báo cáo sinh bằng `python sprint1_tools/verify_torso_review.py`. Frame đánh số từ 1.
Tracking lấy từ skeleton; tư thế lấy từ quan sát ảnh ghép RGB của trợ lý. Không suy nhãn từ COM.

| Clip | Frame đủ 17/17 | Số frame 17/17 | Đủ tracking thân | Bổ sung | Xác nhận nằm (nhóm thân) |
|---|---|---:|---:|---:|---:|
| S001C001P001R001A043 | 1-6, 10-17, 31-33 | 17 | 85 | 68 | 0 |
| S001C001P001R002A043 | 12-15, 18-23, 25 | 11 | 78 | 67 | 0 |
| S001C001P002R001A043 | 14-20, 25-35, 38-40 | 21 | 84 | 63 | 0 |
| S001C001P002R002A043 | 1-4, 6-7, 9-18 | 16 | 64 | 48 | 0 |
| S001C001P003R001A043 | 1, 3-14, 16-36, 38-40 | 37 | 71 | 34 | 0 |
| S001C001P003R002A043 | 1-12, 14-29, 32-33, 35-38 | 34 | 88 | 54 | 0 |
| S001C001P004R001A043 | 3-4, 7-8, 10-19, 21-23, 34-42, 44 | 27 | 82 | 55 | 0 |
| S001C001P004R002A043 | 1-39, 41-46, 50-51, 54 | 48 | 83 | 35 | 0 |

Xác nhận nằm trên RGB: 0/211 frame đủ 17/17; 0/635 frame đủ tracking thân (trong đó 0/424 frame bổ sung).
Trong nhóm bổ sung: inferred từ 1 đến 14 khớp COM/frame, trung vị 7; tổng 2825 lượt khớp inferred và 0 lượt khớp untracked.

Chưa chọn h_thr. Phạm vi chỉ gồm P001–P004; giữ P005–P008 để đánh giá.
Quan sát RGB không kiểm chứng mặt sàn.

Nguồn đầu vào (SHA-256):
- Tracking: `46fbd6aadf67bf8c33302f2b9b2c9fdfe0c911b1657986170eb335a44533cd4c`
- Đối chiếu 8 manifest và SHA-256 của 21 trang ảnh lưu local.

Khớp thân: ID 3, 13, 17 (1-based), đều có state 2. Không lọc theo độ cao.
Quan sát định tính của ChatGPT trên ảnh ghép RGB thu nhỏ từ video đã cung cấp.
Các khoảng quan sát và SHA-256 video nằm trong script; script không tự nhận diện tư thế.
Không xác nhận nằm không có nghĩa là đã loại trừ tư thế nằm ở mọi frame.
Số frame khớp không chứng minh đồng bộ RGB và skeleton hay độ chính xác COM.
Chi tiết số khớp inferred từng frame: cột n_com_inferred trong CSV tracking.

---
type: workflow
name: Tìm khách club hằng tuần
slug: tim-khach-club-hang-tuan
status: active
group: Bán hàng
description: Mỗi tuần tìm 10-20 nơi có dấu hiệu cần bàn, nỉ hoặc thi công club, chấm điểm và soạn tin riêng chờ chủ duyệt.
steps:
- agent: tim-khach-club
  task: 'Tìm khách tuần này. Khu vực và yêu cầu thêm của chủ (có thể trống, trống thì Hà Nội và TP.HCM): {{input}}


    Tìm 10-20 nơi theo năm bước của kỹ năng tim-khach-chu-club. Chỉ giữ nơi có dấu hiệu cụ
    thể. Xếp theo điểm phù hợp, soạn tin riêng cho nơi điểm 4-5, ghi vào CRM nếu có. Không
    gửi tin nào.'
  max_retries: 1
updated: '2026-12-06'
---

Chạy mỗi sáng thứ Hai. Kết quả là danh sách để chủ đọc, sửa tin và tự gửi qua Zalo hoặc
Facebook. Muốn chạy tự động thì tạo Nhắc hẹn trỏ vào quy trình này.

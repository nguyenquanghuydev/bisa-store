---
type: workflow
name: Báo cáo cuối ngày club
slug: bao-cao-cuoi-ngay-club
status: active
group: Vận hành club
description: Tổng hợp doanh thu, công suất bàn và giờ cao điểm của một ngày, so với cùng thứ tuần trước, ra một bản tóm tắt cho chủ club.
steps:
- agent: quan-ly-ca-club
  task: 'Viết báo cáo cuối ngày cho club. Ngày cần báo cáo và yêu cầu thêm của chủ (có thể trống, trống thì lấy hôm nay): {{input}}


    Theo đúng mẫu trong kỹ năng bao-cao-cuoi-ngay-club: doanh thu (giờ bàn, đồ uống, tổng),
    số lượt mở bàn, công suất bàn, khung giờ đông nhất, so với cùng thứ tuần trước, và tối
    đa ba việc chủ nên để ý ngày mai. Chỉ dùng số thật từ nguồn đã kết nối.'
  max_retries: 1
updated: '2026-12-06'
---

Chạy cuối mỗi ngày, sau giờ đóng cửa. Muốn nhận tự động qua Telegram thì vào trang Việc,
tạo Nhắc hẹn lúc 23:30 hằng ngày trỏ vào quy trình này, chọn kênh nhận là Telegram.

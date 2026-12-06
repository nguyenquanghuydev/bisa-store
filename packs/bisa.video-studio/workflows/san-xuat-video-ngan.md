---
type: workflow
name: Sản xuất video ngắn
slug: san-xuat-video-ngan
status: active
group: Video
description: Từ ghi chú thô và danh sách clip ra video 9:16 hoàn chỉnh, kèm phụ đề, ảnh bìa, mô tả và hashtag.
steps:
- agent: bien-kich-video
  task: 'Viết kịch bản video ngắn từ ghi chú và clip sau của chủ: {{input}}


    Làm đủ năm phần theo kỹ năng kich-ban-video-that: ba câu mở đầu có chấm điểm, lời nói,
    danh sách cảnh có đường dẫn clip và giây bắt đầu, kết thúc, phụ đề có thời điểm, mô tả
    kèm hashtag. Chọn câu mở đầu tốt nhất và dùng nó trong lời nói.'
  max_retries: 1
- agent: dung-phim-video
  task: 'Dựng video 9:16 từ kịch bản và danh sách cảnh ở bước trước. Đọc thông tin từng clip
    trước, rồi gọi bisa_video_dung một lần kèm phụ đề, sau đó cắt ảnh bìa. Trả về đường dẫn
    video, ảnh bìa, phụ đề, mô tả và hashtag.'
  max_retries: 1
updated: '2026-12-06'
---

Đưa vào: ghi chú thô (chuyện gì đã xảy ra, con số nào) và đường dẫn các clip, ví dụ
"Thi công club Mansion Hà Đông ngày 3, cân sàn lệch 8 mm, clip: D:/Clip/san.mp4,
D:/Clip/lap-ban.mp4". Kết quả là file video trong thư mục Video của bộ não, để chủ xem
lại rồi tự đăng.

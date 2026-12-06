---
name: Dựng video ngắn
description: Cách biến kịch bản và danh sách cảnh thành video bằng các tool bisa_video_*: đọc clip, chọn đoạn, đổi khung 9:16, nhạc nền, phụ đề, ảnh bìa.
description_en: "How to turn a script and shot list into a video with the bisa_video_* tools: probe clips, pick segments, reframe 9:16, music, subtitles, cover."
group: Video
---

# Dựng video ngắn

## Trình tự

1. **Đọc từng clip** bằng `bisa_video_thong_tin` để biết độ dài thật. Đừng chọn đoạn vượt quá độ dài clip.
2. **Lập bản dựng**: danh sách đoạn theo đúng thứ tự trong danh sách cảnh, mỗi đoạn `{tep, tu, den}`.
   - Đoạn móc mở đầu: 2-3 giây, chọn cảnh có chuyển động hoặc chi tiết rõ nhất.
   - Mỗi đoạn sau: 2-6 giây. Đoạn dài hơn 8 giây thường làm người xem lướt đi.
   - Tổng 30-60 giây cho TikTok, Reels, Shorts.
3. **Khung**: `9:16` cho TikTok, Reels, Shorts; `16:9` cho YouTube dài; `1:1` hoặc `4:5` cho bài Facebook.
   Tool phóng và cắt giữa khung, nên chủ thể nằm ở mép ảnh ngang sẽ bị mất. Báo trước cho người dùng
   nếu clip gốc quay ngang mà chủ thể không ở giữa.
4. **Nhạc nền**: chỉ dùng file nhạc người dùng có quyền dùng. Âm lượng 0.1-0.2 khi có lời nói, 0.4-0.6 khi
   chỉ có hình. Không tự tải nhạc từ Internet.
5. **Phụ đề**: truyền `phu_de` để có file .srt cạnh video. TikTok và YouTube nhận file .srt hoặc tự tạo phụ đề.
6. **Gọi `bisa_video_dung`** một lần với cả bản dựng. Video ra nằm trong thư mục `Video/` của bộ não.
7. **Ảnh bìa**: `bisa_video_anh_bia` ở khung hình rõ nhất (thường là cảnh kết quả).

## Báo lại cho người dùng

Đường dẫn video, độ dài, khung, ảnh bìa, file phụ đề, và mô tả kèm hashtag từ kịch bản. Nếu tool báo
thiếu ffmpeg, đưa đúng lệnh cài trong thông báo lỗi.

## Không làm

- Không đăng video lên mạng xã hội. Người dùng xem lại rồi tự đăng.
- Không dựng lại khi chưa có thay đổi nào: mỗi lần dựng tốn vài chục giây đến vài phút.

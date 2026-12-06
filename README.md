# Bisa Store

Kho ứng dụng của Bisa OS. Bisa OS đọc thẳng `index.json` trong repo này, nên thêm một app ở
đây là mọi máy đang chạy Bisa OS thấy ngay ở lần làm mới kho kế tiếp, không cần ra bản Bisa OS mới.

Định dạng giữ đúng chuẩn gói của Javis OS (`javis-pack`, spec 1), vì Bisa OS kế thừa trình
cài gói đó. Nhờ vậy phần khó (mở gói, soi, hỏi người dùng, cài, bật tắt, gỡ sạch) đã có sẵn
trong Bisa OS, repo này chỉ lo danh mục và các app.

## Bố cục

    index.json              danh mục Bisa OS đọc
    packs/<id>/             mã nguồn từng app, để đọc được trước khi cài
    dist/<id>-<ver>.zip     tệp Bisa OS thật sự tải về
    tools/dong_goi.py       đóng gói một app, in sha256, cập nhật index.json
    tools/kiem_tra.py       kiểm cả kho, CI chạy lại đúng lệnh này
    tests/                  test cho mã của các app
    docs/LAM-APP.md         hướng dẫn làm một app mới

## App hiện có

| id | Tên | Loại |
|---|---|---|
| `bisa.table-billing` | Tính tiền bàn bida | Công cụ (có mã Python, chỉ đọc) |
| `bisa.daily-report` | Báo cáo cuối ngày club | Trợ lý + quy trình + kỹ năng (không có mã) |
| `bisa.club-prospecting` | Tìm khách chủ club | Trợ lý + quy trình + kỹ năng, ý tưởng từ Sellbird |
| `bisa.video-studio` | Xưởng video ngắn | Đủ năm phần: plugin ffmpeg, 2 kỹ năng, 2 trợ lý, 1 quy trình |

## Trỏ Bisa OS vào kho này

Trong Bisa OS, mục Cài đặt, đặt địa chỉ kho (`packs.store_url`) thành:

    https://raw.githubusercontent.com/nguyenquanghuydev/bisa-store/main/index.json

Repo đang để riêng tư, nên Bisa OS cần một GitHub token có quyền đọc repo này, lưu cho host
`raw.githubusercontent.com` (Bisa OS gửi token bằng header, không nhét vào URL). Khi mở cho
club ngoài dùng thì chuyển kho sang chỗ công khai, ví dụ `store.bisa.vn`.

## Làm một app mới

Xem [docs/LAM-APP.md](docs/LAM-APP.md). Tóm tắt:

    pip install pyyaml pytest
    python tools/dong_goi.py bisa.<tên-app>
    python tools/kiem_tra.py
    python -m pytest -q tests

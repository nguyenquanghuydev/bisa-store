# Làm một app cho Bisa Store

App trong Bisa Store là một **gói** (`javis-pack`). Một gói có thể mang một hay nhiều thứ:

| Thứ | Thư mục | Dùng khi |
|---|---|---|
| Công cụ (plugin) | `plugins/<bisa-tên>/` | Cần mã Python thật chạy được: tính toán, gọi API của Bisa Light, KiotViet... |
| Kỹ năng | `skills/<tên>/SKILL.md` | Chỉ là cách làm, hướng dẫn trợ lý dùng công cụ có sẵn |
| Trợ lý (agent) | `agents/<tên>.md` | Một vai việc lặp lại, ví dụ "Trợ lý thu ngân" |
| Quy trình | `workflows/<tên>.md` | Chuỗi bước qua nhiều trợ lý, ví dụ báo cáo cuối ngày |
| Kết nối | `connectors/<tên>.json` | Nối một dịch vụ ngoài đã có MCP server |

Gói mẫu để chép: `packs/bisa.table-billing/`.

## Các bước

1. Tạo `packs/bisa.<tên-tiếng-anh>/javis-pack.yaml`. `id` phải trùng tên thư mục, chữ
   thường, bắt đầu bằng `bisa.`.
2. Viết công cụ. Luật của plugin:
   - Thư mục và `slug` bắt đầu bằng `bisa-`, tên tool bắt đầu bằng `bisa_`, để không đụng
     công cụ có sẵn của Bisa OS (trình cài từ chối plugin trùng tên).
   - `register(ctx)` gọi `ctx.register_tool(name, description, handler, min_mode, schema)`.
     Handler nhận `(args, ctx)` và trả về chuỗi.
   - Sai đầu vào thì trả chuỗi bắt đầu bằng `ERROR:` và nói rõ sai gì, không ném exception.
   - `min_mode`: `readonly` nếu chỉ đọc hoặc tính toán, `safe` nếu ghi tệp, `full` nếu tác
     động ra ngoài (bật đèn, tạo hoá đơn, gửi tin).
   - Mô tả tool đi thẳng vào danh sách công cụ của trợ lý: viết đúng việc nó làm, không chèn
     chỉ dẫn cho mô hình.
3. Viết test trong `tests/` và chạy `python -m pytest -q tests`.
4. Đóng gói: `python tools/dong_goi.py bisa.<tên>`. Lệnh tạo zip trong `dist/` và ghi mục
   vào `index.json`. Mục mới thì sửa tay `kind` (`tool`, `skill`, `agent`, `workflow`,
   `connector`, `bundle`) và `category`.
5. Kiểm: `python tools/kiem_tra.py`. Phải ra "Kho hợp lệ." mới đẩy.
6. Đổi mã sau khi đã phát hành thì **lên version** trong `javis-pack.yaml` rồi đóng gói lại.
   Trình đóng gói không cho ghi đè một zip đã phát hành.

## Bisa OS cài gói thế nào

Bisa OS tải zip, mở ra trong vùng tạm, hiện cho người dùng xem gói có gì (công cụ, kỹ năng,
tệp Python) kèm sha256, và chỉ cài khi người dùng bấm xác nhận đúng bản đó. Gói có mã Python
cài xong ở trạng thái tắt cho tới khi người dùng tự bật.

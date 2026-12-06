---
name: Tính tiền bàn bida
description: Tính tiền giờ chơi bida cho khách theo bảng giá từng khung giờ, làm tròn phút, giảm giá thành viên. Dùng kèm tool bisa_tinh_tien_ban.
description_en: "Bill a billiard table by time band, minute rounding and member discount. Pairs with the bisa_tinh_tien_ban tool."
group: Vận hành club
---

# Tính tiền bàn bida

## Khi nào dùng

Khi chủ club, thu ngân hay quản lý hỏi kiểu "bàn 5 vào 16h30 ra 18h15 hết bao nhiêu", "khách
chơi từ 10 giờ tối tới 1 rưỡi sáng", "thẻ thành viên giảm 10% thì còn bao nhiêu", hoặc muốn
kiểm lại một hoá đơn mà khách thắc mắc.

## Trước khi tính, cần đủ ba thứ

1. **Giờ vào và giờ ra.** Khách chỉ nói giờ thì truyền HH:MM. Ca chơi qua nhiều ngày thì
   truyền cả ngày.
2. **Bảng giá của club.** Nếu club có giá khác nhau theo khung giờ (giờ thường, giờ vàng, qua
   đêm) thì truyền `bang_gia`. Chưa biết bảng giá thì **hỏi lại một câu**, đừng tự đặt giá.
   Nếu bảng giá đã có trong ghi chú của club (bộ não), đọc từ đó.
3. **Quy tắc làm tròn của club.** Có club tính đúng phút, có club tính theo block 5, 10 hoặc
   15 phút, có club tính tối thiểu 30 phút. Không biết thì tính đúng phút và nói rõ là đã
   tính đúng phút.

## Cách gọi tool

Gọi `bisa_tinh_tien_ban`. Ví dụ club có ba khung giá:

    gio_vao: "16:30", gio_ra: "18:15",
    bang_gia: [
      {ten: "Giờ thường", tu: "08:00", den: "17:00", gia_gio: 50000},
      {ten: "Giờ vàng",   tu: "17:00", den: "23:00", gia_gio: 70000},
      {ten: "Qua đêm",    tu: "23:00", den: "08:00", gia_gio: 60000}
    ]

Tiền đồ uống, đồ ăn, thuê cơ thì cộng vào `tien_dich_vu`. Giảm giá thành viên mặc định chỉ
áp vào tiền giờ. Club áp giảm giá cho cả hoá đơn thì thêm `giam_gia_ap_dung: "tat_ca"`.

## Báo lại kết quả thế nào

Một câu là đủ, lấy từ trường `tom_tat`. Khi ca chơi vắt qua hai khung giá trở lên, thêm
từng dòng của `chi_tiet` để thu ngân đọc cho khách nghe, vì đây là chỗ khách hay thắc mắc
nhất.

Nếu số ra trông bất thường (ca chơi hơn 12 tiếng, hoặc tổng tiền cao gấp nhiều lần một ca
bình thường), nói ra điều đó trước khi đưa số, vì thường là nhập nhầm giờ hoặc nhầm ngày.

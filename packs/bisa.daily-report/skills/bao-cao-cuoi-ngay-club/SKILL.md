---
name: Báo cáo cuối ngày club
description: Định nghĩa các chỉ số báo cáo cuối ngày của club bida (doanh thu giờ bàn, đồ uống, công suất bàn, giờ cao điểm) và mẫu báo cáo gửi chủ.
description_en: "Defines a billiard club's end-of-day metrics (table and drink revenue, utilisation, peak hours) and the report template for the owner."
group: Vận hành club
---

# Báo cáo cuối ngày club

## Thông tin cần có về club

Lấy từ ghi chú của club trong bộ não. Chưa có thì hỏi chủ một lần rồi đề nghị lưu lại:

- Số bàn đang hoạt động (không tính bàn hỏng, bàn để trưng bày).
- Giờ mở cửa và đóng cửa.
- Cách phân biệt tiền giờ bàn với đồ uống trong phần mềm bán hàng (thường là nhóm hàng
  "Giờ chơi" hay "Tiền bàn" trong KiotViet).

## Các chỉ số

| Chỉ số | Cách tính |
|---|---|
| Doanh thu giờ bàn | Tổng tiền các dòng thuộc nhóm giờ chơi trong ngày |
| Doanh thu đồ uống, dịch vụ | Tổng tiền các dòng còn lại |
| Tổng doanh thu | Hai dòng trên cộng lại, sau giảm giá |
| Số lượt mở bàn | Số hoá đơn có dòng giờ chơi |
| Giờ chơi trung bình một lượt | Tổng giờ chơi chia số lượt |
| Công suất bàn | Tổng giờ chơi chia (số bàn nhân số giờ mở cửa), ra phần trăm |
| Khung giờ đông nhất | Khung một giờ có nhiều bàn đang mở cùng lúc nhất |
| Đồ uống trên mỗi lượt | Doanh thu đồ uống chia số lượt mở bàn |

Công suất bàn là con số chủ club quan tâm nhất: dưới 30 phần trăm là vắng, 30 đến 60 là
ổn, trên 60 là đông. Đây là ngưỡng tham khảo, chủ club có thể đặt ngưỡng riêng.

## Mẫu báo cáo

    Báo cáo ngày <ngày> (<thứ>)
    Tổng doanh thu: <số>đ (<+/- %> so với <thứ> tuần trước)
    - Giờ bàn: <số>đ, <số lượt> lượt, trung bình <giờ> giờ/lượt
    - Đồ uống, dịch vụ: <số>đ, <số>đ/lượt
    Công suất bàn: <%> (<vắng/ổn/đông>), đông nhất <khung giờ> với <n>/<tổng> bàn
    Để ý ngày mai:
    1. ...

Tối đa ba việc cần để ý, mỗi việc một dòng, phải xuất phát từ số liệu (ví dụ: "Đồ uống
mỗi lượt giảm từ 35k còn 22k, kiểm tra lại tủ lạnh hoặc nhân viên mời nước").

## Điều không được làm

- Không bịa số khi chưa có nguồn. Nói rõ cần kết nối KiotViet hoặc gửi file xuất hoá đơn.
- Không gộp tiền cọc, tiền thẻ thành viên nạp trước vào doanh thu ngày.

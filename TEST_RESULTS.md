# Kết quả kiểm thử Lab 8 — 03/12/2026

| Bài | PlatformIO | Wokwi lint | Flow và logic | Dashboard | MQTT giả lập |
| --- | --- | --- | --- | --- | --- |
| `bai1` | PASS | PASS | PASS | HTTP 200 | PASS |
| `bai2` | PASS | PASS | PASS | HTTP 200 | PASS |
| `bai3` | PASS | PASS | PASS | HTTP 200 | PASS |
| `bai4` | PASS | PASS | PASS | HTTP 200 | PASS |
| `bai5` | PASS | PASS | PASS | HTTP 200 | PASS |
| `bai1_vn` | PASS | PASS | PASS | HTTP 200 | PASS |
| `bai2_vn` | PASS | PASS | PASS | HTTP 200 | PASS |
| `bai3_vn` | PASS | PASS | PASS | HTTP 200 | PASS |

PlatformIO đã tạo `firmware.bin` và `firmware.elf` trong `.pio/build/esp32dev/` của cả tám thư mục `wokwi/`. Wokwi CLI 0.29.1 đã lint cả tám sơ đồ với `--warnings-as-errors`: không có lỗi hoặc cảnh báo. CLI có một thông báo mức info cho loại board `board-esp32-devkit-c-v4`; đây là board đã mở được trong Wokwi Diagram Editor. Bài kiểm thử flow chạy các hàm gửi lệnh và xử lý phản hồi, đồng thời kiểm tra topic, mạch và dây nối. Bài kiểm thử runtime khởi động riêng từng flow bằng Node-RED 4.1.18 cùng `node-red-dashboard` 3.6.6 và nhận HTTP 200 tại `/ui/`. Bài kiểm thử MQTT dùng namespace duy nhất trên broker công cộng: inject lệnh `1`, thiết bị giả lập nhận `/v3/set`, trả `/v3/state`, Node-RED nhận và phát lại xác nhận `Đèn thực tế: BẬT`.

Trong quá trình kiểm thử, `ui_base` thiếu trường `theme` làm Node-RED báo `TypeError`; sơ đồ Wokwi cũng dùng giá trị màu LED `lime` không hợp lệ. Đã sửa trong `scripts/generate.py`, cập nhật cả tám flow/sơ đồ và chạy lại các kiểm tra thành công.

Chưa kiểm thử trực tiếp firmware trong trình mô phỏng Wokwi hoặc ESP32 thật. License đã được người dùng cài trong extension VS Code, nhưng phiên kiểm thử dòng lệnh này không điều khiển được cửa sổ VS Code; Wokwi CLI yêu cầu token CI riêng. Kết quả MQTT xác nhận flow và broker trao đổi đúng với thiết bị giả lập, chưa xác nhận firmware ESP32 chạy trong mô phỏng.

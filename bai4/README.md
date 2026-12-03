# bai4: Đồng bộ trạng thái khi khởi động

Reset ESP32; sau khi MQTT kết nối, Dashboard nhận trạng thái GPIO hiện tại.

- Chạy Dashboard: `npm.cmd run bai4` tại thư mục `lab8` (PowerShell).
- Build firmware: `npm.cmd run build:bai4` hoặc mở `wokwi/` trong VS Code.
- Xem mạch, MQTT topics và quy trình kiểm thử trong [README chung](../README.md).

Firmware trong `wokwi/` là một project độc lập và đã bao gồm đầy đủ các cơ chế của Lab 8; bài này tập trung quan sát phần nêu trên.

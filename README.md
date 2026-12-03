# Lab 8 – Đồng bộ trạng thái ESP32 và Dashboard

Lab 8 gồm năm bài trên lớp (`bai1`–`bai5`) và ba bài về nhà (`bai1_vn`–`bai3_vn`). Mỗi bài có `flows.json` để chạy Node-RED và thư mục `wokwi/` chứa chương trình ESP32 cùng sơ đồ mạch. Cách chia thư mục theo [Lab 7](https://github.com/maihuy1301/2026_iot_lab7).

## Chuẩn bị một lần

Cần có Node.js, Python/PlatformIO, VS Code với hai extension **PlatformIO IDE** và **Wokwi Simulator**. License Wokwi phải được kích hoạt trong VS Code.

Nếu chưa có mã nguồn, mở PowerShell và chạy:

```powershell
git clone https://github.com/MinhQuann205/2026_IOT_Lap8.git
cd 2026_IOT_Lap8
npm.cmd ci
```

Nếu đã có mã nguồn, mở terminal tại thư mục chứa `package.json` và chỉ chạy `npm.cmd ci`. Trên Command Prompt hoặc Bash, có thể dùng `npm`.

## Cách chạy từng bài

Làm theo thứ tự từ `bai1` đến `bai3_vn`. Với mỗi dòng trong bảng:

1. Chạy lệnh **Build ESP32**. Đợi PlatformIO báo `SUCCESS`.
2. Chạy lệnh **Node-RED** ở một terminal khác. Mở Dashboard tại `http://localhost:1880/ui`.
3. Trong VS Code, mở `<tên_bài>/wokwi/diagram.json`. Nhấn `Ctrl+Shift+P` → **Wokwi: Select Config File** → chọn `wokwi.toml` nằm **cùng thư mục với sơ đồ đang mở**. Sau đó bấm nút ▶.
4. Thử thao tác ghi ở cột cuối. Trước khi sang bài kế tiếp, dừng Wokwi và nhấn `Ctrl+C` ở terminal Node-RED.

| Bài | Build ESP32 | Chạy Node-RED | Thao tác cần thử |
| --- | --- | --- | --- |
| `bai1` | `npm.cmd run build:bai1` | `npm.cmd run bai1` | Xem V0 (nhiệt độ), V1 (độ ẩm), V3 (đèn), V5 (kết nối) trên Dashboard. |
| `bai2` | `npm.cmd run build:bai2` | `npm.cmd run bai2` | Mở Serial Monitor, xem ESP32 nối Wi-Fi/MQTT; Dashboard tiếp tục nhận cảm biến. |
| `bai3` | `npm.cmd run build:bai3` | `npm.cmd run bai3` | Nhấn nút xanh trên mạch; LED đổi và switch trên Dashboard cập nhật. |
| `bai4` | `npm.cmd run build:bai4` | `npm.cmd run bai4` | Reset ESP32; sau khi kết nối, Dashboard trở về đúng trạng thái LED. |
| `bai5` | `npm.cmd run build:bai5` | `npm.cmd run bai5` | Gạt switch trên Dashboard; xem LED và dòng thời gian phản hồi `App → ESP32 → App`. |
| `bai1_vn` | `npm.cmd run build:bai1_vn` | `npm.cmd run bai1_vn` | Bật/tắt luân phiên bằng nút trên mạch và switch trên App; hai bên phải khớp. |
| `bai2_vn` | `npm.cmd run build:bai2_vn` | `npm.cmd run bai2_vn` | Gửi `x` trong Serial Monitor để ngắt mạng, đổi LED bằng nút, gửi `r` để nối lại; Dashboard phải nhận trạng thái mới. |
| `bai3_vn` | `npm.cmd run build:bai3_vn` | `npm.cmd run bai3_vn` | Nhấn nút một lần và thay giá trị DHT22: chỉ gửi cảm biến khi nhiệt độ lệch ít nhất 0,5 °C hoặc độ ẩm lệch ít nhất 1%. |

**Chọn đúng cặp bài.** Khi chạy `npm.cmd run bai1_vn`, hãy mở sơ đồ và cấu hình trong `bai1_vn/wokwi/`. Nếu Wokwi báo thiếu `firmware.bin`, chạy lại lệnh build của bài đó và kiểm tra file trong `wokwi/.pio/build/esp32dev/`.

## Mạch và MQTT

Mạch Wokwi dùng LED ở GPIO 2, nút nhấn ở GPIO 18 (nối GND, `INPUT_PULLUP`) và DHT22 ở GPIO 15. Nếu chuyển sang ESP32 thật, sửa `WIFI_SSID` và `WIFI_PASSWORD` trong `wokwi/config.h`, đồng thời nối LED qua điện trở 220 Ω. ESP32 và máy chạy Node-RED đều cần kết nối tới broker.

Mỗi bài dùng `BASE_TOPIC = iot_lab8/smart_env/<tên_bài>` trên `broker.emqx.io:1883`, giống cách dùng MQTT trong Lab 7. Đây là broker công cộng; khi chạy cùng người khác, nên đổi phần cuối topic cho riêng mình trong cả `config.h` và `flows.json`.

| Kênh | Topic sau `BASE_TOPIC` | Chức năng |
| --- | --- | --- |
| V0 | `/v0` | Nhiệt độ DHT22, ESP32 gửi lên App. |
| V1 | `/v1` | Độ ẩm DHT22, ESP32 gửi lên App. |
| V3 lệnh | `/v3/set` | Switch trên App gửi `0` hoặc `1` tới ESP32. |
| V3 trạng thái | `/v3/state` | ESP32 gửi trạng thái LED thực tế về App. |
| V5 | `/v5` | Trạng thái kết nối `Online`/`Offline`. |

App chỉ gửi **lệnh** qua `/v3/set`; LED đổi xong, ESP32 mới xác nhận qua `/v3/state`. Bấm nút vật lý cũng gửi cùng bản tin xác nhận này. Trạng thái được giữ trên broker để Dashboard nhận đúng khi mở lại. Lệnh `/set` không được giữ, tránh chạy lại lệnh cũ sau khi reset.

Khi vừa khởi động, LED mặc định tắt. Sau khi ESP32 kết nối MQTT, nó gửi trạng thái tắt lên Dashboard. Khi mất mạng, nút vật lý vẫn dùng được; có mạng trở lại thì trạng thái LED và giá trị cảm biến gần nhất được gửi lại. Nút được chống dội 50 ms. DHT22 được đọc mỗi 2 giây và chỉ gửi khi thay đổi qua ngưỡng nêu trong `bai3_vn`.

## Kiểm tra và nộp bài

Các lệnh dưới đây kiểm tra mã nguồn và flow mà không cần bấm chạy từng mạch Wokwi:

```powershell
npm.cmd run test:static
npm.cmd run test:runtime
npm.cmd run test:mqtt
```

`test:mqtt` cần Internet. Nó dùng một topic thử riêng để gửi lệnh tới thiết bị MQTT giả lập rồi kiểm tra phản hồi của Node-RED. Kết quả từng bài nằm trong [TEST_RESULTS.md](TEST_RESULTS.md). Kiểm thử bằng thiết bị giả lập không thay cho việc tự bấm nút và xem LED trong Wokwi.

Để đóng gói mã nguồn, chạy:

```powershell
python scripts/package.py
```

Script lưu `lab8_submission.zip` vào thư mục cha của dự án và thêm số thứ tự nếu tên đã tồn tại. ZIP gồm tám bài, README, báo cáo kiểm thử và các script. Sau khi giải nén trên máy khác, chạy `npm.cmd ci` và build bài cần mở trong Wokwi.

`firmware/sketch.ino` là mã gốc dùng chung. Nếu sửa firmware, chạy `python scripts/generate.py` để cập nhật bản `sketch.ino` trong từng bài, rồi build lại các bài cần kiểm tra.

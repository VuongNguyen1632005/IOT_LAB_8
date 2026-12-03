"""Generate independent Lab 8 Wokwi projects and Node-RED flows.

Run from any directory: python lab8/scripts/generate.py
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKETCH = (ROOT / "firmware" / "sketch.ino").read_text(encoding="utf-8")

EXERCISES = {
    "bai1": "Ánh xạ Firmware và Virtual Pins",
    "bai2": "Tích hợp kết nối Platform",
    "bai3": "Publish trạng thái khi thay đổi",
    "bai4": "Đồng bộ trạng thái khi khởi động",
    "bai5": "Đo vòng lặp phản hồi",
    "bai1_vn": "Điều khiển đèn hai chiều",
    "bai2_vn": "Tự khôi phục kết nối và đồng bộ",
    "bai3_vn": "Debounce và Dead-band",
}

CHECKS = {
    "bai1": "Mở config.h và đối chiếu V0/V1/V3/V5 với bảng MQTT trong README gốc.",
    "bai2": "Quan sát log Wi-Fi/MQTT và xác nhận cảm biến vẫn được đọc mỗi 2 giây.",
    "bai3": "Nhấn nút vật lý và xem /v3/state cùng switch đổi ngay.",
    "bai4": "Reset ESP32; sau khi MQTT kết nối, Dashboard nhận trạng thái GPIO hiện tại.",
    "bai5": "Gạt switch, đọc RTT trên Dashboard và các mốc millis() trong Serial Monitor.",
    "bai1_vn": "Thử điều khiển luân phiên bằng nút vật lý và switch; hai trạng thái luôn khớp.",
    "bai2_vn": "Ngắt mạng, đổi đèn tại thiết bị, nối lại mạng và quan sát trạng thái được gửi lại.",
    "bai3_vn": "Thử dội nút và đổi DHT22 dưới/trên ngưỡng 0,5 °C hoặc 1%.",
}


def put(path: Path, value: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8", newline="\n")


def diagram(name):
    return {
        "version": 1,
        "author": f"IoT Lab 8 - {name}",
        "editor": "wokwi",
        "parts": [
            {"type": "board-esp32-devkit-c-v4", "id": "esp", "top": 0, "left": 0, "attrs": {}},
            {"type": "wokwi-led", "id": "led", "top": -75, "left": 210,
             "attrs": {"color": "green", "label": "V3 LED"}},
            {"type": "wokwi-resistor", "id": "r1", "top": -20, "left": 150,
             "attrs": {"value": "220"}},
            {"type": "wokwi-pushbutton", "id": "btn", "top": 55, "left": 230,
             "attrs": {"color": "blue", "label": "Physical button"}},
            {"type": "wokwi-dht22", "id": "dht", "top": 145, "left": 210,
             "attrs": {"temperature": "27.5", "humidity": "65.0"}},
        ],
        "connections": [
            ["esp:TX", "$serialMonitor:RX", "", []],
            ["esp:RX", "$serialMonitor:TX", "", []],
            ["esp:2", "r1:1", "green", ["h0"]],
            ["r1:2", "led:A", "green", ["h0"]],
            ["led:C", "esp:GND.2", "black", ["v0"]],
            ["esp:18", "btn:1.l", "blue", ["h0"]],
            ["btn:2.l", "esp:GND.1", "black", ["v0"]],
            ["dht:VCC", "esp:3V3", "red", ["v0"]],
            ["dht:GND", "esp:GND.3", "black", ["v0"]],
            ["dht:SDA", "esp:15", "green", ["v0"]],
        ],
        "dependencies": {},
    }


def flow(name, title):
    base = f"iot_lab8/smart_env/{name}"
    prefix = name.replace("_", "")

    def ident(suffix):
        return f"{prefix}_{suffix}"

    tab, broker, ui_tab = ident("flow"), ident("broker"), ident("ui_tab")
    control, feedback, sensor = ident("control"), ident("feedback"), ident("sensor")
    nodes = [
        {"id": tab, "type": "tab", "label": f"Lab 8 - {title}", "disabled": False,
         "info": "MQTT /set -> GPIO -> retained /state; GPIO is authoritative."},
        {"id": broker, "type": "mqtt-broker", "name": "EMQX Public Broker",
         "broker": "broker.emqx.io", "port": "1883", "autoConnect": True,
         "usetls": False, "protocolVersion": "4", "keepalive": "60", "cleansession": True},
        {"id": ident("base"), "type": "ui_base",
         "theme": {"name": "theme-dark"},
         "site": {"name": f"Lab 8 - {title}", "hideToolbar": "false",
                  "dateFormat": "DD/MM/YYYY",
                  "sizes": {"sx": 48, "sy": 48, "gx": 10, "gy": 10,
                            "cx": 10, "cy": 10, "px": 10, "py": 10}}},
        {"id": ui_tab, "type": "ui_tab", "name": f"{name} - {title}",
         "icon": "dashboard", "order": 1, "disabled": False, "hidden": False},
        {"id": control, "type": "ui_group", "name": "Điều khiển đèn",
         "tab": ui_tab, "order": 1, "disp": True, "width": "6", "collapse": False},
        {"id": feedback, "type": "ui_group", "name": "Phản hồi ESP32",
         "tab": ui_tab, "order": 2, "disp": True, "width": "6", "collapse": False},
        {"id": sensor, "type": "ui_group", "name": "Cảm biến DHT22",
         "tab": ui_tab, "order": 3, "disp": True, "width": "6", "collapse": False},
        {"id": ident("switch"), "type": "ui_switch", "z": tab,
         "name": "Công tắc V3", "label": "Đèn LED (V3)", "group": control,
         "order": 1, "width": 6, "height": 1, "passthru": False,
         "decouple": "false", "topic": "v3", "onvalue": "1", "onvalueType": "str",
         "offvalue": "0", "offvalueType": "str", "animate": True,
         "x": 130, "y": 100, "wires": [[ident("command")]]},
        {"id": ident("command"), "type": "function", "z": tab,
         "name": "Ghi mốc gửi lệnh", "func":
         f"flow.set('pendingSince', Date.now());\nmsg.topic = '{base}/v3/set';\n"
         "msg.payload = String(msg.payload);\nreturn msg;",
         "outputs": 1, "x": 360, "y": 100, "wires": [[ident("set_out")]]},
        {"id": ident("set_out"), "type": "mqtt out", "z": tab,
         "name": "V3 set (không retain)", "topic": "", "qos": "1",
         "retain": "false", "broker": broker, "x": 600, "y": 100, "wires": []},
        {"id": ident("state_in"), "type": "mqtt in", "z": tab,
         "name": "V3 state (retained)", "topic": f"{base}/v3/state",
         "qos": "1", "datatype": "utf8", "broker": broker,
         "x": 140, "y": 200, "wires": [[ident("feedback_fn")]]},
        {"id": ident("feedback_fn"), "type": "function", "z": tab,
         "name": "Trạng thái thật và RTT", "func":
         "const value = String(msg.payload).trim();\n"
         "if (value !== '0' && value !== '1') return [null, null, null];\n"
         "const sent = flow.get('pendingSince');\n"
         "const age = sent ? Date.now() - sent : -1;\n"
         "if (sent) flow.set('pendingSince', null);\n"
         "const state = value === '1' ? 'BẬT' : 'TẮT';\n"
         "return [{payload:value}, {payload:'Đèn thực tế: ' + state}, "
         "{payload:age >= 0 && age < 10000 ? 'App → ESP32 → App: ' + age + ' ms' "
         ": 'Cập nhật từ ESP32 / khởi động'}];",
         "outputs": 3, "x": 390, "y": 200,
         "wires": [[ident("switch")], [ident("state_text")], [ident("latency_text")]]},
        {"id": ident("state_text"), "type": "ui_text", "z": tab,
         "group": feedback, "order": 1, "width": 6, "height": 1,
         "name": "LED thực tế", "label": "Trạng thái", "format": "{{msg.payload}}",
         "layout": "row-spread", "x": 650, "y": 190, "wires": []},
        {"id": ident("latency_text"), "type": "ui_text", "z": tab,
         "group": feedback, "order": 2, "width": 6, "height": 1,
         "name": "Độ trễ", "label": "Phản hồi", "format": "{{msg.payload}}",
         "layout": "row-spread", "x": 650, "y": 230, "wires": []},
        {"id": ident("online_in"), "type": "mqtt in", "z": tab,
         "name": "V5 online", "topic": f"{base}/v5", "qos": "1",
         "datatype": "utf8", "broker": broker,
         "x": 130, "y": 280, "wires": [[ident("online_text")]]},
        {"id": ident("online_text"), "type": "ui_text", "z": tab,
         "group": feedback, "order": 3, "width": 6, "height": 1,
         "name": "Kết nối", "label": "ESP32", "format": "{{msg.payload}}",
         "layout": "row-spread", "x": 390, "y": 280, "wires": []},
    ]
    for pin, label, unit, minimum, maximum, y in [
        ("v0", "Nhiệt độ", "°C", 0, 50, 370),
        ("v1", "Độ ẩm", "%", 0, 100, 440),
    ]:
        nodes.extend([
            {"id": ident(pin + "_in"), "type": "mqtt in", "z": tab,
             "name": f"{pin.upper()} {label}", "topic": f"{base}/{pin}",
             "qos": "1", "datatype": "utf8", "broker": broker,
             "x": 140, "y": y, "wires": [[ident(pin + "_gauge")]]},
            {"id": ident(pin + "_gauge"), "type": "ui_gauge", "z": tab,
             "name": label, "group": sensor, "order": 1 if pin == "v0" else 2,
             "width": 3, "height": 3, "gtype": "gage", "title": label,
             "label": unit, "format": "{{value}}", "min": minimum, "max": maximum,
             "colors": ["#22c55e", "#facc15", "#ef4444"],
             "seg1": "", "seg2": "", "x": 390, "y": y, "wires": []},
        ])
    return nodes


def config(name):
    return f'''#pragma once
// Change these values for your own Wi-Fi and unique MQTT namespace.
// Wokwi uses Wokwi-GUEST with an empty password.
#define WIFI_SSID "Wokwi-GUEST"
#define WIFI_PASSWORD ""
#define MQTT_BROKER "broker.emqx.io"
#define MQTT_PORT 1883
#define DEVICE_ID "{name}"
#define BASE_TOPIC "iot_lab8/smart_env/{name}"

// Lab 7 mapping retained: V0 temperature, V1 humidity, V3 LED, V5 online.
#define LED_PIN 2
#define BUTTON_PIN 18
#define DHT_PIN 15

constexpr unsigned long BUTTON_DEBOUNCE_MS = 50;
constexpr unsigned long SENSOR_INTERVAL_MS = 2000;
constexpr unsigned long WIFI_RETRY_MS = 10000;
constexpr unsigned long MQTT_RETRY_MS = 5000;
constexpr unsigned long PUBLISH_RETRY_MS = 500;
constexpr float TEMP_DEADBAND_C = 0.5f;
constexpr float HUM_DEADBAND_PERCENT = 1.0f;
'''


def main():
    for name, title in EXERCISES.items():
        folder = ROOT / name
        wokwi = folder / "wokwi"
        put(folder / "README.md", f"""# {name}: {title}

{CHECKS[name]}

- Chạy Dashboard: `npm.cmd run {name}` tại thư mục `lab8` (PowerShell).
- Build firmware: `npm.cmd run build:{name}` hoặc mở `wokwi/` trong VS Code.
- Xem mạch, MQTT topics và quy trình kiểm thử trong [README chung](../README.md).

Firmware trong `wokwi/` là một project độc lập và đã bao gồm đầy đủ các cơ chế của Lab 8; bài này tập trung quan sát phần nêu trên.
""")
        put(folder / "flows.json", json.dumps(flow(name, title), ensure_ascii=False, indent=2) + "\n")
        put(wokwi / "config.h", config(name))
        put(wokwi / "sketch.ino", SKETCH)
        put(wokwi / "diagram.json", json.dumps(diagram(name), ensure_ascii=False, indent=2) + "\n")
        put(wokwi / "libraries.txt", "PubSubClient\nDHT sensor library\nAdafruit Unified Sensor\n")
        put(wokwi / "platformio.ini", """[platformio]
src_dir = .

[env:esp32dev]
platform = espressif32
board = esp32dev
framework = arduino
monitor_speed = 115200
lib_deps =
    adafruit/DHT sensor library@^1.4.6
    adafruit/Adafruit Unified Sensor@^1.1.14
    knolleary/PubSubClient@^2.8
""")
        put(wokwi / "wokwi.toml", """[wokwi]
version = 1
firmware = '.pio/build/esp32dev/firmware.bin'
elf = '.pio/build/esp32dev/firmware.elf'
""")


if __name__ == "__main__":
    main()

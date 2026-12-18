# AFET — User Guide

Automation Field Engineer Toolkit (AFET) v1.0 — công cụ hỗ trợ kỹ sư tự động hóa trong commissioning, troubleshooting, maintenance và engineering tại nhà máy.

> **AFET là công cụ hỗ trợ, không thay thế phần mềm chính hãng** (TIA Portal, Sysmac Studio, GX Works, TwinCAT, Studio 5000, EcoStruxure…). Baseline hoạt động **read-only, offline-first**: không tự động ghi cấu hình, không điều khiển thiết bị thật, không upload dữ liệu nhà máy lên Internet.

## 1. Cài đặt & khởi chạy

**Yêu cầu:** Windows 10/11, Python 3.12 (khi chạy từ source).

```bash
# Từ source
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python main.py

# Từ bản build
dist\AFET\AFET.exe
```

**Dữ liệu ứng dụng** lưu tại `%LOCALAPPDATA%\AFET\` (có thể override bằng biến môi trường `AFET_DATA_DIR`):

| Thư mục | Nội dung |
|---|---|
| `afet.db` | SQLite database |
| `logs\app.log`, `error.log`, `audit.log`, `comm.log` | Log ứng dụng, lỗi, audit, giao tiếp |
| `backups\` | File backup đã import |
| `documents\` | Tài liệu thiết bị đã đính kèm |

## 2. Giao diện chung

- **Top navigation**: 14 khu vực chức năng (Home, Project, Commissioning, Network, Devices, Backup, Troubleshooting, Electrical, Motion, Production, Checklist, Reports, Knowledge Base, Settings).
- **Project Explorer** (sidebar trái): cây Plant → Line → Machine → Station → Device.
- **Log Viewer** (dock dưới): log trực tiếp của ứng dụng.
- **Status bar**: trạng thái module, đồng hồ, chế độ Offline (phiên bản hiển thị trên tiêu đề cửa sổ).

## 3. Các module

### 3.1 Home — Dashboard

Tổng quan số liệu thật từ DB: stat cards (Projects, Devices, Stations, Machines), biểu đồ phân cấp/thiết bị theo loại/trạng thái, Recent Activities và System Status. Empty state khi chưa có dữ liệu.

### 3.2 Project — Project & Machine Manager

Quản lý cấu trúc nhà máy: **Project → Plant → Production Line → Machine → Station → Device**.

- Tạo/sửa/xóa mềm từng cấp (xóa có xác nhận, cascade xuống cấp con).
- Device có đầy đủ: Device ID, Manufacturer, Model, Serial, Type, Firmware, IP, Protocol, Location, Description.
- Đính kèm tài liệu (copy vào `documents\`) và ghi lịch sử bảo trì.

### 3.3 Commissioning — I/O Commissioning Manager

- **Import I/O list** từ CSV/Excel (file mẫu `samples/io_list_sample.csv` đi kèm source tree). Cột hỗ trợ: Tag, Description, Type (DI/DO/AI/AO), PLC Address, Terminal, Module, Channel, Device, Expected, Unit, Range Min, Range Max, Comment. Trạng thái test **không** import từ file — được giữ nguyên khi re-import.
- Re-import cùng Tag sẽ cập nhật điểm hiện có và **giữ nguyên trạng thái test**.
- **Record Test**: chọn điểm → Set Result → status (PASS/FAIL/WARNING/NOT_VERIFIED/NOT_APPLICABLE), actual value, tested by, comment, evidence.
- **Export Results**: CSV/Excel với kết quả test mới nhất.
- Baseline **không kích hoạt output** trên máy thật.

### 3.4 Network — Industrial Network Diagnostic

- **Interfaces**: tên, IPv4, netmask, MAC, up/down, tốc độ.
- **Ping**: ping đơn hoặc series (min/avg/max/loss %), chạy nền không đơ UI.
- **TCP Port Check**: open/closed + thời gian phản hồi.
- **Protocol Adapters**: danh sách adapter với capability trung thực — Modbus/OPC UA/MQTT hiện là **NOT_AVAILABLE** (chưa triển khai, không giả lập).
- Không scan ngoài phạm vi mạng được phép.

### 3.5 Devices — Device Inventory

Bảng toàn bộ thiết bị với search/filter theo type. Double-click để **sửa** thiết bị; nút **Details** để xem tài liệu & lịch sử bảo trì.

### 3.6 Backup — Backup & Version Manager

- Tạo backup (PLC/HMI/Servo/Robot/Parameters/Network/Documentation).
- **Import version**: copy file vào `backups\`, tính SHA-256, version number tăng dần.
- **Verify**: re-hash file trên đĩa → PASS/FAIL/MISSING.
- **Compare**: so sánh 2 version (hash, size, text diff).
- **Restore Checklist**: danh sách bước thủ công — **AFET không tự động restore**.

### 3.7 Troubleshooting — Alarm & Troubleshooting Database

- CRUD alarm: code, description, severity, machine/station/device, root cause, evidence, corrective/preventive action, resolution time, related document.
- Search theo text, filter theo severity/device.
- Ghi lịch sử troubleshooting (occurred/resolved/notes/resolved_by).
- Export CSV.

### 3.8 Electrical — Electrical Engineering Utilities

11 phép tính: Ohm's Law, Voltage Divider, Power, Cable Voltage Drop (1/3 pha, Cu/Al), Power Supply Sizing, Fuse Selection Reference, Relay Coil, RC Time Constant, Analog Scaling, 4–20 mA, 0–10 V.

Mỗi phép tính hiển thị **kết quả + công thức + engineering note + warning**. Fuse selection chỉ là **tra cứu** — luôn xác minh theo datasheet/tiêu chuẩn.

Tab **Signal Reference**: NPN/PNP và cách đấu dây cảm biến.

### 3.9 Motion — Motion & Mechanical Utilities

9 phép tính: RPM↔Linear Speed, Gear Ratio, Motor Torque, Accel/Decel Time, Pulse-to-Distance, Encoder Resolution, Electronic Gear Ratio + **Motion Profile** (trapezoidal/triangular, biểu đồ trực quan).

Baseline **không gửi lệnh chuyển động** tới servo/máy thật.

### 3.10 Checklist — FAT/SAT Checklist Manager

- Tạo checklist từ 6 template chuẩn: FAT, SAT, Commissioning, Electrical, Network, Safety.
- Ghi kết quả từng item: status, actual, comment, evidence, responsible person.
- **Quy tắc bắt buộc**: PASS cần evidence nếu item yêu cầu; WAIVED cần comment; **sign-off chỉ khi mọi item đã có kết quả**.
- Checklist đã sign-off **không thể sửa** (immutable).

### 3.11 Reports — Report Generator

8 loại báo cáo từ dữ liệu thật: Commissioning, I/O Test, Device Inventory, Backup, Troubleshooting, FAT/SAT, Maintenance, Network.

- Preview trước khi xuất.
- Định dạng: **HTML, CSV, Excel, PDF** (PDF hỗ trợ tiếng Việt).
- Báo cáo có project info, timestamp, version, summary; failed/warning items liệt kê riêng.

### 3.12 Settings

Đường dẫn dữ liệu, log, database; thông tin phiên bản.

### 3.13 Production & Knowledge Base

**Placeholder** — chưa triển khai (chưa có nguồn dữ liệu sản xuất / use case rõ ràng). Trạng thái hiển thị trung thực là NOT_IMPLEMENTED.

## 4. Quy trình làm việc điển hình

1. **Setup**: Tạo Project → Plant → Line → Machine → Station.
2. **Inventory**: Thêm Device (IP, serial, firmware), đính kèm datasheet.
3. **Commissioning**: Import I/O list → test từng điểm → export kết quả.
4. **Network**: Kiểm tra interface, ping, port của thiết bị.
5. **Backup**: Import backup PLC/HMI → verify → so sánh version.
6. **Acceptance**: Tạo FAT/SAT checklist → điền kết quả + evidence → sign-off.
7. **Report**: Xuất báo cáo commissioning/FAT gửi khách hàng.
8. **Troubleshooting**: Ghi alarm + root cause vào knowledge base để tái sử dụng.

## 5. Giới hạn baseline (đọc kỹ)

| Hạng mục | Trạng thái |
|---|---|
| Điều khiển/ghi thiết bị thật | **Không** — read-only |
| Protocol adapter thực thi (Modbus/OPC UA/MQTT) | NOT_AVAILABLE |
| Auto-restore backup | Không — chỉ checklist thủ công |
| Sync/cloud | Không — offline-first |
| Production Analyzer | NOT_IMPLEMENTED |

Mọi kết quả chưa kiểm chứng với phần cứng thật được ghi rõ **NOT_VERIFIED** — không bao giờ đánh dấu PASS khi chưa có bằng chứng.

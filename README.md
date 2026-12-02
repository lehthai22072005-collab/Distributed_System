# Đồ án cuối kỳ Track C — Sinh viên 3

[![macOS, Linux và Windows CI](https://github.com/lehthai22072005-collab/Distributed_System/actions/workflows/verify.yml/badge.svg)](https://github.com/lehthai22072005-collab/Distributed_System/actions/workflows/verify.yml)

## Chạy bằng Docker — dành cho giảng viên tải source

Chỉ cần **Docker Engine + Docker Compose** hoặc **Docker Desktop đang chạy** (Linux containers). Không cần cài Python, pip hay thư viện trên máy chấm. Lần đầu cần Internet để tải image Python.

Tải source từ GitHub, giải nén nếu dùng Download ZIP, rồi mở terminal tại folder có `Dockerfile` và `compose.yaml`:

```bash
docker compose up --build
```

Mở **http://localhost:8090**. Backend và frontend đã chạy chung trong container; không chạy frontend riêng. Mặc định đây là **mock/demo**, có Primary và hai Replica giả lập. Thử ba nút demo RYW / Monotonic Reads / Failover.

- Dừng: **Ctrl+C**, sau đó `docker compose down` để dọn container/network của đồ án.
- Chạy nền: `docker compose up --build -d`.
- Xem trạng thái/health: `docker compose ps`.
- Xem log: `docker compose logs -f proxy`.
- Sau khi sửa source, chạy lại với `--build` để đóng gói phiên bản mới. Không cần giữ terminal Python bên ngoài.

### Chạy nhanh trên Mac / Linux bằng file SH

**Dành cho giảng viên dùng Mac:** cài Docker Desktop đúng bản Intel hoặc Apple Silicon, mở Docker Desktop và đợi Engine sẵn sàng. Tải toàn bộ source, giải nén, mở Terminal tại folder dự án rồi chạy:

```sh
sh run_mock.sh
```

Script build/chạy Docker mock ở nền, chờ healthcheck rồi tự mở **http://localhost:8090** trên Mac. Không cần chạy frontend riêng hoặc cài Python trên máy. Để đổi chế độ hay dừng:

| Lệnh | Công dụng |
|---|---|
| `sh run_mock.sh` | Chạy mock với Primary và hai Replica giả lập; thử ba demo. |
| `sh run_real.sh` | Chạy external; nhập IP:port server SV1/SV2 trên giao diện rồi Lưu. |
| `sh stop_docker.sh` | Dừng và xóa container/network của đồ án, giữ image đã build. |
| Mở `open_localhost.html` | Chuyển trình duyệt đến localhost:8090; chạy Docker trước. |

Nếu folder có khoảng trắng, ví dụ sau vẫn chạy được:

```sh
cd "$HOME/Downloads/Distributed System"
sh run_mock.sh
```

Có thể chạy `sh /duong/dan/toi/Distributed_System/run_mock.sh` từ folder khác; script tự chuyển về folder source. Dùng `sh` không cần cấp quyền executable sau khi giải nén ZIP. Nếu muốn chạy `./run_mock.sh`, cấp quyền bằng `chmod +x run_mock.sh run_real.sh stop_docker.sh` trước.

Các file start dùng `-d --wait`: sau khi thành công, đóng Terminal thì container vẫn chạy. Dùng `sh stop_docker.sh` khi dùng xong. Chuyển mock/real sẽ tạo lại container, trạng thái RAM bắt đầu lại. Nếu khởi động lỗi, script báo lỗi trong Terminal và trả exit code khác 0.

Nếu `.env` có `WEB_PORT` khác 8090, script tự đọc port được publish và mở đúng địa chỉ. File HTML mở nhanh luôn dùng 8090; dùng địa chỉ do script in nếu đã đổi port. Trên Linux, script mở trình duyệt nếu có `xdg-open`; vẫn in URL để mở thủ công. File `.bat` đã được thay bằng `.sh`; Windows có thể dùng các lệnh Docker Compose trực tiếp trong PowerShell/CMD.

### Docker chạy với server thật của SV1/SV2

Dừng bản mock trước vì hai chế độ cùng dùng port web 8090:

```bash
docker compose down
docker compose -f compose.yaml -f compose.real.yaml up --build
```

Mở cùng địa chỉ **http://localhost:8090**. Mở **Cấu hình kết nối nhóm qua LAN**, điền IP:port thật của Primary và hai Replica rồi Lưu. Chế độ này không khởi động mock; các server của SV1/SV2 phải chạy sẵn và dùng giao thức TCP JSON bên dưới.

**Phân biệt địa chỉ trong Docker:**

- `localhost:8090` trên trình duyệt là web ở máy đang chạy Docker.
- IP LAN của máy SV1/SV2, ví dụ `192.168.1.10:9000`, vẫn nhập trên web như khi chạy Python.
- `127.0.0.1` trong container là **chính container**, không phải máy host. Nếu server thật chạy trên cùng máy với Docker, dùng `host.docker.internal:port`. Compose đã thêm mapping cho Linux; server trên host phải lắng nghe trên IP có thể truy cập từ Docker, không chỉ bind loopback.
- Trong mock, `127.0.0.1:9000/9001/9002` là đúng vì mock và proxy cùng container. Không cần publish các port mock này ra ngoài.
- Primary/Replica ở máy khác cần bind IP LAN hoặc `0.0.0.0`, cho phép TCP qua firewall và không bị Wi-Fi client isolation. Docker không tự tạo hay cấu hình server của hai bạn đó.

Có thể nhập sẵn endpoint và timeout bằng biến môi trường `PRIMARY_ADDR`, `REPLICA1_ADDR`, `REPLICA2_ADDR`, `RPC_TIMEOUT` khi chạy Compose real. Mặc định real dùng `host.docker.internal:9000/9001/9002` để không nhầm container loopback với host; bạn thay bằng địa chỉ máy nhóm trên giao diện.

Nếu port web 8090 đang bận, tạo file `.env` tại folder dự án có dòng `WEB_PORT=8091`, rồi chạy lại Compose và mở `http://localhost:8091`. File `.env` không cần đưa lên GitHub. Không cần sửa Dockerfile.

### Docker đóng gói gì?

`Dockerfile` dùng image Python 3.12 slim chính thức, copy backend, frontend và file Python chính. Container chạy với user không phải root, web bind `0.0.0.0` **bên trong container** để port mapping hoạt động. Compose chỉ publish web lên loopback của host. Healthcheck kiểm tra backend HTTP; nhãn healthy không xác nhận các server thật SV1/SV2 đã kết nối.

Mock/session/cache vẫn ở RAM, mất khi container restart; Docker không biến mock thành kho lưu trữ bền vững. Phần persistence của cụm thật thuộc SV1/SV2.

Các file SH dùng cho macOS/Linux với Docker Desktop hoặc Docker Engine. Trên Windows dùng lệnh Docker Compose; nếu không dùng Docker thì chạy Python trực tiếp. Source phải được tải **đầy đủ folder**, bao gồm các file Docker (kể cả `.dockerignore`).

Tài liệu chính thức: [Docker Compose networking](https://docs.docker.com/compose/how-tos/networking/), [Python Official Image](https://hub.docker.com/_/python).


## Chạy Python trực tiếp — tùy chọn, không dùng Docker

Nếu chạy trực tiếp, cần **Python 3.12**; code chỉ dùng thư viện chuẩn, không cần pip, Flask hay database. Linux thường dùng lệnh `python3`; Windows có thể dùng `py -3.12` hoặc `python` nếu đã thêm Python vào PATH. Cách chạy Docker phía trên không cần Python trên máy host.

```bash
cd Distributed_System
python3 final_trackC_student3.py
```

Ghép server thật bằng Python trực tiếp:

```bash
python3 final_trackC_student3.py --mode external
```

Mở **http://127.0.0.1:8090**. Giữ terminal đang chạy; **Ctrl+C** để dừng và giải phóng socket.

Mặc định dashboard dùng port 8090; mock Primary 9000, Replica 1 9001, Replica 2 9002. Nếu port bận, chương trình báo lỗi ngay; không để web chạy trong khi socket nền thất bại âm thầm. Đổi port khi cần:

```bash
python3 final_trackC_student3.py --port 8091 --primary 127.0.0.1:9100 --replica1 127.0.0.1:9101 --replica2 127.0.0.1:9102
```

`python3 final_trackC_student3.py --help` xem các tùy chọn. File `final_trackC_student3.py` là điểm khởi động; các phần xử lý đã được tách vào folder riêng bên dưới.

## Tổ chức code để trình bày với thầy

```text
Distributed_System/
├── final_trackC_student3.py   # Điểm chạy, gọi main()
├── run_mock.sh               # Mac/Linux: Docker mock, chờ sẵn sàng, mở web
├── run_real.sh               # Mac/Linux: Docker real, chờ sẵn sàng, mở web
├── stop_docker.sh            # Mac/Linux: dừng container/network của đồ án
├── open_localhost.html       # Mở nhanh http://localhost:8090
├── Dockerfile                # Đóng gói Python + source + giao diện
├── compose.yaml              # Một lệnh chạy Docker mock
├── compose.real.yaml         # Ghi đè để chạy Docker real/external
├── .dockerignore             # Loại cache và file không cần khỏi build
├── .gitignore                # Không commit cache/môi trường cục bộ
├── .gitattributes            # Giữ line ending ổn định khi clone
├── backend/
│   ├── cli.py                # Tham số IP/port, demo/external, start/stop
│   ├── proxy.py              # PHẦN CHÍNH SV3: RYW, MR, cache, failover
│   ├── transport.py          # TCP JSON, timeout, đọc đủ gói, kiểm tra version
│   ├── web.py                # HTTP API: nối giao diện với proxy
│   ├── mock_cluster.py       # Mock Primary + 2 Replica, lag/offline/catch-up
│   ├── demo_scenarios.py     # Ba tình huống demo RYW / MR / Failover
│   └── __init__.py
├── .github/workflows/
│   └── verify.yml            # CI: Python Mac/Linux/Windows, Docker Mac/Linux
├── tests/
│   ├── test_proxy.py         # 12 kiểm thử hồi quy backend/HTTP
│   └── check_docker_launchers.py # Kiểm tra mock/real/stop và TCP failover
├── frontend/
│   └── index.html            # Toàn bộ giao diện HTML + CSS + JavaScript
└── README.md                 # Cách chạy, bản đồ code và giải thích đề
```

**Khi thầy hỏi code, ưu tiên mở `backend/proxy.py`.** Đây là middleware của SV3. Các file `backend/mock_cluster.py` và `backend/demo_scenarios.py` giúp tự trình diễn khi chưa ghép server thật của SV1/SV2; chúng đã được gộp vào backend, không còn folder demo riêng. Không có code thuật toán bị lặp lại trong file chính; các import cũ vẫn được giữ để ứng dụng đã dùng file chính như thư viện không bị hỏng.

| Thầy hỏi | Mở file | Hàm / chỗ cần giải thích |
|---|---|---|
| Chương trình bắt đầu ở đâu? | `final_trackC_student3.py`, `backend/cli.py` | `main()` đọc tham số, tạo proxy/server và đóng server khi Ctrl+C. |
| Địa chỉ máy SV1/SV2 cấu hình ở đâu? | `backend/cli.py`, `backend/web.py` | `--primary`, `--replica1`, `--replica2`; route `/api/net_config`. Trên giao diện: mục Cấu hình kết nối nhóm qua LAN. |
| Gửi/nhận socket như thế nào, timeout ở đâu? | `backend/transport.py` | `tcp_rpc()`: deadline, `socket.create_connection`, vòng lặp `recv`, JSON và giới hạn gói. |
| Proxy nhớ lịch sử phiên ở đâu? | `backend/proxy.py` | `reset_session()`: `write_versions`, `read_versions`, `write_floor`, `read_floor`, `local_cache`. |
| Ghi/xóa và ACK hoạt động thế nào? | `backend/proxy.py` | `put()` / `delete()` gọi `_write()`: kiểm ACK rồi mới cập nhật lịch sử/cache. |
| Read-Your-Writes kiểm tra chỗ nào? | `backend/proxy.py` | `_acceptable()`, biến `ryw`: so sánh version với lần ghi của phiên. |
| Monotonic Reads kiểm tra chỗ nào? | `backend/proxy.py` | `_acceptable()`, biến `mr`; `_return_read()` cập nhật mốc đã đọc. |
| Cache nằm đâu, vì sao DELETE không sống lại? | `backend/proxy.py` | `get()` kiểm cache; `_write()` giữ tombstone khi DELETE; `_return_read()` cache cả NOT_FOUND. |
| Node lỗi thì chuyển node ở đâu? | `backend/proxy.py` | `get()`: `candidates`, vòng `for`, nhánh `except` và `failover_events`. |
| Không có replica đủ mới thì sao? | `backend/proxy.py` | `get()`: thử node khác/Primary; cuối hàm trả ERROR, không trả dữ liệu cũ trái lịch sử phiên. |
| Ba demo chứng minh gì? | `backend/demo_scenarios.py` | `run_demo()`: nhánh 1 RYW; nhánh 2 client khác ghi để chứng minh MR; nhánh 3 failover. |
| Làm sao giả lập lag/crash/rejoin? | `backend/mock_cluster.py` | `toggle_lag()`, `toggle_alive()`, `_catch_up()`. Đây là mock RAM, không phải OS process crash/storage thật. |
| Web gọi vào Python như thế nào? | `frontend/index.html`, `backend/web.py` | JS `api()` gửi HTTP; `do_POST()` route sang proxy; `do_GET()` trả trạng thái. |
| Giao diện, màu sắc, cây trạng thái ở đâu? | `frontend/index.html` | `<style>` chứa CSS, phần `<body>` chứa bố cục, `<script>` chứa JS; `renderState()` cập nhật node/session/log. |

Luồng giải thích GET: **`frontend/index.html` → `backend/web.py` → `SmartClientProxy.get()` → `tcp_rpc()` → replica → `_acceptable()` → `_return_read()` → kết quả trên web**.

Cách chạy vẫn giữ nguyên. Muốn sửa giao diện, chỉ mở `frontend/index.html` rồi khởi động lại Python. Đường dẫn frontend tính theo vị trí source nên không phụ thuộc terminal đang ở thư mục nào. Khi sao chép/nộp bài, gửi **cả folder Distributed_System**, không chỉ file khởi động.

## Các lỗi đã sửa sau review

- **Nhập địa chỉ LAN:** cả ba ô được giữ như một bản nháp. Polling trạng thái không ghi đè khi chuyển ô; Lưu lỗi vẫn giữ nội dung để sửa. Nút **Hủy chỉnh sửa** phục hồi địa chỉ đang dùng.
- **Lưu nguyên cấu hình:** không gọi `reset_session()`, giữ lịch sử đọc/ghi và cache. Chỉ đổi bộ địa chỉ mới mở phiên mới; response có `session_reset` để phân biệt.
- **Cache dict/list:** `_write()` sao chép giá trị trước khi gửi RPC. Sửa đối tượng đầu vào sau PUT hoặc trong lúc chờ ACK không làm cache đổi sang giá trị chưa được ghi.

## Giao diện một màn hình

Dashboard tối chia ba cột trên laptop: điều khiển bên trái, cụm node và kết quả ở giữa, session và nhật ký bên phải. Trang vừa chiều cao cửa sổ; dữ liệu/log dài cuộn trong từng khung. Cấu hình LAN mở bằng mục thu gọn ở cột trái. Trên màn hình hẹp có ba tab Điều khiển / Cụm & kết quả / Session & log. Không cần đổi lệnh chạy.

## Đề Track C yêu cầu gì?

Nguồn: **Projects_Final exam.pdf, trang 2**, phần “Fault-Tolerant Replicated Key-Value Store”. Mục tiêu chung là cụm lưu key-value có nhiều bản sao, chịu lỗi và có bảo đảm consistency cấu hình được.

| Thành viên | Phần việc trong đề | Trách nhiệm chính |
|---|---|---|
| SV1 | Primary / Coordinator Node & Write Protocol | Nhận PUT/DELETE, cấp version tăng, phát cập nhật sang backup theo primary-based protocol hoặc quorum. |
| SV2 | Backup Replica Nodes & Catch-Up Recovery | Lưu dữ liệu bền vững, nhận replication, phát hiện cập nhật bỏ lỡ và đồng bộ bù sau crash/rejoin. |
| **SV3 — bạn** | **Smart Client Proxy & Client-Centric Consistency** | Thư viện middleware phía client: Read-Your-Writes, Monotonic Reads, cache các lần đọc gần đây và tự chuyển sang backup khi timeout. |

Luồng tích hợp:

```text
Ứng dụng client / dashboard
           │ get / put / delete
           ▼
SmartClientProxy — phần của SV3
  - lịch sử phiên, cache, kiểm tra version
  - PUT/DELETE → Primary
  - GET → Replica ưu tiên → Replica khác → Primary
           │ TCP JSON
     ┌─────┼───────────────┐
     ▼     ▼               ▼
 Primary  Replica 1       Replica 2
   SV1        SV2            SV2
```

Các lớp mock hiện tại phục vụ tự demo phần SV3. Chúng dùng ba TCP listener/thread nhưng dữ liệu nằm trong một process và trong RAM; nút Crash chỉ mô phỏng node không phục vụ request. **Chúng chưa phải triển khai phân tán độc lập, lưu bền và catch-up sau crash thực của SV1/SV2.** Cả nhóm cần tích hợp code thật của hai bạn đó trước khi kết luận hoàn thành toàn Track C.

## Các bảo đảm cần giải thích khi báo cáo

### 1. Read-Your-Writes — đọc thấy lần ghi của chính mình

Bạn ghi `username = An` v5. Nếu replica đang ở v4, proxy không được trả giá trị v4 cho bạn. Proxy lưu version lần ghi đã ACK, kiểm tra version trả về và chọn node khác đủ mới. Nếu không có node/cache đáp ứng thì báo không đọc được; không đánh đổi bằng cách trả giá trị cũ.

Nút **Test 1**: Replica 1 bị lag trước khi ghi. Ghi lên Primary, Replica 2 nhận dữ liệu mới. Proxy chặn Replica 1 và đọc từ Replica 2. Quan sát `ryw_violations_blocked` tăng.

### 2. Monotonic Reads — đã đọc mới thì không đọc lùi

Giả sử **một client khác** ghi v6. Bạn đọc được v6 từ Replica 1, sau đó đổi sang Replica 2 còn v5. Dù bạn không tự ghi v6, proxy vẫn phải chặn v5. Đây là khác biệt với RYW.

Nút **Test 2**: ghi v1 qua proxy; cho Replica 2 lag; client khác cập nhật v2 trực tiếp lên Primary; proxy đọc v2 từ Replica 1 rồi thử Replica 2. Replica 2 vẫn đủ mới so với lần ghi của bạn nhưng cũ hơn lần đọc của bạn: bộ đếm **Monotonic Reads** tăng, bộ đếm **RYW** không tăng. Số version thật tăng xuyên suốt thời gian chạy Primary, không nhất thiết đúng 1 và 2 nếu đã bấm demo khác.

### 3. Cache và failover

**Cache:** lưu cả giá trị lẫn version và kết quả NOT_FOUND/tombstone. Khi bật cache, proxy có thể trả local nếu bản cache đáp ứng lịch sử phiên. Khi tắt cache, không có fallback cache ngầm. Trả từ cache cũng cập nhật lịch sử đọc.

**Failover:** nếu node đầu mất kết nối, timeout hoặc trả lỗi, tự thử node tiếp theo; mọi kết quả vẫn phải qua kiểm tra consistency. Nút **Test 3** mô phỏng Replica 1 offline và đọc thành công ở Replica 2. Kiểm thử còn có socket thật không phản hồi để xác nhận timeout hoạt động.

`failover_attempts` đếm lần node thất bại; `failover_events` đếm lần một request đọc thực sự được cứu bởi node thay thế. Replica bị lag nhưng vẫn trả lời được được ghi nhận bằng bộ đếm chặn consistency riêng.

Ghi vẫn gửi Primary; chương trình không tự biến backup thành Primary hoặc retry PUT khi ACK bị mất. Timeout ghi có thể xảy ra sau khi server đã ghi, nên kết quả là **chưa xác nhận**, không cam kết giao dịch chắc chắn chưa xảy ra.

## Review code ban đầu và các điểm đã sửa

Code ban đầu **đúng hướng**, đã có class middleware, theo dõi version theo key, cache, TCP và failover. Tuy nhiên chưa đủ để khẳng định mọi bảo đảm luôn đúng.

| Điểm ban đầu | Vấn đề | Bản đã sửa |
|---|---|---|
| Một lần `recv(4096)` | TCP có thể chia gói; dữ liệu >4 KB hoặc UTF-8 chia giữa các lần nhận bị lỗi | Nhận tích lũy đến JSON hoàn chỉnh, giới hạn 1 MiB và deadline tổng; luôn đóng socket bằng context manager. |
| PUT lấy version mặc định 1, không kiểm tra status | ACK lỗi có thể bị coi là ghi thành công | Kiểm tra status/version; không cập nhật session/cache nếu chưa có ACK hợp lệ. |
| Cache hit không cập nhật lịch sử đọc | Thiếu tracking khi chuyển từ cache sang replica | Mọi lần đọc thành công đều cập nhật V_read và read floor. |
| NOT_FOUND không thay cache cũ | Có nguy cơ giá trị đã xóa sống lại qua cache | Cache cả kết quả vắng mặt/tombstone có version; DELETE cập nhật cache có version. |
| Cache fallback dù checkbox tắt | Giao diện và hành vi không khớp | Chỉ sử dụng cache khi bật; có thử Primary thực sự. |
| Demo MR dùng proxy tự ghi v2 | Nhánh kiểm tra RYW chặn trước, không chứng minh MR độc lập | Dùng một client khác ghi; proxy đọc v2 trước khi đổi sang bản cũ. |
| Chỉ kiểm version từng key | Chưa chứng minh replica đã áp dụng các cập nhật khác thuộc lịch sử phiên | Bổ sung watermark toàn cục `applied_version`, write/read floor cùng kiểm tra per-key. |
| Khởi động server ngay khi import | Không thuận tiện ghép thư viện; bind lỗi nền khó biết | Import không mở port; `main()` quản lý start/stop và báo bind lỗi. |
| Đổi sang LAN vẫn hiện mock local online | Dễ nhầm dữ liệu mô phỏng với cluster thật | Chế độ external không mở mock, vô hiệu hóa nút mock/demo và không khẳng định trạng thái storage. |
| HTTP luôn 200, không trả kết quả | Frontend không biết request thành công hay thất bại | Trả JSON kết quả; 400/404/503 phù hợp; có ô kết quả trên dashboard. |
| Render log bằng `innerHTML` | Nội dung value có thể bị diễn giải thành HTML | Tạo phần tử và gán `textContent`. |

Một instance `SmartClientProxy` tương ứng **một phiên client**, có khóa để tuần tự hóa các thao tác cùng phiên. Dashboard demo dùng chung một instance, do đó hai tab trình duyệt ở dashboard này cũng dùng chung lịch sử; khi tích hợp ứng dụng nhiều người dùng, tạo instance riêng cho từng phiên.

## Ghép nhóm với SV1 và SV2

Ví dụ địa chỉ sau là minh họa; thay bằng IP/port của nhóm:

```bash
python3 final_trackC_student3.py --mode external \
  --primary 192.168.1.10:9000 \
  --replica1 192.168.1.11:9001 \
  --replica2 192.168.1.12:9002
```

Chế độ này chỉ chạy dashboard/proxy. Code của các bạn SV1/SV2 phải chạy trước và thực hiện đúng giao thức dưới đây. Có thể thay địa chỉ qua giao diện external. Nếu bộ địa chỉ thay đổi, chương trình mở phiên mới, xóa cache/lịch sử cũ để không so nhầm version giữa hai cluster. Lưu nguyên địa chỉ đang dùng sẽ giữ nguyên phiên, cache và các mốc RYW/MR.

Dùng class trực tiếp trong app Python:

```python
from backend.proxy import SmartClientProxy

proxy = SmartClientProxy(
    primary_addr=("192.168.1.10", 9000),
    replica_addrs={1: ("192.168.1.11", 9001), 2: ("192.168.1.12", 9002)},
    timeout=1.2,
)
print(proxy.put("name", "An"))
print(proxy.get("name"))
```

### Giao thức TCP cần thống nhất

Một request JSON trên mỗi kết nối TCP, UTF-8, kết thúc bằng newline (`\n`). Response là JSON object, cũng nên kết thúc bằng newline. Client vẫn nhận được response JSON hoàn chỉnh không có newline từ server cũ. Tối đa 1 MiB cho mỗi gói.

Request:

```json
{"action":"PUT","key":"name","value":"An"}
{"action":"DELETE","key":"name"}
{"action":"GET","key":"name","min_version":5,"min_applied_version":7}
```

PUT/DELETE ACK thành công phải có `status: "OK"` và `version` nguyên dương tăng từ Primary. Không thành công thì `status: "ERROR"` và `error`.

GET ví dụ:

```json
{"status":"OK","value":"An","version":5,"deleted":false,"applied_version":7}
```

Sau DELETE:

```json
{"status":"NOT_FOUND","value":null,"version":8,"deleted":true,"applied_version":8}
```

Key chưa từng tồn tại có version 0; vẫn phải trả `applied_version` hiện tại. Giá trị JSON null hợp lệ khác với key không tồn tại: trường `status` phân biệt chúng.

**Ý nghĩa quan trọng:** `version` là lần cập nhật gần nhất của key; `applied_version` là mốc log toàn cục mà replica đã áp dụng **đủ và liên tục**, không phải max của vài version rời rạc. Nếu Primary cấp version 1…10 mà replica bỏ mất 6, replica chưa được báo applied=10. SV2 phải quản lý mốc này cùng cơ chế catch-up. Bản demo dùng full snapshot nên mốc này không có lỗ hổng.

Proxy yêu cầu:

```text
version(key) >= max(V_write[key], V_read[key])
applied_version >= max(write_floor, read_floor)
```

Replica có thể chờ/catch-up theo `min_*`, hoặc trả trạng thái hiện tại để proxy lọc và chuyển node. Không có metadata đúng thì proxy từ chối, không giả định replica đã mới. **Bản này chưa được kiểm tra với server thật của SV1/SV2 vì chưa có code/giao thức của hai bạn đó.**

Nếu Primary restart/election, SV1/SV2 phải giữ version tăng bền vững hoặc bổ sung epoch thống nhất cho giao thức; không reset counter trong cùng một cluster đang có phiên client cũ.

## Phạm vi đã kiểm tra

- 14 kiểm thử sau khi tách file, gồm kiểm tra các import cũ, nhiều request cùng phiên và các chức năng: RYW, MR độc lập, timeout TCP thật, cache, DELETE, key chưa tồn tại/giá trị null, dữ liệu Unicode >4 KB, phiên qua nhiều key, ACK lỗi, catch-up mock khi trở lại, API và Primary fallback.
- Đã chạy thật `final_trackC_student3.py` ở cả demo và external từ terminal ở `/tmp` để kiểm tra đường dẫn giao diện. Kiểm tra trình duyệt cho demo và external (external ghép với mock fixture độc lập): ba demo, GET/PUT/DELETE, cache, chọn replica, ô cấu hình IP/port, log và bố cục laptop/mobile.
- Toàn bộ HTML/CSS/JavaScript được giữ nguyên nội dung khi chuyển sang `frontend/index.html`; thuật toán proxy/TCP/mock/demo giữ nguyên khi chuyển module. Không cần cài thêm thư viện.
- Bản demo không có storage bền vững hoặc failover Primary/election. Đây là phần việc SV1/SV2, không nên trình bày mock như triển khai hoàn chỉnh của nhóm.
- RYW/MR là bảo đảm theo phiên, **không phải** linearizability hay “luôn thấy lần ghi mới nhất từ mọi client”. Cache có thể cũ so với client khác mà vẫn hợp lệ với lịch sử phiên; chưa có cơ chế TTL/invalidation toàn hệ thống.

### Kiểm tra sau khi sửa ba lỗi

12 kiểm thử backend/hồi quy đạt: cache dict/list, snapshot trước RPC, giữ phiên khi lưu cấu hình cũ, reset khi đổi địa chỉ, cấu hình lỗi không cập nhật một phần, RYW, MR, failover, DELETE/cache, Unicode lớn, timeout socket thật và HTTP/frontend. Trình duyệt đã kiểm tra polling khi nhập ba IP, Lưu/Hủy/Lưu lỗi, cache và phiên ở demo/external; bố cục 1280×720, 1024×600 và 390×844. File Python chính cũng đã được chạy thật từ thư mục khác và thử ba demo qua HTTP. External dùng fixture server kiểm thử; chưa xác nhận với code thật của SV1/SV2.

### Kết quả kiểm tra Docker

- Đã build `trackc-student3:local` từ Dockerfile bằng Docker Compose.
- Chạy mock và real bằng hai cấu hình Compose, không bind-mount source hoặc dùng Python của host.
- Cả hai container đạt healthcheck; process ứng dụng chạy uid 10001.
- 12 kiểm thử backend/hồi quy chạy **bên trong container** đều đạt.
- Ba demo RYW/MR/failover chạy qua trình duyệt, giao diện được phục vụ từ container. Kiểm tra nhập IP không mất bản nháp và bố cục laptop/mobile.
- External đã PUT/GET/DELETE qua TCP tới fixture trên host, bên ngoài container, bằng `host.docker.internal`; ngắt Replica 1 thì đọc được từ Replica 2.
- `docker compose stop` gửi SIGTERM; ứng dụng dọn server và thoát exit code 0. Đã dọn container/network chạy thử, giữ image đã build để lần chạy sau nhanh hơn.
- Kiểm tra trên Docker Engine Linux tại máy hiện tại. Chưa xác nhận kết nối với code thật của SV1/SV2; hai bên vẫn cần thống nhất giao thức và mở đúng port LAN.

### Kiểm tra script macOS / Linux

**Kết quả ngày 02/12/2026: cả 6 job đều đạt.** [Xem lượt kiểm tra GitHub Actions](https://github.com/lehthai22072005-collab/Distributed_System/actions/runs/46865007404), source commit `52c7526`:

- 12 kiểm thử Python đạt trên mỗi môi trường: macOS Apple Silicon, macOS Intel, Windows và Ubuntu.
- Ba script SH chạy đạt với Docker thật trên macOS Intel (Colima) và Ubuntu: đủ ba demo, external PUT/GET/DELETE, failover Replica 1 → Replica 2, stop/dọn container/network. Có kiểm tra port web tùy chọn và đường dẫn source chứa khoảng trắng.
- Docker trên Mac Apple Silicon và thao tác GUI Docker Desktop chưa được kiểm thử trực tiếp; kiểm thử Apple Silicon ở trên là backend/HTTP Python chạy native.


Bộ test thực thi trực tiếp cả ba file SH từ folder khác, với đường dẫn source chứa khoảng trắng. Kiểm tra build/start mock, ba demo, đổi sang external, healthcheck, PUT/GET/DELETE qua TCP tới storage fixture độc lập, ngắt Replica 1 và đọc từ Replica 2, sau cùng stop/dọn container và network. Fixture không thay thế code thật của SV1/SV2.

Workflow GitHub Actions chạy kiểm thử Python trên Windows, Linux, macOS Intel và macOS Apple Silicon. Docker end-to-end chạy trên Linux và macOS Intel; macOS dùng Colima để có Docker Engine Linux thật trong máy ảo. Máy người dùng chỉ cần Docker Desktop; không cần cài Colima theo CI. Thiết lập macOS tham khảo [CI chính thức của Colima](https://github.com/abiosoft/colima/blob/main/.github/workflows/macos-integration.yml).

### Tự chạy kiểm thử

Nếu đã cài Python 3.12, chạy 12 kiểm thử hồi quy (không cần thư viện ngoài):

```sh
python3 -B -m unittest discover -s tests -p test_proxy.py -v
```

Windows dùng `python` hoặc `py -3.12` thay cho `python3` nếu cần.

Kiểm tra Docker từ đầu đến cuối trên Mac / Linux, khi Docker Engine đã sẵn sàng:

```sh
python3 -B tests/check_docker_launchers.py
```

CI chỉ đặt `TRACKC_NO_BROWSER=1` để bỏ mở cửa sổ trình duyệt. Docker Engine, build image, container, HTTP và TCP vẫn chạy thật. Người dùng bình thường không cần đặt biến này. Thao tác nhấp GUI Docker Desktop không nằm trong kiểm thử tự động.

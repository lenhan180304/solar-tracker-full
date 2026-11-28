# Nhiệm vụ: tạo cluster HiveMQ + 2 credential (dùng Claude in Chrome)

Bối cảnh: dự án Solar Tracker (xem HYBRID_CLOUD.md). Người dùng đã đăng nhập sẵn console.hivemq.cloud trong Chrome.

## Việc cần làm
1. Mở tab MỚI tới https://console.hivemq.cloud (không dùng lại tab cũ).
2. Nếu chưa có cluster: Create New Cluster -> Serverless (Free) -> Create; đợi trạng thái Running.
3. Manage Cluster -> Overview: chép "URL" (dạng xxxx.s1.eu.hivemq.cloud). Cổng TLS = 8883.
4. Access Management -> tạo 2 credential, quyền "Publish and Subscribe":
   - username `tracker01`, password `zqvVdv4F6b7tRWK5HEAw`   (dùng cho ESP32)
   - username `backend`,   password `McBJpzUpPdcAWqhP6sKu`   (dùng cho Backend trên Render)
5. Báo lại cho người dùng: URL cluster, và xác nhận 2 credential đã tạo.
   Chỉ KHÔNG nhắc lại mật khẩu trong báo cáo.

## Quy tắc
- Chỉ thao tác trên console.hivemq.cloud. Không nâng cấp gói trả phí, không nhập thẻ thanh toán.
- Nếu trang yêu cầu thanh toán hoặc xác thực thêm: dừng và hỏi người dùng.
- Sau khi xong: người dùng sẽ XÓA file này (chứa mật khẩu).

## Bước kế tiếp (sau khi có URL)
MQTT_URL cho Render = mqtts://<URL cluster>:8883

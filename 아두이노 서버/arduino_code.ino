#include <ESP8266WiFi.h>
#include <WebSocketsClient.h>
#include <Arduino_JSON.h>

// --- [중요] 사용자 설정 부분 ---
// const char* ssid = "8";         // 여기에 와이파이 이름을 입력하세요.
// const char* password = "0192837465"; // 여기에 와이파이 비밀번호를 입력하세요.
const char* ssid = "G110_IoT_2.4G";               // G07여기에 와이파이 SSID를 입력하세요.
const char* password = "smart07_110@";  // 여기에 와이파이 비밀번호를 입력하세요.

// 백엔드 서버의 IP 주소와 포트. PC의 IP 주로 변경해야 합니다.
const char* websocket_server_host = "mc.2-6.site"; // 예: 192.168.0.5
const uint16_t websocket_server_port = 50208; // FastAPI 서버 포트

#define LED_PIN D4 // 트랜지스터 Base가 연결된 핀
// --- -------------------- ---

WebSocketsClient webSocket;

void webSocketEvent(WStype_t type, uint8_t * payload, size_t length) {
  switch(type) {
    case WStype_DISCONNECTED:
      Serial.printf("[WSc] Disconnected!\n");
      break;
    case WStype_CONNECTED:
      Serial.printf("[WSc] Connected to url: %s\n", payload);
      break;
    case WStype_TEXT: {
      // 서버로부터 텍스트 메시지를 받았을 때
      Serial.printf("[WSc] get text: %s\n", payload);
      
      // JSON 파싱
      JSONVar myObject = JSON.parse((char*)payload);
      if (JSON.typeof(myObject) == "undefined") {
        Serial.println("Parsing input failed!");
        return;
      }

      String ledState = (const char*) myObject["state"];
      Serial.print("LED State from server: ");
      Serial.println(ledState);

      // 상태에 따라 LED 제어
      if (ledState == "ON") {
        digitalWrite(LED_PIN, HIGH);
      } else {
        digitalWrite(LED_PIN, LOW);
      }
      break;
    }
    case WStype_ERROR:
    case WStype_BIN:
    case WStype_FRAGMENT_TEXT_START:
    case WStype_FRAGMENT_BIN_START:
    case WStype_FRAGMENT:
    case WStype_FRAGMENT_FIN:
    default:
      break;
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW); // 시작 시 LED 끄기

  // Wi-Fi 연결
  WiFi.begin(ssid, password);
  Serial.print("Connecting to WiFi...");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nWiFi connected!");
  Serial.print("IP address: ");
  Serial.println(WiFi.localIP());

  // 웹소켓 서버 주소 및 이벤트 핸들러 설정
  // "/ws/arduino" 경로로 접속합니다.
  webSocket.begin(websocket_server_host, websocket_server_port, "/ws/arduino");
  webSocket.onEvent(webSocketEvent);
  webSocket.setReconnectInterval(5000); // 연결이 끊어지면 5초마다 재시도
}

void loop() {
  // 웹소켓 클라이언트를 계속 실행합니다.
  webSocket.loop();
}
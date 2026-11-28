// Dongle - ESP32-C3 SuperMini receiver (docs/spec_A_LED2_IMU.md 6.2)
// Receives GunState over ESP-NOW and forwards each one to the PC as a binary frame:
//   0xAA 0x55 | len | payload(len) | XOR(payload)
//   payload = GunState (19 bytes) + sender MAC (6 bytes) = 25 bytes, so the PC can tell which XIAO it is
// No text is printed (it would break the binary stream). Use DongleNowTest for a text view.
//
// PC -> dongle (LED control, spec 6.3):  0xAA 0x56 | len | LedCtrl(len) | XOR(payload)
//   The LedCtrl is broadcast to the guns over ESP-NOW, LED_REPEAT times (broadcast has no ACK).
//   The gun reports its current LED mode in GunState.buttons bits 2-3, so the PC can check it arrived.
//
// Heat reduction (the SuperMini ran very hot):
//   - CPU 80 MHz
//   - lowest Wi-Fi TX power (it only sends short, rare LED commands)
//   - if the chip gets hotter than TEMP_LIMIT_C, ESP-NOW is stopped and the LED blinks

#include <WiFi.h>
#include <esp_wifi.h>
#include <esp_now.h>
#include <GunPacket.h>

const float TEMP_LIMIT_C = 75.0f;
const int PIN_STATUS_LED = 8;   // SuperMini on-board LED (GPIO8, active LOW)

const uint8_t BCAST[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
const int LED_REPEAT = 3;          // send each LED command 3 times, 5 ms apart

struct RxItem {
  GunState s;
  uint8_t mac[6];
} __attribute__((packed));

QueueHandle_t rxQueue;
bool radioOn = false;

void onRecv(const esp_now_recv_info_t* info, const uint8_t* data, int len) {
  if (len != sizeof(GunState) || data[0] != PKT_STATE_IMU) return;
  RxItem it;
  memcpy(&it.s, data, sizeof(GunState));
  memcpy(it.mac, info->src_addr, 6);
  xQueueSend(rxQueue, &it, 0);   // drop if the queue is full
}

void radioStart() {
  WiFi.mode(WIFI_STA);
  esp_wifi_set_channel(GUN_ESPNOW_CHANNEL, WIFI_SECOND_CHAN_NONE);
  WiFi.setTxPower(WIFI_POWER_2dBm);
  if (esp_now_init() == ESP_OK) {
    esp_now_register_recv_cb(onRecv);
    esp_now_peer_info_t peer = {};
    memcpy(peer.peer_addr, BCAST, 6);
    peer.channel = GUN_ESPNOW_CHANNEL;
    peer.ifidx = WIFI_IF_STA;
    esp_now_add_peer(&peer);
    radioOn = true;
  }
}

void radioStop() {
  esp_now_deinit();
  WiFi.mode(WIFI_OFF);
  radioOn = false;
}

void sendFrame(const uint8_t* p, uint8_t len) {
  uint8_t x = 0;
  for (int i = 0; i < len; i++) x ^= p[i];
  // one write per frame (several small writes stall the USB CDC)
  uint8_t buf[3 + 255 + 1];
  buf[0] = 0xAA; buf[1] = 0x55; buf[2] = len;
  memcpy(buf + 3, p, len);
  buf[3 + len] = x;
  Serial.write(buf, len + 4);
}

// Parse frames from the PC: 0xAA 0x56 | len | payload | XOR
void readPcCommands() {
  static uint8_t state = 0, len = 0, idx = 0, x = 0;
  static uint8_t payload[32];
  while (Serial.available()) {
    uint8_t b = Serial.read();
    switch (state) {
      case 0: if (b == 0xAA) state = 1; break;
      case 1: state = b == 0x56 ? 2 : (b == 0xAA ? 1 : 0); break;
      case 2: len = b; idx = 0; x = 0; state = (len == 0 || len > sizeof(payload)) ? 0 : 3; break;
      case 3: payload[idx++] = b; x ^= b; if (idx == len) state = 4; break;
      case 4:
        state = 0;
        if (b != x || !radioOn) break;
        if (len == sizeof(LedCtrl) && payload[0] == PKT_LED_CTRL) {
          for (int i = 0; i < LED_REPEAT; i++) {
            esp_now_send(BCAST, payload, len);
            delay(5);
          }
        }
        break;
    }
  }
}

void setup() {
  setCpuFrequencyMhz(80);
  pinMode(PIN_STATUS_LED, OUTPUT);
  digitalWrite(PIN_STATUS_LED, HIGH);   // off
  Serial.begin(921600);
  Serial.setTxTimeoutMs(0);   // never block when the PC is slow to read
  rxQueue = xQueueCreate(32, sizeof(RxItem));
  radioStart();
}

void loop() {
  readPcCommands();
  RxItem p;
  while (xQueueReceive(rxQueue, &p, 0) == pdTRUE) {
    sendFrame((const uint8_t*)&p, sizeof(p));
  }

  static uint32_t lastCheck = 0;
  uint32_t now = millis();
  if (now - lastCheck >= 2000) {
    lastCheck = now;
    if (radioOn && temperatureRead() > TEMP_LIMIT_C) radioStop();   // overheat guard
  }
  if (!radioOn) digitalWrite(PIN_STATUS_LED, (now / 250) % 2 ? LOW : HIGH);  // fast blink = overheated
  delay(1);
}

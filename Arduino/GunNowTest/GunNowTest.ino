// GunNowTest - step 4/5: XIAO ESP32C3 sends GunState over ESP-NOW broadcast at 100 Hz
// Buttons: D2 trigger, D3 calib (INPUT_PULLUP). LED on D1 lights while trigger is pressed.
// ASCII serial only, 115200.

#include <WiFi.h>
#include <esp_wifi.h>
#include <esp_now.h>
#include <GunPacket.h>

const uint8_t GUN_ID = 0;
const int PIN_LED = D1, PIN_TRIG = D2, PIN_CALIB = D3;
const uint8_t BCAST[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

GunState pkt = {};
uint32_t sendOk = 0, sendFail = 0;

void setup() {
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, LOW);
  pinMode(PIN_TRIG, INPUT_PULLUP);
  pinMode(PIN_CALIB, INPUT_PULLUP);
  Serial.begin(115200);
  delay(1000);

  WiFi.mode(WIFI_STA);
  esp_wifi_set_channel(GUN_ESPNOW_CHANNEL, WIFI_SECOND_CHAN_NONE);
  if (esp_now_init() != ESP_OK) { Serial.println("esp_now_init FAILED"); return; }

  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, BCAST, 6);
  peer.channel = GUN_ESPNOW_CHANNEL;
  peer.ifidx = WIFI_IF_STA;
  if (esp_now_add_peer(&peer) != ESP_OK) Serial.println("add_peer FAILED");

  pkt.type = PKT_STATE_IMU;
  pkt.gunId = GUN_ID;
  pkt.quat[0] = 16384;  // identity until IMU is wired in
  Serial.printf("GunNowTest start mac=%s ch=%d\n", WiFi.macAddress().c_str(), GUN_ESPNOW_CHANNEL);
}

void loop() {
  static uint32_t next = 0, lastPrint = 0;
  uint32_t now = millis();
  if ((int32_t)(now - next) < 0) return;
  next = now + 10;  // 100 Hz

  uint8_t b = 0;
  if (digitalRead(PIN_TRIG) == LOW)  b |= BTN_TRIGGER;
  if (digitalRead(PIN_CALIB) == LOW) b |= BTN_CALIB;
  pkt.buttons = b;
  digitalWrite(PIN_LED, (b & BTN_TRIGGER) ? HIGH : LOW);

  if (esp_now_send(BCAST, (uint8_t*)&pkt, sizeof(pkt)) == ESP_OK) sendOk++; else sendFail++;
  pkt.seq++;

  if (now - lastPrint >= 1000) {
    lastPrint = now;
    Serial.printf("tx seq=%u ok=%lu fail=%lu btn=%u\n", pkt.seq, (unsigned long)sendOk, (unsigned long)sendFail, b);
  }
}

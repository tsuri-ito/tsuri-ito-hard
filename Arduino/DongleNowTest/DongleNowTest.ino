// DongleNowTest - step 4/5: SuperMini receives GunState over ESP-NOW and prints text
// Prints a summary every second and a line whenever buttons change. ASCII, 115200.

#include <WiFi.h>
#include <esp_wifi.h>
#include <esp_now.h>
#include <GunPacket.h>

volatile uint32_t rxCount = 0, lostCount = 0;
volatile uint16_t lastSeq = 0;
volatile uint8_t lastBtn = 0, btnChanged = 0;
volatile int lastRssi = 0;
volatile bool haveSeq = false;

void onRecv(const esp_now_recv_info_t* info, const uint8_t* data, int len) {
  if (len != sizeof(GunState) || data[0] != PKT_STATE_IMU) return;
  GunState p;
  memcpy(&p, data, sizeof(p));
  if (haveSeq) {
    uint16_t gap = (uint16_t)(p.seq - lastSeq);
    if (gap > 1) lostCount += gap - 1;
  }
  haveSeq = true;
  lastSeq = p.seq;
  lastRssi = info->rx_ctrl->rssi;
  if (p.buttons != lastBtn) { lastBtn = p.buttons; btnChanged = 1; }
  rxCount++;
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  WiFi.mode(WIFI_STA);
  esp_wifi_set_channel(GUN_ESPNOW_CHANNEL, WIFI_SECOND_CHAN_NONE);
  if (esp_now_init() != ESP_OK) { Serial.println("esp_now_init FAILED"); return; }
  esp_now_register_recv_cb(onRecv);
  Serial.printf("DongleNowTest start mac=%s ch=%d\n", WiFi.macAddress().c_str(), GUN_ESPNOW_CHANNEL);
}

void loop() {
  static uint32_t lastPrint = 0, lastRx = 0;
  if (btnChanged) {
    btnChanged = 0;
    Serial.printf("btn trigger=%d calib=%d\n", (lastBtn & BTN_TRIGGER) ? 1 : 0, (lastBtn & BTN_CALIB) ? 1 : 0);
  }
  uint32_t now = millis();
  if (now - lastPrint >= 1000) {
    lastPrint = now;
    uint32_t rx = rxCount;
    Serial.printf("rx/s=%lu seq=%u lost=%lu rssi=%d\n", (unsigned long)(rx - lastRx), lastSeq, (unsigned long)lostCount, lastRssi);
    lastRx = rx;
  }
}

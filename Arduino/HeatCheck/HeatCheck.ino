// HeatCheck - find out why the SuperMini gets hot. ASCII serial, 115200.
// Phase 1 (0-3 min):  Wi-Fi OFF, CPU 80 MHz   -> if it is already hot here, the board is faulty
// Phase 2 (3-6 min):  ESP-NOW receive, CPU 80 MHz, lowest TX power (same as the new Dongle)
// Phase 3 (6 min-):   ESP-NOW receive, CPU 160 MHz, default TX power (same as the old test)
// Safety: if the chip temperature goes over 75 C, the radio is stopped and it stays in phase 1 settings.

#include <WiFi.h>
#include <esp_wifi.h>
#include <esp_now.h>

const float TEMP_LIMIT_C = 75.0f;
const uint8_t CH = 1;
volatile uint32_t rxCount = 0;
int phase = 0;
bool tripped = false;
bool radioActive = false;

void onRecv(const esp_now_recv_info_t*, const uint8_t*, int) { rxCount++; }

void radioOn(bool lowPower) {
  WiFi.mode(WIFI_STA);
  esp_wifi_set_channel(CH, WIFI_SECOND_CHAN_NONE);
  if (lowPower) WiFi.setTxPower(WIFI_POWER_2dBm);
  esp_now_init();
  esp_now_register_recv_cb(onRecv);
  radioActive = true;
}

void radioOff() {
  if (!radioActive) return;   // never started: deinit would crash
  esp_now_deinit();
  WiFi.mode(WIFI_OFF);
  radioActive = false;
}

void enterPhase(int p) {
  phase = p;
  if (p == 1) { radioOff(); setCpuFrequencyMhz(80); }
  if (p == 2) { setCpuFrequencyMhz(80); radioOn(true); }
  if (p == 3) { radioOff(); setCpuFrequencyMhz(160); radioOn(false); }
  Serial.printf("=== phase %d ===\n", p);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.println("HeatCheck start. Unplug at once if the board is too hot to touch.");
  enterPhase(1);
}

void loop() {
  static uint32_t last = 0, lastRx = 0;
  uint32_t now = millis();
  if (now - last < 5000) return;
  last = now;

  float t = temperatureRead();
  uint32_t rx = rxCount;
  Serial.printf("t=%lus phase=%d cpu=%luMHz chip_temp=%.1fC rx/5s=%lu%s\n",
                (unsigned long)(now / 1000), phase, (unsigned long)getCpuFrequencyMhz(), t,
                (unsigned long)(rx - lastRx), tripped ? " OVERHEAT-STOPPED" : "");
  lastRx = rx;

  if (!tripped && t > TEMP_LIMIT_C) {
    tripped = true;
    enterPhase(1);
    Serial.println("!!! over 75C: radio stopped. Unplug the board.");
    return;
  }
  if (tripped) return;
  if (phase == 1 && now > 180000) enterPhase(2);
  else if (phase == 2 && now > 360000) enterPhase(3);
}

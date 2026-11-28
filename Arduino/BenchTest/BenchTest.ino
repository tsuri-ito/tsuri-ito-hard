// BenchTest - step-by-step hardware diagnosis for the gun board (XIAO ESP32C3).
// See docs/bench_test.md. ASCII serial only, 115200.
//
// Every second it prints ONE line:
//   STAT up=<s> reset=<reason> radio=<on|off> i2c_ok=<n> i2c_ng=<n> who=0x?? btn=<trig><calib> led=<0|1>
// - reset reason tells a normal power-on from a BROWNOUT (supply voltage dip) or a crash
// - i2c_ok / i2c_ng count WHO_AM_I reads during the last second (20 reads/s)
// - the radio sends a dummy 19-byte ESP-NOW broadcast at 100 Hz when ON (same load as the real gun)
// - LED (D1) blinks 1 s on / 1 s off
//
// Serial commands (type in the monitor + Enter):
//   r  radio ON/OFF toggle      (default ON)
//   p  TX power: 5 dBm <-> 20 dBm (default 5 dBm)
//   l  LED blink ON/OFF         (default ON)

#include <WiFi.h>
#include <esp_wifi.h>
#include <esp_now.h>
#include <Wire.h>

const int PIN_LED = D1, PIN_TRIG = D2, PIN_CALIB = D3;
const uint8_t MPU = 0x68;
const uint8_t BCAST[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

bool radioOn = true, highPower = false, ledBlink = true, radioReady = false;
uint32_t i2cOk = 0, i2cNg = 0;
uint8_t lastWho = 0;

const char* resetName(esp_reset_reason_t r) {
  switch (r) {
    case ESP_RST_POWERON:  return "POWERON";
    case ESP_RST_BROWNOUT: return "BROWNOUT";
    case ESP_RST_PANIC:    return "PANIC";
    case ESP_RST_INT_WDT:
    case ESP_RST_TASK_WDT:
    case ESP_RST_WDT:      return "WATCHDOG";
    case ESP_RST_SW:       return "SOFTWARE";
    case ESP_RST_USB:      return "USB";
    case ESP_RST_EXT:      return "EXT";
    default:               return "OTHER";
  }
}

void radioStart() {
  WiFi.mode(WIFI_STA);
  esp_wifi_set_channel(1, WIFI_SECOND_CHAN_NONE);
  WiFi.setTxPower(highPower ? WIFI_POWER_19_5dBm : WIFI_POWER_5dBm);
  esp_now_init();
  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, BCAST, 6);
  peer.channel = 1;
  peer.ifidx = WIFI_IF_STA;
  esp_now_add_peer(&peer);
  radioReady = true;
}

void radioStop() {
  if (!radioReady) return;
  esp_now_deinit();
  WiFi.mode(WIFI_OFF);
  radioReady = false;
}

bool readWho(uint8_t& who) {
  Wire.beginTransmission(MPU);
  Wire.write(0x75);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(MPU, (uint8_t)1) != 1) return false;
  who = Wire.read();
  return who != 0x00 && who != 0xFF;
}

void setup() {
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, LOW);
  pinMode(PIN_TRIG, INPUT_PULLUP);
  pinMode(PIN_CALIB, INPUT_PULLUP);
  Serial.begin(115200);
  delay(1500);
  Serial.printf("BOOT reset=%s mac=%s\n", resetName(esp_reset_reason()), WiFi.macAddress().c_str());
  Wire.begin(D4, D5);
  Wire.setClock(100000);
  Wire.setTimeOut(20);
  // wake the MPU6050 (clear sleep bit) so it behaves like in the real firmware
  Wire.beginTransmission(MPU); Wire.write(0x6B); Wire.write(0x00); Wire.endTransmission();
  if (radioOn) radioStart();
}

void loop() {
  static uint32_t lastSend = 0, lastI2c = 0, lastStat = 0;
  static uint8_t dummy[19] = {0x01};
  uint32_t now = millis();

  while (Serial.available()) {
    char c = Serial.read();
    if (c == 'r') { radioOn = !radioOn; radioOn ? radioStart() : radioStop(); Serial.printf("CMD radio=%s\n", radioOn ? "on" : "off"); }
    if (c == 'p') { highPower = !highPower; if (radioReady) WiFi.setTxPower(highPower ? WIFI_POWER_19_5dBm : WIFI_POWER_5dBm); Serial.printf("CMD tx=%s\n", highPower ? "20dBm" : "5dBm"); }
    if (c == 'l') { ledBlink = !ledBlink; Serial.printf("CMD led=%s\n", ledBlink ? "blink" : "off"); }
  }

  if (radioReady && now - lastSend >= 10) { lastSend = now; esp_now_send(BCAST, dummy, sizeof(dummy)); }

  if (now - lastI2c >= 50) {
    lastI2c = now;
    uint8_t w = 0;
    if (readWho(w)) { i2cOk++; lastWho = w; } else { i2cNg++; lastWho = w; }
  }

  bool ledOn = ledBlink && ((now / 1000) % 2 == 0);
  digitalWrite(PIN_LED, ledOn ? HIGH : LOW);

  if (now - lastStat >= 1000) {
    lastStat = now;
    Serial.printf("STAT up=%lu reset=%s radio=%s tx=%s i2c_ok=%lu i2c_ng=%lu who=0x%02X btn=%d%d led=%d\n",
                  (unsigned long)(now / 1000), resetName(esp_reset_reason()), radioReady ? "on" : "off",
                  highPower ? "20dBm" : "5dBm", (unsigned long)i2cOk, (unsigned long)i2cNg, lastWho,
                  digitalRead(PIN_TRIG) == LOW, digitalRead(PIN_CALIB) == LOW, ledOn);
    i2cOk = i2cNg = 0;
  }
}

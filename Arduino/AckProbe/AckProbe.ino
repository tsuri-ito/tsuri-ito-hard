// AckProbe - オシロで I2C の返事（ACK）を見るためのスケッチ（XIAO ESP32C3、D4=SDA / D5=SCL）
// 10ms ごとにアドレス 0x68 を呼ぶだけ（データは送らない）。1秒ごとに ACK/NACK をシリアルに表示
// 波形：START → 1101000 → 0(書き込み) → 9個目のクロックで SDA が Low なら ACK（返事あり）
#include <Wire.h>
const uint8_t ADDR = 0x68;
uint32_t ack = 0, nack = 0, lastPrint = 0;
void setup() {
  Serial.begin(115200);
  Serial.setTxTimeoutMs(0);
  Wire.begin(D4, D5);
  Wire.setClock(100000);  // 100kHz：1回の呼びかけは約 0.1ms
}
void loop() {
  Wire.beginTransmission(ADDR);
  if (Wire.endTransmission() == 0) ack++; else nack++;
  if (millis() - lastPrint >= 1000) {
    lastPrint = millis();
    Serial.printf("0x%02X  ACK=%lu  NACK=%lu\n", ADDR, ack, nack);
    ack = nack = 0;
  }
  delay(10);
}

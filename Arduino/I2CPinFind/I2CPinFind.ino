// I2CPinFind - try every SDA/SCL pin pair and report where an MPU6050 (0x68/0x69) answers. ASCII, 115200.
#include <Wire.h>
const int pins[] = {D0, D4, D5, D6, D7, D8, D9, D10};
const char* names[] = {"D0", "D4", "D5", "D6", "D7", "D8", "D9", "D10"};
const int N = 8;

void setup() {
  Serial.begin(115200);
  delay(1500);
}

void loop() {
  Serial.println("--- pin search ---");
  int hits = 0;
  for (int s = 0; s < N; s++) for (int c = 0; c < N; c++) {
    if (s == c) continue;
    Wire.begin(pins[s], pins[c], 100000);
    for (uint8_t a : {0x68, 0x69}) {
      Wire.beginTransmission(a); Wire.write(0x75);
      if (Wire.endTransmission(false) == 0 && Wire.requestFrom(a, (uint8_t)1) == 1) {
        uint8_t id = Wire.read();
        if (id != 0x00 && id != 0xFF) {
          Serial.printf("FOUND SDA=%s SCL=%s addr=0x%02X WHO_AM_I=0x%02X\n", names[s], names[c], a, id);
          hits++;
        }
      }
    }
    Wire.end();
  }
  if (!hits) Serial.println("not found on any pin pair");
  delay(3000);
}

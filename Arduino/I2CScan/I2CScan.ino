// I2CScan - list I2C devices on D4(SDA)/D5(SCL), and read WHO_AM_I at 0x68/0x69. ASCII, 115200.
#include <Wire.h>
void setup() {
  Serial.begin(115200);
  delay(1500);
  Wire.begin(D4, D5);
  Wire.setClock(100000);
}
void loop() {
  int found = 0;
  Serial.print("scan:");
  for (uint8_t a = 1; a < 127; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) { Serial.printf(" 0x%02X", a); found++; }
  }
  if (!found) Serial.print(" (none)");
  Serial.println();
  for (uint8_t a : {0x68, 0x69}) {
    Wire.beginTransmission(a); Wire.write(0x75);
    if (Wire.endTransmission(false) == 0 && Wire.requestFrom(a, (uint8_t)1) == 1)
      Serial.printf("  0x%02X WHO_AM_I=0x%02X\n", a, Wire.read());
  }
  delay(1000);
}

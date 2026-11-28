// GunTest - wiring check for the gun board (XIAO ESP32C3)
// - D1: LED (via PN2222) blinks every 0.5 s
// - D2: trigger button, D3: calibration button (INPUT_PULLUP, pressed = LOW)
// - D4/D5: GY-521 (MPU6050) WHO_AM_I check over I2C
// Serial output is ASCII only. Open the monitor at 115200.

#include <Wire.h>

const int PIN_LED   = D1;
const int PIN_TRIG  = D2;
const int PIN_CALIB = D3;
const uint8_t MPU_ADDR = 0x68;

uint8_t readWhoAmI() {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x75);                       // WHO_AM_I register
  if (Wire.endTransmission(false) != 0) return 0xFF;  // no ACK
  if (Wire.requestFrom(MPU_ADDR, (uint8_t)1) != 1) return 0xFF;
  return Wire.read();
}

void setup() {
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, LOW);             // LED off right after boot
  pinMode(PIN_TRIG, INPUT_PULLUP);
  pinMode(PIN_CALIB, INPUT_PULLUP);

  Serial.begin(115200);
  delay(1500);                            // wait for USB serial
  Serial.println("GunTest start");

  Wire.begin(D4, D5);                     // SDA=D4, SCL=D5
  uint8_t id = readWhoAmI();
  Serial.printf("MPU WHO_AM_I = 0x%02X ", id);
  if (id == 0x68)      Serial.println("(genuine MPU6050)");
  else if (id == 0xFF) Serial.println("(NO RESPONSE: check VCC/GND/SDA/SCL)");
  else                 Serial.println("(compatible chip, may not support DMP)");
}

void loop() {
  static uint32_t lastBlink = 0, lastPrint = 0;
  static bool led = false;
  uint32_t now = millis();

  if (now - lastBlink >= 500) {
    lastBlink = now;
    led = !led;
    digitalWrite(PIN_LED, led ? HIGH : LOW);
  }

  if (now - lastPrint >= 200) {
    lastPrint = now;
    int trig  = digitalRead(PIN_TRIG)  == LOW ? 1 : 0;
    int calib = digitalRead(PIN_CALIB) == LOW ? 1 : 0;
    Serial.printf("led=%d trigger=%d calib=%d\n", led, trig, calib);
  }
}

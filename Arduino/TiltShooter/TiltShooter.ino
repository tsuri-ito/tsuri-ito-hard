// TiltShooter - GY-521 (MPU-6050) accel + gyro + button -> Serial (for Unity)
// Board : ELEGOO MEGA 2560 (FQBN arduino:avr:mega)
// Wiring: GY-521 SDA -> 20, SCL -> 21, VCC -> 5V, GND -> GND
//         Button -> BUTTON_PIN and GND (INPUT_PULLUP)
// Output: "ax,ay,az,pitch,roll,yaw,btn\n"
//   ax/ay/az        = acceleration x100 (100 = 1g)
//   pitch/roll/yaw  = angle in degrees x10 (yaw drifts slowly; Unity can recenter)
//   btn             = 1 pressed / 0 released
// Keep the sensor STILL for ~1 second after reset (gyro calibration).
// No extra library needed (uses Wire directly).

#include <Wire.h>
#include <math.h>

const uint8_t MPU_ADDR   = 0x68;
const uint8_t BUTTON_PIN = 3;
const unsigned long SEND_INTERVAL_MS = 20;    // 50 times per second
const unsigned long DEBOUNCE_MS      = 30;
const float ALPHA = 0.98;                     // complementary filter (gyro weight)

unsigned long lastSend = 0;
unsigned long lastButtonChange = 0;
unsigned long lastMicros = 0;
bool buttonState = false;
bool lastRawButton = false;

float gyroOffX = 0, gyroOffY = 0, gyroOffZ = 0;
float pitch = 0, roll = 0, yaw = 0;
float accX = 0, accY = 0, accZ = 1;           // in g
bool mpuOk = false;

bool mpuWrite(uint8_t reg, uint8_t value) {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(reg);
  Wire.write(value);
  return Wire.endTransmission() == 0;
}

// reads accel (raw) and gyro (raw)
bool readMpu(int16_t a[3], int16_t g[3]) {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x3B);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(MPU_ADDR, (uint8_t)14) != 14) return false;
  uint8_t b[14];
  for (int i = 0; i < 14; i++) b[i] = Wire.read();
  for (int i = 0; i < 3; i++) {
    a[i] = (int16_t)((b[i * 2] << 8) | b[i * 2 + 1]);
    g[i] = (int16_t)((b[8 + i * 2] << 8) | b[8 + i * 2 + 1]);   // skip temperature (b[6], b[7])
  }
  return true;
}

void calibrateGyro() {
  long sx = 0, sy = 0, sz = 0;
  int n = 0;
  int16_t a[3], g[3];
  for (int i = 0; i < 400; i++) {
    if (readMpu(a, g)) { sx += g[0]; sy += g[1]; sz += g[2]; n++; }
    delay(2);
  }
  if (n > 0) { gyroOffX = (float)sx / n; gyroOffY = (float)sy / n; gyroOffZ = (float)sz / n; }
}

void setup() {
  Serial.begin(115200);
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  Wire.begin();
  Wire.setClock(400000);
  mpuOk = mpuWrite(0x6B, 0x00);   // wake up
  mpuWrite(0x1A, 0x03);           // DLPF ~44Hz (less noise)
  mpuWrite(0x1B, 0x00);           // gyro  +-250 deg/s (131 = 1 deg/s)
  mpuWrite(0x1C, 0x00);           // accel +-2g (16384 = 1g)
  if (!mpuOk) {
    Serial.println("ERROR: MPU6050 not found. Check SDA/SCL/VCC/GND.");
  } else {
    Serial.println("Calibrating gyro... keep still");
    calibrateGyro();
    int16_t a[3], g[3];
    if (readMpu(a, g)) {          // start angles from gravity
      float x = a[0] / 16384.0, y = a[1] / 16384.0, z = a[2] / 16384.0;
      pitch = atan2(-x, sqrt(y * y + z * z)) * RAD_TO_DEG;
      roll  = atan2(y, z) * RAD_TO_DEG;
    }
  }
  lastMicros = micros();
}

void updateAngles() {
  int16_t a[3], g[3];
  if (!readMpu(a, g)) return;
  unsigned long now = micros();
  float dt = (now - lastMicros) / 1000000.0;
  lastMicros = now;
  if (dt > 0.1) dt = 0.1;

  accX = a[0] / 16384.0; accY = a[1] / 16384.0; accZ = a[2] / 16384.0;
  float gx = (g[0] - gyroOffX) / 131.0;   // deg/s
  float gy = (g[1] - gyroOffY) / 131.0;
  float gz = (g[2] - gyroOffZ) / 131.0;

  float accPitch = atan2(-accX, sqrt(accY * accY + accZ * accZ)) * RAD_TO_DEG;
  float accRoll  = atan2(accY, accZ) * RAD_TO_DEG;

  pitch = ALPHA * (pitch + gy * dt) + (1 - ALPHA) * accPitch;
  roll  = ALPHA * (roll  + gx * dt) + (1 - ALPHA) * accRoll;
  yaw  += gz * dt;                        // no reference -> drifts slowly
}

void loop() {
  // --- sensor (as fast as possible) ---
  updateAngles();

  // --- button with debounce ---
  bool raw = (digitalRead(BUTTON_PIN) == LOW);
  if (raw != lastRawButton) { lastRawButton = raw; lastButtonChange = millis(); }
  if (millis() - lastButtonChange > DEBOUNCE_MS) buttonState = raw;

  // --- send ---
  if (millis() - lastSend >= SEND_INTERVAL_MS) {
    lastSend = millis();
    Serial.print((int)(accX * 100)); Serial.print(',');
    Serial.print((int)(accY * 100)); Serial.print(',');
    Serial.print((int)(accZ * 100)); Serial.print(',');
    Serial.print((long)(pitch * 10)); Serial.print(',');
    Serial.print((long)(roll * 10));  Serial.print(',');
    Serial.print((long)(yaw * 10));   Serial.print(',');
    Serial.println(buttonState ? 1 : 0);
  }
}

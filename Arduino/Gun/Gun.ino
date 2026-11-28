// Gun - XIAO ESP32C3 gun firmware (method A, docs/spec_A_LED2_IMU.md 5.1)
// - GY-521 (MPU6050) DMP quaternion, ~100 Hz
// - D2 trigger, D3 calib (INPUT_PULLUP)
// - D1 LEDs (via PN2222): ON at boot (camera tracking). The PC can switch them to
//   OFF / ON / BLINK(onMs, offMs) / PULSE (one flash) with an LedCtrl packet (PC -> dongle -> gun, spec 6.3).
//   The current mode is sent back in GunState.buttons bits 2-3.
// - sends GunState over ESP-NOW broadcast whenever a new DMP sample is ready
// GY-521 on this build is a compatible chip (WHO_AM_I=0x72); offset calibration is skipped.
// ASCII serial only, 115200.

#include <WiFi.h>
#include <esp_wifi.h>
#include <esp_now.h>
#include <esp_mac.h>
#include <Wire.h>
#include <MPU6050_6Axis_MotionApps20.h>
#include <GunPacket.h>
#include <Preferences.h>
#include <esp_system.h>

// --- boot / reset history (kept in NVS, survives power off) ---
// On battery a voltage drop can reset the chip (brownout). The counts below show it later over USB.
uint32_t bootCount = 0, brownouts = 0, crashes = 0;
esp_reset_reason_t resetReason;
const char* resetName(esp_reset_reason_t r) {
  switch (r) {
    case ESP_RST_POWERON: return "POWERON";
    case ESP_RST_SW: return "SOFTWARE";
    case ESP_RST_PANIC: return "PANIC";
    case ESP_RST_INT_WDT: return "INT_WDT";
    case ESP_RST_TASK_WDT: return "TASK_WDT";
    case ESP_RST_WDT: return "WDT";
    case ESP_RST_BROWNOUT: return "BROWNOUT";
    case ESP_RST_USB: return "USB";
    case ESP_RST_EXT: return "EXT(reset button)";
    case ESP_RST_DEEPSLEEP: return "DEEPSLEEP";
    default: return "OTHER";
  }
}
void recordBoot() {
  resetReason = esp_reset_reason();
  Preferences p;
  p.begin("gundiag", false);
  bootCount = p.getUInt("boots", 0) + 1;
  brownouts = p.getUInt("brown", 0) + (resetReason == ESP_RST_BROWNOUT);
  bool crash = resetReason == ESP_RST_PANIC || resetReason == ESP_RST_INT_WDT ||
               resetReason == ESP_RST_TASK_WDT || resetReason == ESP_RST_WDT;
  crashes = p.getUInt("crash", 0) + crash;
  p.putUInt("boots", bootCount);
  p.putUInt("brown", brownouts);
  p.putUInt("crash", crashes);
  p.end();
  Serial.printf("BOOT #%lu reset=%s (total brownouts=%lu crashes=%lu)\n", (unsigned long)bootCount,
                resetName(resetReason), (unsigned long)brownouts, (unsigned long)crashes);
}

// Gun ID comes from this board's own MAC, so the same sketch can be written to every XIAO.
// Known boards get fixed IDs; any other board gets 3. IDs must be < 4 (GunReceiver.MaxGuns).
uint8_t GUN_ID = 3;
struct KnownGun { uint8_t mac[6]; uint8_t id; };
const KnownGun KNOWN_GUNS[] = {
  {{0x1C, 0xDB, 0xD4, 0xEC, 0xE1, 0xBC}, 0},   // XIAO-C (first prototype gun)
  {{0x80, 0xF1, 0xB2, 0x61, 0x86, 0xC8}, 1},   // XIAO-A
  {{0x1C, 0xDB, 0xD4, 0xEC, 0xE1, 0xF4}, 2},   // XIAO-B
};
void pickGunId() {
  uint8_t mac[6];
  esp_read_mac(mac, ESP_MAC_WIFI_STA);
  for (auto& k : KNOWN_GUNS) if (!memcmp(k.mac, mac, 6)) GUN_ID = k.id;
  Serial.printf("MAC %02X:%02X:%02X:%02X:%02X:%02X -> GUN_ID %u\n", mac[0], mac[1], mac[2], mac[3], mac[4], mac[5], GUN_ID);
}
const int PIN_LED = D1, PIN_TRIG = D2, PIN_CALIB = D3;
const uint8_t BCAST[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

MPU6050 mpu;
bool dmpReady = false;
uint8_t fifo[64];
GunState pkt = {};
uint32_t sent = 0;

// LED state, written by the ESP-NOW receive callback, used by loop()
volatile uint8_t ledMode = LED_ON;
volatile uint16_t ledOnMs = 500, ledOffMs = 500;
volatile uint32_t ledStart = 0;      // millis() when the current mode began (blink phase)
volatile uint32_t ledCmds = 0;
// one-shot flash (LED_PULSE): dark pulseOff ms, lit pulseOn ms, then back to ledMode
volatile bool pulseActive = false;
volatile uint32_t pulseStart = 0;
volatile uint16_t pulseOn = 100, pulseOff = 50;

// --- stall diagnostics (find where loop() stops) ---
// Each section's longest time in the current 1 s window is printed in the status line.
// A loop longer than STALL_MS (or a long gap between two loops) prints a "STALL" line at once.
enum { SEC_SER, SEC_IMU, SEC_SEND, SEC_INIT, SEC_PRINT, SEC_N };
const char* const SEC_NAME[SEC_N] = {"serial", "imu", "send", "init", "print"};
const uint32_t STALL_MS = 50;
uint32_t secMaxUs[SEC_N];   // longest time per section in this window (us)
uint32_t secLoopUs[SEC_N];  // time per section in the current loop (us)
uint32_t loops = 0, gapMaxUs = 0, sendFail = 0, stalls = 0;
uint32_t worstUs = 0, worstAtMs = 0;
uint8_t worstSec = SEC_N;   // SEC_N = outside loop() (gap)

void noteSec(uint8_t sec, uint32_t us) {
  secLoopUs[sec] += us;
  if (us > secMaxUs[sec]) secMaxUs[sec] = us;
}

void onRecv(const esp_now_recv_info_t* info, const uint8_t* data, int len) {
  if (len != sizeof(LedCtrl) || data[0] != PKT_LED_CTRL) return;
  LedCtrl c;
  memcpy(&c, data, sizeof(c));
  if (c.gunId != GUN_ID && c.gunId != GUN_ID_ALL) return;
  if (c.mode > LED_PULSE) return;
  if (c.mode == LED_PULSE) {
    // the dongle repeats each command 3 times within ~15 ms: ignore the repeats
    if (pulseActive && millis() - pulseStart < 40) return;
    pulseOn = c.onMs ? c.onMs : 1;
    pulseOff = c.offMs;
    pulseStart = millis();
    pulseActive = true;
    ledCmds++;
    return;
  }
  // the dongle repeats each command; do not restart the blink phase for an identical one
  if (c.mode == ledMode && c.onMs == ledOnMs && c.offMs == ledOffMs) return;
  ledOnMs = c.onMs ? c.onMs : 1;
  ledOffMs = c.offMs ? c.offMs : 1;
  ledStart = millis();
  ledMode = c.mode;
  ledCmds++;
}

// Same commands from the USB serial, for testing without the dongle:
//   on  |  off  |  b <onMs> <offMs>   (e.g. "b 200 300")  |  p   (one flash)
void readSerialCommands() {
  static char line[32];
  static uint8_t n = 0;
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch != '\n' && ch != '\r') { if (n < sizeof(line) - 1) line[n++] = ch; continue; }
    line[n] = 0;
    if (n == 0) continue;
    n = 0;
    LedCtrl c = {PKT_LED_CTRL, GUN_ID, 0, 500, 500};
    unsigned a = 0, b = 0;
    if (!strcmp(line, "on")) c.mode = LED_ON;
    else if (!strcmp(line, "off")) c.mode = LED_OFF;
    else if (!strcmp(line, "p")) { c.mode = LED_PULSE; c.onMs = 100; c.offMs = 50; }
    else if (sscanf(line, "b %u %u", &a, &b) == 2) { c.mode = LED_BLINK; c.onMs = a; c.offMs = b; }
    else { Serial.printf("? unknown command: %s  (on | off | b <onMs> <offMs> | p)\n", line); continue; }
    onRecv(nullptr, (const uint8_t*)&c, sizeof(c));
    Serial.printf("LED mode=%u on=%u off=%u\n", ledMode, ledOnMs, ledOffMs);
  }
}

void updateLed(uint32_t now) {
  bool on;
  if (pulseActive) {
    uint32_t t = now - pulseStart;
    if (t < pulseOff) { digitalWrite(PIN_LED, LOW); return; }
    if (t < (uint32_t)pulseOff + pulseOn) { digitalWrite(PIN_LED, HIGH); return; }
    pulseActive = false;
  }
  if (ledMode == LED_ON) on = true;
  else if (ledMode == LED_OFF) on = false;
  else on = (now - ledStart) % ((uint32_t)ledOnMs + ledOffMs) < ledOnMs;
  digitalWrite(PIN_LED, on ? HIGH : LOW);
}

void setupRadio() {
  pickGunId();
#ifdef NO_RADIO
  WiFi.mode(WIFI_OFF);
  Serial.println("NO_RADIO test build: radio is OFF");
  return;
#endif
  WiFi.mode(WIFI_STA);
  esp_wifi_set_channel(GUN_ESPNOW_CHANNEL, WIFI_SECOND_CHAN_NONE);
  // Lowest TX power (same as the dongle): smaller current spikes. On battery (3x AA through a 1N4007)
  // the spikes caused brownout resets (359 in 9 min at 5 dBm). 1-3 m is enough.
  WiFi.setTxPower(WIFI_POWER_2dBm);
  if (esp_now_init() != ESP_OK) { Serial.println("esp_now_init FAILED"); return; }
  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, BCAST, 6);
  peer.channel = GUN_ESPNOW_CHANNEL;
  peer.ifidx = WIFI_IF_STA;
  esp_now_add_peer(&peer);
  esp_now_register_recv_cb(onRecv);
}

// Returns true when the DMP is running. Called at boot and retried every 3 s until it works
// (on battery power-up the GY-521 sometimes is not ready yet).
// I2C bus recovery: if the GY-521 was cut off in the middle of a transfer (USB plugged/unplugged,
// battery swap), it can keep holding SDA low and every later read returns 0 (WHO_AM_I=0x00).
// Clocking SCL up to 9 times lets it finish the byte and release SDA; then send a STOP.
void i2cRecover() {
  Wire.end();
  pinMode(D4, INPUT_PULLUP);
  pinMode(D5, OUTPUT_OPEN_DRAIN);
  digitalWrite(D5, HIGH);
  delayMicroseconds(10);
  bool stuck = digitalRead(D4) == LOW;
  for (int i = 0; i < 9 && digitalRead(D4) == LOW; i++) {
    digitalWrite(D5, LOW); delayMicroseconds(10);
    digitalWrite(D5, HIGH); delayMicroseconds(10);
  }
  pinMode(D4, OUTPUT_OPEN_DRAIN);   // STOP: SDA low -> high while SCL is high
  digitalWrite(D4, LOW); delayMicroseconds(10);
  digitalWrite(D4, HIGH); delayMicroseconds(10);
  Serial.printf("I2C recover: SDA was %s, now %s\n", stuck ? "LOW (stuck)" : "high", digitalRead(D4) ? "high" : "LOW");
  Wire.begin(D4, D5);
  Wire.setClock(100000);
}

bool setupImu() {
  i2cRecover();
  mpu.reset();
  delay(100);
  mpu.initialize();
  Serial.printf("MPU WHO_AM_I=0x%02X\n", mpu.getDeviceID() << 1);   // getDeviceID() returns bits 6:1
  uint8_t st = mpu.dmpInitialize();
  if (st != 0) {
    Serial.printf("DMP init FAILED (code %u). Will retry.\n", st);
    return false;
  }
  // The library's CalibrateAccel/CalibrateGyro never finish on compatible chips (WHO_AM_I=0x72 etc.),
  // so they are skipped. Yaw drift is reset with the calib button instead.
  mpu.setDMPEnabled(true);
  Serial.println("DMP ready");
  return true;
}

uint8_t readButtons() {
  uint8_t b = 0;
  if (digitalRead(PIN_TRIG) == LOW)  b |= BTN_TRIGGER;
  if (digitalRead(PIN_CALIB) == LOW) b |= BTN_CALIB;
  b |= (ledMode << BTN_LED_SHIFT) & BTN_LED_MASK;
  if (dmpReady) b |= BTN_IMU_OK;
  return b;
}

void send() {
  pkt.buttons = readButtons();
#ifndef NO_RADIO
  uint32_t t = micros();
  if (esp_now_send(BCAST, (uint8_t*)&pkt, sizeof(pkt)) != ESP_OK) sendFail++;
  noteSec(SEC_SEND, micros() - t);
#endif
  pkt.seq++;
  sent++;
}

void setup() {
  setCpuFrequencyMhz(80);   // less current on battery (same as the dongle); 80 MHz is enough for 100 Hz DMP
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, HIGH);   // LEDs always on (tracking markers)
  pinMode(PIN_TRIG, INPUT_PULLUP);
  pinMode(PIN_CALIB, INPUT_PULLUP);
  Serial.begin(115200);
  Serial.setTxTimeoutMs(0);   // never block when no one reads the USB port (it stalled the whole loop)
  delay(1000);
  Serial.println("Gun start");
  recordBoot();

  pkt.type = PKT_STATE_IMU;
  pkt.quat[0] = 16384;

  setupRadio();               // decides GUN_ID from the MAC
  pkt.gunId = GUN_ID;
  Wire.begin(D4, D5);
  Wire.setClock(100000);         // 100 kHz: more tolerant of long jumper wires
  delay(200);                     // let the GY-521 power up
  dmpReady = setupImu();
}

void loop() {
  static uint32_t lastSend = 0, lastPrint = 0, lastImu = 0;
  static uint32_t prevEndUs = 0;
  uint32_t startUs = micros();
  uint32_t gapUs = prevEndUs ? startUs - prevEndUs : 0;   // time outside loop() since the previous one ended
  if (gapUs > gapMaxUs) gapMaxUs = gapUs;
  memset(secLoopUs, 0, sizeof(secLoopUs));
  loops++;

  uint32_t now = millis();
  if (lastImu == 0) lastImu = now;   // start the IMU timeout from the first loop
  uint32_t t0 = micros();
  readSerialCommands();
  noteSec(SEC_SER, micros() - t0);

  // trigger feedback: the LED goes dark for a moment on each press (shows the switch works, no PC needed)
  static bool lastTrig = false;
  bool trig = digitalRead(PIN_TRIG) == LOW;
  if (trig && !lastTrig) {
    pulseOff = 120; pulseOn = 0;
    pulseStart = now;
    pulseActive = true;
    Serial.println("TRIGGER pressed");
  }
  lastTrig = trig;
  updateLed(now);

  if (dmpReady) {
    t0 = micros();
    bool got = mpu.dmpGetCurrentFIFOPacket(fifo);
    noteSec(SEC_IMU, micros() - t0);
    if (got) {
      Quaternion q;
      VectorInt16 a;
      mpu.dmpGetQuaternion(&q, fifo);
      mpu.dmpGetAccel(&a, fifo);
      pkt.quat[0] = (int16_t)(q.w * 16384); pkt.quat[1] = (int16_t)(q.x * 16384);
      pkt.quat[2] = (int16_t)(q.y * 16384); pkt.quat[3] = (int16_t)(q.z * 16384);
      pkt.accel[0] = a.x; pkt.accel[1] = a.y; pkt.accel[2] = a.z;
      send();
      lastSend = now;
      lastImu = now;
    } else if (now - lastImu > 2000) {  // no IMU data for 2 s: contact lost -> re-init
      Serial.println("IMU lost, re-init");
      dmpReady = false;
    }
  }
  if (now - lastSend >= 10) { send(); lastSend = now; }   // keep 100 Hz even without IMU

  static uint32_t lastRetry = 0;
  if (!dmpReady && now - lastRetry >= 3000) {   // retry IMU init
    lastRetry = now;
    t0 = micros();
    dmpReady = setupImu();
    noteSec(SEC_INIT, micros() - t0);
    lastImu = now;
  }

  if (now - lastPrint >= 1000) {
    lastPrint = now;
    t0 = micros();
    Serial.printf("imu=%s sent/s=%lu q=%d,%d,%d,%d btn=%u trig=%d calib=%d led=%u(%u/%u) cmds=%lu\n", dmpReady ? "OK" : "NG",
                  (unsigned long)sent, pkt.quat[0], pkt.quat[1], pkt.quat[2], pkt.quat[3], pkt.buttons,
                  (pkt.buttons & BTN_TRIGGER) != 0, (pkt.buttons & BTN_CALIB) != 0, ledMode, ledOnMs, ledOffMs,
                  (unsigned long)ledCmds);
    // max ms per section in the last second; gap = longest time spent outside loop()
    Serial.printf("  diag up=%lus loops/s=%lu gapMax=%lums serial=%lu imu=%lu send=%lu init=%lu print=%lu sendFail=%lu stalls=%lu worst=%lums(%s @%lus) heap=%lu\n",
                  (unsigned long)(now / 1000), (unsigned long)loops, (unsigned long)(gapMaxUs / 1000),
                  (unsigned long)(secMaxUs[SEC_SER] / 1000), (unsigned long)(secMaxUs[SEC_IMU] / 1000),
                  (unsigned long)(secMaxUs[SEC_SEND] / 1000), (unsigned long)(secMaxUs[SEC_INIT] / 1000),
                  (unsigned long)(secMaxUs[SEC_PRINT] / 1000), (unsigned long)sendFail, (unsigned long)stalls,
                  (unsigned long)(worstUs / 1000), worstSec < SEC_N ? SEC_NAME[worstSec] : "gap",
                  (unsigned long)(worstAtMs / 1000), (unsigned long)ESP.getFreeHeap());
    Serial.printf("  boot=#%lu reset=%s brownouts=%lu crashes=%lu\n", (unsigned long)bootCount,
                  resetName(resetReason), (unsigned long)brownouts, (unsigned long)crashes);
    sent = 0;
    loops = 0; gapMaxUs = 0; sendFail = 0;
    memset(secMaxUs, 0, sizeof(secMaxUs));
    noteSec(SEC_PRINT, micros() - t0);   // shows up in the next line
  }

  // stall check: this loop's own time, and the gap before it (time spent outside loop())
  uint32_t endUs = micros();
  uint32_t bodyUs = endUs - startUs;
  uint32_t longest = bodyUs > gapUs ? bodyUs : gapUs;
  if (longest >= STALL_MS * 1000) {
    uint8_t sec = SEC_N;
    if (bodyUs >= gapUs) {
      uint32_t m = 0;
      for (uint8_t i = 0; i < SEC_N; i++) if (secLoopUs[i] > m) { m = secLoopUs[i]; sec = i; }
    }
    stalls++;
    if (longest > worstUs) { worstUs = longest; worstSec = sec; worstAtMs = now; }
    Serial.printf("STALL %lums in %s at %lus (body=%lums gap=%lums serial=%lu imu=%lu send=%lu init=%lu print=%lu)\n",
                  (unsigned long)(longest / 1000), sec < SEC_N ? SEC_NAME[sec] : "gap(outside loop)",
                  (unsigned long)(now / 1000), (unsigned long)(bodyUs / 1000), (unsigned long)(gapUs / 1000),
                  (unsigned long)(secLoopUs[SEC_SER] / 1000), (unsigned long)(secLoopUs[SEC_IMU] / 1000),
                  (unsigned long)(secLoopUs[SEC_SEND] / 1000), (unsigned long)(secLoopUs[SEC_INIT] / 1000),
                  (unsigned long)(secLoopUs[SEC_PRINT] / 1000));
  }
  prevEndUs = micros();   // the STALL print itself is not counted as gap
}

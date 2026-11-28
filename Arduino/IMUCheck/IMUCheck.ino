// IMUCheck - 6軸センサーが使えるかを確かめる（XIAO ESP32C3、D4=SDA / D5=SCL、115200、ASCII）
// 1. I2C をスキャンし、WHO_AM_I からチップを判定
// 2. 対応チップ（MPU6050系 / ICM-42670 / BMI160 / LSM6DS3系）なら加速度・ジャイロを 10Hz で表示
// 3. 起動直後 約3秒の静止データから合否を判定（|a|≒1g、ジャイロのブレが小さい）
// 通信エラー数も常に表示（接触不良の検出用）
#include <Wire.h>

enum Chip { NONE, MPU, BMI160, LSM6, ICM42670, OTHER };
Chip chip = NONE;
uint8_t addr = 0;
float aScale = 16384.0f, gScale = 131.0f;  // LSB/g, LSB/(deg/s)
uint32_t okCount = 0, errCount = 0;

bool rd(uint8_t reg, uint8_t* buf, uint8_t n) {
  Wire.beginTransmission(addr); Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(addr, n) != n) return false;
  for (uint8_t i = 0; i < n; i++) buf[i] = Wire.read();
  return true;
}
int rd1(uint8_t a, uint8_t reg) {
  Wire.beginTransmission(a); Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return -1;
  if (Wire.requestFrom(a, (uint8_t)1) != 1) return -1;
  return Wire.read();
}
void wr(uint8_t reg, uint8_t v) {
  for (int i = 0; i < 5; i++) {
    Wire.beginTransmission(addr); Wire.write(reg); Wire.write(v);
    int e = Wire.endTransmission();
    if (e == 0) return;
    Serial.printf("write 0x%02X err=%d\n", reg, e); delay(2);
  }
}

void scan() {
  Serial.print("scan:");
  int found = 0;
  for (uint8_t a = 1; a < 127; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) { Serial.printf(" 0x%02X", a); found++; }
  }
  Serial.println(found ? "" : " (none)  -> 配線/電源/CSピンを確認");
}

void identify() {
  for (uint8_t a : {0x68, 0x69}) {
    int b = rd1(a, 0x00), m = rd1(a, 0x75);
    if (b < 0 && m < 0) continue;
    Serial.printf("0x%02X: reg00=0x%02X WHO_AM_I(75)=0x%02X\n", a, b & 0xFF, m & 0xFF);
    if (b == 0xD1) { chip = BMI160; addr = a; Serial.println("chip: BMI160"); return; }
    if (b == 0x24) { chip = OTHER; addr = a; Serial.println("chip: BMI270（設定ファイルの書き込みが必要。このスケッチでは値は読まない）"); return; }
    const char* name = nullptr;
    switch (m) {
      case 0x68: name = "MPU6050（本物）"; break;
      case 0x72: case 0x98: name = "MPU6050 互換チップ"; break;
      case 0x70: name = "MPU6500"; break;
      case 0x71: case 0x73: name = "MPU9250/9255（MPU6500互換で読む）"; break;
      case 0x12: name = "ICM-20602"; break;
      case 0x11: name = "ICM-20600"; break;
      case 0xAC: name = "ICM-20690"; break;
    }
    if (name) { chip = MPU; addr = a; Serial.printf("chip: %s\n", name); return; }
    if (m == 0x67) { chip = ICM42670; addr = a; Serial.println("chip: ICM-42670-P"); return; }
    if (m == 0x47 || m == 0x42) {
      chip = OTHER; addr = a; Serial.println("chip: ICM-42xxx 系（レジスタ配置が違うので値は読まない）"); return;
    }
  }
  for (uint8_t a : {0x6A, 0x6B}) {
    int l = rd1(a, 0x0F), q = rd1(a, 0x00);
    if (l < 0 && q < 0) continue;
    Serial.printf("0x%02X: WHO_AM_I(0F)=0x%02X reg00=0x%02X\n", a, l & 0xFF, q & 0xFF);
    if (l == 0x69 || l == 0x6A || l == 0x6C || l == 0x6B) {
      chip = LSM6; addr = a;
      Serial.printf("chip: LSM6 系（0x%02X: 69=DS3 / 6A=DSL,DS3TR-C / 6C=DSO）\n", l); return;
    }
    if (q == 0x05) { chip = OTHER; addr = a; Serial.println("chip: QMI8658（値は読まない）"); return; }
  }
}

void setupChip() {
  if (chip == MPU) {
    wr(0x6B, 0x00); delay(100);      // スリープ解除
    wr(0x1B, 0x00); wr(0x1C, 0x00);  // ±250dps / ±2g
    aScale = 16384; gScale = 131;
  } else if (chip == ICM42670) {
    wr(0x02, 0x10); delay(10);       // ソフトリセット
    for (int i = 0; i < 5; i++) {
      wr(0x20, 0x69); wr(0x21, 0x69);  // ±250dps 100Hz / ±2g 100Hz
      wr(0x1F, 0x0F); delay(100);      // PWR_MGMT0: 加速度・ジャイロとも低ノイズモード
      int pm = rd1(addr, 0x1F), gc = rd1(addr, 0x20), ac = rd1(addr, 0x21);
      Serial.printf("ICM set try%d: PWR=0x%02X GYRO=0x%02X ACCEL=0x%02X\n", i, pm & 0xFF, gc & 0xFF, ac & 0xFF);
      if (pm == 0x0F && gc == 0x69 && ac == 0x69) break;
    }
    aScale = 16384; gScale = 131;
  } else if (chip == BMI160) {
    wr(0x7E, 0x11); delay(60);       // 加速度 ON
    wr(0x7E, 0x15); delay(100);      // ジャイロ ON
    wr(0x41, 0x03); wr(0x43, 0x03);  // ±2g / ±250dps
    aScale = 16384; gScale = 131.2f;
  } else if (chip == LSM6) {
    wr(0x12, 0x44);                  // BDU + アドレス自動加算
    wr(0x10, 0x40); wr(0x11, 0x40);  // 104Hz ±2g / 104Hz ±245dps
    delay(100);
    aScale = 16393; gScale = 114.3f;
  }
}

// 加速度[g]・ジャイロ[deg/s] を読む
bool readIMU(float a[3], float g[3]) {
  uint8_t b[14]; int16_t ra[3], rg[3];
  if (chip == MPU) {
    if (!rd(0x3B, b, 14)) return false;           // AX..AZ, TEMP, GX..GZ（ビッグエンディアン）
    for (int i = 0; i < 3; i++) { ra[i] = (b[i*2] << 8) | b[i*2+1]; rg[i] = (b[8+i*2] << 8) | b[9+i*2]; }
  } else if (chip == ICM42670) {
    if (!rd(0x0B, b, 12)) return false;           // AX..AZ, GX..GZ（ビッグエンディアン）
    for (int i = 0; i < 3; i++) { ra[i] = (b[i*2] << 8) | b[i*2+1]; rg[i] = (b[6+i*2] << 8) | b[7+i*2]; }
  } else if (chip == BMI160) {
    if (!rd(0x0C, b, 12)) return false;           // GX..GZ, AX..AZ（リトルエンディアン）
    for (int i = 0; i < 3; i++) { rg[i] = (b[i*2+1] << 8) | b[i*2]; ra[i] = (b[7+i*2] << 8) | b[6+i*2]; }
  } else if (chip == LSM6) {
    if (!rd(0x22, b, 12)) return false;           // GX..GZ, AX..AZ（リトルエンディアン）
    for (int i = 0; i < 3; i++) { rg[i] = (b[i*2+1] << 8) | b[i*2]; ra[i] = (b[7+i*2] << 8) | b[6+i*2]; }
  } else return false;
  for (int i = 0; i < 3; i++) { a[i] = ra[i] / aScale; g[i] = rg[i] / gScale; }
  return true;
}

// 静止判定用の集計
const int CAL_N = 300;  // 100Hz × 3秒
int calN = 0; bool judged = false;
double sumA = 0, sumA2 = 0, sumG[3] = {0}, sumG2[3] = {0};

void setup() {
  Serial.begin(115200);
  Serial.setTxTimeoutMs(0);
  delay(1500);
  Wire.begin(D4, D5);
  Wire.setClock(100000);
  Serial.println("\n=== IMUCheck ===");
  scan();
  identify();
  if (chip == NONE) Serial.println("result: NG  対応チップが見つからない（scan の結果を報告してください）");
  else if (chip == OTHER) Serial.println("result: 応答あり。値の確認は別スケッチが必要");
  else { setupChip(); Serial.println("台の上に置いて 3秒 動かさないでください..."); }
}

void loop() {
  if (chip == NONE || chip == OTHER) {  // 1秒ごとに再スキャン（配線を直しながら確認できる）
    delay(1000); scan(); identify();
    if (chip != NONE && chip != OTHER) { setupChip(); Serial.println("台の上に置いて 3秒 動かさないでください..."); }
    return;
  }
  static uint32_t last = 0, lastPrint = 0;
  if (millis() - last < 10) return;  // 100Hz
  last = millis();

  float a[3], g[3];
  if (!readIMU(a, g)) { errCount++; return; }
  okCount++;
  float am = sqrtf(a[0]*a[0] + a[1]*a[1] + a[2]*a[2]);

  if (!judged) {
    sumA += am; sumA2 += am * am;
    for (int i = 0; i < 3; i++) { sumG[i] += g[i]; sumG2[i] += g[i] * g[i]; }
    if (++calN >= CAL_N) {
      judged = true;
      double mA = sumA / CAL_N, sA = sqrt(fmax(0, sumA2 / CAL_N - mA * mA));
      double off[3], sd[3], maxOff = 0, maxSd = 0;
      for (int i = 0; i < 3; i++) {
        off[i] = sumG[i] / CAL_N; sd[i] = sqrt(fmax(0, sumG2[i] / CAL_N - off[i] * off[i]));
        maxOff = fmax(maxOff, fabs(off[i])); maxSd = fmax(maxSd, sd[i]);
      }
      bool okA = mA > 0.9 && mA < 1.1, okN = sA < 0.02, okG = maxOff < 10, okGN = maxSd < 0.5;
      Serial.println("---- 静止テスト結果 ----");
      Serial.printf("|a| 平均 %.3f g (0.9-1.1) %s / ブレ %.4f g (<0.02) %s\n", mA, okA ? "OK" : "NG", sA, okN ? "OK" : "NG");
      Serial.printf("gyro ゼロ点 %.2f %.2f %.2f dps (<10) %s / ブレ最大 %.3f dps (<0.5) %s\n",
                    off[0], off[1], off[2], okG ? "OK" : "NG", maxSd, okGN ? "OK" : "NG");
      Serial.printf("I2C 成功 %lu / 失敗 %lu\n", okCount, errCount);
      Serial.printf("result: %s\n", (okA && okN && okG && okGN && errCount == 0) ? "PASS" : "要確認（NG の項目を報告してください）");
      Serial.println("次は手で動かして、各軸が反応するか見てください");
      Serial.println("------------------------");
      Serial.flush(); delay(50);
    }
  }

  if (millis() - lastPrint >= 100) {  // 10Hz 表示
    lastPrint = millis();
    Serial.printf("a[g] %+6.2f %+6.2f %+6.2f |a|=%.2f  g[dps] %+7.1f %+7.1f %+7.1f  ok=%lu err=%lu\n",
                  a[0], a[1], a[2], am, g[0], g[1], g[2], okCount, errCount);
  }
}

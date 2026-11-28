// ButtonLedTest: 試作基板のボタンと LED の確認用（XIAO ESP32C3）
// 赤・緑の LED は同じトランジスタ（D1）で一緒に点くので、ボタンごとに光り方を変える。
//   引き金（D2）を押している間      → LED 点きっぱなし
//   キャリブレーション（D3）を押している間 → LED 速く点滅（0.1 秒ごと）
//   両方                              → 点きっぱなし（引き金を優先）
// シリアル（115200）に 0.2 秒ごとに状態を出す: BTN trig=1 calib=0 led=1
const int PIN_LED = D1, PIN_TRIG = D2, PIN_CALIB = D3;

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  digitalWrite(PIN_LED, LOW);
  pinMode(PIN_TRIG, INPUT_PULLUP);
  pinMode(PIN_CALIB, INPUT_PULLUP);
}

void loop() {
  bool trig = digitalRead(PIN_TRIG) == LOW;
  bool calib = digitalRead(PIN_CALIB) == LOW;
  bool led = trig || (calib && (millis() / 100) % 2);
  digitalWrite(PIN_LED, led ? HIGH : LOW);

  static unsigned long last = 0;
  if (millis() - last >= 200) {
    last = millis();
    Serial.printf("BTN trig=%d calib=%d led=%d\n", trig, calib, led);
  }
  delay(5);
}

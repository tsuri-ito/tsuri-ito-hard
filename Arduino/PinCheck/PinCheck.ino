// PinCheck - prints which pins are connected to GND (LOW)
// Pins 2-12, 14-19, A0-A15 use INPUT_PULLUP. (0,1 = USB, 13 = LED, 20/21 = I2C: skipped)
const uint8_t pins[] = {2,3,4,5,6,7,8,9,10,11,12,14,15,16,17,18,19,
  A0,A1,A2,A3,A4,A5,A6,A7,A8,A9,A10,A11,A12,A13,A14,A15};
const int N = sizeof(pins);

void setup() {
  Serial.begin(115200);
  for (int i = 0; i < N; i++) pinMode(pins[i], INPUT_PULLUP);
  Serial.println("PinCheck start. Touch a wire from GND to a pin.");
}

void loop() {
  Serial.print("LOW pins: ");
  bool any = false;
  for (int i = 0; i < N; i++) {
    if (digitalRead(pins[i]) == LOW) {
      if (pins[i] >= A0) { Serial.print('A'); Serial.print(pins[i] - A0); }
      else Serial.print(pins[i]);
      Serial.print(' ');
      any = true;
    }
  }
  if (!any) Serial.print("(none)");
  Serial.println();
  delay(300);
}

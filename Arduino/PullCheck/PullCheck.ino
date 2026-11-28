// PullCheck - which XIAO pins are wired to the GY-521 SDA/SCL?
// GY-521 has pull-up resistors on SDA/SCL, so a pin wired to them reads HIGH even with INPUT_PULLDOWN.
const int pins[] = {D0, D4, D5, D6, D7, D8, D9, D10};
const char* names[] = {"D0", "D4", "D5", "D6", "D7", "D8", "D9", "D10"};
void setup() {
  Serial.begin(115200);
  delay(1500);
  for (int i = 0; i < 8; i++) pinMode(pins[i], INPUT_PULLDOWN);
}
void loop() {
  Serial.print("HIGH (pulled up by GY-521?):");
  bool any = false;
  for (int i = 0; i < 8; i++) if (digitalRead(pins[i])) { Serial.printf(" %s", names[i]); any = true; }
  if (!any) Serial.print(" (none)");
  Serial.println();
  delay(500);
}

// D9 -> buzzer + ; buzzer - -> ground. Plays a rising scale, a note every 300 ms.
void setup() {}

void loop() {
  int notes[] = {262, 294, 330, 349, 392, 440, 494, 523};
  for (int i = 0; i < 8; i++) {
    tone(9, notes[i]);
    delay(300);
  }
  noTone(9);
  delay(1000);
}

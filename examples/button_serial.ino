// Button between D2 and ground. Click it while Run is on; T in the circuit view sends text to the chip.
const int PIN = 2;
bool last = HIGH;

void setup() {
  Serial.begin(9600);
  pinMode(PIN, INPUT_PULLUP);
  Serial.println("ready");
}

void loop() {
  bool now = digitalRead(PIN);
  if (now != last) {
    last = now;
    Serial.println(now == LOW ? "button down" : "button up");
    delay(20);
  }
}

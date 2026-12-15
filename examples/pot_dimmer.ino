// Pot: 5V - wiper to A0 - ground. D9 (PWM) -> 220 ohm -> LED. Drag the pot while Run is on.
void setup() {
  pinMode(9, OUTPUT);
}

void loop() {
  analogWrite(9, analogRead(A0) / 4);
  delay(10);
}

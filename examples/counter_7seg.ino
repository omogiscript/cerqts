// 74HC595 on D8 (data), D12 (clock), D9 (latch). Q0..Q6 drive segments a..g; the display counts 0 to 9.
const byte DIGIT[10] = {0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F};

void setup() {
  pinMode(8, OUTPUT);
  pinMode(12, OUTPUT);
  pinMode(9, OUTPUT);
}

void loop() {
  for (int n = 0; n < 10; n++) {
    digitalWrite(9, LOW);
    shiftOut(8, 12, MSBFIRST, DIGIT[n]);
    digitalWrite(9, HIGH);
    delay(700);
  }
}

// 8 WS2812 pixels on D6, written with port writes and nops (no library). Timing is tuned for the simulator,
// which reads a high pulse over about 9 cycles as a 1. Real strips need exact timing, so use a library there.
#define NOP asm volatile("nop")
#define NOP4 NOP; NOP; NOP; NOP

const uint8_t COLORS[8][3] = {   // red, green, blue
  {60, 0, 0}, {60, 25, 0}, {50, 50, 0}, {0, 60, 0}, {0, 50, 40}, {0, 0, 60}, {35, 0, 55}, {60, 0, 25}
};
uint8_t offset = 0;

static void sendByte(uint8_t b) {
  for (uint8_t i = 0; i < 8; i++) {
    if (b & 0x80) { PORTD |= 0x40; NOP4; NOP4; NOP4; PORTD &= ~0x40; NOP; NOP; }
    else          { PORTD |= 0x40; NOP; NOP; PORTD &= ~0x40; NOP4; NOP4; }
    b <<= 1;
  }
}

void setup() {
  pinMode(6, OUTPUT);
}

void loop() {
  noInterrupts();
  for (uint8_t i = 0; i < 8; i++) {
    const uint8_t *c = COLORS[(i + offset) & 7];
    sendByte(c[1]);   // the wire order is green, red, blue
    sendByte(c[0]);
    sendByte(c[2]);
  }
  interrupts();
  offset++;
  delay(300);
}

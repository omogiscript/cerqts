// New Year 2027 demo. Idle -> countdown 9..0 -> burst, tune and servo wave -> greeting. The button (re)starts it.
// D2..D8 -> 220R -> 7-segment g..a (common cathode). D9 servo. D10 buzzer. D11, D12, D13 -> the three WS2812 strips.
// A0 button to ground. A4 SDA, A5 SCL -> SSD1306 128x64 at 0x3C.
// No frame buffer: the OLED is written one page per loop pass, straight from flash. Nothing uses delay().
// Strips run near full brightness so they read well on screen. On real hardware dim HUES or give them their own 5 V supply.
// Strip timing is tuned for the cerqts simulator, like led_strip.ino. Use a WS2812 library on real strips.
#include <Servo.h>
#include <avr/pgmspace.h>

#define SERVO_PIN 9
#define BUZZ_PIN 10
#define BTN_PIN A0

// Declared up here because the Arduino build puts function prototypes above the first function.
struct Line { uint8_t page; uint8_t scale; const char *text; };

// ---------------- OLED: polled TWI, master transmit only ----------------
static void twWait() { while (!(TWCR & _BV(TWINT))) {} }
static void twSend(uint8_t b) { TWDR = b; TWCR = _BV(TWINT) | _BV(TWEN); twWait(); }
static void twBegin(uint8_t control) {
  TWCR = _BV(TWINT) | _BV(TWSTA) | _BV(TWEN); twWait();
  twSend(0x3C << 1);
  twSend(control);
}
static void twEnd() { TWCR = _BV(TWINT) | _BV(TWSTO) | _BV(TWEN); }
static void cmd(uint8_t c) { twBegin(0x00); twSend(c); twEnd(); }

// 5x7 glyphs, one byte per column, only the characters the messages use
const char GLYPHS[] PROGMEM = " 027AEHNOPRSTWYcfgimoprt";
const uint8_t FONT[][5] PROGMEM = {
  {0x00,0x00,0x00,0x00,0x00}, {0x3E,0x51,0x49,0x45,0x3E}, {0x42,0x61,0x51,0x49,0x46}, {0x01,0x71,0x09,0x05,0x03},
  {0x7E,0x11,0x11,0x11,0x7E}, {0x7F,0x49,0x49,0x49,0x41}, {0x7F,0x08,0x08,0x08,0x7F}, {0x7F,0x04,0x08,0x10,0x7F},
  {0x3E,0x41,0x41,0x41,0x3E}, {0x7F,0x09,0x09,0x09,0x06}, {0x7F,0x09,0x19,0x29,0x46}, {0x46,0x49,0x49,0x49,0x31},
  {0x01,0x01,0x7F,0x01,0x01}, {0x3F,0x40,0x38,0x40,0x3F}, {0x07,0x08,0x70,0x08,0x07}, {0x38,0x44,0x44,0x44,0x20},
  {0x08,0x7E,0x09,0x01,0x02}, {0x0C,0x52,0x52,0x52,0x3E}, {0x00,0x44,0x7D,0x40,0x00}, {0x7C,0x04,0x18,0x04,0x78},
  {0x38,0x44,0x44,0x44,0x38}, {0x7C,0x14,0x14,0x14,0x08}, {0x7C,0x08,0x04,0x04,0x08}, {0x04,0x3F,0x44,0x40,0x20}
};

const char T_PRESS[] PROGMEM = "PRESS";
const char T_START[] PROGMEM = "START";
const char T_HAPPY[] PROGMEM = "HAPPY";
const char T_NEWYEAR[] PROGMEM = "NEW YEAR";
const char T_YEAR[]  PROGMEM = "2027";
const char T_FROM[]  PROGMEM = "from OmogiScript";

enum Screen : uint8_t { SCR_BLANK, SCR_PRESS, SCR_GREETING };
uint8_t screen = SCR_BLANK;
uint8_t nextPage = 8;              // 8 = nothing left to draw

static void show(uint8_t s) { screen = s; nextPage = 0; }

static bool lineFor(uint8_t page, Line &l) {
  if (screen == SCR_PRESS) {
    if (page == 2 || page == 3) { l = {2, 2, T_PRESS}; return true; }
    if (page == 4 || page == 5) { l = {4, 2, T_START}; return true; }
  }
  if (screen == SCR_GREETING) {
    if (page <= 1) { l = {0, 2, T_HAPPY}; return true; }
    if (page <= 3) { l = {2, 2, T_NEWYEAR}; return true; }
    if (page <= 5) { l = {4, 2, T_YEAR}; return true; }
    if (page == 7) { l = {7, 1, T_FROM}; return true; }
  }
  return false;
}

// one column of a glyph, doubled vertically when scale is 2
static uint8_t columnBits(char ch, uint8_t col, uint8_t scale, uint8_t half) {
  if (col >= 5) return 0;
  uint8_t g = 0;
  while (pgm_read_byte(&GLYPHS[g]) && pgm_read_byte(&GLYPHS[g]) != ch) g++;
  uint8_t bits = pgm_read_byte(&FONT[g][col]);
  if (scale == 1) return bits;
  uint8_t out = 0;
  for (uint8_t i = 0; i < 4; i++)
    if (bits & (1 << (i + half * 4))) out |= 3 << (i * 2);
  return out;
}

static void drawPage(uint8_t page) {
  Line l;
  bool has = lineFor(page, l);
  uint8_t len = has ? strlen_P(l.text) : 0;
  uint8_t width = has ? len * 6 * l.scale : 0;
  uint8_t left = (128 - width) / 2;
  cmd(0x21); cmd(0); cmd(127);
  cmd(0x22); cmd(page); cmd(page);
  twBegin(0x40);
  for (uint8_t x = 0; x < 128; x++) {
    uint8_t b = 0;
    if (has && x >= left && x < left + width) {
      uint8_t at = (x - left) / l.scale;
      b = columnBits(pgm_read_byte(&l.text[at / 6]), at % 6, l.scale, page - l.page);
    }
    twSend(b);
  }
  twEnd();
}

// ---------------- 7-segment ----------------
// bit 0 = segment a ... bit 6 = segment g
const uint8_t DIGITS[10] PROGMEM = {0x3F,0x06,0x5B,0x4F,0x66,0x6D,0x7D,0x07,0x7F,0x6F};

static void segments(uint8_t mask) {
  for (uint8_t s = 0; s < 7; s++) digitalWrite(8 - s, (mask >> s) & 1);   // a = D8 ... g = D2
}

// ---------------- strips ----------------
#define NOP asm volatile("nop")
#define NOP4 NOP; NOP; NOP; NOP
#define SEND_BIT(mask, one) \
  if (one) { PORTB |= (mask); NOP4; NOP4; NOP4; PORTB &= ~(mask); NOP; NOP; } \
  else     { PORTB |= (mask); NOP; NOP; PORTB &= ~(mask); NOP4; NOP4; }

static inline void sendByte(uint8_t pin, uint8_t b) {
  for (uint8_t i = 0; i < 8; i++) {
    bool one = b & 0x80;
    if (pin == 0)      { SEND_BIT(_BV(3), one); }   // D11
    else if (pin == 1) { SEND_BIT(_BV(4), one); }   // D12
    else               { SEND_BIT(_BV(5), one); }   // D13
    b <<= 1;
  }
}

const uint8_t HUES[6][3] PROGMEM = { {255,0,0}, {255,110,0}, {230,230,0}, {0,255,0}, {0,120,255}, {200,0,255} };
uint8_t px[3][8][3];               // 72 bytes: strip, pixel, r g b

static void sendStrips() {
  for (uint8_t s = 0; s < 3; s++) {
    noInterrupts();                // about 250 us per strip
    for (uint8_t i = 0; i < 8; i++) {
      sendByte(s, px[s][i][1]);    // wire order is green, red, blue
      sendByte(s, px[s][i][0]);
      sendByte(s, px[s][i][2]);
    }
    interrupts();
  }
}

// distance from the centre of the 8 x 3 block: 0 (middle of the middle strip) .. 4 (outer corners)
static uint8_t ring(uint8_t s, uint8_t i) {
  uint8_t across = i < 4 ? 3 - i : i - 4;
  return across + (s == 1 ? 0 : 1);
}

static void paint(uint16_t frame, bool burst) {
  for (uint8_t s = 0; s < 3; s++) {
    for (uint8_t i = 0; i < 8; i++) {
      uint8_t r = ring(s, i);
      uint8_t hue = (uint8_t)(r + 36 - (frame % 6)) % 6;       // colours move outwards
      bool lit = !burst || ((frame + 6 - r) % 6) < 3;          // wave fronts leave the centre
      if (burst && frame < 6 && r > frame) lit = false;        // the first wave grows from the middle
      for (uint8_t c = 0; c < 3; c++) {
        uint8_t v = lit ? pgm_read_byte(&HUES[hue][c]) : 0;
        px[s][i][c] = burst ? v : v / 2;
      }
    }
  }
}

static void clearStrips() { memset(px, 0, sizeof(px)); sendStrips(); }

// ---------------- sound ----------------
const uint16_t TUNE[] PROGMEM = {523, 659, 784, 1047, 784, 1047, 1319, 1047, 1175, 1319, 1568};
const uint16_t LENGTHS[] PROGMEM = {150, 150, 150, 300, 150, 150, 300, 150, 150, 150, 600};
const uint8_t NOTES = sizeof(TUNE) / sizeof(TUNE[0]);

// ---------------- sequence ----------------
enum State : uint8_t { IDLE, COUNTDOWN, BURST, GREETING };
uint8_t state = IDLE;
uint32_t stateAt, frameAt, noteAt, servoAt, btnAt;
uint16_t frame;
uint8_t note, digit;
bool btnStable = HIGH, btnLast = HIGH, waveHigh;
Servo arm;

static void startCountdown(uint32_t now) {
  state = COUNTDOWN; stateAt = now; digit = 9;
  noTone(BUZZ_PIN);
  arm.writeMicroseconds(1500);
  clearStrips();
  show(SCR_BLANK);
  segments(pgm_read_byte(&DIGITS[9]));
  tone(BUZZ_PIN, 880, 150);
}

void setup() {
  for (uint8_t p = 2; p <= 8; p++) pinMode(p, OUTPUT);
  pinMode(11, OUTPUT); pinMode(12, OUTPUT); pinMode(13, OUTPUT);
  pinMode(BUZZ_PIN, OUTPUT);
  pinMode(BTN_PIN, INPUT_PULLUP);
  arm.attach(SERVO_PIN);
  arm.writeMicroseconds(1500);

  PORTC |= _BV(4) | _BV(5);        // pull-ups on SDA and SCL
  TWSR = 0;
  TWBR = 12;                       // 400 kHz at 16 MHz
  cmd(0xAE);
  cmd(0x20); cmd(0x00);            // horizontal addressing
  cmd(0x8D); cmd(0x14);            // charge pump on
  cmd(0xA1); cmd(0xC8);            // the usual module orientation
  cmd(0xAF);
  show(SCR_PRESS);
  clearStrips();
}

void loop() {
  uint32_t now = millis();

  bool raw = digitalRead(BTN_PIN);
  if (raw != btnLast) { btnLast = raw; btnAt = now; }
  if (raw != btnStable && now - btnAt >= 20) {
    btnStable = raw;
    if (raw == LOW) startCountdown(now);
  }

  if (nextPage < 8) drawPage(nextPage++);

  if (state == COUNTDOWN) {
    uint8_t secs = (now - stateAt) / 1000;
    if (secs >= 10) {
      state = BURST; stateAt = now; frame = 0; frameAt = now - 80;
      note = 0; noteAt = now; servoAt = now - 400; waveHigh = false;
      segments(0);
    } else if (9 - secs != digit) {
      digit = 9 - secs;
      segments(pgm_read_byte(&DIGITS[digit]));
      tone(BUZZ_PIN, digit ? 880 : 1320, 150);
    }
  }

  if (state == BURST) {
    if (note <= NOTES && (int32_t)(now - noteAt) >= 0) {
      if (note < NOTES) {
        uint16_t len = pgm_read_word(&LENGTHS[note]);
        tone(BUZZ_PIN, pgm_read_word(&TUNE[note]), len - 20);
        noteAt = now + len;
      }
      note++;
    }
    if (now - servoAt >= 400) { servoAt = now; waveHigh = !waveHigh; arm.writeMicroseconds(waveHigh ? 1830 : 1170); }
    if (now - frameAt >= 80) { frameAt = now; paint(frame++, true); sendStrips(); }
    if (now - stateAt >= 5000) {
      state = GREETING;
      noTone(BUZZ_PIN);
      arm.writeMicroseconds(1500);
      show(SCR_GREETING);
    }
  }

  if (state == GREETING && now - frameAt >= 250) { frameAt = now; paint(frame++, false); sendStrips(); }
}

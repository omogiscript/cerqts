// SSD1306 128x64 at address 0x3C on A4 (SDA) and A5 (SCL), written with raw Wire commands, no library.
#include <Wire.h>

static void cmd(uint8_t c) {
  Wire.beginTransmission(0x3C);
  Wire.write(0x00);
  Wire.write(c);
  Wire.endTransmission();
}

void setup() {
  Wire.begin();
  cmd(0xAE);                       // display off
  cmd(0x20); cmd(0x00);            // horizontal addressing
  cmd(0x8D); cmd(0x14);            // charge pump on
  cmd(0x21); cmd(0); cmd(127);     // columns 0..127
  cmd(0x22); cmd(0); cmd(7);       // pages 0..7
  for (uint8_t page = 0; page < 8; page++) {
    for (uint8_t col = 0; col < 128; col += 16) {
      Wire.beginTransmission(0x3C);
      Wire.write(0x40);
      for (uint8_t i = 0; i < 16; i++) {
        Wire.write((((col + i) / 8 + page) & 1) ? 0xFF : 0x00);   // 8x8 checkerboard
      }
      Wire.endTransmission();
    }
  }
  cmd(0xAF);                       // display on
}

void loop() {}

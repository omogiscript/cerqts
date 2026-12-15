// Servo signal on D9, power from 5V and ground. Sweeps 0 to 180 degrees.
#include <Servo.h>

Servo arm;

void setup() {
  arm.attach(9);
}

void loop() {
  for (int a = 0; a <= 180; a += 5) { arm.write(a); delay(30); }
  for (int a = 180; a >= 0; a -= 5) { arm.write(a); delay(30); }
}

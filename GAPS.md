# GAPS

## Engine
- Weld and slider joints: added to yaphe-engine (createWeld, createPrismatic), not compiled or run. A slider has no servo mode.
- yaphe-engine bodies are boxes or circles only: drawn outlines cannot be a body yet.

## Standard library
- (none logged yet)

## Compiler
- (none logged yet)

## Limits and notes
- See-through chips. Chips nested inside show as solid. A board shows real body sizes, but pin positions are the schematic ones squeezed onto the body, not real footprints. Projects saved with a see-through chip do not load that part in older builds.
- Looking inside a chip. The view is read-only, draws wires without bus grouping, and shows 7-segment and other animated analog parts as plain boxes.
- The inspector panel. It shows top-level parts only.
- Chip face displays, and pause / step.
- Chip shape editor (`face.oms`, hooks in board/chips/app). Text in a chip drawing does not scale or rotate with the view.
- No fixed limit on chips, parts, depth, blocks, nets or solver elements (4096 pins per chip, about 500,000 parts from the pin naming). The solver matrix is dense, so large analog circuits are slow. Memory/block parts: (RAM 256 and ROM 32K load `projects/<name>.bin`); blocks and screens inside a chip simulate but are not drawn, 64 gate/analog crossings, four AVR chips per circuit (devices and serial work with the first only). Logic advances with Run in 1 ms slices; at most 64 clock edges per slice. LEDs, scope and probe do not work on parts or wires inside a chip.
- A chip is found by its file name, so renaming `chips/x.chip` breaks projects that use it. Editing a chip means editing the project it was made from and pressing Make chip again.

- `sketch.oms`, `editor.oms` and the Code view in `app.oms`. They use `standard/1/Process.oms` (`spawn`, `Child.waitMs`, `getEnv`), character literals such as '\\n', and a 32 KB array local.

## Examples
- `examples/` holds seven circuits with their sketches (blink, button_serial, pot_dimmer, servo_sweep, counter_7seg, led_strip, oled_checker). The home screen copies one into `projects/`; nothing is compiled for you, so open it, press Code, Build, then Run. Parts are placed by hand-written coordinates, so expect to nudge them.
- `servo_sweep` needs the Servo library (a separate download; the installer now runs `arduino-cli lib install Servo`, older installs need it run by hand) and `oled_checker` needs Wire (part of the AVR core). Whether cpu.oms runs their interrupt-driven code is untested (GAPS above: TWI is incomplete). `led_strip` is tuned to the simulator, not to a real strip.

- Safe save, autosave and crash recovery (board.oms `writeFile`/`save`/`dirty`, app.oms `autosave`/`recoverPath`).

- Zoom: the board's lowest zoom follows the size of the circuit (a fortieth of the fit, 0.0002 at the least), up to 40; inside a chip 0.02 to 4. Zoomed out, parts become dots and wires are left out. (Earlier: Zoom 0.02 to 40 (inside a chip 0.02 to 4), a per-frame budget for wire routing (6 ms; stale routes are kept while they are refreshed), and level of detail when zoomed out. Gate symbols instead of names are not done.)

- UI restyle, the custom title bar (`App.chrome`: window buttons, drag, edge resize, `setDecorated(false)`), fitted buttons and the board grid.

## Sketch build
- `host.oms` finds the OS at run time (OS variable = Windows, /system/bin/sh = Android, else Linux/macOS). It needs `Process.oms` to work on the target: the Linux and Android overlays are in the engine repo, not applied here.
- arduino-cli is looked up in `tools/<windows|posix>/`, then `OMNISIM_ARDUINO_CLI`, then PATH. If none is found the Build button becomes "Install Arduino tools", which downloads it from downloads.arduino.cc (needs internet) and installs the AVR core into Arduino's default per-user folder. The download addresses were not checked. Nothing is bundled.
- Android cannot build: Build is replaced by a note. Edit the sketch, compile elsewhere, copy the .hex into `projects/<name>.hex`.
- macOS is treated like Linux and was never considered further; `tools/posix` serves both.
- Deleting a project leaves its sketch folder; a new project with the same name picks it up.
- A failed build keeps the previous `projects/<name>.hex`, so Run uses the old program.
- The editor has no mouse cursor placement, selection, clipboard, undo or highlighting. ASCII typing only.

- Pin table and clock (plan step 1). `model.oms` now derives `unoPort/unoBit/unoAnalog` from the real ATmega328P DIP table (`chipPort/chipBit/chipAnalog`, `digitalChipPin`, `unoChipPin`); the results were checked against the old hand-written mapping for all 23 slots outside the engine. `M.ATMEGA` (kind 13, 28 slots = DIP pin - 1) exists as data only: no UI button, no drawing, no netlist or rig handling yet. `Rig.clockHz` replaces `SLICE_CYCLES`, and `Meter.clock` replaces the 16 MHz constants in `hertz`, `angle` and `active` (default 16 MHz, so `s2.oms`, `demo.oms` and `rc.oms` behave as before; `rc.oms` and `demo.oms` still run 16000-cycle slices). New test `tests/avr_instr/pins_test.oms`, added to `run_all.ps1`.
- `netlist_test.oms` and `rig_test.oms` indexed pins with `part * 16` while `M.SLOTS` is 32; changed to `M.SLOTS`.

- Bare chip and plain parts (plan steps 2 and 3). `rig.oms` now runs "the chip" = the first `M.ATMEGA` part in the project (`Rig.chip`, `chipKind`); the per-slot arrays are still shared, so only one chip runs. A bare ATmega runs only while VCC (DIP 7) and GND (DIP 8) are on separate nets with 4 V or more across them and RESET (DIP 1) is above 60% of that voltage (an unwired RESET counts as high). Losing power or pulling RESET low stops the chip and floats its pins; coming back calls `cpu.reset()` (flash is kept) and starts from address 0. Chip clock: `M.XTAL` wired across XTAL1/XTAL2 (DIP 9, 10) sets it from its value, otherwise 8 MHz (`Rig.updateClock`).
- Bare chip limits: the Norton output sources reference global ground, not the chip's own GND pin; AVCC (DIP 20) and the second GND (DIP 22) are not checked; RESET and PB6/PB7 are not usable as GPIO; the chip's own pull-up on RESET is not a solver element. The first slice after power-up is not run (power is read from the solve that follows it). Any wiring change rebuilds the circuit, which power-cycles a bare chip.
- Power: regulators draw from IN with dropout and current limit; nothing overheats or burns out. Not modelled: USB data and 500 mA fuse trip (USB only limits current), reverse current through a regulator, ATmega supply current, the board's capacitors. `M.XTAL` has no solver element. Lower palette buttons may be off screen in a short window.

## Simulator (not a language gap)
- Chip and circuit run in 1 ms slices. A PWM pin is its duty over the slice, not its edges, so a fast PWM into an RC filter is averaged, and a PWM LED's current is the average of 1 ms solves.
- LEDs, the scope and the ADC only work while Run is on.
- Chip pin model: outputs 25 ohm, input pull-up 30 kohm, digital input threshold 2.5 V. A0 and A1 read a voltage and draw no current. The ADC reference is whatever cpu.oms uses (not rechecked).
- Rebuilding the circuit (any wire or part kind change) empties the capacitors.
- D0/D1 as serial lines are not driven onto the circuit (not checked).
- Devices (servo, buzzer, LED strip, 74HC595, OLED) take their signal from whatever drives the pin: a pin of any AVR chip, a gate / flip-flop / block output (a logic net) or an output of a 74HC595 (Q0..Q7, QH'). They find it on the pin's own net, then across series resistors (up to 7, never through ground). A transistor is not followed (there is no transistor part yet).
- Logic and 74HC595 edges are stamped in ns of simulated time; a logic clock edge is placed inside its 1 ms slice from the clock's own phase. Two clocks in one slice are not ordered against each other. A ring of 74HC595s whose outputs feed their own clocks stops after 64 levels.
- Level check: when a device pin reaches an AVR pin through series resistors, the solver voltage at the pin (with the chip pin's duty known, the network is linear) tells whether the pin really reaches a logic level (above half the chip's supply when high, below it when low). If not, that input is ignored: a pull-down or divider can block a signal. The estimate waits for a slice in which the source pin was an output and moved; until then the input is let through. Not checked: gate or 74HC595 sources behind a resistor, and the OLED (its pull-ups are not looked at).
- OLED works only with SDA on PC4 and SCL on PC5 of one AVR chip (any chip, also through series resistors), address 0x3C, horizontal addressing. Strip is 8 WS2812 pixels with no DOUT; its bit timing follows the clock of what drives DIN (an AVR chip's, or 1 GHz for a gate).
- 74HC595: SER, SRCLK, RCLK and MR follow their source's edges (so chains work: QH' into the next SER, all registers shift together). OE (pin 13, low = on) and MR (pin 14, low = clear) are new, and QH' (pin 15) too: an unwired OE counts as enabled, an unwired MR as not clearing. OE is read once per 1 ms slice as a voltage: high = outputs off, in between = outputs dimmed like a PWM duty. MR from an AVR pin counts as low unless the chip drives it high (a floating or INPUT_PULLUP pin clears the register). MR on a plain level (no chip or gate behind it) clears when its voltage is below 0.8 V, so a wired but floating MR clears too. QH' is a solver output, so it reflects the last shift of the slice. MR clears only the shift register, not the latch.
- The strip and the display draw no current.
- The buzzer plays a generated square wave (`buzzer.oms`) at the measured frequency, 20 Hz to 20 kHz, while it has voltage across it. It needs `Tone` in `standard/1/Audio.oms` and the extra `ma_waveform_*` / `ma_sound_init_from_data_source` / `ma_sound_set_pitch` externs in `standard/1/c/miniaudio.oms`; whether `miniaudio.dll` exports those symbols is unchecked (send `dependencies/miniaudio/miniaudio_dll.c`). The engine is never freed (process exit), and `Meter.hertz` still assumes 16 MHz.
- Pot is fixed at 10 kohm, resistor and capacitor values step in E12 with the arrow keys; Enter on a selected resistor or capacitor types a value.
- A button is a plain switch. A mouse press only reaches it while Run is on.
- HEX loading: Run uses `projects/<name>.hex` if it exists, else the built-in demo. There is no file picker.
- Missing in cpu.oms: TWI, SPI, watchdog, EEPROM, input capture, ADC auto-trigger, RX overrun, sleep.
- USART timing assumes 8N1.
- Serial: T sends one typed line plus a newline (ASCII only); sent text is not echoed in the monitor.
- The solver still has the fixed limits (160 elements, 48 unknowns); the editor allows 40 nets and 128 parts and warns past them.

- Chips made before the single-transform face (no "placed" in the .chip face) cannot be seen through; press Make chip again.
- Safety: sketch / .asm text is not autosaved; an OS-level window close saves without asking; loops already in a saved file are not detected (the guard checks at placing, pasting and Make chip).
- Console: the corner marks are rubbed out where the player runs over them (the erase draws shade 0; there is no conditional or compare to restore them). Not yet run in the app; checked only on console-tools/sim.py.
- Console2 and console3: the inside is laid out to fit the face (cerqts-compact patch); not yet looked at in the app. Square wires through the tight 80 x 60 gate grids may need a wider pitch if they bunch up.
- Console2 and console3: not yet run in the app after the second patch; checked only on console-tools/sim.py (it orders the gates once and runs a settle as one Python function, handles 16 / 32-bit blocks and the mux, and gives the same pictures as the old model on `console`). The chips need a clock of about 3000 Hz for 24 frames a second; if the app runs them slowly, lower the clock. A program has at most 8192 instructions, a jump can only reach 0 to 255 (the argument byte), a hit is the 3x3 boxes touching (a corner can count with no pixel overlap), and the ROM is 8 bits wide so an instruction is four ROMs reading the same .bin. A project copied from the first console2 patch has an old .bin that does not fit the new chip: delete it and copy console2 from the home screen again. `console-tools/stress.py` is from the one-dot console and does not describe the diamond.

## Robot car
- The Robot car part (kind 46) is a temporary built-in stand-in. The intended design is a composite chip (chips/robot_car.chip) built from basic physical parts (motor + wheel, chassis, encoder, range sensor, motor driver) that all share one physics world. Not started.
- Exposed physical fields (step 2, not compiled): a Wheel's fields can be offered to its chip with typed names; a placed chip's copy holds its own values (by position in the chip's exposed list, so changing what a chip exposes shifts values on copies already placed). Nothing reads them yet. At most 16 per chip.
- Wheel part (kind 47) and the Inspector's Props tab: first step, compiled. The wheel has no behaviour; its six fields (mass, offset x / y, radius, grip, drive) are saved as an 11th element of the part's array, so a project that changes one does not load in older builds.
- Physics design agreed, rest not built: world tabs (a sub-project kind that holds shapes and placed chips, run on its own), physical fields on parts with exposed fields on chips, a Properties tab, and independent circuits per placed chip (today the rig runs one AVR chip's state, devices read the first chip only, four AVR chips at most). See CERQUTS_HANDOFF.txt section 8.
- Needs the yaphe-engine package (`os pkg add yaphe --path ...`). Robot arena is fixed (1.6 x 1.0 m, one obstacle). Motors draw no current from VM; VM only has to be above 4 V. No range sensor yet. Encoder levels change at slice ends (1 ms). The robot resets only when the circuit is rebuilt.

- Wheels (not compiled): one fixed-size body and arena, max speed fixed at 0.5 m/s, exposed wheel values are ignored.

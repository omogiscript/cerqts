# GAPS

## Engine
- (none logged yet)

## Standard library
- (none logged yet)

## Compiler
- (none logged yet)

## Unverified code (nothing below has been compiled or run)
- `model.oms`, `netlist.oms`, `rig.oms`, the new `board.oms`, the `session.oms` serial history and `tests/avr_instr/netlist_test.oms` / `rig_test.oms` were written without an engine. Expect compile errors; send the first one and fix in small steps.
- APIs used that no file in this repo proves: `Fs.exists`, `Win.keyPressed(264/265)`, `Pen2D.circle`, `Io.snprintf` with `double` arguments, `L.List<M.Part>*` as a parameter type (module-qualified type argument through a pointer).
- cpu.oms changes and periph_test.oms have not been compiled or run (unchanged from before).

## Simulator (not a language gap)
- Chip and circuit run in 1 ms slices. A PWM pin is its duty over the slice, not its edges, so a fast PWM into an RC filter is averaged, and a PWM LED's current is the average of 1 ms solves.
- LEDs, the scope and the ADC only work while Run is on; with the chip stopped the Uno 5V rail is not simulated.
- Chip pin model: outputs 25 ohm, 5V rail 1 ohm, input pull-up 30 kohm, digital input threshold 2.5 V. A0 and A1 read a voltage and draw no current. The ADC reference is whatever cpu.oms uses (not rechecked).
- Rebuilding the circuit (any wire or part kind change) empties the capacitors.
- Only Uno pins D13, D12, D9, D8, D2, A0, A1, GND and 5V exist. D3-D7, D10, D11, A2-A5, 3V3 and VIN are not on the part yet.
- Pot is fixed at 10 kohm, resistor and capacitor values step in E12 with the arrow keys; there is no text entry for a value yet.
- A button is a plain switch. A mouse press only reaches it while Run is on.
- HEX loading: Run uses `projects/<name>.hex` if it exists, else the built-in demo. There is no file picker and no in-app compile (milestone 4).
- Missing in cpu.oms: TWI, SPI, watchdog, EEPROM, input capture, ADC auto-trigger, RX overrun, sleep.
- USART timing assumes 8N1.
- Serial monitor is read-only (no sending text to the chip).
- The solver still has the fixed limits (160 elements, 48 unknowns); the editor allows 40 nets and 128 parts and warns past them.

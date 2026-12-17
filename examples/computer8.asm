; computer8's instruction set, then its program. Edit, save, then Stop and Run.
; Byte 1 of each instruction is the opcode (stored from 256), byte 2 the argument (from 0).
.lanes 256 0

.op ADD  00000000 nnnnnnnn
.op LOAD 00000001 nnnnnnnn
.op JUMP 00000010 nnnnnnnn
.op OUT  00000100 00000000
.op PLOT 00001000 00000000

        LOAD 0
loop:   PLOT
        OUT
        ADD 4
        JUMP loop

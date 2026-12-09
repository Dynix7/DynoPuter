from ttboard.demoboard import DemoBoard
from ttboard.mode import RPMode

tt = DemoBoard.get()
tt.mode = RPMode.ASIC_RP_CONTROL
tt.clock_project_stop()

# 6-bit opcodes from defines.vh
OP_NOP = 0x00
OP_HALT = 0x01
OP_ADD = 0x02
OP_SUB = 0x03
OP_ADDI = 0x04
OP_LI = 0x11
OP_LUI = 0x12
OP_LW = 0x13
OP_SW = 0x14
OP_OUT = 0x26


def enc_r(op, ra=0, rb=0, rc=0):
    return ((op & 0x3F) << 26) | ((ra & 0x1F) << 21) | ((rb & 0x1F) << 16) | ((rc & 0x1F) << 11)


def enc_i(op, ra=0, rb=0, imm16=0):
    return ((op & 0x3F) << 26) | ((ra & 0x1F) << 21) | ((rb & 0x1F) << 16) | (imm16 & 0xFFFF)


def to_spi_bytes(start_addr, words):
    data = [start_addr & 0xFF] # start 0x00
    for w in words:
        data.extend([
            (w >> 24) & 0xFF,
            (w >> 16) & 0xFF,
            (w >> 8) & 0xFF,
            w & 0xFF,
        ])
    return data


def clock_cycles(n):
    for _ in range(n):
        tt.clock_project_once()


def spi_write(data_bytes):
    # ui_in[0] = CS (active low), ui_in[1] = SCK, ui_in[2] = MOSI
    base_ui = int(tt.ui_in) & ~0x07

    tt.ui_in = base_ui & ~0x01 # low CS
    clock_cycles(2)

    for byte in data_bytes:
        for bit in range(7, -1, -1):
            mosi = (byte >> bit) & 1
            ui = (base_ui & ~0x07) | (mosi << 2)

            tt.ui_in = ui
            clock_cycles(2)

            tt.ui_in = ui | 0x02 # SCK high
            clock_cycles(4)

            tt.ui_in = ui & ~0x02 # SCK low
            clock_cycles(2)

    clock_cycles(2)
    tt.ui_in = (int(tt.ui_in) & ~0x07) | 0x01


def test_project():
    print("Start")

    print("Reset")
    tt.uio_in = 0
    tt.ui_in = 0b00001001
    tt.reset_project(True)
    clock_cycles(5)
    tt.reset_project(False)
    clock_cycles(5)

    program = to_spi_bytes(0x00, [
        enc_i(OP_LI, ra=1, imm16=20), # LI R1, 20
        enc_i(OP_LI, ra=2, imm16=30), # LI R2, 30
        enc_r(OP_ADD, ra=3, rb=1, rc=2), # ADD R3, R1, R2
        enc_r(OP_OUT, rb=3), # OUT R3
        enc_r(OP_HALT), # HALT
    ])

    print("Test project behavior")
    print("programming cpu over spi")
    spi_write(program)
    print("enabled:", tt.shuttle.enabled)
    print("ui_in after spi_write:", bin(int(tt.ui_in)))

    clock_cycles(40)

    uo = int(tt.uo_out)
    uio = int(tt.uio_out)

    print("CPU Output Data:", uo, "uio:", bin(uio))
    assert uo == 50, "expect:50, got {}".format(uo)
    assert (uio & 0x01) == 1, "no halt :("

    print("test good good good sahur")


def test_new_isa():
    print("Start")

    print("Reset")
    tt.uio_in = 0
    tt.ui_in = 0b00001001
    tt.reset_project(True)
    clock_cycles(5)
    tt.reset_project(False)
    clock_cycles(5)

    program = to_spi_bytes(0x00, [
        enc_i(OP_LI, ra=1, imm16=10), # LI R1, 10
        enc_i(OP_ADDI, ra=2, rb=1, imm16=15), # ADDI R2, R1, 15
        enc_i(OP_SW, ra=2, rb=0, imm16=0x0080), # SW R2, R0, 0x80
        enc_i(OP_LW, ra=3, rb=0, imm16=0x0080), # LW R3, R0, 0x80
        enc_i(OP_LI, ra=4, imm16=0x0081), # LI R4, 0x81
        enc_i(OP_SW, ra=3, rb=4, imm16=0), # SW R3, R4, 0
        enc_i(OP_LW, ra=5, rb=4, imm16=0), # LW R5, R4, 0
        enc_r(OP_ADD, ra=6, rb=2, rc=5), # ADD R6, R2, R5
        enc_r(OP_OUT, rb=6), # OUT R6
        enc_r(OP_HALT), # HALT
    ])

    print("Test project behavior")
    print("programming cpu over spi")
    spi_write(program)

    clock_cycles(80)

    uo = int(tt.uo_out)
    uio = int(tt.uio_out)

    print("CPU Output Data:", uo)
    assert uo == 50, "expect:50, got {}".format(uo)
    assert (uio & 0x01) == 1, "no halt :("

    print("test good good good sahur")


test_project()
test_new_isa()
from ttboard.demoboard import DemoBoard

tt = DemoBoard.get()
tt.clock_project_stop()


def clock_cycles(n):
    for _ in range(n):
        tt.clock_project_once()


def spi_write(data_bytes):
    # ui_in[0] = CS (active low), ui_in[1] = SCK, ui_in[2] = MOSI
    base_ui = int(tt.ui_in) & ~0x07  

    tt.ui_in = base_ui & ~0x01  # low CS
    clock_cycles(2)

    for byte in data_bytes:
        for bit in range(7, -1, -1):
            mosi = (byte >> bit) & 1
            ui = (base_ui & ~0x07) | (mosi << 2)  

            tt.ui_in = ui
            clock_cycles(2)

            tt.ui_in = ui | 0x02  # SCK high
            clock_cycles(4)

            tt.ui_in = ui & ~0x02  # SCK low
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

    program = [
        0x00,        # start 0x00
        0x61, 0x14,  # LI  R1, 20
        0x62, 0x1E,  # LI  R2, 30
        0x13, 0x12,  # ADD R3, R1, R2
        0xF6, 0x30,  # OUT R3
        0xE0, 0x00,  # HALT
    ]

    print("Test project behavior")
    print("programming cpu over spi")
    spi_write(program)

    clock_cycles(40)

    uo = int(tt.uo_out)
    uio = int(tt.uio_out)

    print("CPU Output Data:", uo)
    assert uo == 50, "expect:50, got {}".format(uo)
    assert (uio & 0x01) == 1, "no halt :("

    print("test good good good sahur")


test_project()
# SPDX-FileCopyrightText: © 2024 Tiny Tapeout
# SPDX-License-Identifier: Apache-2.0

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles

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
    data = [start_addr & 0xFF] #start 0x00
    for w in words:
        data.extend([
            (w >> 24) & 0xFF,
            (w >> 16) & 0xFF,
            (w >> 8) & 0xFF,
            w & 0xFF,
        ])
    return data


async def spi_write(dut, data_bytes):
    dut.ui_in[0].value = 0 #low cs
    await ClockCycles(dut.clk, 2)
    for byte in data_bytes:
        for bit in range(7, -1, -1):
            dut.ui_in[2].value = (byte >> bit) & 1 #Mosi

            await ClockCycles(dut.clk, 2)
            dut.ui_in[1].value = 1 #clock high

            await ClockCycles(dut.clk, 4)
            dut.ui_in[1].value = 0 #clock low

            await ClockCycles(dut.clk, 2)
    await ClockCycles(dut.clk, 2)
    dut.ui_in[0].value = 1 #cs high


@cocotb.test()
async def test_project(dut):
    dut._log.info("Start")

    # Set the clock period to 40ns
    clock = Clock(dut.clk, 50, units="ns")
    cocotb.start_soon(clock.start())

    # Reset
    dut._log.info("Reset")
    dut.ena.value = 1
    dut.rst_n.value = 0
    dut.uio_in.value = 0
    dut.ui_in.value = 0b00001001

    await ClockCycles(dut.clk, 5)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 5)

    program = to_spi_bytes(0x00, [
        enc_i(OP_LI, ra=1, imm16=20), #LI R1, 20
        enc_i(OP_LI, ra=2, imm16=30), #LI R2, 30
        enc_r(OP_ADD, ra=3, rb=1, rc=2), #ADD R3, R1, R2
        enc_r(OP_OUT, rb=3), #OUT R3
        enc_r(OP_HALT), #HALT
    ])
    dut._log.info("Test project behavior")

    dut._log.info("programming cpu over spi")
    await spi_write(dut, program)

    await ClockCycles(dut.clk, 40)

    dut._log.info(f"CPU Output Data: {dut.uo_out.value.integer}")
    assert dut.uo_out.value.integer == 50, f"expect:50, got {dut.uo_out.value.integer}"

    assert (dut.uio_out.value.integer & 0x01) == 1, "no halt :("

    dut._log.info("test good good good sahur")


@cocotb.test()
async def test_new_isa(dut):
    dut._log.info("Start")

    # Set the clock period to 40ns
    clock = Clock(dut.clk, 40, units="ns")
    cocotb.start_soon(clock.start())

    # Reset
    dut._log.info("Reset")
    dut.ena.value = 1
    dut.rst_n.value = 0
    dut.uio_in.value = 0
    dut.ui_in.value = 0b00001001

    await ClockCycles(dut.clk, 5)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 5)

    program = to_spi_bytes(0x00, [
        enc_i(OP_LI, ra=1, imm16=10), #LI R1, 10
        enc_i(OP_ADDI, ra=2, rb=1, imm16=15), #ADDI R2, R1, 15
        enc_i(OP_SW, ra=2, rb=0, imm16=0x0080), #SW R2, R0, 0x80 (mem[0x80] = R2)
        enc_i(OP_LW, ra=3, rb=0, imm16=0x0080), #LW R3, R0, 0x80 (R3 = mem[0x80])
        enc_i(OP_LI, ra=4, imm16=0x0081), #LI R4, 0x81
        enc_i(OP_SW, ra=3, rb=4, imm16=0), #SW R3, R4, 0 (mem[R4] = R3)
        enc_i(OP_LW, ra=5, rb=4, imm16=0), #LW R5, R4, 0 (R5 = mem[R4])
        enc_r(OP_ADD, ra=6, rb=2, rc=5), #ADD R6, R2, R5
        enc_r(OP_OUT, rb=6), #OUT R6
        enc_r(OP_HALT), #HALT
    ])
    dut._log.info("Test project behavior")

    dut._log.info("programming cpu over spi")
    await spi_write(dut, program)

    await ClockCycles(dut.clk, 80)

    dut._log.info(f"CPU Output Data: {dut.uo_out.value.integer}")
    assert dut.uo_out.value.integer == 50, f"expect:50, got {dut.uo_out.value.integer}"

    assert (dut.uio_out.value.integer & 0x01) == 1, "no halt :("

    dut._log.info("test good good good sahur")
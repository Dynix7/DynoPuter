# SPDX-FileCopyrightText: © 2024 Tiny Tapeout
# SPDX-License-Identifier: Apache-2.0

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles


async def spi_write(dut, data_bytes):
    dut.ui_in[0].value = 0; #low cs
    await ClockCycles(dut.clk, 2)
    for byte in data_bytes:
        for bit in range(7,-1,-1):
            dut.ui_in[2].value = (byte>>bit) & 1 #Mosi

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
    clock = Clock(dut.clk, 25, units="ns")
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

    program = [ 
        0x00, #start 0x00
        0x61, 0x14, #LI  R1, 20      
        0x62, 0x1E, #LI  R2, 30
        0x13, 0x12, #ADD R3, R1, R2
        0xF6, 0x30, #OUT R3
        0xE0, 0x00  #HALT
    ]
    dut._log.info("Test project behavior")

    dut._log.info("programming cpu over spi")
    await spi_write(dut, program)
  
    await ClockCycles(dut.clk, 40)

    dut._log.info(f"CPU Output Data: {dut.uo_out.value.integer}")
    assert dut.uo_out.value.integer == 50, f"expect:50, got {dut.uo_out.value.integer}"

    assert (dut.uio_out.value.integer & 0x01) == 1, "no halt :("

    dut._log.info("test good good good sahur")

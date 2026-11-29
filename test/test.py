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

    # Set the clock period to 20ns
    clock = Clock(dut.clk, 20, units="ns")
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

    # Set the input values you want to test
    dut.ui_in.value = 20
    dut.uio_in.value = 30

    # Wait for one clock cycle to see the output values
    await ClockCycles(dut.clk, 1)

    # The following assersion is just an example of how to check the output values.
    # Change it to match the actual expected output of your module:
    assert dut.uo_out.value == 50

    # Keep testing the module by changing the input values, waiting for
    # one or more clock cycles, and asserting the expected output values.

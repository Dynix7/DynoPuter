<!---

This file is used to generate your project datasheet. Please fill in the information below and delete any unused
sections.

You can also include images in this folder and reference them in the markdown. Each image must be less than
512 kb in size, and the combined size of all images must be less than 1 MB.
-->

## How it works

Dynoputer is a 16 bit CPU with 256 x 16 bits of SRAM through the use of paralell 256 x 8 bit SRAM macros.
The CPU currently have 22 opcodes (including extended opcodes). It also features 16 x 16 bit registers along 
with the ability to push and pop data to a stack. The main logic is handled inside the CPU16_Core while SRAM
memory operations will be done through a wrapper.

## How to test

Set the enable pin high and the n_reset pin low to reset the CPU. Then drive the ui_in pins to load data (potentially future SPI support).
While doing this run the clock signal and data should be outputted on the output pins.

## External hardware

List external hardware used in your project (e.g. PMOD, LED display, etc), if any
None :D

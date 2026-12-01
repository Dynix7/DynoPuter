![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg) ![](../../workflows/fpga/badge.svg)

# Dynoputer - 16-Bit RISC-Inspiried CPU

### WHAT IS THIS PROJECT?
**Dynoputer** is a 16-bit CPU with 16-bit instruction, a 16-bit datapath, 16 registers (16-bits each), 256 x 16 bit internal SRAM, and programable using SPI.

I pursued this project as a follow up to one of my previous projetcs, being a Chip-8 Emulator. From the Chip-8 emulator I already had an understanding of registers, opcodes, pointers, the stack, etc. With this, I gained a deeper understanding of how everything is actually implemented within hardware and a HDL. It is written in Verilog for the GlobalFoundries 180nm (GF180MCU) process via Tiny Tapeout.

This project is sponsored by Hack Club ASIC (a program helping high school students fabricate their own custom silicon chips).

<img width="10758" height="7370" alt="chip" src="https://github.com/user-attachments/assets/e38a5cb1-4dae-41e3-bdad-1bd1191638f2" />

<img width="1859" height="863" alt="wiresfr" src="https://github.com/user-attachments/assets/4eb1333d-5fe8-45b2-8277-e8a56e54c1ff" />

# ARCHITECTURE 

 * **Architecture**: 16-bit word width + 16-bit instructions + Multi-cycle State Machine
 * **Registers**: 16 general-purpose registers with R0 acting as a zero register
 * **Stack**: Dedicated Stack + Stack Pointer that grows down + Push and Pop Instructions
 * **Condition Flags**: Zero and Carry Flags
* **On-Chip Memory**: Dual 256×8 SRAM macros to form a total of 256x16 SRAM for the CPU
* **Programming Interface**: SPI Slave Loader to write directly to SRAM with an external programmer
* **Target Frequency**: 25 MHz (40 ns clock period)


# INSTRUCTION SET ARCHITECTURE (ISA)

Dynoputer uses fixed-length 16-bit instructions categorized into four encoding formats:
* **R-Type (Register)**: `[15:12] Opcode` | `[11:8] RA` | `[7:4] RB` | `[3:0] RC`
* **I-Type (Immediate)**: `[15:12] Opcode` | `[11:8] RA` | `[7:0] Immediate`
* **J-Type (Jump)**: `[15:12] Opcode` | `[11:0] Address`
* **Extended (EXT)**: `[15:12] 0xF` | `[11:8] Sub-Opcode` | `[7:4] RB` | `[3:0] RC`

### Primary Opcodes (`0x0` – `0xE`)

| Opcode | Hex | Operands | Description |
| :--- | :---: |  :--- | :--- |
| **NOP** | `0x0` | None | No operation  |
| **ADD** | `0x1` |`RA, RB, RC` | `R[RA] = R[RB] + R[RC]`|
| **SUB** | `0x2` |  `RA, RB, RC` | `R[RA] = R[RB] - R[RC]` |
| **ADDI**| `0x3` | `RA, Imm8` | `R[RA] = R[RA] + sign_ext(Imm8)` |
| **LOAD**| `0x4` |  `RA, Imm8` | `R[RA] = Memory[{8'd0, Imm8}]` |
| **STORE**|`0x5`| `RA, Imm8` | `Memory[{8'd0, Imm8}] = R[RA]` |
| **LI** | `0x6` |  `RA, Imm8` | `R[RA] = {8'd0, Imm8}` |
| **JMP** | `0x7` | `Addr12` | `PC = {4'd0, Addr12}` |
| **JZ** | `0x8` |  `Addr12` | Jump if Zero (`flag_z == 1`) |
| **JNZ** | `0x9` |  `Addr12` | Jump if not Zero (`flag_z == 0`)|
| **XOR** | `0xA` |  `RA, RB, RC` | `R[RA] = R[RB] ^ R[RC]` |
| **AND** | `0xB` | `RA, RB, RC` | `R[RA] = R[RB] & R[RC]` |
| **OR** | `0xC` |  `RA, RB, RC` | `R[RA] = R[RB] \| R[RC]` |
| **NOT** | `0xD` |  `RA, RB` | `R[RA] = ~R[RB]`|
| **HALT**| `0xE` |  None | Halts the CPU |

---

### Extended Opcodes (`Opcode = 0xF`)

Extended operations utilize the `RA` field as a sub-opcode:

| Mnemonic | Sub-Op | Operand | Description |
| :--- | :---: | :--- | :--- |
| **PUSH** | `0x0` | `RB` | Pushes `R[RB]` to stack address `SP - 1` |
| **POP**  | `0x1` | `RB` | Pops value at `SP` into `R[RB]` |
| **SHL**  | `0x2` | `RB, RC` | `R[RB] = R[RC] << 1` |
| **SHR**  | `0x3` | `RB, RC` | `R[RB] = R[RC] >> 1` |
| **MOV**  | `0x4` | `RB, RC` | `R[RB] = R[RC]` |
| **CMP**  | `0x5` | `RB, RC` | Compares `R[RB] - R[RC]` |
| **OUT**  | `0x6` | `RB` | Outputs `R[RB]` to external output pins |
| **IN**   | `0x7` | `RB` | Reads external input pins into `R[RB]` (`R[RB] = {8'h00, in_data}`) |



# MODULE ARCHITECTURE


### 1. tt_um_Dynoputer (Top Module)
* Connects the design to IO. 
* Manages the connections between modules
* Memory Bus Multiplexer for control for the SRAM between the SPI_Programmer and the CPU.
* Output Latch & Multiplexer: Allows toggling between the lower byte, upper byte, or the Program Counter

### 2. CPU16_Core.v
The CPU is built around an explicit multi-cycle finite state machine:
* **STATE_FETCH_REQ**: Requests memory at `pc` 
* **STATE_FETCH_WAIT**: Awaits `mem_ready` handshake from SRAM Wrapper
* **STATE_EXEC**: Decodes opcode, performs ALU operations, does branching, and queues memory operations
* **STATE_MEM_REQ & STATE_MEM_WAIT**: Performs data load, store, push, or pop operations with SRAM.
* **STATE_HALT**: Halts clock execution, and raises `cpu_halt` pin.

* For optimization it features a muxed ALU output in a separate always @() loop to reduce the amount of flip flops.
* There is also a mux for the program counter in a separate always @() loop to advance the pc depending on the instruction.
* The Stack Pointer starts at the top (255) and grows down, it points at the last space with data stored.

### 3. SPI_Programmer.v
Allows  programs into on-chip SRAM via SPI:
* Uses double-flop synchronizers on external inputs (`spi_cs_n`, `spi_sclk`, `spi_mosi`) 
* Detects clock edges and deserializes bits into bytes using an 8-bit shift register.
* **Protocol**: The first byte received is the target SRAM address. The following bytes are assembled into 16-bit (High Byte, then Low Byte) and  then written into SRAM. Pulling `CS_n` HIGH releases the CPU to execute.

* It is also split into a state machine: STATE_ADDR, STATE_BYTE_HIGH, STATE_BYTE_LOW, and STATE_MEM_WAIT.
- The STATE_ADDR is for the SPI programmer to specify a start location in SRAM for the program
- The STATE_BYTE_HIGH is waiting for the first high byte
- The STATE_BYTE_LOW is waiting for the lower byte. Once it is received, it will send a memory request through the SRAM wrapper
- The STATE_MEM_WAIT is just waiting for the SRAM to send back the `mem_ready` handshake. 
  

### 4. SRAM_Wrapper.v
Interfaces with two open-source [GF180MCU 256×8 SRAM macros](https://github.com/RTimothyEdwards/gf180mcu_ocd_ip_sram):
* sram_inst_0: Stores Low Byte (`D[7:0]`).
* sram_inst_1: Stores High Byte (`D[15:8]`).
* This allows for the CPU to address 16 bits with one address and prevents a multi-cycle instruction fetch 
* Generates a 1-cycle `mem_ready` handshake acknowledging reads and writes.

---

# PINOUT CONFIGURATION

Dynoputer uses standard Tiny Tapeout pins as follows:

| Pin | Name | Direction | Description |
| :--- | :--- | :---: | :--- |
| **`ui_in[0]`** | `spi_cs_n` | Input | Active-low SPI Chip Select (Hold LOW to program) |
| **`ui_in[1]`** | `spi_sclk` | Input | SPI Clock from host (RP2040) |
| **`ui_in[2]`** | `spi_mosi` | Input | SPI Data input from host |
| **`ui_in[3]`** | `cpu_en` | Input | CPU Run Enable (1 = Run, 0 = Pause fetch) |
| **`ui_in[4]`** | `byte_select` | Input | 0 = Display Low Byte `[7:0]`, 1 = High Byte `[15:8]` |
| **`ui_in[5]`** | `debug_select`| Input | 0 = Display `OUT` data register, 1 = Display `PC` |
| **`ui_in[6]`** | `in_d0` | Input | General-purpose data input bit 0 (used by `IN` instruction) |
| **`ui_in[7]`** | `in_d1` | Input | General-purpose data input bit 1 (used by `IN` instruction) |
| **`uo_out[7:0]`** | `out_d[7:0]` | Output | Full 8-bit data output bus (latched `OUT` instruction data or `PC`) |
| **`uio[0]`** | `cpu_halt` | Output | High when CPU executes `HALT` (`0xE000`) |
| **`uio[1]`** | `out_sig` | Output | Pulses high for 1 clock cycle when `OUT` executes |
| **`uio[2]`** | `prog_active`| Output | High while SPI programming is active |
| **`uio[3]`** | `mem_ready` | Output | Internal memory read/write handshake signal |
| **`uio[4]`** | `in_d2` | Input | General-purpose data input bit 2 (used by `IN` instruction) |
| **`uio[5]`** | `in_d3` | Input | General-purpose data input bit 3 (used by `IN` instruction) |
| **`uio[6]`** | `in_d4` | Input | General-purpose data input bit 4 (used by `IN` instruction) |
| **`uio[7]`** | `in_d5` | Input | General-purpose data input bit 5 (used by `IN` instruction) |

---

# TESTING & VERIFICATION

Automated testing is performed using **Cocotb** in test.py:

1. **System Reset**: DUT is reset for 5 clock cycles at 25 MHz.
2. **SPI Loading**: The testbench initiates an SPI transaction:
   * Starting Address: `0x00`
   * `0x6114` = `LI  R1, 20` (Load 20 into R1)
   * `0x621E` = `LI  R2, 30` (Load 30 into R2)
   * `0x1312` = `ADD R3, R1, R2` (R3 = 20 + 30 = 50)
   * `0xF630` = `OUT R3` (Output R3 to external pins)
   * `0xE000` = `HALT` (Halt CPU)
3. **Execution**: `CS_n` is brought HIGH. The CPU leaves reset, executes the loaded program from address `0x00`, outputs `50` (`0x32`) onto `uo_out`, and halts with `uio_out[0] == 1`.

**QSPI Programming**
This image is of the GTK wave that is the CPU being programmed by the test program over SPI.
<img width="1594" height="361" alt="gtkwave1" src="https://github.com/user-attachments/assets/6ee9be29-8a96-49f9-9a36-701f1c3b91ed" />

**Outputs**
Image of the CPU outputting 50 to it's pins and entering a halt state.
<img width="1588" height="339" alt="gtkwave2" src="https://github.com/user-attachments/assets/976e4984-9bb4-4c7d-9c8a-98be5715b32c" />

# FPGA Verification
Using FPGAs.online by Tiny Tapeout I was able to get my CPU running on real hardware. I ran the FPGA_test.py program on it and it passed the test.
<img width="606" height="566" alt="fpga2" src="https://github.com/user-attachments/assets/f5240d60-3ba0-4d08-9733-d6a7b2b1f364" />
<img width="624" height="566" alt="fpga1" src="https://github.com/user-attachments/assets/ed9a1f9b-8b57-433b-aa18-b9eca84a61f2" />

# Conclusion
I really enjoyed working on this project as it built on top of my Chip-8 emulator project and made me consider factors that go into actual hardware. I had to learn about clocks, logic, and the general workflow for getting a production file (through many hours with Librelane). For a future project I definitely want to work on a 32-bit CPU with more memory than what I have else since it feels a bit limiting. I also want to work on having it boot from a SPI Flash chip. Overall, I would say this is a project I'm really proud of.



# SPDX-FileCopyrightText: © 2024-2026 Tiny Tapeout / Johnny Chen
# SPDX-License-Identifier: Apache-2.0

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles

OP_NOP      = 0x00
OP_HALT     = 0x01
OP_ADD      = 0x02
OP_SUB      = 0x03
OP_ADDI     = 0x04
OP_MUL      = 0x05
OP_XOR      = 0x06
OP_AND      = 0x07
OP_AND_IMM  = 0x08
OP_OR       = 0x09
OP_NOT      = 0x0A
OP_SHL      = 0x0B
OP_SHR      = 0x0C
OP_SRA      = 0x0D
OP_SHLI     = 0x0E
OP_SHRI     = 0x0F
OP_SRAI     = 0x10
OP_LI       = 0x11
OP_LUI      = 0x12
OP_LW       = 0x13
OP_SW       = 0x14
OP_OR_IMM   = 0x15
OP_XOR_IMM  = 0x16
OP_PUSH     = 0x17
OP_POP      = 0x18
OP_JMP      = 0x19
OP_JMP_PTR  = 0x1A
OP_BEQ      = 0x1B
OP_BNE      = 0x1C
OP_BLT      = 0x1D
OP_BGE      = 0x1E
OP_BLTU     = 0x1F
OP_BGEU     = 0x20
OP_CALL     = 0x21
OP_RET      = 0x22
OP_MOV      = 0x23
OP_CALL_PTR = 0x24
OP_IN       = 0x25
OP_OUT      = 0x26
OP_SLT      = 0x27
OP_SLTU     = 0x28
OP_SLTI     = 0x29
OP_SLTIU    = 0x2A
OP_DIV      = 0x2B
OP_DIVU     = 0x2C
OP_MOD      = 0x2D
OP_MODU     = 0x2E

REG_SP = 2
EXPECTED_UIO_OE = 0b00010111


# ==============================================================================
# Instruction Encoders and Mini Two-Pass Assembler
# ==============================================================================
def enc_r(op, ra=0, rb=0, rc=0):
    return ((op & 0x3F) << 26) | ((ra & 0x1F) << 21) | ((rb & 0x1F) << 16) | ((rc & 0x1F) << 11)


def enc_i(op, ra=0, rb=0, imm16=0):
    return ((op & 0x3F) << 26) | ((ra & 0x1F) << 21) | ((rb & 0x1F) << 16) | (imm16 & 0xFFFF)


def enc_j(op, addr26=0):
    return ((op & 0x3F) << 26) | (addr26 & 0x3FFFFFF)


class Asm:
    """Two-pass assembler with automatic label resolution and self-check helpers."""

    def __init__(self, base_addr=0, with_fail_stub=True):
        self.base_addr = base_addr
        self.items = []  # ("word", int) or ("fixup", kind, data)
        self.labels = {}
        self._auto_id = 0

        if with_fail_stub:
            # Put fail stub at addr 1 (behind all checks at >= 3) so backward
            # branches using Rc=R31 always have negative offsets & exact [15:11]=31.
            self.jmp("main")
            self.label("fail")
            self.out(30)
            self.halt()
            self.label("main")

    def new_label(self, prefix="L"):
        self._auto_id += 1
        return f"__{prefix}_{self._auto_id}"

    @property
    def pc(self):
        return self.base_addr + len(self.items)

    def label(self, name):
        assert name not in self.labels, f"Duplicate label: {name}"
        self.labels[name] = self.pc

    def raw(self, word):
        self.items.append(("word", word & 0xFFFFFFFF))
        return self.pc - 1

    def nop(self):          return self.raw(enc_r(OP_NOP))
    def halt(self):         return self.raw(enc_r(OP_HALT))
    def illegal(self, op=0x3F): return self.raw(enc_r(op))

    def add(self, ra, rb, rc):   return self.raw(enc_r(OP_ADD, ra, rb, rc))
    def sub(self, ra, rb, rc):   return self.raw(enc_r(OP_SUB, ra, rb, rc))
    def addi(self, ra, rb, imm): return self.raw(enc_i(OP_ADDI, ra, rb, imm))
    def mul(self, ra, rb, rc):   return self.raw(enc_r(OP_MUL, ra, rb, rc))
    def div(self, ra, rb, rc):   return self.raw(enc_r(OP_DIV, ra, rb, rc))
    def divu(self, ra, rb, rc):  return self.raw(enc_r(OP_DIVU, ra, rb, rc))
    def mod(self, ra, rb, rc):   return self.raw(enc_r(OP_MOD, ra, rb, rc))
    def modu(self, ra, rb, rc):  return self.raw(enc_r(OP_MODU, ra, rb, rc))

    def xor_(self, ra, rb, rc):     return self.raw(enc_r(OP_XOR, ra, rb, rc))
    def xor_imm(self, ra, rb, imm): return self.raw(enc_i(OP_XOR_IMM, ra, rb, imm))
    def and_(self, ra, rb, rc):     return self.raw(enc_r(OP_AND, ra, rb, rc))
    def and_imm(self, ra, rb, imm): return self.raw(enc_i(OP_AND_IMM, ra, rb, imm))
    def or_(self, ra, rb, rc):      return self.raw(enc_r(OP_OR, ra, rb, rc))
    def or_imm(self, ra, rb, imm):  return self.raw(enc_i(OP_OR_IMM, ra, rb, imm))
    def not_(self, ra, rb):         return self.raw(enc_r(OP_NOT, ra, rb, 0))
    def mov(self, ra, rb):          return self.raw(enc_r(OP_MOV, ra, rb, 0))

    def shl(self, ra, rb, rc):    return self.raw(enc_r(OP_SHL, ra, rb, rc))
    def shr(self, ra, rb, rc):    return self.raw(enc_r(OP_SHR, ra, rb, rc))
    def sra(self, ra, rb, rc):    return self.raw(enc_r(OP_SRA, ra, rb, rc))
    def shli(self, ra, rb, sh):   return self.raw(enc_i(OP_SHLI, ra, rb, sh & 0x1F))
    def shri(self, ra, rb, sh):   return self.raw(enc_i(OP_SHRI, ra, rb, sh & 0x1F))
    def srai(self, ra, rb, sh):   return self.raw(enc_i(OP_SRAI, ra, rb, sh & 0x1F))

    def slt(self, ra, rb, rc):   return self.raw(enc_r(OP_SLT, ra, rb, rc))
    def sltu(self, ra, rb, rc):  return self.raw(enc_r(OP_SLTU, ra, rb, rc))
    def slti(self, ra, rb, imm): return self.raw(enc_i(OP_SLTI, ra, rb, imm))
    def sltiu(self, ra, rb, imm):return self.raw(enc_i(OP_SLTIU, ra, rb, imm))

    def li(self, ra, imm16):  return self.raw(enc_i(OP_LI, ra, 0, imm16))
    def lui(self, ra, imm16): return self.raw(enc_i(OP_LUI, ra, 0, imm16))

    def li32(self, ra, val):
        val &= 0xFFFFFFFF
        if val <= 0xFFFF:
            return self.li(ra, val)
        self.lui(ra, (val >> 16) & 0xFFFF)
        if val & 0xFFFF:
            self.or_imm(ra, ra, val & 0xFFFF)
        return self.pc - 1

    def li_label(self, ra, target):
        self.items.append(("fixup", "li_label", (ra, target)))
        return self.pc - 1

    def lw(self, ra, rb, imm16=0): return self.raw(enc_i(OP_LW, ra, rb, imm16))
    def sw(self, ra, rb, imm16=0): return self.raw(enc_i(OP_SW, ra, rb, imm16))
    def push(self, rb):            return self.raw(enc_r(OP_PUSH, 0, rb, 0))
    def pop(self, ra):             return self.raw(enc_r(OP_POP, ra, 0, 0))

    def jmp(self, target):
        self.items.append(("fixup", "jump", (OP_JMP, target)))
        return self.pc - 1

    def call(self, target):
        self.items.append(("fixup", "jump", (OP_CALL, target)))
        return self.pc - 1

    def jmp_ptr(self, rb):  return self.raw(enc_r(OP_JMP_PTR, 0, rb, 0))
    def call_ptr(self, rb): return self.raw(enc_r(OP_CALL_PTR, 0, rb, 0))
    def ret(self):          return self.raw(enc_r(OP_RET))

    def in_(self, ra):  return self.raw(enc_r(OP_IN, ra, 0, 0))
    def out(self, rb):  return self.raw(enc_r(OP_OUT, 0, rb, 0))

    def _branch(self, op, rb, rc, target):
        self.items.append(("fixup", "branch", (op, rb, rc, target)))
        return self.pc - 1

    def beq(self, rb, rc, target):  return self._branch(OP_BEQ, rb, rc, target)
    def bne(self, rb, rc, target):  return self._branch(OP_BNE, rb, rc, target)
    def blt(self, rb, rc, target):  return self._branch(OP_BLT, rb, rc, target)
    def bge(self, rb, rc, target):  return self._branch(OP_BGE, rb, rc, target)
    def bltu(self, rb, rc, target): return self._branch(OP_BLTU, rb, rc, target)
    def bgeu(self, rb, rc, target): return self._branch(OP_BGEU, rb, rc, target)

    def check_eq(self, reg, expected, err_id):
        """Assert regs[reg] == expected; on mismatch jump to fail with R30 = err_id."""
        assert 1 <= err_id <= 0xFFFF
        self.li32(31, expected)
        self.li(30, err_id)
        self.bne(reg, 31, "fail")

    def pass_and_halt(self, pass_code):
        self.li32(30, pass_code)
        self.out(30)
        return self.halt()

    def assemble(self):
        words = []
        for idx, item in enumerate(self.items):
            cur_pc = self.base_addr + idx
            kind = item[0]
            if kind == "word":
                words.append(item[1])
            else:
                fkind, data = item[1], item[2]
                if fkind == "jump":
                    op, target = data
                    taddr = self.labels[target] if isinstance(target, str) else target
                    words.append(enc_j(op, taddr))
                elif fkind == "li_label":
                    ra, target = data
                    taddr = self.labels[target] if isinstance(target, str) else target
                    words.append(enc_i(OP_LI, ra, 0, taddr))
                elif fkind == "branch":
                    op, rb, rc, target = data
                    taddr = self.labels[target] if isinstance(target, str) else target
                    offset = taddr - cur_pc
                    imm16 = offset & 0xFFFF
                    # Guard against CPU32_Core.v Rc [15:11] / imm16[15:11] overlap
                    encoded_rc = (imm16 >> 11) & 0x1F
                    assert encoded_rc == (rc & 0x1F), (
                        f"Branch encoding collision at PC {cur_pc}: "
                        f"rc={rc}, offset={offset}, imm16[15:11]={encoded_rc}"
                    )
                    words.append(enc_i(op, 0, rb, imm16))
        assert self.base_addr + len(words) <= 256, f"Program exceeds 256-word SRAM: {len(words)} words"
        return words


# ==============================================================================
# Pin / SPI / UART / Verification Helpers (GLS-safe, top-level ports only)
# ==============================================================================
def to_spi_bytes(start_addr, words):
    data = [start_addr & 0xFF]
    for w in words:
        w &= 0xFFFFFFFF
        data.extend([
            (w >> 24) & 0xFF,
            (w >> 16) & 0xFF,
            (w >> 8) & 0xFF,
            w & 0xFF,
        ])
    return data


def make_ui_in(cs_n=1, sclk=0, mosi=0, cpu_en=1, byte_sel=0, debug_sel=0, in0=0):
    return (
        ((in0 & 1) << 7)
        | ((debug_sel & 1) << 6)
        | ((byte_sel & 3) << 4)
        | ((cpu_en & 1) << 3)
        | ((mosi & 1) << 2)
        | ((sclk & 1) << 1)
        | (cs_n & 1)
    )


def make_uio_in(in1=0, uart_rx=1, in2=0, in3=0):
    return ((in3 & 1) << 7) | ((in2 & 1) << 6) | ((uart_rx & 1) << 5) | ((in1 & 1) << 3)


def set_ui_in_fields(dut, **kwargs):
    cur = int(dut.ui_in.value)
    cs_n = kwargs.get("cs_n", cur & 1)
    sclk = kwargs.get("sclk", (cur >> 1) & 1)
    mosi = kwargs.get("mosi", (cur >> 2) & 1)
    cpu_en = kwargs.get("cpu_en", (cur >> 3) & 1)
    byte_sel = kwargs.get("byte_sel", (cur >> 4) & 3)
    debug_sel = kwargs.get("debug_sel", (cur >> 6) & 1)
    in0 = kwargs.get("in0", (cur >> 7) & 1)
    dut.ui_in.value = make_ui_in(cs_n, sclk, mosi, cpu_en, byte_sel, debug_sel, in0)


def set_cpu_in_nibble(dut, nibble):
    """Drive cpu_inputs[3:0] = {uio_in[7], uio_in[6], uio_in[3], ui_in[7]}."""
    set_ui_in_fields(dut, in0=nibble & 1)
    cur_uio = int(dut.uio_in.value)
    uart_rx = (cur_uio >> 5) & 1
    dut.uio_in.value = make_uio_in(
        in1=(nibble >> 1) & 1,
        uart_rx=uart_rx,
        in2=(nibble >> 2) & 1,
        in3=(nibble >> 3) & 1,
    )


async def reset_dut(dut, period_ns=50):
    clock = Clock(dut.clk, period_ns, units="ns")
    cocotb.start_soon(clock.start())
    dut.ena.value = 1
    dut.rst_n.value = 0
    dut.uio_in.value = make_uio_in(uart_rx=1)
    dut.ui_in.value = make_ui_in(cs_n=1, sclk=0, mosi=0, cpu_en=1, byte_sel=0, debug_sel=0, in0=0)
    await ClockCycles(dut.clk, 5)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 5)
    assert int(dut.uio_oe.value) == EXPECTED_UIO_OE, f"uio_oe mismatch: {bin(int(dut.uio_oe.value))}"


async def spi_write(dut, data_bytes, verify_prog_active=False):
    set_ui_in_fields(dut, cs_n=0, sclk=0, mosi=0)
    await ClockCycles(dut.clk, 3)
    if verify_prog_active:
        assert ((int(dut.uio_out.value) >> 2) & 1) == 1, "prog_active should be 1 while CS low"
        assert (int(dut.uio_out.value) & 1) == 0, "halt should clear while programming (cpu_rst_n=0)"

    for byte in data_bytes:
        for bit in range(7, -1, -1):
            set_ui_in_fields(dut, mosi=(byte >> bit) & 1)
            await ClockCycles(dut.clk, 2)
            set_ui_in_fields(dut, sclk=1)
            await ClockCycles(dut.clk, 4)
            set_ui_in_fields(dut, sclk=0)
            await ClockCycles(dut.clk, 2)

    await ClockCycles(dut.clk, 2)
    set_ui_in_fields(dut, cs_n=1, sclk=0, mosi=0)
    await ClockCycles(dut.clk, 3)
    if verify_prog_active:
        assert ((int(dut.uio_out.value) >> 2) & 1) == 0, "prog_active should be 0 after CS high"


async def read_uo_word(dut, debug_pc=False):
    val = 0
    for b in range(4):
        set_ui_in_fields(dut, byte_sel=b, debug_sel=1 if debug_pc else 0)
        await ClockCycles(dut.clk, 1)
        val |= (int(dut.uo_out.value) & 0xFF) << (8 * b)
    set_ui_in_fields(dut, byte_sel=0, debug_sel=0)
    await ClockCycles(dut.clk, 1)
    return val


async def wait_halt(dut, max_cycles=10000):
    for _ in range(max_cycles):
        await ClockCycles(dut.clk, 1)
        assert int(dut.uio_oe.value) == EXPECTED_UIO_OE
        if int(dut.uio_out.value) & 0x01:
            return
    pc = await read_uo_word(dut, debug_pc=True)
    out = await read_uo_word(dut, debug_pc=False)
    raise AssertionError(f"Timed out after {max_cycles} cycles waiting for HALT (PC=0x{pc:08X}, OUT=0x{out:08X})")


async def wait_out_pulse(dut, max_cycles=5000):
    for _ in range(max_cycles):
        await ClockCycles(dut.clk, 1)
        if int(dut.uio_out.value) & 0x02:
            # Wait 1 cycle for latched_out_data <= cpu_out_data
            await ClockCycles(dut.clk, 1)
            return await read_uo_word(dut, debug_pc=False)
    pc = await read_uo_word(dut, debug_pc=True)
    raise AssertionError(f"Timed out waiting for cpu_out_sig pulse (PC=0x{pc:08X})")


async def run_self_checking_program(dut, words, expected_pass_code, max_cycles=15000, start_addr=0):
    await spi_write(dut, to_spi_bytes(start_addr, words), verify_prog_active=True)
    await wait_halt(dut, max_cycles=max_cycles)
    out = await read_uo_word(dut, debug_pc=False)
    pc = await read_uo_word(dut, debug_pc=True)
    assert out == expected_pass_code, (
        f"Self-check failed: expected 0x{expected_pass_code:08X}, got 0x{out:08X} "
        f"(err_id={out}, PC=0x{pc:08X})"
    )


async def uart_rx_monitor(dut, baud_div, count, captured):
    """Sample UART TX pin (uio_out[4]) asynchronously and append decoded bytes."""
    for _ in range(count):
        # Wait for start bit (0)
        for _ in range(10000):
            await ClockCycles(dut.clk, 1)
            if ((int(dut.uio_out.value) >> 4) & 1) == 0:
                break
        else:
            raise AssertionError("Timed out waiting for UART TX start bit")

        # Move to center of start bit
        await ClockCycles(dut.clk, baud_div // 2)
        assert ((int(dut.uio_out.value) >> 4) & 1) == 0, "Glitch on UART TX start bit"

        byte_val = 0
        for bit_idx in range(8):
            await ClockCycles(dut.clk, baud_div)
            bit = (int(dut.uio_out.value) >> 4) & 1
            byte_val |= (bit << bit_idx)

        await ClockCycles(dut.clk, baud_div)
        stop_bit = (int(dut.uio_out.value) >> 4) & 1
        assert stop_bit == 1, f"UART TX framing error: stop bit was {stop_bit} (byte=0x{byte_val:02X})"
        captured.append(byte_val)


async def uart_send_byte(dut, baud_div, byte_val):
    """Drive UART RX pin (uio_in[5]) with 1 start bit, 8 LSB-first bits, 1 stop bit."""
    def set_rx(b):
        cur = int(dut.uio_in.value)
        dut.uio_in.value = (cur | (1 << 5)) if b else (cur & ~(1 << 5))

    set_rx(0)  # start bit
    await ClockCycles(dut.clk, baud_div)
    for bit_idx in range(8):
        set_rx((byte_val >> bit_idx) & 1)
        await ClockCycles(dut.clk, baud_div)
    set_rx(1)  # stop bit
    await ClockCycles(dut.clk, baud_div)


# ==============================================================================
# Smoke Tests (Original)
# ==============================================================================
@cocotb.test()
async def test_project(dut):
    await reset_dut(dut, period_ns=50)
    program = to_spi_bytes(0x00, [
        enc_i(OP_LI, ra=1, imm16=20),
        enc_i(OP_LI, ra=2, imm16=30),
        enc_r(OP_ADD, ra=3, rb=1, rc=2),
        enc_r(OP_OUT, rb=3),
        enc_r(OP_HALT),
    ])
    await spi_write(dut, program)
    await wait_halt(dut, max_cycles=200)
    assert int(dut.uo_out.value) == 50


# ==============================================================================
# Comprehensive Test Suite
# ==============================================================================
@cocotb.test()
async def test_01_alu_imm_bitwise_r0(dut):
    """Test NOP, LI, LUI, MOV, ADD, SUB, ADDI, AND/OR/XOR(+IMM), NOT, R0 immutability."""
    await reset_dut(dut)
    a = Asm()

    a.nop()

    # R0 immutability
    a.li(0, 0x1234)
    a.lui(0, 0xABCD)
    a.li(1, 0x5555)
    a.add(0, 1, 1)
    a.addi(0, 0, 7)
    a.check_eq(0, 0x00000000, 1)

    # LI zero-extension vs LUI
    a.li(1, 0xFFFF)
    a.check_eq(1, 0x0000FFFF, 2)
    a.lui(1, 0xDEAD)
    a.check_eq(1, 0xDEAD0000, 3)
    a.or_imm(1, 1, 0xBEEF)
    a.check_eq(1, 0xDEADBEEF, 4)
    a.mov(3, 1)
    a.check_eq(3, 0xDEADBEEF, 5)

    # ADD wraparound & signed overflow
    a.li32(4, 0xFFFFFFFF)
    a.li(5, 1)
    a.add(6, 4, 5)
    a.check_eq(6, 0x00000000, 6)
    a.li32(4, 0x7FFFFFFF)
    a.add(6, 4, 5)
    a.check_eq(6, 0x80000000, 7)

    # SUB underflow & normal
    a.sub(6, 0, 5)
    a.check_eq(6, 0xFFFFFFFF, 8)
    a.li(4, 10)
    a.li(5, 25)
    a.sub(6, 4, 5)
    a.check_eq(6, 0xFFFFFFF1, 9)

    # ADDI positive & negative sign-extended immediates
    a.li32(4, 0x00010000)
    a.addi(6, 4, -1)
    a.check_eq(6, 0x0000FFFF, 10)
    a.addi(6, 4, -32768)  # 0x8000 -> -32768
    a.check_eq(6, 0x00008000, 11)
    a.addi(6, 4, 0x7FFF)
    a.check_eq(6, 0x00017FFF, 12)

    # Bitwise R-type and zero-extended I-type + NOT
    a.li32(4, 0x12345678)
    a.li32(5, 0xF0F00F0F)
    a.and_(6, 4, 5)
    a.check_eq(6, 0x10300608, 13)
    a.or_(6, 4, 5)
    a.check_eq(6, 0xF2F45F7F, 14)
    a.xor_(6, 4, 5)
    a.check_eq(6, 0xE2C45977, 15)
    a.not_(6, 4)
    a.check_eq(6, 0xEDCBA987, 16)

    # Bitwise immediates zero-extend (upper 16 bits cleared for AND_IMM, preserved for OR_IMM/XOR_IMM)
    a.and_imm(6, 4, 0xFFFF)
    a.check_eq(6, 0x00005678, 17)
    a.or_imm(6, 4, 0x000F)
    a.check_eq(6, 0x1234567F, 18)
    a.xor_imm(6, 4, 0xFFFF)
    a.check_eq(6, 0x1234A987, 19)

    a.pass_and_halt(0x600D0001)
    await run_self_checking_program(dut, a.assemble(), 0x600D0001)


@cocotb.test()
async def test_02_shifts_and_compares(dut):
    """Test SHL/SHLI/SHR/SHRI/SRA/SRAI (incl. 0, 31, masking) and SLT/SLTU/SLTI/SLTIU."""
    await reset_dut(dut)
    a = Asm()

    # Shifts
    a.li32(4, 0x80000001)
    a.shli(6, 4, 0)
    a.check_eq(6, 0x80000001, 1)
    a.shri(6, 4, 0)
    a.check_eq(6, 0x80000001, 2)
    a.srai(6, 4, 0)
    a.check_eq(6, 0x80000001, 3)

    a.shli(6, 4, 1)
    a.check_eq(6, 0x00000002, 4)
    a.shri(6, 4, 1)
    a.check_eq(6, 0x40000000, 5)
    a.srai(6, 4, 1)
    a.check_eq(6, 0xC0000000, 6)
    a.srai(6, 4, 31)
    a.check_eq(6, 0xFFFFFFFF, 7)
    a.shri(6, 4, 31)
    a.check_eq(6, 0x00000001, 8)
    a.li(5, 1)
    a.shli(6, 5, 31)
    a.check_eq(6, 0x80000000, 9)

    # Positive SRAI (sign bit 0 -> zero fill)
    a.li32(4, 0x40000000)
    a.srai(6, 4, 4)
    a.check_eq(6, 0x04000000, 10)

    # Register shifts with upper bits set in Rc (tests [4:0] masking)
    a.li32(4, 0x8000F000)
    a.li32(5, 0xFFFFFFE4)  # low 5 bits = 4
    a.shl(6, 4, 5)
    a.check_eq(6, 0x000F0000, 11)
    a.shr(6, 4, 5)
    a.check_eq(6, 0x08000F00, 12)
    a.sra(6, 4, 5)
    a.check_eq(6, 0xF8000F00, 13)

    # Signed vs Unsigned compares
    a.li32(4, 0xFFFFFFFF)  # -1 signed / 0xFFFFFFFF unsigned
    a.li(5, 1)
    a.slt(6, 4, 5)   # -1 < 1 -> 1
    a.check_eq(6, 1, 14)
    a.sltu(6, 4, 5)  # 0xFFFFFFFF < 1 -> 0
    a.check_eq(6, 0, 15)
    a.slt(6, 5, 4)   # 1 < -1 -> 0
    a.check_eq(6, 0, 16)
    a.sltu(6, 5, 4)  # 1 < 0xFFFFFFFF -> 1
    a.check_eq(6, 1, 17)

    # Signed overflow boundary: 0x80000000 < 0x7FFFFFFF
    a.li32(4, 0x80000000)
    a.li32(5, 0x7FFFFFFF)
    a.slt(6, 4, 5)
    a.check_eq(6, 1, 18)
    a.sltu(6, 4, 5)
    a.check_eq(6, 0, 19)
    a.slt(6, 4, 4)   # equal -> 0
    a.check_eq(6, 0, 20)
    a.sltu(6, 4, 4)
    a.check_eq(6, 0, 21)

    # SLTI & SLTIU (both sign-extend imm16 in CPU32_Core)
    a.li32(4, 0xFFFFFFFB)  # -5
    a.slti(6, 4, -1)       # -5 < -1 -> 1
    a.check_eq(6, 1, 22)
    a.slti(6, 0, -1)       # 0 < -1 -> 0
    a.check_eq(6, 0, 23)
    a.li(5, 5)
    a.sltiu(6, 5, -1)      # 5 < 0xFFFFFFFF -> 1
    a.check_eq(6, 1, 24)
    a.li32(4, 0xFFFFFFFF)
    a.sltiu(6, 4, -1)      # 0xFFFFFFFF < 0xFFFFFFFF -> 0
    a.check_eq(6, 0, 25)

    a.pass_and_halt(0x600D0002)
    await run_self_checking_program(dut, a.assemble(), 0x600D0002)


@cocotb.test()
async def test_03_mul_div_mod(dut):
    """Test MUL (signed/overflow/aliasing), DIV, DIVU, MOD, MODU (all sign combos + div-by-0)."""
    await reset_dut(dut)
    a = Asm()

    # MUL
    a.li32(4, 0x12345678)
    a.mul(6, 4, 0)
    a.check_eq(6, 0, 1)
    a.mul(6, 0, 4)
    a.check_eq(6, 0, 2)

    a.li32(4, 0x00012345)
    a.li(5, 0x6789)
    a.mul(6, 4, 5)  # (0x12345 * 0x6789) & 0xFFFFFFFF = 0x7650F4AD
    a.check_eq(6, (0x12345 * 0x6789) & 0xFFFFFFFF, 3)

    a.li32(4, (-7) & 0xFFFFFFFF)
    a.li(5, 13)
    a.mul(6, 4, 5)
    a.check_eq(6, (-91) & 0xFFFFFFFF, 4)

    a.li32(4, (-12) & 0xFFFFFFFF)
    a.li32(5, (-11) & 0xFFFFFFFF)
    a.mul(6, 4, 5)
    a.check_eq(6, 132, 5)

    # MUL destination aliasing (ra == rb, ra == rb == rc)
    a.li(5, 9)
    a.li(6, 12)
    a.mul(5, 5, 6)
    a.check_eq(5, 108, 6)
    a.li(5, 11)
    a.mul(5, 5, 5)
    a.check_eq(5, 121, 7)

    a.li32(4, 0xFFFFFFFF)
    a.mul(6, 4, 4)  # (-1)*(-1) = 1
    a.check_eq(6, 1, 8)

    # Signed DIV & MOD across all 4 sign combinations
    a.li(4, 100)
    a.li(5, 7)
    a.li32(7, (-100) & 0xFFFFFFFF)
    a.li32(8, (-7) & 0xFFFFFFFF)

    a.div(6, 4, 5)   # 100 / 7 = 14
    a.check_eq(6, 14, 9)
    a.div(6, 7, 5)   # -100 / 7 = -14
    a.check_eq(6, (-14) & 0xFFFFFFFF, 10)
    a.div(6, 4, 8)   # 100 / -7 = -14
    a.check_eq(6, (-14) & 0xFFFFFFFF, 11)
    a.div(6, 7, 8)   # -100 / -7 = 14
    a.check_eq(6, 14, 12)

    a.mod(6, 4, 5)   # 100 % 7 = 2
    a.check_eq(6, 2, 13)
    a.mod(6, 7, 5)   # -100 % 7 = -2
    a.check_eq(6, (-2) & 0xFFFFFFFF, 14)
    a.mod(6, 4, 8)   # 100 % -7 = 2
    a.check_eq(6, 2, 15)
    a.mod(6, 7, 8)   # -100 % -7 = -2
    a.check_eq(6, (-2) & 0xFFFFFFFF, 16)

    # Edge cases: 0 / -7, INT_MIN / 2, div by 0
    a.div(6, 0, 8)
    a.check_eq(6, 0, 17)
    a.li32(4, 0x80000000)
    a.li(5, 2)
    a.div(6, 4, 5)
    a.check_eq(6, 0xC0000000, 18)

    a.li(4, 123)
    a.div(6, 4, 0)
    a.check_eq(6, 0xFFFFFFFF, 19)
    a.mod(6, 7, 0)   # -100 % 0 = -100
    a.check_eq(6, (-100) & 0xFFFFFFFF, 20)

    # Unsigned DIVU & MODU
    a.li32(4, 0x80000000)
    a.li(5, 3)
    a.divu(6, 4, 5)
    a.check_eq(6, 0x2AAAAAAA, 21)
    a.modu(6, 4, 5)
    a.check_eq(6, 2, 22)

    a.li32(4, 0xFFFFFFFF)
    a.li(5, 10)
    a.divu(6, 4, 5)
    a.check_eq(6, 0x19999999, 23)
    a.modu(6, 4, 5)
    a.check_eq(6, 5, 24)

    a.li(4, 42)
    a.divu(6, 4, 0)
    a.check_eq(6, 0xFFFFFFFF, 25)
    a.modu(6, 4, 0)
    a.check_eq(6, 42, 26)

    a.pass_and_halt(0x600D0003)
    await run_self_checking_program(dut, a.assemble(), 0x600D0003, max_cycles=25000)


@cocotb.test()
async def test_04_branches_and_jumps(dut):
    """Test BEQ/BNE/BLT/BGE/BLTU/BGEU (taken & not-taken), loops, JMP, and JMP_PTR."""
    await reset_dut(dut)
    a = Asm()

    def fwd_taken(op_fn, rb_val, err_id):
        a.li32(1, rb_val)
        ok = a.new_label("ft_ok")
        op_fn(1, 0, ok)
        a.li(30, err_id)
        a.jmp("fail")
        a.label(ok)

    def fwd_nottaken(op_fn, rb_val, err_id):
        a.li32(1, rb_val)
        bad = a.new_label("fnt_bad")
        ok = a.new_label("fnt_ok")
        op_fn(1, 0, bad)
        a.jmp(ok)
        a.label(bad)
        a.li(30, err_id)
        a.jmp("fail")
        a.label(ok)

    def back_taken_r31(op_fn, rb_val, r31_val, err_id):
        a.li32(1, rb_val)
        a.li32(31, r31_val)
        skip = a.new_label("bt_skip")
        hit = a.new_label("bt_hit")
        ok = a.new_label("bt_ok")
        a.jmp(skip)
        a.label(hit)
        a.jmp(ok)
        a.label(skip)
        op_fn(1, 31, hit)  # target behind skip -> offset -1, [15:11] == 31
        a.li(30, err_id)
        a.jmp("fail")
        a.label(ok)

    def back_nottaken_r31(op_fn, rb_val, r31_val, err_id):
        a.li32(1, rb_val)
        a.li32(31, r31_val)
        skip = a.new_label("bnt_skip")
        bad = a.new_label("bnt_bad")
        a.jmp(skip)
        a.label(bad)
        a.li(30, err_id)
        a.jmp("fail")
        a.label(skip)
        op_fn(1, 31, bad)  # target behind skip -> offset -2, [15:11] == 31

    # Forward branches vs R0
    fwd_taken(a.beq, 0, 1)
    fwd_nottaken(a.beq, 1, 2)
    fwd_taken(a.bne, 0xFFFFFFFF, 3)
    fwd_nottaken(a.bne, 0, 4)
    fwd_taken(a.blt, 0x80000000, 5)
    fwd_nottaken(a.blt, 0, 6)
    fwd_taken(a.bge, 0, 7)
    fwd_nottaken(a.bge, 0xFFFFFFFF, 8)
    fwd_nottaken(a.bltu, 0xFFFFFFFF, 9)
    fwd_taken(a.bgeu, 0xFFFFFFFF, 10)

    # Backward branches vs R31 (arbitrary 32-bit comparisons)
    back_taken_r31(a.beq, 0x12345678, 0x12345678, 11)
    back_nottaken_r31(a.beq, 0x12345678, 0x12345679, 12)
    back_taken_r31(a.bne, 5, 6, 13)
    back_nottaken_r31(a.bne, 5, 5, 14)

    # Signed vs Unsigned boundaries: 0x80000000 vs 0x7FFFFFFF, -1 vs 1
    back_taken_r31(a.blt, 0x80000000, 0x7FFFFFFF, 15)
    back_nottaken_r31(a.blt, 0x7FFFFFFF, 0x80000000, 16)
    back_nottaken_r31(a.blt, 42, 42, 17)
    back_taken_r31(a.bge, 42, 42, 18)
    back_nottaken_r31(a.bge, 0xFFFFFFFF, 1, 19)

    back_taken_r31(a.bltu, 1, 0xFFFFFFFF, 20)
    back_nottaken_r31(a.bltu, 0xFFFFFFFF, 1, 21)
    back_taken_r31(a.bgeu, 0xFFFFFFFF, 1, 22)
    back_nottaken_r31(a.bgeu, 1, 0xFFFFFFFF, 23)

    # Loop summing 1..10 = 55
    a.li(1, 1)
    a.li(3, 0)
    a.li(31, 11)
    loop = a.new_label("sum_loop")
    a.label(loop)
    a.add(3, 3, 1)
    a.addi(1, 1, 1)
    a.blt(1, 31, loop)
    a.check_eq(3, 55, 24)

    # Forward + Backward JMP
    jmp_fwd = a.new_label("jmp_fwd")
    jmp_back = a.new_label("jmp_back")
    jmp_after = a.new_label("jmp_after")
    a.jmp(jmp_fwd)
    a.li(30, 25); a.jmp("fail")
    a.label(jmp_back)
    a.li(4, 0xBEEF)
    a.jmp(jmp_after)
    a.li(30, 26); a.jmp("fail")
    a.label(jmp_fwd)
    a.jmp(jmp_back)
    a.li(30, 27); a.jmp("fail")
    a.label(jmp_after)
    a.check_eq(4, 0xBEEF, 28)

    # Indirect JMP_PTR
    jptr_t = a.new_label("jptr_t")
    a.li_label(5, jptr_t)
    a.jmp_ptr(5)
    a.li(30, 29); a.jmp("fail")
    a.label(jptr_t)
    a.li(6, 0xCAFE)
    a.check_eq(6, 0xCAFE, 30)

    a.pass_and_halt(0x600D0004)
    await run_self_checking_program(dut, a.assemble(), 0x600D0004)


@cocotb.test()
async def test_05_mem_stack_call_recursion(dut):
    """Test non-zero SPI load, LW/SW (+/- offsets), PUSH/POP/SP, CALL/CALL_PTR/RET, recursion."""
    await reset_dut(dut)

    # Pre-load data words at SRAM 0xA0..0xA3 over SPI
    preload = [0x11223344, 0xAABBCCDD, 0x00000000, 0xFFFFFFFF]
    await spi_write(dut, to_spi_bytes(0xA0, preload), verify_prog_active=True)

    a = Asm()

    # Check initial SP == 0x100
    a.mov(4, REG_SP)
    a.check_eq(4, 0x0100, 1)

    # Verify SPI preloaded SRAM contents via LW (+/- offsets)
    a.li(5, 0xA2)
    a.lw(6, 5, -2)  # 0xA0
    a.check_eq(6, 0x11223344, 2)
    a.lw(6, 5, -1)  # 0xA1
    a.check_eq(6, 0xAABBCCDD, 3)
    a.lw(6, 5, 0)   # 0xA2
    a.check_eq(6, 0x00000000, 4)
    a.lw(6, 5, 1)   # 0xA3
    a.check_eq(6, 0xFFFFFFFF, 5)

    # SW overwrite with negative & positive offset
    a.li32(7, 0xCAFEBABE)
    a.sw(7, 5, -2)  # mem[0xA0] = 0xCAFEBABE
    a.li32(8, 0x13572468)
    a.sw(8, 5, 2)   # mem[0xA4] = 0x13572468
    a.lw(6, 5, -2)
    a.check_eq(6, 0xCAFEBABE, 6)
    a.lw(6, 5, 2)
    a.check_eq(6, 0x13572468, 7)

    # PUSH / POP + direct SRAM stack inspection
    a.li32(7, 0x1111AAAA)
    a.li32(8, 0x2222BBBB)
    a.li32(9, 0x3333CCCC)
    a.push(7)
    a.push(8)
    a.push(9)
    a.mov(4, REG_SP)
    a.check_eq(4, 0x00FD, 8)
    a.lw(6, 0, 0xFF)
    a.check_eq(6, 0x1111AAAA, 9)
    a.lw(6, 0, 0xFE)
    a.check_eq(6, 0x2222BBBB, 10)
    a.lw(6, 0, 0xFD)
    a.check_eq(6, 0x3333CCCC, 11)

    a.pop(10)
    a.pop(11)
    a.pop(12)
    a.check_eq(10, 0x3333CCCC, 12)
    a.check_eq(11, 0x2222BBBB, 13)
    a.check_eq(12, 0x1111AAAA, 14)
    a.mov(4, REG_SP)
    a.check_eq(4, 0x0100, 15)

    # Nested CALL -> CALL_PTR -> RET -> RET
    a.li(1, 10)
    a.call("sub_a")
    a.check_eq(1, 45, 16)  # (10 + 5) * 3 = 45
    a.mov(4, REG_SP)
    a.check_eq(4, 0x0100, 17)

    # Recursive factorial: fact(6) = 720
    a.li(1, 6)
    a.call("fact")
    a.check_eq(3, 720, 18)
    a.mov(4, REG_SP)
    a.check_eq(4, 0x0100, 19)

    a.pass_and_halt(0x600D0005)

    # Subroutines
    a.label("sub_a")
    a.addi(1, 1, 5)
    a.li_label(13, "sub_b")
    a.call_ptr(13)
    a.ret()

    a.label("sub_b")
    a.li(14, 3)
    a.mul(1, 1, 14)
    a.ret()

    a.label("fact")
    a.addi(15, 1, -1)
    a.beq(15, 0, "fact_base")
    a.blt(15, 0, "fact_base")
    a.push(1)
    a.addi(1, 1, -1)
    a.call("fact")
    a.pop(1)
    a.mul(3, 1, 3)
    a.ret()
    a.label("fact_base")
    a.li(3, 1)
    a.ret()

    await run_self_checking_program(dut, a.assemble(), 0x600D0005, max_cycles=20000)


@cocotb.test()
async def test_06_io_debug_en_halt_spi(dut):
    """Test OP_IN pins, 32-bit OUT/byte mux, debug PC, en/ena pause, SPI abort/reprogram, illegal op."""
    await reset_dut(dut)

    a = Asm()
    # Read initial IN = 0xA, output handshake 0xA0000001
    a.in_(4)
    a.check_eq(4, 0x0A, 1)
    a.li32(10, 0xA0000001)
    a.out(10)

    # Poll IN until nibble == 0x5
    a.li(31, 0x5)
    wait_5 = a.new_label("wait_5")
    a.label(wait_5)
    a.in_(5)
    a.bne(5, 31, wait_5)
    a.li32(10, 0xB0000002)
    a.out(10)

    # Poll IN until nibble == 0xF
    a.li(31, 0xF)
    wait_f = a.new_label("wait_f")
    a.label(wait_f)
    a.in_(6)
    a.bne(6, 31, wait_f)
    a.li32(10, 0xC0000003)
    a.out(10)

    # Countdown loop during which TB tests ui_in[3] (cpu_en) and ena freezing
    a.li(7, 80)
    a.li(31, 0)
    dly = a.new_label("dly")
    a.label(dly)
    a.addi(7, 7, -1)
    a.bne(7, 31, dly)

    a.li32(10, 0xDEADBEEF)
    a.out(10)
    halt_pc = a.halt()

    # Drive initial nibble 0xA before releasing SPI CS
    set_cpu_in_nibble(dut, 0xA)
    await spi_write(dut, to_spi_bytes(0x00, a.assemble()), verify_prog_active=True)

    # Handshake 1 -> switch to 0x5
    v1 = await wait_out_pulse(dut)
    assert v1 == 0xA0000001, f"Expected 0xA0000001, got 0x{v1:08X}"
    set_cpu_in_nibble(dut, 0x5)

    # Handshake 2 -> switch to 0xF
    v2 = await wait_out_pulse(dut)
    assert v2 == 0xB0000002, f"Expected 0xB0000002, got 0x{v2:08X}"
    set_cpu_in_nibble(dut, 0xF)

    # Handshake 3 -> test cpu_en (ui_in[3]=0) & ena=0 freeze
    v3 = await wait_out_pulse(dut)
    assert v3 == 0xC0000003, f"Expected 0xC0000003, got 0x{v3:08X}"

    # Freeze via ui_in[3] = 0
    set_ui_in_fields(dut, cpu_en=0)
    await ClockCycles(dut.clk, 5)
    pc_frozen_1 = await read_uo_word(dut, debug_pc=True)
    await ClockCycles(dut.clk, 25)
    pc_frozen_2 = await read_uo_word(dut, debug_pc=True)
    assert pc_frozen_1 == pc_frozen_2, f"PC moved while cpu_en=0: {pc_frozen_1} -> {pc_frozen_2}"
    assert (int(dut.uio_out.value) & 1) == 0

    # Resume, run briefly, then freeze via ena = 0
    set_ui_in_fields(dut, cpu_en=1)
    await ClockCycles(dut.clk, 15)
    dut.ena.value = 0
    await ClockCycles(dut.clk, 5)
    pc_ena_1 = await read_uo_word(dut, debug_pc=True)
    await ClockCycles(dut.clk, 20)
    pc_ena_2 = await read_uo_word(dut, debug_pc=True)
    assert pc_ena_1 == pc_ena_2, f"PC moved while ena=0: {pc_ena_1} -> {pc_ena_2}"
    dut.ena.value = 1

    await wait_halt(dut, max_cycles=5000)
    out_final = await read_uo_word(dut, debug_pc=False)
    pc_final = await read_uo_word(dut, debug_pc=True)
    assert out_final == 0xDEADBEEF, f"Expected 0xDEADBEEF, got 0x{out_final:08X}"
    assert pc_final == halt_pc, f"Expected halt PC {halt_pc}, got {pc_final}"

    # Part B: Aborted incomplete SPI transfer must reset SPI FSM cleanly,
    # and reprogramming with an illegal opcode must halt at the illegal instruction's PC.
    await spi_write(dut, [0x00, 0xAA], verify_prog_active=True)  # truncated < 4 data bytes

    b = Asm(with_fail_stub=False)
    b.nop()            # PC 0
    b.nop()            # PC 1
    ill_pc = b.illegal(0x3F)  # PC 2 -> halts in default case
    b.nop()
    await spi_write(dut, to_spi_bytes(0x00, b.assemble()), verify_prog_active=True)
    await wait_halt(dut, max_cycles=200)
    pc_ill = await read_uo_word(dut, debug_pc=True)
    assert pc_ill == ill_pc, f"Illegal opcode halt PC mismatch: expected {ill_pc}, got {pc_ill}"


@cocotb.test()
async def test_07_mmio_cycle_cnt_and_uart(dut):
    """Test MMIO cycle counter, UART baud R/W, UART TX serial frames, UART RX, and RX overrun."""
    await reset_dut(dut)
    baud_div = 10

    a = Asm()
    a.li(10, 0x1000)

    # 1) Cycle counter (0x1000)
    a.lw(11, 10, 0x00)
    for _ in range(8):
        a.nop()
    a.lw(12, 10, 0x00)
    a.sub(13, 12, 11)
    a.slti(14, 13, 20)    # delta >= 20
    a.check_eq(14, 0, 1)
    a.slti(14, 13, 200)   # delta < 200
    a.check_eq(14, 1, 2)

    # 2) UART baud divider default (87) & R/W (10)
    a.lw(11, 10, 0x18)
    a.check_eq(11, 87, 3)
    a.li(11, baud_div)
    a.sw(11, 10, 0x18)
    a.lw(12, 10, 0x18)
    a.check_eq(12, baud_div, 4)

    # 3) UART TX: transmit 3 bytes ['H', 'i', 0xA5]
    tx_bytes = [0x48, 0x69, 0xA5]
    for byte in tx_bytes:
        a.li(31, 0)
        wtx = a.new_label("wtx")
        a.label(wtx)
        a.lw(12, 10, 0x14)
        a.and_imm(12, 12, 1)  # tx_busy
        a.bne(12, 31, wtx)
        a.li(11, byte)
        a.sw(11, 10, 0x10)

    # Wait until last TX completes
    a.li(31, 0)
    wtx_done = a.new_label("wtx_done")
    a.label(wtx_done)
    a.lw(12, 10, 0x14)
    a.and_imm(12, 12, 1)
    a.bne(12, 31, wtx_done)

    # 4) UART RX single byte (0x3C)
    a.li32(11, 0x0000BEE1)
    a.out(11)
    a.li(31, 0)
    wrx = a.new_label("wrx")
    a.label(wrx)
    a.lw(12, 10, 0x14)
    a.and_imm(12, 12, 2)  # rx_valid
    a.beq(12, 31, wrx)
    a.lw(13, 10, 0x10)
    a.check_eq(13, 0x3C, 5)
    a.lw(12, 10, 0x14)
    a.and_imm(12, 12, 2)  # rx_valid must clear on read
    a.check_eq(12, 0, 6)

    # 5) UART RX overrun: signal BEE2, wait ~420 cycles while TB sends 0x55 then 0xAA
    a.li32(11, 0x0000BEE2)
    a.out(11)
    a.li(15, 70)
    a.li(31, 0)
    dly = a.new_label("rx_dly")
    a.label(dly)
    a.addi(15, 15, -1)
    a.bne(15, 31, dly)

    a.lw(12, 10, 0x14)
    a.and_imm(12, 12, 6)  # rx_overrun (4) | rx_valid (2) == 6
    a.check_eq(12, 6, 7)
    a.lw(13, 10, 0x10)
    a.check_eq(13, 0xAA, 8)  # latest received byte kept
    a.lw(12, 10, 0x14)
    a.and_imm(12, 12, 6)  # both cleared on read
    a.check_eq(12, 0, 9)

    a.pass_and_halt(0x600D0007)

    captured_tx = []
    mon_task = cocotb.start_soon(uart_rx_monitor(dut, baud_div, len(tx_bytes), captured_tx))

    await spi_write(dut, to_spi_bytes(0x00, a.assemble()), verify_prog_active=True)

    # Wait for CPU ready for RX byte 1
    rx_ready_1 = await wait_out_pulse(dut)
    assert rx_ready_1 == 0x0000BEE1, f"Unexpected handshake 1: 0x{rx_ready_1:08X}"
    assert captured_tx == tx_bytes, f"UART TX mismatch: expected {tx_bytes}, got {captured_tx}"
    await mon_task

    await ClockCycles(dut.clk, 10)
    await uart_send_byte(dut, baud_div, 0x3C)

    # Wait for CPU ready for overrun burst
    rx_ready_2 = await wait_out_pulse(dut)
    assert rx_ready_2 == 0x0000BEE2, f"Unexpected handshake 2: 0x{rx_ready_2:08X}"
    await uart_send_byte(dut, baud_div, 0x55)
    await ClockCycles(dut.clk, 5)
    await uart_send_byte(dut, baud_div, 0xAA)

    await wait_halt(dut, max_cycles=5000)
    final_out = await read_uo_word(dut, debug_pc=False)
    assert final_out == 0x600D0007, f"UART/MMIO test failed with err_id={final_out} (0x{final_out:08X})"

/*
 * Copyright (c) 2026 Johnny Chen
 * SPDX-License-Identifier: Apache-2.0
 */


`ifndef DEFINES_VH
`define DEFINES_VH

localparam WORD_WIDTH = 32;
localparam INSTRUCT_WIDTH = 32;
localparam ADDR_WIDTH = 8; //for sram

// 6 bits
localparam OPCODE_MSB = 31;
localparam OPCODE_LSB = 26;

//5 bits each
localparam RA_MSB = 25;
localparam RA_LSB = 21;

localparam RB_MSB = 20;
localparam RB_LSB = 16;

localparam RC_MSB = 15;
localparam RC_LSB = 11;

// 16 bit immediate
localparam IMM_MSB = 15;
localparam IMM_LSB = 0;

//26 bits for address
localparam ADDR_MSB = 25;
localparam ADDR_LSB = 0;

// Main Opcodes
//alu operatations
localparam OP_NOP = 4'h0;
localparam OP_ADD = 4'h1;
localparam OP_SUB = 4'h2;
localparam OP_ADDI = 4'h3;

//memory operations and stuff
localparam OP_LOAD = 4'h4;
localparam OP_STORE = 4'h5;
localparam OP_LI = 4'h6;

//branching conditonals
localparam OP_JMP = 4'h7;
localparam OP_JZ = 4'h8;
localparam OP_JNZ = 4'h9;

//bitwise operations
localparam OP_XOR = 4'hA;
localparam OP_AND = 4'hB;
localparam OP_OR = 4'hC;
localparam OP_NOT = 4'hD;

localparam OP_SPECIAL_HALT = 4'hE; //basically halt for now, might reassign later

localparam OP_EXT = 4'hF;
//Extended op codes
localparam SUB_OP_PUSH = 4'h0;
localparam SUB_OP_POP = 4'h1;
localparam SUB_OP_SHL = 4'h2;
localparam SUB_OP_SHR = 4'h3;
localparam SUB_OP_MOV = 4'h4;
localparam SUB_OP_CMP = 4'h5;
localparam SUB_OP_OUT = 4'h6; // output opcode, might remove later tho
localparam SUB_OP_IN = 4'h7;

//stack pointer start
localparam SP_START = 16'h00FF; //grows down

//register stuff
localparam REG_SIZE = 32;
localparam REG_0 = 32'd0;

`endif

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
localparam OP_NOP = 6'h00;
localparam OP_HALT = 6'h01;

localparam OP_ADD = 6'h02;
localparam OP_SUB = 6'h03;
localparam OP_ADDI = 6'h04;
localparam OP_MUL = 6'h05; // possible multiplier if i have time


//bitwise operations
localparam OP_XOR = 6'h06;
localparam OP_AND = 6'h07;
localparam OP_AND_IMM = 6'h08;
localparam OP_OR = 6'h09;
localparam OP_NOT = 6'h0A;


//shifts
localparam OP_SHL = 6'h0B;
localparam OP_SHR = 6'h0C;
localparam OP_SRA = 6'h0D; //signed shift right, implement if i have time

//memory operations and stuff
localparam OP_LOAD = 6'h4;
localparam OP_STORE = 6'h5;
localparam OP_LI = 6'h6;

//branching conditonals
localparam OP_JMP = 6'h7;
localparam OP_JZ = 6'h8;
localparam OP_JNZ = 6'h9;




localparam OP_SPECIAL_HALT = 6'hE; //basically halt for now, might reassign later

localparam OP_EXT = 6'hF;
//Extended op codes
localparam SUB_OP_PUSH = 6'h0;
localparam SUB_OP_POP = 6'h1;

localparam SUB_OP_MOV = 6'h4;
localparam SUB_OP_CMP = 6'h5;
localparam SUB_OP_OUT = 6'h6; // output opcode, might remove later tho
localparam SUB_OP_IN = 6'h7;

//stack pointer start
localparam SP_START = 16'hFF; //grows down

//register stuff
localparam REG_SIZE = 32;
localparam REG_0 = 32'd0;

`endif

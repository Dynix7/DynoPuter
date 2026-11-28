`default_nettype none
`include "defines.vh"

module CPU16_Core(
    input wire clk,
    input wire rst_n,
    input wire en,

    output reg mem_req, // to request a read or write
    output reg mem_wq, // 1 for write and 0 to read
    output reg [WORD_WIDTH-1:0] mem_addr, // the target address

    output reg [WORD_WIDTH-1:0] mem_wdata, //data to write
    input wire [WORD_WIDTH-1:0] mem_rdata, //data to read

    input wire mem_ready, // asserted when memory operation is done

    //IO out and debug
    output reg halt, //high when halted
    output reg out_sig, // pulse when io out
    output reg [WORD_WIDTH-1:0] out_data, //16 bit so might only use first 8 bits or change to [7:0] later
    output reg [WORD_WIDTH-1:0] pc
);

integer i; // for loops and stuff

//state machine for cpu, mostly memory waiting wslop
localparam [2:0]
    STATE_FETCH_REQ = 3'd0,
    STATE_FETCH_WAIT = 3'd1,
    STATE_EXEC = 3'd2,
    STATE_MEM_REQ = 3'd3,
    STATE_MEM_WAIT = 3'd4,
    STATE_HALT = 3'd5;

reg [2:0] state;
reg flag_z; //zero flag
reg flag_c; //carry flag

reg [WORD_WIDTH-1:0] instr; // instruction finally
reg [WORD_WIDTH-1:0] regs [0:REG_SIZE-1];
reg [WORD_WIDTH-1:0] sp; //stack pointer

//Decoding the instruction
wire [3:0] opcode = instr[OPCODE_MSB:OPCODE_LSB]; //opcode mentioned
wire [3:0] sub_opcode = instr[RA_MSB:RA_LSB];

wire [3:0] ra = instr[RA_MSB:RA_LSB];
wire [3:0] rb = instr[RB_MSB:RB_LSB];
wire [3:0] rc = instr[RC_MSB:RC_LSB];

wire[7:0] imm8 = instr[7:0]; //for instructions like ADDI
wire[11:0] addr12 = instr[11:0]; // jump instructions

endmodule
`default_nettype none
`include "defines.vh"

module SRAM_Wrapper(
    input wire clk,
    input wire rst_n,

    input wire mem_req,
    input wire mem_wq, //1 for write and 0 to read
    input wire [7:0] mem_addr,
    input wire [15:0] mem_wdata,
    output wire [15:0] mem_rdata,

    output reg mem_ready
);

wire cen = ~mem_req; //chip enable, oppsite of mem_req
wire gwen = ~(mem_req & mem_wq); // global write enable
wire [7:0] wen = 8'h00; // bit mask all zero cuz write to entire byte

wire [7:0] data_high; // first/high 8 bits of data
wire [7:0] data_low; // second/low 8 bits of data

endmodule
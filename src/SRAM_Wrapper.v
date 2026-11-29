`default_nettype none
`include "defines.vh"

module SRAM_Wrapper(
    input wire clk,
    input wire rst_n,

    input wire mem_req,
    input wire mem_wq,
    input wire [7:0] mem_addr,
    input wire [15:0] mem_wdata,
    output wire [15:0] mem_rdata,

    output reg mem_ready
);

endmodule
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

gf180mcu_ocd_ip_sram__sram256x8m8wm1 SRAM_High(
	.CLK(clk),
	.CEN(cen),
	.GWEN(gwen),
	.WEN(wen),
	.A(mem_addr),
	.D(mem_wdata[15:8]),
	.Q(data_high)
);

gf180mcu_ocd_ip_sram__sram256x8m8wm1 SRAM_Low(
	.CLK(clk),
	.CEN(cen),
	.GWEN(gwen),
	.WEN(wen),
	.A(mem_addr),
	.D(mem_wdata[7:0]),
	.Q(data_low)
);

assign mem_rdata = {data_high, data_low};

endmodule
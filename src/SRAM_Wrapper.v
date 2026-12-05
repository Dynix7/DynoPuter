/*
 * Copyright (c) 2026 Johnny Chen
 * SPDX-License-Identifier: Apache-2.0
 */


`default_nettype none
`include "defines.vh"

module SRAM_Wrapper(
    input wire clk,
    input wire rst_n,

    input wire mem_req,
    input wire mem_wq, //1 for write and 0 to read
    input wire [7:0] mem_addr,
    input wire [31:0] mem_wdata,
    output wire [31:0] mem_rdata,

    output reg mem_ready
);

wire cen = ~mem_req; //chip enable, oppsite of mem_req
wire gwen = ~(mem_req & mem_wq); // global write enable
wire [7:0] wen = (mem_req && mem_wq) ? 8'h00 : 8'hFF; // bit mask all zero cuz write to entire byte when write

wire [7:0] data_byte3; // MSB
wire [7:0] data_byte2;
wire [7:0] data_byte1; // 
wire [7:0] data_byte0; // LSB

reg req_seen;

gf180mcu_ocd_ip_sram__sram256x8m8wm1 sram_inst_3(
	.CLK(clk),
	.CEN(cen),
	.GWEN(gwen),
	.WEN(wen),
	.A(mem_addr),
	.D(mem_wdata[31:24]),
	.Q(data_byte3)
);


gf180mcu_ocd_ip_sram__sram256x8m8wm1 sram_inst_2(
	.CLK(clk),
	.CEN(cen),
	.GWEN(gwen),
	.WEN(wen),
	.A(mem_addr),
	.D(mem_wdata[23:16]),
	.Q(data_byte2)
);

gf180mcu_ocd_ip_sram__sram256x8m8wm1 sram_inst_1(
	.CLK(clk),
	.CEN(cen),
	.GWEN(gwen),
	.WEN(wen),
	.A(mem_addr),
	.D(mem_wdata[15:8]),
	.Q(data_byte1)
);

gf180mcu_ocd_ip_sram__sram256x8m8wm1 sram_inst_0(

	.CLK(clk),
	.CEN(cen),
	.GWEN(gwen),
	.WEN(wen),
	.A(mem_addr),
	.D(mem_wdata[7:0]),
	.Q(data_byte0)
);

assign mem_rdata = {data_byte3, data_byte2, data_byte1, data_byte0};

always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
        mem_ready <= 1'b0; // reset to zero 
        req_seen <= 1'b0;
    end else begin
        mem_ready <= 1'b0; //defualt no signal

        if (!mem_req) begin
            req_seen <= 1'b0; // no request = not seen
        end

        if (mem_req && !req_seen) begin // if request and not seen then it'll be processed by next clk
            req_seen <= 1'b1;
            mem_ready <= 1'b1;
        end
    end
end

endmodule
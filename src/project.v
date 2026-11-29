/*
 * Copyright (c) 2026 Johnny Chen
 * SPDX-License-Identifier: Apache-2.0
 */

`default_nettype none
`include "defines.vh"

module tt_um_Dynoputer (
    `ifdef USE_POWER_PINS
    inout wire VPWR,
    inout wire VGND,
    `endif
    input  wire [7:0] ui_in,    // Dedicated inputs
    output wire [7:0] uo_out,   // Dedicated outputs
    input  wire [7:0] uio_in,   // IOs: Input path
    output wire [7:0] uio_out,  // IOs: Output path
    output wire [7:0] uio_oe,   // IOs: Enable path (active high: 0=input, 1=output)
    input  wire       ena,      // always 1 when the design is powered, so you can ignore it
    input  wire       clk,      // clock
    input  wire       rst_n     // reset_n - low to reset
);

  wire spi_cs_n = ui_in[0];
  wire spi_sclk = ui_in[1];
  wire spi_mosi = ui_in[2];
  wire cpu_en_input = ui_in[3];
  wire byte_select = ui_in[4]; // 0 for low byte output and 1 for high byte output
  wire debug_select = ui_in[5]; // 1 for pc on the out

  wire cpu_run_en = ena && cpu_en_input;

  assign uio_oe = 8'b11111111; // all set to output


  // itneterconnect wires
  // SPI Programming
  wire prog_active;
  wire prog_mem_req;
  wire prog_mem_wq;
  wire [ADDR_WIDTH-1:0] prog_mem_addr;
  wire [WORD_WIDTH-1:0] prog_mem_wdata;
  
  //cpu memory wires
  wire cpu_mem_req;
  wire cpu_mem_wq;
  wire [15:0] cpu_mem_addr; //REMINDER to truncate down to a byte
  wire [WORD_WIDTH-1:0] cpu_mem_wdata;

  //sram wires
  wire [WORD_WIDTH-1:0] sram_rdata;
  wire sram_ready;

  //cpu outputs
  wire cpu_halt;
  wire cpu_out_sig;
  wire [15:0] cpu_out_data;
  wire [15:0] cpu_pc;

  // switching between who has control over sram (programmer vs cpu)
  wire mem_req = prog_active ? prog_mem_req : cpu_mem_req;
  wire mem_wq = prog_active ? prog_mem_wq : cpu_mem_wq;
  wire [7:0] mem_addr = prog_active ? prog_mem_addr : cpu_mem_addr[7:0];
  wire [15:0] mem_wdata = prog_active ? prog_mem_wdata : cpu_mem_wdata;
  
  wire cpu_rst_n = rst_n && !prog_active; // resets when programmer active
  

  SPI_Programmer spi_programmer(
    .clk(clk),
    .rst_n(rst_n),
    .spi_cs_n(spi_cs_n),
    .spi_sclk(spi_sclk),
    .spi_mosi(spi_mosi),
    
    .prog_active(prog_active),

    .mem_req(prog_mem_req),
    .mem_wq(prog_mem_wq),
    .mem_addr(prog_mem_addr),
    .mem_wdata(prog_mem_wdata),
    .mem_ready(sram_ready)
  );

  CPU16_Core cpu_main(
    .clk(clk),
    .rst_n(cpu_rst_n),
    .en(cpu_run_en),

    .mem_req(cpu_mem_req),
    .mem_wq(cpu_mem_wq),
    .mem_addr(cpu_mem_addr),

    .mem_wdata(cpu_mem_wdata),
    .mem_rdata(sram_rdata),

    .mem_ready(sram_ready),

    .halt(cpu_halt),
    .out_sig(cpu_out_sig),
    .out_data(cpu_out_data),
    .pc(cpu_pc)
  );

  SRAM_Wrapper u_sram_ctrl (
    `ifdef USE_POWER_PINS
    .VPWR(VPWR),
    .VGND(VGND),
    `endif
    .clk(clk),
    .rst_n(rst_n),

    .mem_req(mem_req),
    .mem_wq(mem_wq),
    .mem_addr(mem_addr),
    .mem_wdata(mem_wdata),
    .mem_rdata(sram_rdata),
    
    .mem_ready(sram_ready)
  );

  reg [15:0] latched_out_data;

  always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      latched_out_data <= 16'h0000;
    end else if (cpu_out_sig) begin
      latched_out_data <= cpu_out_data;
    end
  end

  wire [7:0] selected_out_byte = byte_select ? latched_out_data[15:8] : latched_out_data[7:0];
  wire [7:0] selected_pc_byte = byte_select ? cpu_pc[15:8] : cpu_pc[7:0]; // ngl kinda no point in this cuz max at 255

  assign uo_out = debug_select ? selected_pc_byte : selected_out_byte;

  assign uio_out[0] = cpu_halt;
  assign uio_out[1] = cpu_out_sig;
  assign uio_out[2] = prog_active;
  assign uio_out[3] = sram_ready;
  assign uio_out[7:4] = cpu_pc[3:0]; 

  // List all unused inputs to prevent warnings
  wire _unused = &{ena, clk, rst_n, 1'b0};

endmodule

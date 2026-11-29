/*
 * Copyright (c) 2026 Johnny Chen
 * SPDX-License-Identifier: Apache-2.0
 */

`default_nettype none
`include "defines.vh"

module SPI_Programmer(
    input wire clk,
    input wire rst_n,

    input wire spi_cs_n, // chip select
    input wire spi_sclk, //spi clock
    input wire spi_mosi, // data in

    output wire prog_active,

    output reg mem_req,
    output reg mem_wq,
    output reg [ADDR_WIDTH-1:0] mem_addr,
    output reg [WORD_WIDTH-1:0] mem_wdata,
    input wire mem_ready

);


endmodule
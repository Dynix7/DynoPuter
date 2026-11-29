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

    //memory stuff
    output reg mem_req,
    output reg mem_wq,
    output reg [ADDR_WIDTH-1:0] mem_addr,
    output reg [WORD_WIDTH-1:0] mem_wdata,
    input wire mem_ready

);

// registers to store past states to detect edge
reg [2:0] cs_sync;
reg [2:0] sclk_sync;
reg [1:0] mosi_sync;

always @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin //resets to base state
         cs_sync <= 3'b111; //all high aka nothing cuz its active low
         sclk_sync <= 2'b000;
         mosi_sync <= 2'b00;
    end else begin
        //stores the most recent result/signal in LSB
        cs_sync <= {cs_sync[1:0], spi_cs_n};
        sclk_sync <= {sclk_sync[1:0], spi_sclk};
        mosi_sync <= {mosi_sync[0], spi_mosi};
    end
end

endmodule
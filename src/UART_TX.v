/*
 * Copyright (c) 2026 Johnny Chen
 * SPDX-License-Identifier: Apache-2.0
 */

`default_nettype none

module UART_TX (
    input  wire clk,
    input  wire rst_n,
    input  wire tx_start,
    input  wire [7:0] tx_data,
    input  wire [15:0] baud_div,
    output reg  tx,
    output wire tx_busy
);

    reg busy_reg;
    reg [8:0] shift_reg; // {stop_bit(1), data[7:0]}
    reg [3:0] bit_cnt;
    reg [15:0] baud_cnt;

    assign tx_busy = busy_reg | tx_start;

endmodule
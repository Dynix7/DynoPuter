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



endmodule
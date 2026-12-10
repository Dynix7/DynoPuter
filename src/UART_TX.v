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

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            tx        <= 1'b1; // idle is high
            busy_reg  <= 1'b0;
            shift_reg <= 9'h1FF;
            bit_cnt   <= 4'd0;
            baud_cnt  <= 16'd0;

        end else if (!busy_reg) begin
            tx <= 1'b1;
            if (tx_start) begin
                busy_reg <= 1'b1;
                tx <= 1'b0; // start bit
                shift_reg <= {1'b1, tx_data};
                bit_cnt <= 4'd9; // 8 data bits + 1 stop bit
                baud_cnt <= 16'd0;
            end
        end
    end
endmodule
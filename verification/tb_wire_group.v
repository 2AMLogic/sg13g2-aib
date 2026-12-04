// Bench top for two aib_wire_group instances, in the style of tb_datapath.v:
// per group the channel is a zero-delay wire from tx_pin back to rx_pin, and
// rx_clk is clk delayed by a quarter cycle. The groups share clk, rst_n, sdr
// and l1, and take one oe each. INJECT_TIED_OE (negative control) ties group
// b's enable to group a's.
`timescale 1ns/1ps

module tb_wire_group #(
    parameter N = 20
) (
    input  wire         clk,
    input  wire         rst_n,
    input  wire         sdr,
    input  wire         l1,
    input  wire         oe_a,
    input  wire         oe_b,
    input  wire [N-1:0] tx_d0_a,
    input  wire [N-1:0] tx_d1_a,
    input  wire [N-1:0] tx_d0_b,
    input  wire [N-1:0] tx_d1_b,
    output wire [N-1:0] tx_pin_a,
    output wire [N-1:0] tx_pin_b,
    output wire         rx_clk,
    output wire [N-1:0] rx_q0_a,
    output wire [N-1:0] rx_q1_a,
    output wire [N-1:0] rx_q0_b,
    output wire [N-1:0] rx_q1_b
);
    assign #2.5 rx_clk = clk;

    aib_wire_group #(.N(N)) u_a (
        .clk(clk), .rx_clk(rx_clk), .rst_n(rst_n), .sdr(sdr), .l1(l1), .oe(oe_a),
        .tx_d0(tx_d0_a), .tx_d1(tx_d1_a), .tx_pin(tx_pin_a), .rx_pin(tx_pin_a),
        .rx_q0(rx_q0_a), .rx_q1(rx_q1_a));

`ifdef INJECT_TIED_OE
    aib_wire_group #(.N(N)) u_b (
        .clk(clk), .rx_clk(rx_clk), .rst_n(rst_n), .sdr(sdr), .l1(l1), .oe(oe_a),
        .tx_d0(tx_d0_b), .tx_d1(tx_d1_b), .tx_pin(tx_pin_b), .rx_pin(tx_pin_b),
        .rx_q0(rx_q0_b), .rx_q1(rx_q1_b));
`else
    aib_wire_group #(.N(N)) u_b (
        .clk(clk), .rx_clk(rx_clk), .rst_n(rst_n), .sdr(sdr), .l1(l1), .oe(oe_b),
        .tx_d0(tx_d0_b), .tx_d1(tx_d1_b), .tx_pin(tx_pin_b), .rx_pin(tx_pin_b),
        .rx_q0(rx_q0_b), .rx_q1(rx_q1_b));
`endif
endmodule

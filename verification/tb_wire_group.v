// Bench top for two aib_wire_group instances, in the style of tb_datapath.v:
// per group the channel is a zero-delay wire from tx_pin back to rx_pin, and
// rx_clk is clk delayed by a quarter cycle. rx_ext_en drives each group's
// rx_pin from rx_ext_a / rx_ext_b instead, so the receive path can be fed a
// pattern that is not the group's own TX data. The groups share clk, rst_n,
// sdr and dig_loop, and take one oe and one pull_sel each; each returns the
// pun and pd its cells get. INJECT_TIED_OE (negative control) ties group b's
// enable to group a's; INJECT_TIED_PULL does the same to its pull selection.
`timescale 1ns/1ps

module tb_wire_group #(
    parameter N = 20
) (
    input  wire         clk,
    input  wire         rst_n,
    input  wire         sdr,
    input  wire         dig_loop,
    input  wire         rx_ext_en,
    input  wire [N-1:0] rx_ext_a,
    input  wire [N-1:0] rx_ext_b,
    input  wire         oe_a,
    input  wire         oe_b,
    input  wire [1:0]   pull_sel_a,
    input  wire [1:0]   pull_sel_b,
    input  wire [N-1:0] tx_d0_a,
    input  wire [N-1:0] tx_d1_a,
    input  wire [N-1:0] tx_d0_b,
    input  wire [N-1:0] tx_d1_b,
    output wire [N-1:0] tx_pin_a,
    output wire [N-1:0] tx_pin_b,
    output wire         pun_a,
    output wire         pd_a,
    output wire         pun_b,
    output wire         pd_b,
    output wire         rx_clk,
    output wire [N-1:0] rx_q0_a,
    output wire [N-1:0] rx_q1_a,
    output wire [N-1:0] rx_q0_b,
    output wire [N-1:0] rx_q1_b
);
    assign #2.5 rx_clk = clk;
    wire [N-1:0] rx_pin_a = rx_ext_en ? rx_ext_a : tx_pin_a;
    wire [N-1:0] rx_pin_b = rx_ext_en ? rx_ext_b : tx_pin_b;
`ifdef INJECT_TIED_OE
    wire oe_group_b = oe_a;
`else
    wire oe_group_b = oe_b;
`endif
`ifdef INJECT_TIED_PULL
    wire [1:0] pull_sel_group_b = pull_sel_a;
`else
    wire [1:0] pull_sel_group_b = pull_sel_b;
`endif

    aib_wire_group #(.N(N)) u_a (
        .clk(clk), .rx_clk(rx_clk), .rst_n(rst_n), .sdr(sdr), .dig_loop(dig_loop), .oe(oe_a),
        .pull_sel(pull_sel_a), .tx_d0(tx_d0_a), .tx_d1(tx_d1_a), .tx_pin(tx_pin_a), .pun(pun_a), .pd(pd_a),
        .rx_pin(rx_pin_a), .rx_q0(rx_q0_a), .rx_q1(rx_q1_a));

    aib_wire_group #(.N(N)) u_b (
        .clk(clk), .rx_clk(rx_clk), .rst_n(rst_n), .sdr(sdr), .dig_loop(dig_loop), .oe(oe_group_b),
        .pull_sel(pull_sel_group_b), .tx_d0(tx_d0_b), .tx_d1(tx_d1_b), .tx_pin(tx_pin_b), .pun(pun_b), .pd(pd_b),
        .rx_pin(rx_pin_b), .rx_q0(rx_q0_b), .rx_q1(rx_q1_b));
endmodule

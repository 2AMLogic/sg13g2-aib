// One wire group at its pins: an aib_datapath instance, the enable of the
// group's TX cells (T-28, DR-0032) and the selection of their weak pull (T-28,
// DR-0036). `oe` is the per-group output enable: with oe = 1 the group's TX
// pins follow the serializer, with oe = 0 they are released. The release is
// the aib_tx_data cell's output stage, gated by its OE pin
// (design/aib_tx_data.spice); tx_pin stands in for that stage's enable and for
// nothing else about the cell. The serializer output, tx_wire, is the cells'
// DIN and stays two-state, so the dig_loop digital loopback (which samples
// tx_wire ahead of the pins) does not depend on oe. The datapath is not
// re-synthesized behind this wrapper: aib_channel_dir stays the netlist top.
// `pull_sel` selects the weak pull the released pins get, for the whole column:
// every TX cell there shares one PUN and one PD net, the clock pair included.
// pun and pd are those cell inputs: the pull-up is on at pun = 0, the pull-down
// at pd = 1. 00 selects the weak pull-down, the power-up and reset setting,
// which the caller supplies as it supplies oe = 0; 01 the weak pull-up; 10 no
// pull; 11 is unused and selects the pull-down. With oe = 1 both pulls are off.
// The pair is never 01, which ties VDDIO to VSS through both pull resistors
// (DR-0032 point 6). tx_pin stays z when released: the pull's strength is
// T-28's SIM leg, not this model.
// INJECT_NO_RELEASE (negative control): the enable never reaches the pins.
// INJECT_PULL_IGNORES_OE: the selected pull stays on with oe = 1.
// INJECT_BOTH_PULLS: the pull-up request turns on both pulls.
// INJECT_SKEWED_PULLS: pd lags pun by 1 ns at every change.
`timescale 1ns/1ps

module aib_wire_group #(
    parameter N = 20
) (
    input  wire         clk,
    input  wire         rx_clk,
    input  wire         rst_n,
    input  wire         sdr,
    input  wire         dig_loop,
    input  wire         oe,
    input  wire [1:0]   pull_sel,
    input  wire [N-1:0] tx_d0,
    input  wire [N-1:0] tx_d1,
    output wire [N-1:0] tx_pin,
    output wire         pun,
    output wire         pd,
    input  wire [N-1:0] rx_pin,
    output wire [N-1:0] rx_q0,
    output wire [N-1:0] rx_q1
);
    localparam [1:0] PULL_DOWN = 2'b00, PULL_UP = 2'b01, PULL_NONE = 2'b10;
    wire [N-1:0] tx_wire;

    aib_datapath #(.N(N)) u_datapath (
        .clk(clk), .rx_clk(rx_clk), .rst_n(rst_n), .sdr(sdr), .dig_loop(dig_loop),
        .tx_d0(tx_d0), .tx_d1(tx_d1), .tx_wire(tx_wire),
        .rx_wire(rx_pin), .rx_q0(rx_q0), .rx_q1(rx_q1));

`ifdef INJECT_NO_RELEASE
    assign tx_pin = tx_wire;
`else
    assign tx_pin = oe ? tx_wire : {N{1'bz}};
`endif

    wire sel_up = pull_sel == PULL_UP;
    wire sel_none = pull_sel == PULL_NONE;
    wire [1:0] decoded = oe ? 2'b10 : sel_up ? 2'b00 : sel_none ? 2'b10 : 2'b11;
`ifdef INJECT_PULL_IGNORES_OE
    assign {pun, pd} = sel_up ? 2'b00 : sel_none ? 2'b10 : 2'b11;
`elsif INJECT_BOTH_PULLS
    assign {pun, pd} = oe ? 2'b10 : sel_up ? 2'b01 : sel_none ? 2'b10 : 2'b11;
`elsif INJECT_SKEWED_PULLS
    assign pun = decoded[1];
    assign #1 pd = decoded[0];
`else
    assign {pun, pd} = decoded;
`endif
endmodule

// One wire group at its pins: an aib_datapath instance and the enable of the
// group's TX cells (T-28, DR-0032). `oe` is the per-group output enable: with
// oe = 1 the group's TX pins follow the serializer, with oe = 0 they are
// released. The release is the aib_tx_data cell's output stage, gated by its
// OE pin (design/aib_tx_data.spice); tx_pin stands in for that stage's enable
// and for nothing else about the cell. The serializer output, tx_wire, is the
// cells' DIN and stays two-state, so the dig_loop digital loopback (which samples
// tx_wire ahead of the pins) does not depend on oe. The datapath is not
// re-synthesized behind this wrapper: aib_channel_dir stays the netlist top.
// INJECT_NO_RELEASE (negative control): the enable never reaches the pins.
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
    input  wire [N-1:0] tx_d0,
    input  wire [N-1:0] tx_d1,
    output wire [N-1:0] tx_pin,
    input  wire [N-1:0] rx_pin,
    output wire [N-1:0] rx_q0,
    output wire [N-1:0] rx_q1
);
    wire [N-1:0] tx_wire;

    aib_datapath #(.N(N)) u_datapath (
        .clk(clk), .rx_clk(rx_clk), .rst_n(rst_n), .sdr(sdr), .l1(dig_loop),
        .tx_d0(tx_d0), .tx_d1(tx_d1), .tx_wire(tx_wire),
        .rx_wire(rx_pin), .rx_q0(rx_q0), .rx_q1(rx_q1));

`ifdef INJECT_NO_RELEASE
    assign tx_pin = tx_wire;
`else
    assign tx_pin = oe ? tx_wire : {N{1'bz}};
`endif
endmodule

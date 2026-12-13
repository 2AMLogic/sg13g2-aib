// One 20 + 2 channel direction (T-05 placement, DR-0024 points 1 and 4): two
// tx_remap ahead of the TX input register, the 22-wire aib_datapath, and two
// rx_remap behind the RX output register. Both remaps are combinational logic
// in the half-rate clock domain; the serialized path inside the slices is
// aib_datapath's, unchanged. TX and RX take separate {en, pos} selections
// because a chiplet's TX and RX belong to different channel directions.
// Function only, in the test configuration (zero-delay wire, ideal rx_clk):
// not repair on a real channel, and not in the committed netlist (#247).
`timescale 1ns/1ps

module aib_channel_dir (
    input  wire        clk,
    input  wire        rx_clk,
    input  wire        rst_n,
    input  wire        sdr,
    input  wire        dig_loop,
    input  wire        tx_en,
    input  wire [4:0]  tx_pos,
    input  wire        rx_en,
    input  wire [4:0]  rx_pos,
    input  wire [19:0] tx_d0,
    input  wire [19:0] tx_d1,
    output wire [21:0] tx_wire,
    input  wire [21:0] rx_wire,
    output wire [19:0] rx_q0,
    output wire [19:0] rx_q1
);
    wire [21:0] tx_w0, tx_w1, rx_w0, rx_w1;

    tx_remap u_tx_remap_d0 (.d(tx_d0), .en(tx_en), .pos(tx_pos), .w(tx_w0));
    tx_remap u_tx_remap_d1 (.d(tx_d1), .en(tx_en), .pos(tx_pos), .w(tx_w1));

    aib_datapath #(.N(22)) u_datapath (
        .clk(clk), .rx_clk(rx_clk), .rst_n(rst_n), .sdr(sdr), .dig_loop(dig_loop),
        .tx_d0(tx_w0), .tx_d1(tx_w1), .tx_wire(tx_wire),
        .rx_wire(rx_wire), .rx_q0(rx_w0), .rx_q1(rx_w1));

    rx_remap u_rx_remap_q0 (.w(rx_w0), .en(rx_en), .pos(rx_pos), .q(rx_q0));
    rx_remap u_rx_remap_q1 (.w(rx_w1), .en(rx_en), .pos(rx_pos), .q(rx_q1));
endmodule

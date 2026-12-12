// Bench top for aib_channel_dir, in the style of tb_datapath.v: the channel is
// a zero-delay wire, rx_clk is clk delayed by a quarter cycle (an ideal
// stand-in for the DLL's eye-centring, not a model of the DLL), `decoy` drives
// rx_wire with the inverse of tx_wire so a loopback that is not selected is
// visible, and `ext_en` lets the bench drive rx_wire directly for the RX
// latency measurement. On top of that, tb_top.v's per-wire fault injection
// between tx_wire and rx_wire: `fmask` selects wires to corrupt; `fmode` 0 = X,
// 1 = stuck-0, 2 = stuck-1.
`timescale 1ns/1ps

module tb_channel_dir (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        sdr,
    input  wire        dig_loop,
    input  wire        decoy,
    input  wire        ext_en,
    input  wire [21:0] ext_wire,
    input  wire [21:0] fmask,
    input  wire [1:0]  fmode,
    input  wire        tx_en,
    input  wire [4:0]  tx_pos,
    input  wire        rx_en,
    input  wire [4:0]  rx_pos,
    input  wire [19:0] tx_d0,
    input  wire [19:0] tx_d1,
    output wire [21:0] tx_wire,
    output wire        rx_clk,
    output wire [19:0] rx_q0,
    output wire [19:0] rx_q1
);
    assign #2.5 rx_clk = clk;
    wire [21:0] channel = ext_en ? ext_wire : (decoy ? ~tx_wire : tx_wire);

    wire [21:0] rx_wire;
    genvar i;
    generate
        for (i = 0; i < 22; i = i + 1) begin : g_fault
            assign rx_wire[i] = !fmask[i] ? channel[i]
                              : (fmode == 2'd0) ? 1'bx : (fmode == 2'd1) ? 1'b0 : 1'b1;
        end
    endgenerate

    aib_channel_dir dut (.clk(clk), .rx_clk(rx_clk), .rst_n(rst_n), .sdr(sdr), .dig_loop(dig_loop),
                         .tx_en(tx_en), .tx_pos(tx_pos), .rx_en(rx_en), .rx_pos(rx_pos),
                         .tx_d0(tx_d0), .tx_d1(tx_d1), .tx_wire(tx_wire),
                         .rx_wire(rx_wire), .rx_q0(rx_q0), .rx_q1(rx_q1));
endmodule

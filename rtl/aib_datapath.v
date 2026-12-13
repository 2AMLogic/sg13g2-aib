// N-wire TX serializer + RX deserializer with a digital-only loopback select.
// N = 20 is the default channel direction, N = 8 the fallback (target-spec T-03).
// `dig_loop` makes each RX slice sample its own TX wire instead of rx_wire; it
// is a digital-only loopback with no I/O cell, pad or route. Both electrical
// test configurations in spec/test-configuration.md (L1 and L2) need
// `dig_loop = 0` so RX samples the real RX cell on rx_wire. There is no L2
// control input and none is owed (DR-0033). `sdr` is the single-data-rate test
// mode and applies to the TX side.
`timescale 1ns/1ps

module aib_datapath #(
    parameter N = 20
) (
    input  wire         clk,
    input  wire         rx_clk,
    input  wire         rst_n,
    input  wire         sdr,
    input  wire         dig_loop,
    input  wire [N-1:0] tx_d0,
    input  wire [N-1:0] tx_d1,
    output wire [N-1:0] tx_wire,
    input  wire [N-1:0] rx_wire,
    output wire [N-1:0] rx_q0,
    output wire [N-1:0] rx_q1
);
    genvar i;
    generate
        for (i = 0; i < N; i = i + 1) begin : g_wire
            aib_tx_slice u_tx (.clk(clk), .rst_n(rst_n), .sdr(sdr),
                               .d0(tx_d0[i]), .d1(tx_d1[i]), .wire_o(tx_wire[i]));
            aib_rx_slice u_rx (.rx_clk(rx_clk), .rst_n(rst_n),
                               .wire_i(dig_loop ? tx_wire[i] : rx_wire[i]),
                               .q0(rx_q0[i]), .q1(rx_q1[i]));
        end
    endgenerate
endmodule

module aib_channel_dir (clk,
    dig_loop,
    rst_n,
    rx_clk,
    rx_en,
    sdr,
    tx_en,
    rx_pos,
    rx_q0,
    rx_q1,
    rx_wire,
    tx_d0,
    tx_d1,
    tx_pos,
    tx_wire);
 input clk;
 input dig_loop;
 input rst_n;
 input rx_clk;
 input rx_en;
 input sdr;
 input tx_en;
 input [4:0] rx_pos;
 output [19:0] rx_q0;
 output [19:0] rx_q1;
 input [21:0] rx_wire;
 input [19:0] tx_d0;
 input [19:0] tx_d1;
 input [4:0] tx_pos;
 output [21:0] tx_wire;

 wire \u_datapath/_00_ ;
 wire \u_datapath/_01_ ;
 wire \u_datapath/_02_ ;
 wire \u_datapath/_03_ ;
 wire \u_datapath/_04_ ;
 wire \u_datapath/_05_ ;
 wire \u_datapath/_06_ ;
 wire \u_datapath/_07_ ;
 wire \u_datapath/_08_ ;
 wire \u_datapath/_09_ ;
 wire \u_datapath/_10_ ;
 wire \u_datapath/_11_ ;
 wire \u_datapath/_12_ ;
 wire \u_datapath/_13_ ;
 wire \u_datapath/_14_ ;
 wire \u_datapath/_15_ ;
 wire \u_datapath/_16_ ;
 wire \u_datapath/_17_ ;
 wire \u_datapath/_18_ ;
 wire \u_datapath/_19_ ;
 wire \u_datapath/_20_ ;
 wire \u_datapath/_21_ ;
 wire \u_datapath/_22_ ;
 wire \u_datapath/_23_ ;
 wire \u_datapath/g_wire[0].u_rx/_0_ ;
 wire \u_datapath/g_wire[0].u_rx/r0 ;
 wire \u_datapath/g_wire[0].u_rx/r1 ;
 wire \u_datapath/g_wire[0].u_tx/_0_ ;
 wire \u_datapath/g_wire[0].u_tx/_1_ ;
 wire \u_datapath/g_wire[0].u_tx/a0 ;
 wire \u_datapath/g_wire[0].u_tx/a1 ;
 wire \u_datapath/g_wire[0].u_tx/o_n ;
 wire \u_datapath/g_wire[0].u_tx/o_p ;
 wire \u_datapath/g_wire[10].u_rx/_0_ ;
 wire \u_datapath/g_wire[10].u_rx/r0 ;
 wire \u_datapath/g_wire[10].u_rx/r1 ;
 wire \u_datapath/g_wire[10].u_tx/_0_ ;
 wire \u_datapath/g_wire[10].u_tx/_1_ ;
 wire \u_datapath/g_wire[10].u_tx/a0 ;
 wire \u_datapath/g_wire[10].u_tx/a1 ;
 wire \u_datapath/g_wire[10].u_tx/o_n ;
 wire \u_datapath/g_wire[10].u_tx/o_p ;
 wire \u_datapath/g_wire[11].u_rx/_0_ ;
 wire \u_datapath/g_wire[11].u_rx/r0 ;
 wire \u_datapath/g_wire[11].u_rx/r1 ;
 wire \u_datapath/g_wire[11].u_tx/_0_ ;
 wire \u_datapath/g_wire[11].u_tx/_1_ ;
 wire \u_datapath/g_wire[11].u_tx/a0 ;
 wire \u_datapath/g_wire[11].u_tx/a1 ;
 wire \u_datapath/g_wire[11].u_tx/o_n ;
 wire \u_datapath/g_wire[11].u_tx/o_p ;
 wire \u_datapath/g_wire[12].u_rx/_0_ ;
 wire \u_datapath/g_wire[12].u_rx/r0 ;
 wire \u_datapath/g_wire[12].u_rx/r1 ;
 wire \u_datapath/g_wire[12].u_tx/_0_ ;
 wire \u_datapath/g_wire[12].u_tx/_1_ ;
 wire \u_datapath/g_wire[12].u_tx/a0 ;
 wire \u_datapath/g_wire[12].u_tx/a1 ;
 wire \u_datapath/g_wire[12].u_tx/o_n ;
 wire \u_datapath/g_wire[12].u_tx/o_p ;
 wire \u_datapath/g_wire[13].u_rx/_0_ ;
 wire \u_datapath/g_wire[13].u_rx/r0 ;
 wire \u_datapath/g_wire[13].u_rx/r1 ;
 wire \u_datapath/g_wire[13].u_tx/_0_ ;
 wire \u_datapath/g_wire[13].u_tx/_1_ ;
 wire \u_datapath/g_wire[13].u_tx/a0 ;
 wire \u_datapath/g_wire[13].u_tx/a1 ;
 wire \u_datapath/g_wire[13].u_tx/o_n ;
 wire \u_datapath/g_wire[13].u_tx/o_p ;
 wire \u_datapath/g_wire[14].u_rx/_0_ ;
 wire \u_datapath/g_wire[14].u_rx/r0 ;
 wire \u_datapath/g_wire[14].u_rx/r1 ;
 wire \u_datapath/g_wire[14].u_tx/_0_ ;
 wire \u_datapath/g_wire[14].u_tx/_1_ ;
 wire \u_datapath/g_wire[14].u_tx/a0 ;
 wire \u_datapath/g_wire[14].u_tx/a1 ;
 wire \u_datapath/g_wire[14].u_tx/o_n ;
 wire \u_datapath/g_wire[14].u_tx/o_p ;
 wire \u_datapath/g_wire[15].u_rx/_0_ ;
 wire \u_datapath/g_wire[15].u_rx/r0 ;
 wire \u_datapath/g_wire[15].u_rx/r1 ;
 wire \u_datapath/g_wire[15].u_tx/_0_ ;
 wire \u_datapath/g_wire[15].u_tx/_1_ ;
 wire \u_datapath/g_wire[15].u_tx/a0 ;
 wire \u_datapath/g_wire[15].u_tx/a1 ;
 wire \u_datapath/g_wire[15].u_tx/o_n ;
 wire \u_datapath/g_wire[15].u_tx/o_p ;
 wire \u_datapath/g_wire[16].u_rx/_0_ ;
 wire \u_datapath/g_wire[16].u_rx/r0 ;
 wire \u_datapath/g_wire[16].u_rx/r1 ;
 wire \u_datapath/g_wire[16].u_tx/_0_ ;
 wire \u_datapath/g_wire[16].u_tx/_1_ ;
 wire \u_datapath/g_wire[16].u_tx/a0 ;
 wire \u_datapath/g_wire[16].u_tx/a1 ;
 wire \u_datapath/g_wire[16].u_tx/o_n ;
 wire \u_datapath/g_wire[16].u_tx/o_p ;
 wire \u_datapath/g_wire[17].u_rx/_0_ ;
 wire \u_datapath/g_wire[17].u_rx/r0 ;
 wire \u_datapath/g_wire[17].u_rx/r1 ;
 wire \u_datapath/g_wire[17].u_tx/_0_ ;
 wire \u_datapath/g_wire[17].u_tx/_1_ ;
 wire \u_datapath/g_wire[17].u_tx/a0 ;
 wire \u_datapath/g_wire[17].u_tx/a1 ;
 wire \u_datapath/g_wire[17].u_tx/o_n ;
 wire \u_datapath/g_wire[17].u_tx/o_p ;
 wire \u_datapath/g_wire[18].u_rx/_0_ ;
 wire \u_datapath/g_wire[18].u_rx/r0 ;
 wire \u_datapath/g_wire[18].u_rx/r1 ;
 wire \u_datapath/g_wire[18].u_tx/_0_ ;
 wire \u_datapath/g_wire[18].u_tx/_1_ ;
 wire \u_datapath/g_wire[18].u_tx/a0 ;
 wire \u_datapath/g_wire[18].u_tx/a1 ;
 wire \u_datapath/g_wire[18].u_tx/o_n ;
 wire \u_datapath/g_wire[18].u_tx/o_p ;
 wire \u_datapath/g_wire[19].u_rx/_0_ ;
 wire \u_datapath/g_wire[19].u_rx/r0 ;
 wire \u_datapath/g_wire[19].u_rx/r1 ;
 wire \u_datapath/g_wire[19].u_tx/_0_ ;
 wire \u_datapath/g_wire[19].u_tx/_1_ ;
 wire \u_datapath/g_wire[19].u_tx/a0 ;
 wire \u_datapath/g_wire[19].u_tx/a1 ;
 wire \u_datapath/g_wire[19].u_tx/o_n ;
 wire \u_datapath/g_wire[19].u_tx/o_p ;
 wire \u_datapath/g_wire[1].u_rx/_0_ ;
 wire \u_datapath/g_wire[1].u_rx/r0 ;
 wire \u_datapath/g_wire[1].u_rx/r1 ;
 wire \u_datapath/g_wire[1].u_tx/_0_ ;
 wire \u_datapath/g_wire[1].u_tx/_1_ ;
 wire \u_datapath/g_wire[1].u_tx/a0 ;
 wire \u_datapath/g_wire[1].u_tx/a1 ;
 wire \u_datapath/g_wire[1].u_tx/o_n ;
 wire \u_datapath/g_wire[1].u_tx/o_p ;
 wire \u_datapath/g_wire[20].u_rx/_0_ ;
 wire \u_datapath/g_wire[20].u_rx/r0 ;
 wire \u_datapath/g_wire[20].u_rx/r1 ;
 wire \u_datapath/g_wire[20].u_tx/_0_ ;
 wire \u_datapath/g_wire[20].u_tx/_1_ ;
 wire \u_datapath/g_wire[20].u_tx/a0 ;
 wire \u_datapath/g_wire[20].u_tx/a1 ;
 wire \u_datapath/g_wire[20].u_tx/o_n ;
 wire \u_datapath/g_wire[20].u_tx/o_p ;
 wire \u_datapath/g_wire[21].u_rx/_0_ ;
 wire \u_datapath/g_wire[21].u_rx/r0 ;
 wire \u_datapath/g_wire[21].u_rx/r1 ;
 wire \u_datapath/g_wire[21].u_tx/_0_ ;
 wire \u_datapath/g_wire[21].u_tx/_1_ ;
 wire \u_datapath/g_wire[21].u_tx/a0 ;
 wire \u_datapath/g_wire[21].u_tx/a1 ;
 wire \u_datapath/g_wire[21].u_tx/o_n ;
 wire \u_datapath/g_wire[21].u_tx/o_p ;
 wire \u_datapath/g_wire[2].u_rx/_0_ ;
 wire \u_datapath/g_wire[2].u_rx/r0 ;
 wire \u_datapath/g_wire[2].u_rx/r1 ;
 wire \u_datapath/g_wire[2].u_tx/_0_ ;
 wire \u_datapath/g_wire[2].u_tx/_1_ ;
 wire \u_datapath/g_wire[2].u_tx/a0 ;
 wire \u_datapath/g_wire[2].u_tx/a1 ;
 wire \u_datapath/g_wire[2].u_tx/o_n ;
 wire \u_datapath/g_wire[2].u_tx/o_p ;
 wire \u_datapath/g_wire[3].u_rx/_0_ ;
 wire \u_datapath/g_wire[3].u_rx/r0 ;
 wire \u_datapath/g_wire[3].u_rx/r1 ;
 wire \u_datapath/g_wire[3].u_tx/_0_ ;
 wire \u_datapath/g_wire[3].u_tx/_1_ ;
 wire \u_datapath/g_wire[3].u_tx/a0 ;
 wire \u_datapath/g_wire[3].u_tx/a1 ;
 wire \u_datapath/g_wire[3].u_tx/o_n ;
 wire \u_datapath/g_wire[3].u_tx/o_p ;
 wire \u_datapath/g_wire[4].u_rx/_0_ ;
 wire \u_datapath/g_wire[4].u_rx/r0 ;
 wire \u_datapath/g_wire[4].u_rx/r1 ;
 wire \u_datapath/g_wire[4].u_tx/_0_ ;
 wire \u_datapath/g_wire[4].u_tx/_1_ ;
 wire \u_datapath/g_wire[4].u_tx/a0 ;
 wire \u_datapath/g_wire[4].u_tx/a1 ;
 wire \u_datapath/g_wire[4].u_tx/o_n ;
 wire \u_datapath/g_wire[4].u_tx/o_p ;
 wire \u_datapath/g_wire[5].u_rx/_0_ ;
 wire \u_datapath/g_wire[5].u_rx/r0 ;
 wire \u_datapath/g_wire[5].u_rx/r1 ;
 wire \u_datapath/g_wire[5].u_tx/_0_ ;
 wire \u_datapath/g_wire[5].u_tx/_1_ ;
 wire \u_datapath/g_wire[5].u_tx/a0 ;
 wire \u_datapath/g_wire[5].u_tx/a1 ;
 wire \u_datapath/g_wire[5].u_tx/o_n ;
 wire \u_datapath/g_wire[5].u_tx/o_p ;
 wire \u_datapath/g_wire[6].u_rx/_0_ ;
 wire \u_datapath/g_wire[6].u_rx/r0 ;
 wire \u_datapath/g_wire[6].u_rx/r1 ;
 wire \u_datapath/g_wire[6].u_tx/_0_ ;
 wire \u_datapath/g_wire[6].u_tx/_1_ ;
 wire \u_datapath/g_wire[6].u_tx/a0 ;
 wire \u_datapath/g_wire[6].u_tx/a1 ;
 wire \u_datapath/g_wire[6].u_tx/o_n ;
 wire \u_datapath/g_wire[6].u_tx/o_p ;
 wire \u_datapath/g_wire[7].u_rx/_0_ ;
 wire \u_datapath/g_wire[7].u_rx/r0 ;
 wire \u_datapath/g_wire[7].u_rx/r1 ;
 wire \u_datapath/g_wire[7].u_tx/_0_ ;
 wire \u_datapath/g_wire[7].u_tx/_1_ ;
 wire \u_datapath/g_wire[7].u_tx/a0 ;
 wire \u_datapath/g_wire[7].u_tx/a1 ;
 wire \u_datapath/g_wire[7].u_tx/o_n ;
 wire \u_datapath/g_wire[7].u_tx/o_p ;
 wire \u_datapath/g_wire[8].u_rx/_0_ ;
 wire \u_datapath/g_wire[8].u_rx/r0 ;
 wire \u_datapath/g_wire[8].u_rx/r1 ;
 wire \u_datapath/g_wire[8].u_tx/_0_ ;
 wire \u_datapath/g_wire[8].u_tx/_1_ ;
 wire \u_datapath/g_wire[8].u_tx/a0 ;
 wire \u_datapath/g_wire[8].u_tx/a1 ;
 wire \u_datapath/g_wire[8].u_tx/o_n ;
 wire \u_datapath/g_wire[8].u_tx/o_p ;
 wire \u_datapath/g_wire[9].u_rx/_0_ ;
 wire \u_datapath/g_wire[9].u_rx/r0 ;
 wire \u_datapath/g_wire[9].u_rx/r1 ;
 wire \u_datapath/g_wire[9].u_tx/_0_ ;
 wire \u_datapath/g_wire[9].u_tx/_1_ ;
 wire \u_datapath/g_wire[9].u_tx/a0 ;
 wire \u_datapath/g_wire[9].u_tx/a1 ;
 wire \u_datapath/g_wire[9].u_tx/o_n ;
 wire \u_datapath/g_wire[9].u_tx/o_p ;
 wire \u_rx_remap_q0/_000_ ;
 wire \u_rx_remap_q0/_001_ ;
 wire \u_rx_remap_q0/_002_ ;
 wire \u_rx_remap_q0/_003_ ;
 wire \u_rx_remap_q0/_004_ ;
 wire \u_rx_remap_q0/_005_ ;
 wire \u_rx_remap_q0/_006_ ;
 wire \u_rx_remap_q0/_007_ ;
 wire \u_rx_remap_q0/_008_ ;
 wire \u_rx_remap_q0/_009_ ;
 wire \u_rx_remap_q0/_010_ ;
 wire \u_rx_remap_q0/_011_ ;
 wire \u_rx_remap_q0/_012_ ;
 wire \u_rx_remap_q0/_013_ ;
 wire \u_rx_remap_q0/_014_ ;
 wire \u_rx_remap_q0/_015_ ;
 wire \u_rx_remap_q0/_016_ ;
 wire \u_rx_remap_q0/_017_ ;
 wire \u_rx_remap_q0/_018_ ;
 wire \u_rx_remap_q0/_019_ ;
 wire \u_rx_remap_q0/_020_ ;
 wire \u_rx_remap_q0/_021_ ;
 wire \u_rx_remap_q0/_022_ ;
 wire \u_rx_remap_q0/_023_ ;
 wire \u_rx_remap_q0/_024_ ;
 wire \u_rx_remap_q0/_025_ ;
 wire \u_rx_remap_q0/_026_ ;
 wire \u_rx_remap_q0/_027_ ;
 wire \u_rx_remap_q0/_028_ ;
 wire \u_rx_remap_q0/_029_ ;
 wire \u_rx_remap_q0/_030_ ;
 wire \u_rx_remap_q0/_031_ ;
 wire \u_rx_remap_q0/_032_ ;
 wire \u_rx_remap_q0/_033_ ;
 wire \u_rx_remap_q0/_034_ ;
 wire \u_rx_remap_q0/_035_ ;
 wire \u_rx_remap_q0/_036_ ;
 wire \u_rx_remap_q0/_037_ ;
 wire \u_rx_remap_q0/_038_ ;
 wire \u_rx_remap_q0/_039_ ;
 wire \u_rx_remap_q0/_040_ ;
 wire \u_rx_remap_q0/_041_ ;
 wire \u_rx_remap_q0/_042_ ;
 wire \u_rx_remap_q0/_043_ ;
 wire \u_rx_remap_q0/_044_ ;
 wire \u_rx_remap_q0/_045_ ;
 wire \u_rx_remap_q0/_046_ ;
 wire \u_rx_remap_q0/_047_ ;
 wire \u_rx_remap_q0/_048_ ;
 wire \u_rx_remap_q0/_049_ ;
 wire \u_rx_remap_q0/_050_ ;
 wire \u_rx_remap_q0/_051_ ;
 wire \u_rx_remap_q0/_052_ ;
 wire \u_rx_remap_q0/_053_ ;
 wire \u_rx_remap_q0/_054_ ;
 wire \u_rx_remap_q0/_055_ ;
 wire \u_rx_remap_q0/_056_ ;
 wire \u_rx_remap_q0/_057_ ;
 wire \u_rx_remap_q0/_058_ ;
 wire \u_rx_remap_q0/_059_ ;
 wire \u_rx_remap_q0/_060_ ;
 wire \u_rx_remap_q1/_000_ ;
 wire \u_rx_remap_q1/_001_ ;
 wire \u_rx_remap_q1/_002_ ;
 wire \u_rx_remap_q1/_003_ ;
 wire \u_rx_remap_q1/_004_ ;
 wire \u_rx_remap_q1/_005_ ;
 wire \u_rx_remap_q1/_006_ ;
 wire \u_rx_remap_q1/_007_ ;
 wire \u_rx_remap_q1/_008_ ;
 wire \u_rx_remap_q1/_009_ ;
 wire \u_rx_remap_q1/_010_ ;
 wire \u_rx_remap_q1/_011_ ;
 wire \u_rx_remap_q1/_012_ ;
 wire \u_rx_remap_q1/_013_ ;
 wire \u_rx_remap_q1/_014_ ;
 wire \u_rx_remap_q1/_015_ ;
 wire \u_rx_remap_q1/_016_ ;
 wire \u_rx_remap_q1/_017_ ;
 wire \u_rx_remap_q1/_018_ ;
 wire \u_rx_remap_q1/_019_ ;
 wire \u_rx_remap_q1/_020_ ;
 wire \u_rx_remap_q1/_021_ ;
 wire \u_rx_remap_q1/_022_ ;
 wire \u_rx_remap_q1/_023_ ;
 wire \u_rx_remap_q1/_024_ ;
 wire \u_rx_remap_q1/_025_ ;
 wire \u_rx_remap_q1/_026_ ;
 wire \u_rx_remap_q1/_027_ ;
 wire \u_rx_remap_q1/_028_ ;
 wire \u_rx_remap_q1/_029_ ;
 wire \u_rx_remap_q1/_030_ ;
 wire \u_rx_remap_q1/_031_ ;
 wire \u_rx_remap_q1/_032_ ;
 wire \u_rx_remap_q1/_033_ ;
 wire \u_rx_remap_q1/_034_ ;
 wire \u_rx_remap_q1/_035_ ;
 wire \u_rx_remap_q1/_036_ ;
 wire \u_rx_remap_q1/_037_ ;
 wire \u_rx_remap_q1/_038_ ;
 wire \u_rx_remap_q1/_039_ ;
 wire \u_rx_remap_q1/_040_ ;
 wire \u_rx_remap_q1/_041_ ;
 wire \u_rx_remap_q1/_042_ ;
 wire \u_rx_remap_q1/_043_ ;
 wire \u_rx_remap_q1/_044_ ;
 wire \u_rx_remap_q1/_045_ ;
 wire \u_rx_remap_q1/_046_ ;
 wire \u_rx_remap_q1/_047_ ;
 wire \u_rx_remap_q1/_048_ ;
 wire \u_rx_remap_q1/_049_ ;
 wire \u_rx_remap_q1/_050_ ;
 wire \u_rx_remap_q1/_051_ ;
 wire \u_rx_remap_q1/_052_ ;
 wire \u_rx_remap_q1/_053_ ;
 wire \u_rx_remap_q1/_054_ ;
 wire \u_rx_remap_q1/_055_ ;
 wire \u_rx_remap_q1/_056_ ;
 wire \u_rx_remap_q1/_057_ ;
 wire \u_rx_remap_q1/_058_ ;
 wire \u_rx_remap_q1/_059_ ;
 wire \u_rx_remap_q1/_060_ ;
 wire \u_tx_remap_d0/_000_ ;
 wire \u_tx_remap_d0/_001_ ;
 wire \u_tx_remap_d0/_002_ ;
 wire \u_tx_remap_d0/_003_ ;
 wire \u_tx_remap_d0/_004_ ;
 wire \u_tx_remap_d0/_005_ ;
 wire \u_tx_remap_d0/_006_ ;
 wire \u_tx_remap_d0/_007_ ;
 wire \u_tx_remap_d0/_008_ ;
 wire \u_tx_remap_d0/_009_ ;
 wire \u_tx_remap_d0/_010_ ;
 wire \u_tx_remap_d0/_011_ ;
 wire \u_tx_remap_d0/_012_ ;
 wire \u_tx_remap_d0/_013_ ;
 wire \u_tx_remap_d0/_014_ ;
 wire \u_tx_remap_d0/_015_ ;
 wire \u_tx_remap_d0/_016_ ;
 wire \u_tx_remap_d0/_017_ ;
 wire \u_tx_remap_d0/_018_ ;
 wire \u_tx_remap_d0/_019_ ;
 wire \u_tx_remap_d0/_020_ ;
 wire \u_tx_remap_d0/_021_ ;
 wire \u_tx_remap_d0/_022_ ;
 wire \u_tx_remap_d0/_023_ ;
 wire \u_tx_remap_d0/_024_ ;
 wire \u_tx_remap_d0/_025_ ;
 wire \u_tx_remap_d0/_026_ ;
 wire \u_tx_remap_d0/_027_ ;
 wire \u_tx_remap_d0/_028_ ;
 wire \u_tx_remap_d0/_029_ ;
 wire \u_tx_remap_d0/_030_ ;
 wire \u_tx_remap_d0/_031_ ;
 wire \u_tx_remap_d0/_032_ ;
 wire \u_tx_remap_d0/_033_ ;
 wire \u_tx_remap_d0/_034_ ;
 wire \u_tx_remap_d0/_035_ ;
 wire \u_tx_remap_d0/_036_ ;
 wire \u_tx_remap_d0/_037_ ;
 wire \u_tx_remap_d0/_038_ ;
 wire \u_tx_remap_d0/_039_ ;
 wire \u_tx_remap_d0/_040_ ;
 wire \u_tx_remap_d0/_041_ ;
 wire \u_tx_remap_d0/_042_ ;
 wire \u_tx_remap_d0/_043_ ;
 wire \u_tx_remap_d0/_044_ ;
 wire \u_tx_remap_d0/_045_ ;
 wire \u_tx_remap_d0/_046_ ;
 wire \u_tx_remap_d0/_047_ ;
 wire \u_tx_remap_d0/_048_ ;
 wire \u_tx_remap_d0/_049_ ;
 wire \u_tx_remap_d0/_050_ ;
 wire \u_tx_remap_d0/_051_ ;
 wire \u_tx_remap_d0/_052_ ;
 wire \u_tx_remap_d0/_053_ ;
 wire \u_tx_remap_d0/_054_ ;
 wire \u_tx_remap_d0/_055_ ;
 wire \u_tx_remap_d0/_056_ ;
 wire \u_tx_remap_d0/_057_ ;
 wire \u_tx_remap_d0/_058_ ;
 wire \u_tx_remap_d0/_059_ ;
 wire \u_tx_remap_d0/_060_ ;
 wire \u_tx_remap_d0/_061_ ;
 wire \u_tx_remap_d0/_062_ ;
 wire \u_tx_remap_d0/_063_ ;
 wire \u_tx_remap_d0/_064_ ;
 wire \u_tx_remap_d0/_065_ ;
 wire \u_tx_remap_d0/_066_ ;
 wire \u_tx_remap_d0/_067_ ;
 wire \u_tx_remap_d0/_068_ ;
 wire \u_tx_remap_d0/_069_ ;
 wire \u_tx_remap_d0/_070_ ;
 wire \u_tx_remap_d0/_071_ ;
 wire \u_tx_remap_d0/_072_ ;
 wire \u_tx_remap_d0/_073_ ;
 wire \u_tx_remap_d0/_074_ ;
 wire \u_tx_remap_d0/_075_ ;
 wire \u_tx_remap_d0/_076_ ;
 wire \u_tx_remap_d0/_077_ ;
 wire \u_tx_remap_d0/_078_ ;
 wire \u_tx_remap_d0/_079_ ;
 wire \u_tx_remap_d0/_080_ ;
 wire \u_tx_remap_d0/_081_ ;
 wire \u_tx_remap_d0/_082_ ;
 wire \u_tx_remap_d0/_083_ ;
 wire \u_tx_remap_d0/_084_ ;
 wire \u_tx_remap_d0/_085_ ;
 wire \u_tx_remap_d0/_086_ ;
 wire \u_tx_remap_d0/_087_ ;
 wire \u_tx_remap_d0/_088_ ;
 wire \u_tx_remap_d0/_089_ ;
 wire \u_tx_remap_d0/_090_ ;
 wire \u_tx_remap_d0/_091_ ;
 wire \u_tx_remap_d0/_092_ ;
 wire \u_tx_remap_d0/_093_ ;
 wire \u_tx_remap_d1/_000_ ;
 wire \u_tx_remap_d1/_001_ ;
 wire \u_tx_remap_d1/_002_ ;
 wire \u_tx_remap_d1/_003_ ;
 wire \u_tx_remap_d1/_004_ ;
 wire \u_tx_remap_d1/_005_ ;
 wire \u_tx_remap_d1/_006_ ;
 wire \u_tx_remap_d1/_007_ ;
 wire \u_tx_remap_d1/_008_ ;
 wire \u_tx_remap_d1/_009_ ;
 wire \u_tx_remap_d1/_010_ ;
 wire \u_tx_remap_d1/_011_ ;
 wire \u_tx_remap_d1/_012_ ;
 wire \u_tx_remap_d1/_013_ ;
 wire \u_tx_remap_d1/_014_ ;
 wire \u_tx_remap_d1/_015_ ;
 wire \u_tx_remap_d1/_016_ ;
 wire \u_tx_remap_d1/_017_ ;
 wire \u_tx_remap_d1/_018_ ;
 wire \u_tx_remap_d1/_019_ ;
 wire \u_tx_remap_d1/_020_ ;
 wire \u_tx_remap_d1/_021_ ;
 wire \u_tx_remap_d1/_022_ ;
 wire \u_tx_remap_d1/_023_ ;
 wire \u_tx_remap_d1/_024_ ;
 wire \u_tx_remap_d1/_025_ ;
 wire \u_tx_remap_d1/_026_ ;
 wire \u_tx_remap_d1/_027_ ;
 wire \u_tx_remap_d1/_028_ ;
 wire \u_tx_remap_d1/_029_ ;
 wire \u_tx_remap_d1/_030_ ;
 wire \u_tx_remap_d1/_031_ ;
 wire \u_tx_remap_d1/_032_ ;
 wire \u_tx_remap_d1/_033_ ;
 wire \u_tx_remap_d1/_034_ ;
 wire \u_tx_remap_d1/_035_ ;
 wire \u_tx_remap_d1/_036_ ;
 wire \u_tx_remap_d1/_037_ ;
 wire \u_tx_remap_d1/_038_ ;
 wire \u_tx_remap_d1/_039_ ;
 wire \u_tx_remap_d1/_040_ ;
 wire \u_tx_remap_d1/_041_ ;
 wire \u_tx_remap_d1/_042_ ;
 wire \u_tx_remap_d1/_043_ ;
 wire \u_tx_remap_d1/_044_ ;
 wire \u_tx_remap_d1/_045_ ;
 wire \u_tx_remap_d1/_046_ ;
 wire \u_tx_remap_d1/_047_ ;
 wire \u_tx_remap_d1/_048_ ;
 wire \u_tx_remap_d1/_049_ ;
 wire \u_tx_remap_d1/_050_ ;
 wire \u_tx_remap_d1/_051_ ;
 wire \u_tx_remap_d1/_052_ ;
 wire \u_tx_remap_d1/_053_ ;
 wire \u_tx_remap_d1/_054_ ;
 wire \u_tx_remap_d1/_055_ ;
 wire \u_tx_remap_d1/_056_ ;
 wire \u_tx_remap_d1/_057_ ;
 wire \u_tx_remap_d1/_058_ ;
 wire \u_tx_remap_d1/_059_ ;
 wire \u_tx_remap_d1/_060_ ;
 wire \u_tx_remap_d1/_061_ ;
 wire \u_tx_remap_d1/_062_ ;
 wire \u_tx_remap_d1/_063_ ;
 wire \u_tx_remap_d1/_064_ ;
 wire \u_tx_remap_d1/_065_ ;
 wire \u_tx_remap_d1/_066_ ;
 wire \u_tx_remap_d1/_067_ ;
 wire \u_tx_remap_d1/_068_ ;
 wire \u_tx_remap_d1/_069_ ;
 wire \u_tx_remap_d1/_070_ ;
 wire \u_tx_remap_d1/_071_ ;
 wire \u_tx_remap_d1/_072_ ;
 wire \u_tx_remap_d1/_073_ ;
 wire \u_tx_remap_d1/_074_ ;
 wire \u_tx_remap_d1/_075_ ;
 wire \u_tx_remap_d1/_076_ ;
 wire \u_tx_remap_d1/_077_ ;
 wire \u_tx_remap_d1/_078_ ;
 wire \u_tx_remap_d1/_079_ ;
 wire \u_tx_remap_d1/_080_ ;
 wire \u_tx_remap_d1/_081_ ;
 wire \u_tx_remap_d1/_082_ ;
 wire \u_tx_remap_d1/_083_ ;
 wire \u_tx_remap_d1/_084_ ;
 wire \u_tx_remap_d1/_085_ ;
 wire \u_tx_remap_d1/_086_ ;
 wire \u_tx_remap_d1/_087_ ;
 wire \u_tx_remap_d1/_088_ ;
 wire \u_tx_remap_d1/_089_ ;
 wire \u_tx_remap_d1/_090_ ;
 wire \u_tx_remap_d1/_091_ ;
 wire \u_tx_remap_d1/_092_ ;
 wire \u_tx_remap_d1/_093_ ;
 wire \u_rx_remap_q1/net15 ;
 wire \u_tx_remap_d1/net2 ;
 wire \u_rx_remap_q0/net16 ;
 wire \u_tx_remap_d0/net4 ;
 wire clk_regs;
 wire \u_tx_remap_d1/net13 ;
 wire \u_datapath/net7 ;
 wire \u_datapath/net8 ;
 wire \u_tx_remap_d0/net14 ;
 wire clknet_leaf_0_clk;
 wire clknet_leaf_1_clk;
 wire clknet_leaf_2_clk;
 wire clknet_leaf_3_clk;
 wire clknet_leaf_4_clk;
 wire clknet_leaf_5_clk;
 wire clknet_0_clk;
 wire clknet_1_0__leaf_clk;
 wire clknet_1_1__leaf_clk;
 wire clknet_0_clk_regs;
 wire clknet_4_0_0_clk_regs;
 wire clknet_4_1_0_clk_regs;
 wire clknet_4_2_0_clk_regs;
 wire clknet_4_3_0_clk_regs;
 wire clknet_4_4_0_clk_regs;
 wire clknet_4_5_0_clk_regs;
 wire clknet_4_6_0_clk_regs;
 wire clknet_4_7_0_clk_regs;
 wire clknet_4_8_0_clk_regs;
 wire clknet_4_9_0_clk_regs;
 wire clknet_4_10_0_clk_regs;
 wire clknet_4_11_0_clk_regs;
 wire clknet_4_12_0_clk_regs;
 wire clknet_4_13_0_clk_regs;
 wire clknet_4_14_0_clk_regs;
 wire clknet_4_15_0_clk_regs;
 wire \clknet_0_u_datapath/_09_ ;
 wire \clknet_1_0__leaf_u_datapath/_09_ ;
 wire \clknet_1_1__leaf_u_datapath/_09_ ;
 wire \clknet_0_u_datapath/_08_ ;
 wire \clknet_1_0__leaf_u_datapath/_08_ ;
 wire \clknet_1_1__leaf_u_datapath/_08_ ;
 wire \clknet_0_u_datapath/_07_ ;
 wire \clknet_1_0__leaf_u_datapath/_07_ ;
 wire \clknet_1_1__leaf_u_datapath/_07_ ;
 wire \clknet_0_u_datapath/_06_ ;
 wire \clknet_1_0__leaf_u_datapath/_06_ ;
 wire \clknet_1_1__leaf_u_datapath/_06_ ;
 wire \clknet_0_u_datapath/_05_ ;
 wire \clknet_1_0__leaf_u_datapath/_05_ ;
 wire \clknet_1_1__leaf_u_datapath/_05_ ;
 wire \clknet_0_u_datapath/_04_ ;
 wire \clknet_1_0__leaf_u_datapath/_04_ ;
 wire \clknet_1_1__leaf_u_datapath/_04_ ;
 wire \clknet_0_u_datapath/_03_ ;
 wire \clknet_1_0__leaf_u_datapath/_03_ ;
 wire \clknet_1_1__leaf_u_datapath/_03_ ;
 wire \clknet_0_u_datapath/_02_ ;
 wire \clknet_1_0__leaf_u_datapath/_02_ ;
 wire \clknet_1_1__leaf_u_datapath/_02_ ;
 wire \clknet_0_u_datapath/_21_ ;
 wire \clknet_1_0__leaf_u_datapath/_21_ ;
 wire \clknet_1_1__leaf_u_datapath/_21_ ;
 wire \clknet_0_u_datapath/_20_ ;
 wire \clknet_1_0__leaf_u_datapath/_20_ ;
 wire \clknet_1_1__leaf_u_datapath/_20_ ;
 wire \clknet_0_u_datapath/_01_ ;
 wire \clknet_1_0__leaf_u_datapath/_01_ ;
 wire \clknet_1_1__leaf_u_datapath/_01_ ;
 wire \clknet_0_u_datapath/_19_ ;
 wire \clknet_1_0__leaf_u_datapath/_19_ ;
 wire \clknet_1_1__leaf_u_datapath/_19_ ;
 wire \clknet_0_u_datapath/_18_ ;
 wire \clknet_1_0__leaf_u_datapath/_18_ ;
 wire \clknet_1_1__leaf_u_datapath/_18_ ;
 wire \clknet_0_u_datapath/_17_ ;
 wire \clknet_1_0__leaf_u_datapath/_17_ ;
 wire \clknet_1_1__leaf_u_datapath/_17_ ;
 wire \clknet_0_u_datapath/_16_ ;
 wire \clknet_1_0__leaf_u_datapath/_16_ ;
 wire \clknet_1_1__leaf_u_datapath/_16_ ;
 wire \clknet_0_u_datapath/_15_ ;
 wire \clknet_1_0__leaf_u_datapath/_15_ ;
 wire \clknet_1_1__leaf_u_datapath/_15_ ;
 wire \clknet_0_u_datapath/_14_ ;
 wire \clknet_1_0__leaf_u_datapath/_14_ ;
 wire \clknet_1_1__leaf_u_datapath/_14_ ;
 wire \clknet_0_u_datapath/_13_ ;
 wire \clknet_1_0__leaf_u_datapath/_13_ ;
 wire \clknet_1_1__leaf_u_datapath/_13_ ;
 wire \clknet_0_u_datapath/_12_ ;
 wire \clknet_1_0__leaf_u_datapath/_12_ ;
 wire \clknet_1_1__leaf_u_datapath/_12_ ;
 wire \clknet_0_u_datapath/_11_ ;
 wire \clknet_1_0__leaf_u_datapath/_11_ ;
 wire \clknet_1_1__leaf_u_datapath/_11_ ;
 wire \clknet_0_u_datapath/_10_ ;
 wire \clknet_1_0__leaf_u_datapath/_10_ ;
 wire \clknet_1_1__leaf_u_datapath/_10_ ;
 wire \clknet_0_u_datapath/_00_ ;
 wire \clknet_1_0__leaf_u_datapath/_00_ ;
 wire \clknet_1_1__leaf_u_datapath/_00_ ;
 wire delaynet_0_clk;
 wire delaynet_1_clk;
 wire delaynet_2_clk;
 wire delaynet_3_clk;
 wire [21:0] rx_w0;
 wire [21:0] rx_w1;
 wire [21:0] tx_w0;
 wire [21:0] tx_w1;

 sg13g2_buf_16 clkbuf_0_clk (.X(clknet_0_clk),
    .A(delaynet_3_clk));
 sg13g2_buf_16 clkbuf_0_clk_regs (.X(clknet_0_clk_regs),
    .A(clk_regs));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_00_  (.X(\clknet_0_u_datapath/_00_ ),
    .A(\u_datapath/_00_ ));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_01_  (.X(\clknet_0_u_datapath/_01_ ),
    .A(\u_datapath/_01_ ));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_02_  (.X(\clknet_0_u_datapath/_02_ ),
    .A(\u_datapath/_02_ ));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_03_  (.X(\clknet_0_u_datapath/_03_ ),
    .A(\u_datapath/_03_ ));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_04_  (.X(\clknet_0_u_datapath/_04_ ),
    .A(\u_datapath/_04_ ));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_05_  (.X(\clknet_0_u_datapath/_05_ ),
    .A(\u_datapath/_05_ ));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_06_  (.X(\clknet_0_u_datapath/_06_ ),
    .A(\u_datapath/_06_ ));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_07_  (.X(\clknet_0_u_datapath/_07_ ),
    .A(\u_datapath/_07_ ));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_08_  (.X(\clknet_0_u_datapath/_08_ ),
    .A(\u_datapath/_08_ ));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_09_  (.X(\clknet_0_u_datapath/_09_ ),
    .A(\u_datapath/_09_ ));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_10_  (.X(\clknet_0_u_datapath/_10_ ),
    .A(\u_datapath/_10_ ));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_11_  (.X(\clknet_0_u_datapath/_11_ ),
    .A(\u_datapath/_11_ ));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_12_  (.X(\clknet_0_u_datapath/_12_ ),
    .A(\u_datapath/_12_ ));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_13_  (.X(\clknet_0_u_datapath/_13_ ),
    .A(\u_datapath/_13_ ));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_14_  (.X(\clknet_0_u_datapath/_14_ ),
    .A(\u_datapath/_14_ ));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_15_  (.X(\clknet_0_u_datapath/_15_ ),
    .A(\u_datapath/_15_ ));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_16_  (.X(\clknet_0_u_datapath/_16_ ),
    .A(\u_datapath/_16_ ));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_17_  (.X(\clknet_0_u_datapath/_17_ ),
    .A(\u_datapath/_17_ ));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_18_  (.X(\clknet_0_u_datapath/_18_ ),
    .A(\u_datapath/_18_ ));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_19_  (.X(\clknet_0_u_datapath/_19_ ),
    .A(\u_datapath/_19_ ));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_20_  (.X(\clknet_0_u_datapath/_20_ ),
    .A(\u_datapath/_20_ ));
 sg13g2_buf_16 \clkbuf_0_u_datapath/_21_  (.X(\clknet_0_u_datapath/_21_ ),
    .A(\u_datapath/_21_ ));
 sg13g2_buf_16 clkbuf_1_0__f_clk (.X(clknet_1_0__leaf_clk),
    .A(clknet_0_clk));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_00_  (.X(\clknet_1_0__leaf_u_datapath/_00_ ),
    .A(\clknet_0_u_datapath/_00_ ));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_01_  (.X(\clknet_1_0__leaf_u_datapath/_01_ ),
    .A(\clknet_0_u_datapath/_01_ ));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_02_  (.X(\clknet_1_0__leaf_u_datapath/_02_ ),
    .A(\clknet_0_u_datapath/_02_ ));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_03_  (.X(\clknet_1_0__leaf_u_datapath/_03_ ),
    .A(\clknet_0_u_datapath/_03_ ));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_04_  (.X(\clknet_1_0__leaf_u_datapath/_04_ ),
    .A(\clknet_0_u_datapath/_04_ ));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_05_  (.X(\clknet_1_0__leaf_u_datapath/_05_ ),
    .A(\clknet_0_u_datapath/_05_ ));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_06_  (.X(\clknet_1_0__leaf_u_datapath/_06_ ),
    .A(\clknet_0_u_datapath/_06_ ));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_07_  (.X(\clknet_1_0__leaf_u_datapath/_07_ ),
    .A(\clknet_0_u_datapath/_07_ ));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_08_  (.X(\clknet_1_0__leaf_u_datapath/_08_ ),
    .A(\clknet_0_u_datapath/_08_ ));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_09_  (.X(\clknet_1_0__leaf_u_datapath/_09_ ),
    .A(\clknet_0_u_datapath/_09_ ));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_10_  (.X(\clknet_1_0__leaf_u_datapath/_10_ ),
    .A(\clknet_0_u_datapath/_10_ ));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_11_  (.X(\clknet_1_0__leaf_u_datapath/_11_ ),
    .A(\clknet_0_u_datapath/_11_ ));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_12_  (.X(\clknet_1_0__leaf_u_datapath/_12_ ),
    .A(\clknet_0_u_datapath/_12_ ));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_13_  (.X(\clknet_1_0__leaf_u_datapath/_13_ ),
    .A(\clknet_0_u_datapath/_13_ ));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_14_  (.X(\clknet_1_0__leaf_u_datapath/_14_ ),
    .A(\clknet_0_u_datapath/_14_ ));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_15_  (.X(\clknet_1_0__leaf_u_datapath/_15_ ),
    .A(\clknet_0_u_datapath/_15_ ));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_16_  (.X(\clknet_1_0__leaf_u_datapath/_16_ ),
    .A(\clknet_0_u_datapath/_16_ ));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_17_  (.X(\clknet_1_0__leaf_u_datapath/_17_ ),
    .A(\clknet_0_u_datapath/_17_ ));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_18_  (.X(\clknet_1_0__leaf_u_datapath/_18_ ),
    .A(\clknet_0_u_datapath/_18_ ));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_19_  (.X(\clknet_1_0__leaf_u_datapath/_19_ ),
    .A(\clknet_0_u_datapath/_19_ ));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_20_  (.X(\clknet_1_0__leaf_u_datapath/_20_ ),
    .A(\clknet_0_u_datapath/_20_ ));
 sg13g2_buf_16 \clkbuf_1_0__f_u_datapath/_21_  (.X(\clknet_1_0__leaf_u_datapath/_21_ ),
    .A(\clknet_0_u_datapath/_21_ ));
 sg13g2_buf_16 clkbuf_1_1__f_clk (.X(clknet_1_1__leaf_clk),
    .A(clknet_0_clk));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_00_  (.X(\clknet_1_1__leaf_u_datapath/_00_ ),
    .A(\clknet_0_u_datapath/_00_ ));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_01_  (.X(\clknet_1_1__leaf_u_datapath/_01_ ),
    .A(\clknet_0_u_datapath/_01_ ));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_02_  (.X(\clknet_1_1__leaf_u_datapath/_02_ ),
    .A(\clknet_0_u_datapath/_02_ ));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_03_  (.X(\clknet_1_1__leaf_u_datapath/_03_ ),
    .A(\clknet_0_u_datapath/_03_ ));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_04_  (.X(\clknet_1_1__leaf_u_datapath/_04_ ),
    .A(\clknet_0_u_datapath/_04_ ));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_05_  (.X(\clknet_1_1__leaf_u_datapath/_05_ ),
    .A(\clknet_0_u_datapath/_05_ ));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_06_  (.X(\clknet_1_1__leaf_u_datapath/_06_ ),
    .A(\clknet_0_u_datapath/_06_ ));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_07_  (.X(\clknet_1_1__leaf_u_datapath/_07_ ),
    .A(\clknet_0_u_datapath/_07_ ));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_08_  (.X(\clknet_1_1__leaf_u_datapath/_08_ ),
    .A(\clknet_0_u_datapath/_08_ ));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_09_  (.X(\clknet_1_1__leaf_u_datapath/_09_ ),
    .A(\clknet_0_u_datapath/_09_ ));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_10_  (.X(\clknet_1_1__leaf_u_datapath/_10_ ),
    .A(\clknet_0_u_datapath/_10_ ));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_11_  (.X(\clknet_1_1__leaf_u_datapath/_11_ ),
    .A(\clknet_0_u_datapath/_11_ ));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_12_  (.X(\clknet_1_1__leaf_u_datapath/_12_ ),
    .A(\clknet_0_u_datapath/_12_ ));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_13_  (.X(\clknet_1_1__leaf_u_datapath/_13_ ),
    .A(\clknet_0_u_datapath/_13_ ));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_14_  (.X(\clknet_1_1__leaf_u_datapath/_14_ ),
    .A(\clknet_0_u_datapath/_14_ ));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_15_  (.X(\clknet_1_1__leaf_u_datapath/_15_ ),
    .A(\clknet_0_u_datapath/_15_ ));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_16_  (.X(\clknet_1_1__leaf_u_datapath/_16_ ),
    .A(\clknet_0_u_datapath/_16_ ));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_17_  (.X(\clknet_1_1__leaf_u_datapath/_17_ ),
    .A(\clknet_0_u_datapath/_17_ ));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_18_  (.X(\clknet_1_1__leaf_u_datapath/_18_ ),
    .A(\clknet_0_u_datapath/_18_ ));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_19_  (.X(\clknet_1_1__leaf_u_datapath/_19_ ),
    .A(\clknet_0_u_datapath/_19_ ));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_20_  (.X(\clknet_1_1__leaf_u_datapath/_20_ ),
    .A(\clknet_0_u_datapath/_20_ ));
 sg13g2_buf_16 \clkbuf_1_1__f_u_datapath/_21_  (.X(\clknet_1_1__leaf_u_datapath/_21_ ),
    .A(\clknet_0_u_datapath/_21_ ));
 sg13g2_buf_16 clkbuf_4_0_0_clk_regs (.X(clknet_4_0_0_clk_regs),
    .A(clknet_0_clk_regs));
 sg13g2_buf_16 clkbuf_4_10_0_clk_regs (.X(clknet_4_10_0_clk_regs),
    .A(clknet_0_clk_regs));
 sg13g2_buf_16 clkbuf_4_11_0_clk_regs (.X(clknet_4_11_0_clk_regs),
    .A(clknet_0_clk_regs));
 sg13g2_buf_16 clkbuf_4_12_0_clk_regs (.X(clknet_4_12_0_clk_regs),
    .A(clknet_0_clk_regs));
 sg13g2_buf_16 clkbuf_4_13_0_clk_regs (.X(clknet_4_13_0_clk_regs),
    .A(clknet_0_clk_regs));
 sg13g2_buf_16 clkbuf_4_14_0_clk_regs (.X(clknet_4_14_0_clk_regs),
    .A(clknet_0_clk_regs));
 sg13g2_buf_16 clkbuf_4_15_0_clk_regs (.X(clknet_4_15_0_clk_regs),
    .A(clknet_0_clk_regs));
 sg13g2_buf_16 clkbuf_4_1_0_clk_regs (.X(clknet_4_1_0_clk_regs),
    .A(clknet_0_clk_regs));
 sg13g2_buf_16 clkbuf_4_2_0_clk_regs (.X(clknet_4_2_0_clk_regs),
    .A(clknet_0_clk_regs));
 sg13g2_buf_16 clkbuf_4_3_0_clk_regs (.X(clknet_4_3_0_clk_regs),
    .A(clknet_0_clk_regs));
 sg13g2_buf_16 clkbuf_4_4_0_clk_regs (.X(clknet_4_4_0_clk_regs),
    .A(clknet_0_clk_regs));
 sg13g2_buf_16 clkbuf_4_5_0_clk_regs (.X(clknet_4_5_0_clk_regs),
    .A(clknet_0_clk_regs));
 sg13g2_buf_16 clkbuf_4_6_0_clk_regs (.X(clknet_4_6_0_clk_regs),
    .A(clknet_0_clk_regs));
 sg13g2_buf_16 clkbuf_4_7_0_clk_regs (.X(clknet_4_7_0_clk_regs),
    .A(clknet_0_clk_regs));
 sg13g2_buf_16 clkbuf_4_8_0_clk_regs (.X(clknet_4_8_0_clk_regs),
    .A(clknet_0_clk_regs));
 sg13g2_buf_16 clkbuf_4_9_0_clk_regs (.X(clknet_4_9_0_clk_regs),
    .A(clknet_0_clk_regs));
 sg13g2_buf_16 clkbuf_leaf_0_clk (.X(clknet_leaf_0_clk),
    .A(clknet_1_0__leaf_clk));
 sg13g2_buf_16 clkbuf_leaf_1_clk (.X(clknet_leaf_1_clk),
    .A(clknet_1_0__leaf_clk));
 sg13g2_buf_16 clkbuf_leaf_2_clk (.X(clknet_leaf_2_clk),
    .A(clknet_1_1__leaf_clk));
 sg13g2_buf_16 clkbuf_leaf_3_clk (.X(clknet_leaf_3_clk),
    .A(clknet_1_1__leaf_clk));
 sg13g2_buf_16 clkbuf_leaf_4_clk (.X(clknet_leaf_4_clk),
    .A(clknet_1_1__leaf_clk));
 sg13g2_buf_16 clkbuf_leaf_5_clk (.X(clknet_leaf_5_clk),
    .A(clknet_1_0__leaf_clk));
 sg13g2_buf_16 clkbuf_regs_0_clk (.X(clk_regs),
    .A(clk));
 sg13g2_inv_4 clkload0 (.A(clknet_leaf_5_clk));
 sg13g2_inv_1 clkload1 (.A(clknet_4_0_0_clk_regs));
 sg13g2_inv_1 clkload10 (.A(clknet_4_13_0_clk_regs));
 sg13g2_inv_1 clkload11 (.A(clknet_4_14_0_clk_regs));
 sg13g2_inv_1 clkload12 (.A(clknet_4_15_0_clk_regs));
 sg13g2_inv_1 clkload2 (.A(clknet_4_1_0_clk_regs));
 sg13g2_inv_1 clkload3 (.A(clknet_4_2_0_clk_regs));
 sg13g2_inv_1 clkload4 (.A(clknet_4_3_0_clk_regs));
 sg13g2_inv_1 clkload5 (.A(clknet_4_4_0_clk_regs));
 sg13g2_inv_1 clkload6 (.A(clknet_4_5_0_clk_regs));
 sg13g2_inv_1 clkload7 (.A(clknet_4_7_0_clk_regs));
 sg13g2_inv_1 clkload8 (.A(clknet_4_9_0_clk_regs));
 sg13g2_inv_1 clkload9 (.A(clknet_4_11_0_clk_regs));
 sg13g2_buf_16 delaybuf_0_clk (.X(delaynet_0_clk),
    .A(clk));
 sg13g2_buf_16 delaybuf_1_clk (.X(delaynet_1_clk),
    .A(delaynet_0_clk));
 sg13g2_buf_16 delaybuf_2_clk (.X(delaynet_2_clk),
    .A(delaynet_1_clk));
 sg13g2_buf_16 delaybuf_3_clk (.X(delaynet_3_clk),
    .A(delaynet_2_clk));
 sg13g2_buf_8 \u_datapath/_24_  (.A(dig_loop),
    .X(\u_datapath/_22_ ));
 sg13g2_mux2_1 \u_datapath/_25_  (.A0(rx_wire[21]),
    .A1(tx_wire[21]),
    .S(\u_datapath/net8 ),
    .X(\u_datapath/_21_ ));
 sg13g2_mux2_1 \u_datapath/_26_  (.A0(rx_wire[20]),
    .A1(tx_wire[20]),
    .S(\u_datapath/net8 ),
    .X(\u_datapath/_20_ ));
 sg13g2_mux2_1 \u_datapath/_27_  (.A0(rx_wire[19]),
    .A1(tx_wire[19]),
    .S(\u_datapath/net8 ),
    .X(\u_datapath/_19_ ));
 sg13g2_mux2_1 \u_datapath/_28_  (.A0(rx_wire[18]),
    .A1(tx_wire[18]),
    .S(\u_datapath/net8 ),
    .X(\u_datapath/_18_ ));
 sg13g2_mux2_1 \u_datapath/_29_  (.A0(rx_wire[17]),
    .A1(tx_wire[17]),
    .S(\u_datapath/net8 ),
    .X(\u_datapath/_17_ ));
 sg13g2_mux2_1 \u_datapath/_30_  (.A0(rx_wire[16]),
    .A1(tx_wire[16]),
    .S(\u_datapath/net8 ),
    .X(\u_datapath/_16_ ));
 sg13g2_mux2_1 \u_datapath/_31_  (.A0(rx_wire[15]),
    .A1(tx_wire[15]),
    .S(\u_datapath/_22_ ),
    .X(\u_datapath/_15_ ));
 sg13g2_mux2_1 \u_datapath/_32_  (.A0(rx_wire[14]),
    .A1(tx_wire[14]),
    .S(\u_datapath/net8 ),
    .X(\u_datapath/_14_ ));
 sg13g2_mux2_1 \u_datapath/_33_  (.A0(rx_wire[13]),
    .A1(tx_wire[13]),
    .S(\u_datapath/_22_ ),
    .X(\u_datapath/_13_ ));
 sg13g2_mux2_1 \u_datapath/_34_  (.A0(rx_wire[12]),
    .A1(tx_wire[12]),
    .S(\u_datapath/net8 ),
    .X(\u_datapath/_12_ ));
 sg13g2_buf_8 \u_datapath/_35_  (.A(dig_loop),
    .X(\u_datapath/_23_ ));
 sg13g2_mux2_1 \u_datapath/_36_  (.A0(rx_wire[11]),
    .A1(tx_wire[11]),
    .S(\u_datapath/net7 ),
    .X(\u_datapath/_11_ ));
 sg13g2_mux2_1 \u_datapath/_37_  (.A0(rx_wire[10]),
    .A1(tx_wire[10]),
    .S(\u_datapath/net7 ),
    .X(\u_datapath/_10_ ));
 sg13g2_mux2_1 \u_datapath/_38_  (.A0(rx_wire[9]),
    .A1(tx_wire[9]),
    .S(\u_datapath/net7 ),
    .X(\u_datapath/_09_ ));
 sg13g2_mux2_1 \u_datapath/_39_  (.A0(rx_wire[8]),
    .A1(tx_wire[8]),
    .S(\u_datapath/net7 ),
    .X(\u_datapath/_08_ ));
 sg13g2_mux2_1 \u_datapath/_40_  (.A0(rx_wire[7]),
    .A1(tx_wire[7]),
    .S(\u_datapath/net7 ),
    .X(\u_datapath/_07_ ));
 sg13g2_mux2_1 \u_datapath/_41_  (.A0(rx_wire[6]),
    .A1(tx_wire[6]),
    .S(\u_datapath/net7 ),
    .X(\u_datapath/_06_ ));
 sg13g2_mux2_1 \u_datapath/_42_  (.A0(rx_wire[5]),
    .A1(tx_wire[5]),
    .S(\u_datapath/net7 ),
    .X(\u_datapath/_05_ ));
 sg13g2_mux2_1 \u_datapath/_43_  (.A0(rx_wire[4]),
    .A1(tx_wire[4]),
    .S(\u_datapath/net7 ),
    .X(\u_datapath/_04_ ));
 sg13g2_mux2_1 \u_datapath/_44_  (.A0(rx_wire[3]),
    .A1(tx_wire[3]),
    .S(\u_datapath/_23_ ),
    .X(\u_datapath/_03_ ));
 sg13g2_mux2_1 \u_datapath/_45_  (.A0(rx_wire[2]),
    .A1(tx_wire[2]),
    .S(\u_datapath/_23_ ),
    .X(\u_datapath/_02_ ));
 sg13g2_mux2_2 \u_datapath/_46_  (.A0(rx_wire[1]),
    .A1(tx_wire[1]),
    .S(dig_loop),
    .X(\u_datapath/_01_ ));
 sg13g2_mux2_2 \u_datapath/_47_  (.A0(rx_wire[0]),
    .A1(rx_wire[0]),
    .S(dig_loop),
    .X(\u_datapath/_00_ ));
 sg13g2_buf_1 \u_datapath/fanout7  (.A(\u_datapath/_23_ ),
    .X(\u_datapath/net7 ));
 sg13g2_buf_1 \u_datapath/fanout8  (.A(\u_datapath/_22_ ),
    .X(\u_datapath/net8 ));
 sg13g2_inv_2 \u_datapath/g_wire[0].u_rx/_1_  (.Y(\u_datapath/g_wire[0].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[0].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[0].u_rx/r0 ),
    .Q(rx_w0[0]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[0].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[0].u_rx/r1 ),
    .Q(rx_w1[0]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[0].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_00_ ),
    .Q(\u_datapath/g_wire[0].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[0].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[0].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_00_ ),
    .Q(\u_datapath/g_wire[0].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[0].u_tx/_2_  (.A0(\u_datapath/g_wire[0].u_tx/a1 ),
    .A1(\u_datapath/g_wire[0].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[0].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[0].u_tx/_3_  (.A0(\u_datapath/g_wire[0].u_tx/o_p ),
    .A1(\u_datapath/g_wire[0].u_tx/o_n ),
    .S(clknet_leaf_0_clk),
    .X(tx_wire[0]));
 sg13g2_inv_1 \u_datapath/g_wire[0].u_tx/_4_  (.Y(\u_datapath/g_wire[0].u_tx/_1_ ),
    .A(clknet_4_3_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[0].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[0].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[0].u_tx/o_p ),
    .CLK(clknet_4_2_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[0].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[0].u_tx/a0 ),
    .Q(\u_datapath/g_wire[0].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[0].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[0].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[0]),
    .Q(\u_datapath/g_wire[0].u_tx/a0 ),
    .CLK(clknet_4_3_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[0].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[0]),
    .Q(\u_datapath/g_wire[0].u_tx/a1 ),
    .CLK(clknet_4_0_0_clk_regs));
 sg13g2_inv_2 \u_datapath/g_wire[10].u_rx/_1_  (.Y(\u_datapath/g_wire[10].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[10].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[10].u_rx/r0 ),
    .Q(rx_w0[10]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[10].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[10].u_rx/r1 ),
    .Q(rx_w1[10]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[10].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_10_ ),
    .Q(\u_datapath/g_wire[10].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[10].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[10].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_10_ ),
    .Q(\u_datapath/g_wire[10].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[10].u_tx/_2_  (.A0(\u_datapath/g_wire[10].u_tx/a1 ),
    .A1(\u_datapath/g_wire[10].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[10].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[10].u_tx/_3_  (.A0(\u_datapath/g_wire[10].u_tx/o_p ),
    .A1(\u_datapath/g_wire[10].u_tx/o_n ),
    .S(clknet_leaf_2_clk),
    .X(tx_wire[10]));
 sg13g2_inv_1 \u_datapath/g_wire[10].u_tx/_4_  (.Y(\u_datapath/g_wire[10].u_tx/_1_ ),
    .A(clknet_4_13_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[10].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[10].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[10].u_tx/o_p ),
    .CLK(clknet_4_13_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[10].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[10].u_tx/a0 ),
    .Q(\u_datapath/g_wire[10].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[10].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[10].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[10]),
    .Q(\u_datapath/g_wire[10].u_tx/a0 ),
    .CLK(clknet_4_12_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[10].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[10]),
    .Q(\u_datapath/g_wire[10].u_tx/a1 ),
    .CLK(clknet_4_13_0_clk_regs));
 sg13g2_inv_2 \u_datapath/g_wire[11].u_rx/_1_  (.Y(\u_datapath/g_wire[11].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[11].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[11].u_rx/r0 ),
    .Q(rx_w0[11]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[11].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[11].u_rx/r1 ),
    .Q(rx_w1[11]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[11].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_11_ ),
    .Q(\u_datapath/g_wire[11].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[11].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[11].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_11_ ),
    .Q(\u_datapath/g_wire[11].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[11].u_tx/_2_  (.A0(\u_datapath/g_wire[11].u_tx/a1 ),
    .A1(\u_datapath/g_wire[11].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[11].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[11].u_tx/_3_  (.A0(\u_datapath/g_wire[11].u_tx/o_p ),
    .A1(\u_datapath/g_wire[11].u_tx/o_n ),
    .S(clknet_leaf_1_clk),
    .X(tx_wire[11]));
 sg13g2_inv_1 \u_datapath/g_wire[11].u_tx/_4_  (.Y(\u_datapath/g_wire[11].u_tx/_1_ ),
    .A(clknet_4_4_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[11].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[11].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[11].u_tx/o_p ),
    .CLK(clknet_4_4_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[11].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[11].u_tx/a0 ),
    .Q(\u_datapath/g_wire[11].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[11].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[11].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[11]),
    .Q(\u_datapath/g_wire[11].u_tx/a0 ),
    .CLK(clknet_4_4_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[11].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[11]),
    .Q(\u_datapath/g_wire[11].u_tx/a1 ),
    .CLK(clknet_4_4_0_clk_regs));
 sg13g2_inv_2 \u_datapath/g_wire[12].u_rx/_1_  (.Y(\u_datapath/g_wire[12].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[12].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[12].u_rx/r0 ),
    .Q(rx_w0[12]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[12].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[12].u_rx/r1 ),
    .Q(rx_w1[12]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[12].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_12_ ),
    .Q(\u_datapath/g_wire[12].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[12].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[12].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_12_ ),
    .Q(\u_datapath/g_wire[12].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[12].u_tx/_2_  (.A0(\u_datapath/g_wire[12].u_tx/a1 ),
    .A1(\u_datapath/g_wire[12].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[12].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[12].u_tx/_3_  (.A0(\u_datapath/g_wire[12].u_tx/o_p ),
    .A1(\u_datapath/g_wire[12].u_tx/o_n ),
    .S(clknet_leaf_2_clk),
    .X(tx_wire[12]));
 sg13g2_inv_1 \u_datapath/g_wire[12].u_tx/_4_  (.Y(\u_datapath/g_wire[12].u_tx/_1_ ),
    .A(clknet_4_12_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[12].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[12].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[12].u_tx/o_p ),
    .CLK(clknet_4_15_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[12].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[12].u_tx/a0 ),
    .Q(\u_datapath/g_wire[12].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[12].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[12].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[12]),
    .Q(\u_datapath/g_wire[12].u_tx/a0 ),
    .CLK(clknet_4_12_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[12].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[12]),
    .Q(\u_datapath/g_wire[12].u_tx/a1 ),
    .CLK(clknet_4_12_0_clk_regs));
 sg13g2_inv_2 \u_datapath/g_wire[13].u_rx/_1_  (.Y(\u_datapath/g_wire[13].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[13].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[13].u_rx/r0 ),
    .Q(rx_w0[13]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[13].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[13].u_rx/r1 ),
    .Q(rx_w1[13]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[13].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_13_ ),
    .Q(\u_datapath/g_wire[13].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[13].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[13].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_13_ ),
    .Q(\u_datapath/g_wire[13].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[13].u_tx/_2_  (.A0(\u_datapath/g_wire[13].u_tx/a1 ),
    .A1(\u_datapath/g_wire[13].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[13].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[13].u_tx/_3_  (.A0(\u_datapath/g_wire[13].u_tx/o_p ),
    .A1(\u_datapath/g_wire[13].u_tx/o_n ),
    .S(clknet_leaf_1_clk),
    .X(tx_wire[13]));
 sg13g2_inv_1 \u_datapath/g_wire[13].u_tx/_4_  (.Y(\u_datapath/g_wire[13].u_tx/_1_ ),
    .A(clknet_4_5_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[13].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[13].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[13].u_tx/o_p ),
    .CLK(clknet_4_7_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[13].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[13].u_tx/a0 ),
    .Q(\u_datapath/g_wire[13].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[13].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[13].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[13]),
    .Q(\u_datapath/g_wire[13].u_tx/a0 ),
    .CLK(clknet_4_5_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[13].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[13]),
    .Q(\u_datapath/g_wire[13].u_tx/a1 ),
    .CLK(clknet_4_5_0_clk_regs));
 sg13g2_inv_2 \u_datapath/g_wire[14].u_rx/_1_  (.Y(\u_datapath/g_wire[14].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[14].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[14].u_rx/r0 ),
    .Q(rx_w0[14]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[14].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[14].u_rx/r1 ),
    .Q(rx_w1[14]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[14].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_14_ ),
    .Q(\u_datapath/g_wire[14].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[14].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[14].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_14_ ),
    .Q(\u_datapath/g_wire[14].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[14].u_tx/_2_  (.A0(\u_datapath/g_wire[14].u_tx/a1 ),
    .A1(\u_datapath/g_wire[14].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[14].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[14].u_tx/_3_  (.A0(\u_datapath/g_wire[14].u_tx/o_p ),
    .A1(\u_datapath/g_wire[14].u_tx/o_n ),
    .S(clknet_leaf_4_clk),
    .X(tx_wire[14]));
 sg13g2_inv_1 \u_datapath/g_wire[14].u_tx/_4_  (.Y(\u_datapath/g_wire[14].u_tx/_1_ ),
    .A(clknet_4_10_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[14].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[14].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[14].u_tx/o_p ),
    .CLK(clknet_4_8_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[14].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[14].u_tx/a0 ),
    .Q(\u_datapath/g_wire[14].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[14].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[14].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[14]),
    .Q(\u_datapath/g_wire[14].u_tx/a0 ),
    .CLK(clknet_4_9_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[14].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[14]),
    .Q(\u_datapath/g_wire[14].u_tx/a1 ),
    .CLK(clknet_4_9_0_clk_regs));
 sg13g2_inv_2 \u_datapath/g_wire[15].u_rx/_1_  (.Y(\u_datapath/g_wire[15].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[15].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[15].u_rx/r0 ),
    .Q(rx_w0[15]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[15].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[15].u_rx/r1 ),
    .Q(rx_w1[15]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[15].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_15_ ),
    .Q(\u_datapath/g_wire[15].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[15].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[15].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_15_ ),
    .Q(\u_datapath/g_wire[15].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[15].u_tx/_2_  (.A0(\u_datapath/g_wire[15].u_tx/a1 ),
    .A1(\u_datapath/g_wire[15].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[15].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[15].u_tx/_3_  (.A0(\u_datapath/g_wire[15].u_tx/o_p ),
    .A1(\u_datapath/g_wire[15].u_tx/o_n ),
    .S(clknet_leaf_2_clk),
    .X(tx_wire[15]));
 sg13g2_inv_1 \u_datapath/g_wire[15].u_tx/_4_  (.Y(\u_datapath/g_wire[15].u_tx/_1_ ),
    .A(clknet_4_13_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[15].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[15].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[15].u_tx/o_p ),
    .CLK(clknet_4_13_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[15].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[15].u_tx/a0 ),
    .Q(\u_datapath/g_wire[15].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[15].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[15].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[15]),
    .Q(\u_datapath/g_wire[15].u_tx/a0 ),
    .CLK(clknet_4_6_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[15].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[15]),
    .Q(\u_datapath/g_wire[15].u_tx/a1 ),
    .CLK(clknet_4_7_0_clk_regs));
 sg13g2_inv_2 \u_datapath/g_wire[16].u_rx/_1_  (.Y(\u_datapath/g_wire[16].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[16].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[16].u_rx/r0 ),
    .Q(rx_w0[16]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[16].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[16].u_rx/r1 ),
    .Q(rx_w1[16]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[16].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_16_ ),
    .Q(\u_datapath/g_wire[16].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[16].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[16].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_16_ ),
    .Q(\u_datapath/g_wire[16].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[16].u_tx/_2_  (.A0(\u_datapath/g_wire[16].u_tx/a1 ),
    .A1(\u_datapath/g_wire[16].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[16].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[16].u_tx/_3_  (.A0(\u_datapath/g_wire[16].u_tx/o_p ),
    .A1(\u_datapath/g_wire[16].u_tx/o_n ),
    .S(clknet_leaf_4_clk),
    .X(tx_wire[16]));
 sg13g2_inv_1 \u_datapath/g_wire[16].u_tx/_4_  (.Y(\u_datapath/g_wire[16].u_tx/_1_ ),
    .A(clknet_4_11_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[16].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[16].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[16].u_tx/o_p ),
    .CLK(clknet_4_10_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[16].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[16].u_tx/a0 ),
    .Q(\u_datapath/g_wire[16].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[16].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[16].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[16]),
    .Q(\u_datapath/g_wire[16].u_tx/a0 ),
    .CLK(clknet_4_11_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[16].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[16]),
    .Q(\u_datapath/g_wire[16].u_tx/a1 ),
    .CLK(clknet_4_10_0_clk_regs));
 sg13g2_inv_2 \u_datapath/g_wire[17].u_rx/_1_  (.Y(\u_datapath/g_wire[17].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[17].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[17].u_rx/r0 ),
    .Q(rx_w0[17]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[17].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[17].u_rx/r1 ),
    .Q(rx_w1[17]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[17].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_17_ ),
    .Q(\u_datapath/g_wire[17].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[17].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[17].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_17_ ),
    .Q(\u_datapath/g_wire[17].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[17].u_tx/_2_  (.A0(\u_datapath/g_wire[17].u_tx/a1 ),
    .A1(\u_datapath/g_wire[17].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[17].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[17].u_tx/_3_  (.A0(\u_datapath/g_wire[17].u_tx/o_p ),
    .A1(\u_datapath/g_wire[17].u_tx/o_n ),
    .S(clknet_leaf_2_clk),
    .X(tx_wire[17]));
 sg13g2_inv_1 \u_datapath/g_wire[17].u_tx/_4_  (.Y(\u_datapath/g_wire[17].u_tx/_1_ ),
    .A(clknet_4_12_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[17].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[17].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[17].u_tx/o_p ),
    .CLK(clknet_4_12_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[17].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[17].u_tx/a0 ),
    .Q(\u_datapath/g_wire[17].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[17].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[17].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[17]),
    .Q(\u_datapath/g_wire[17].u_tx/a0 ),
    .CLK(clknet_4_6_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[17].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[17]),
    .Q(\u_datapath/g_wire[17].u_tx/a1 ),
    .CLK(clknet_4_6_0_clk_regs));
 sg13g2_inv_2 \u_datapath/g_wire[18].u_rx/_1_  (.Y(\u_datapath/g_wire[18].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[18].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[18].u_rx/r0 ),
    .Q(rx_w0[18]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[18].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[18].u_rx/r1 ),
    .Q(rx_w1[18]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[18].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_18_ ),
    .Q(\u_datapath/g_wire[18].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[18].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[18].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_18_ ),
    .Q(\u_datapath/g_wire[18].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[18].u_tx/_2_  (.A0(\u_datapath/g_wire[18].u_tx/a1 ),
    .A1(\u_datapath/g_wire[18].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[18].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[18].u_tx/_3_  (.A0(\u_datapath/g_wire[18].u_tx/o_p ),
    .A1(\u_datapath/g_wire[18].u_tx/o_n ),
    .S(clknet_leaf_3_clk),
    .X(tx_wire[18]));
 sg13g2_inv_1 \u_datapath/g_wire[18].u_tx/_4_  (.Y(\u_datapath/g_wire[18].u_tx/_1_ ),
    .A(clknet_4_14_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[18].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[18].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[18].u_tx/o_p ),
    .CLK(clknet_4_14_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[18].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[18].u_tx/a0 ),
    .Q(\u_datapath/g_wire[18].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[18].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[18].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[18]),
    .Q(\u_datapath/g_wire[18].u_tx/a0 ),
    .CLK(clknet_4_14_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[18].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[18]),
    .Q(\u_datapath/g_wire[18].u_tx/a1 ),
    .CLK(clknet_4_14_0_clk_regs));
 sg13g2_inv_2 \u_datapath/g_wire[19].u_rx/_1_  (.Y(\u_datapath/g_wire[19].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[19].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[19].u_rx/r0 ),
    .Q(rx_w0[19]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[19].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[19].u_rx/r1 ),
    .Q(rx_w1[19]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[19].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_19_ ),
    .Q(\u_datapath/g_wire[19].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[19].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[19].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_19_ ),
    .Q(\u_datapath/g_wire[19].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[19].u_tx/_2_  (.A0(\u_datapath/g_wire[19].u_tx/a1 ),
    .A1(\u_datapath/g_wire[19].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[19].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[19].u_tx/_3_  (.A0(\u_datapath/g_wire[19].u_tx/o_p ),
    .A1(\u_datapath/g_wire[19].u_tx/o_n ),
    .S(clknet_leaf_3_clk),
    .X(tx_wire[19]));
 sg13g2_inv_1 \u_datapath/g_wire[19].u_tx/_4_  (.Y(\u_datapath/g_wire[19].u_tx/_1_ ),
    .A(clknet_4_11_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[19].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[19].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[19].u_tx/o_p ),
    .CLK(clknet_4_11_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[19].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[19].u_tx/a0 ),
    .Q(\u_datapath/g_wire[19].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[19].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[19].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[19]),
    .Q(\u_datapath/g_wire[19].u_tx/a0 ),
    .CLK(clknet_4_8_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[19].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[19]),
    .Q(\u_datapath/g_wire[19].u_tx/a1 ),
    .CLK(clknet_4_8_0_clk_regs));
 sg13g2_inv_2 \u_datapath/g_wire[1].u_rx/_1_  (.Y(\u_datapath/g_wire[1].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[1].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[1].u_rx/r0 ),
    .Q(rx_w0[1]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[1].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[1].u_rx/r1 ),
    .Q(rx_w1[1]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[1].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_01_ ),
    .Q(\u_datapath/g_wire[1].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[1].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[1].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_01_ ),
    .Q(\u_datapath/g_wire[1].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[1].u_tx/_2_  (.A0(\u_datapath/g_wire[1].u_tx/a1 ),
    .A1(\u_datapath/g_wire[1].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[1].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[1].u_tx/_3_  (.A0(\u_datapath/g_wire[1].u_tx/o_p ),
    .A1(\u_datapath/g_wire[1].u_tx/o_n ),
    .S(clknet_leaf_5_clk),
    .X(tx_wire[1]));
 sg13g2_inv_1 \u_datapath/g_wire[1].u_tx/_4_  (.Y(\u_datapath/g_wire[1].u_tx/_1_ ),
    .A(clknet_4_2_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[1].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[1].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[1].u_tx/o_p ),
    .CLK(clknet_4_2_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[1].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[1].u_tx/a0 ),
    .Q(\u_datapath/g_wire[1].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[1].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[1].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[1]),
    .Q(\u_datapath/g_wire[1].u_tx/a0 ),
    .CLK(clknet_4_2_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[1].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[1]),
    .Q(\u_datapath/g_wire[1].u_tx/a1 ),
    .CLK(clknet_4_2_0_clk_regs));
 sg13g2_inv_2 \u_datapath/g_wire[20].u_rx/_1_  (.Y(\u_datapath/g_wire[20].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[20].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[20].u_rx/r0 ),
    .Q(rx_w0[20]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[20].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[20].u_rx/r1 ),
    .Q(rx_w1[20]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[20].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_20_ ),
    .Q(\u_datapath/g_wire[20].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[20].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[20].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_20_ ),
    .Q(\u_datapath/g_wire[20].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[20].u_tx/_2_  (.A0(\u_datapath/g_wire[20].u_tx/a1 ),
    .A1(\u_datapath/g_wire[20].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[20].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[20].u_tx/_3_  (.A0(\u_datapath/g_wire[20].u_tx/o_p ),
    .A1(\u_datapath/g_wire[20].u_tx/o_n ),
    .S(clknet_leaf_3_clk),
    .X(tx_wire[20]));
 sg13g2_inv_1 \u_datapath/g_wire[20].u_tx/_4_  (.Y(\u_datapath/g_wire[20].u_tx/_1_ ),
    .A(clknet_4_15_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[20].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[20].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[20].u_tx/o_p ),
    .CLK(clknet_4_15_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[20].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[20].u_tx/a0 ),
    .Q(\u_datapath/g_wire[20].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[20].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[20].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[20]),
    .Q(\u_datapath/g_wire[20].u_tx/a0 ),
    .CLK(clknet_4_15_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[20].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[20]),
    .Q(\u_datapath/g_wire[20].u_tx/a1 ),
    .CLK(clknet_4_15_0_clk_regs));
 sg13g2_inv_2 \u_datapath/g_wire[21].u_rx/_1_  (.Y(\u_datapath/g_wire[21].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[21].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[21].u_rx/r0 ),
    .Q(rx_w0[21]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[21].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[21].u_rx/r1 ),
    .Q(rx_w1[21]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[21].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_21_ ),
    .Q(\u_datapath/g_wire[21].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[21].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[21].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_21_ ),
    .Q(\u_datapath/g_wire[21].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[21].u_tx/_2_  (.A0(\u_datapath/g_wire[21].u_tx/a1 ),
    .A1(\u_datapath/g_wire[21].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[21].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[21].u_tx/_3_  (.A0(\u_datapath/g_wire[21].u_tx/o_p ),
    .A1(\u_datapath/g_wire[21].u_tx/o_n ),
    .S(clknet_leaf_4_clk),
    .X(tx_wire[21]));
 sg13g2_inv_1 \u_datapath/g_wire[21].u_tx/_4_  (.Y(\u_datapath/g_wire[21].u_tx/_1_ ),
    .A(clknet_4_8_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[21].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[21].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[21].u_tx/o_p ),
    .CLK(clknet_4_14_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[21].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[21].u_tx/a0 ),
    .Q(\u_datapath/g_wire[21].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[21].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[21].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[21]),
    .Q(\u_datapath/g_wire[21].u_tx/a0 ),
    .CLK(clknet_4_14_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[21].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[21]),
    .Q(\u_datapath/g_wire[21].u_tx/a1 ),
    .CLK(clknet_4_9_0_clk_regs));
 sg13g2_inv_2 \u_datapath/g_wire[2].u_rx/_1_  (.Y(\u_datapath/g_wire[2].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[2].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[2].u_rx/r0 ),
    .Q(rx_w0[2]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[2].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[2].u_rx/r1 ),
    .Q(rx_w1[2]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[2].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_02_ ),
    .Q(\u_datapath/g_wire[2].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[2].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[2].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_02_ ),
    .Q(\u_datapath/g_wire[2].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[2].u_tx/_2_  (.A0(\u_datapath/g_wire[2].u_tx/a1 ),
    .A1(\u_datapath/g_wire[2].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[2].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[2].u_tx/_3_  (.A0(\u_datapath/g_wire[2].u_tx/o_p ),
    .A1(\u_datapath/g_wire[2].u_tx/o_n ),
    .S(clknet_leaf_4_clk),
    .X(tx_wire[2]));
 sg13g2_inv_1 \u_datapath/g_wire[2].u_tx/_4_  (.Y(\u_datapath/g_wire[2].u_tx/_1_ ),
    .A(clknet_4_10_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[2].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[2].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[2].u_tx/o_p ),
    .CLK(clknet_4_10_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[2].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[2].u_tx/a0 ),
    .Q(\u_datapath/g_wire[2].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[2].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[2].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[2]),
    .Q(\u_datapath/g_wire[2].u_tx/a0 ),
    .CLK(clknet_4_11_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[2].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[2]),
    .Q(\u_datapath/g_wire[2].u_tx/a1 ),
    .CLK(clknet_4_10_0_clk_regs));
 sg13g2_inv_2 \u_datapath/g_wire[3].u_rx/_1_  (.Y(\u_datapath/g_wire[3].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[3].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[3].u_rx/r0 ),
    .Q(rx_w0[3]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[3].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[3].u_rx/r1 ),
    .Q(rx_w1[3]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[3].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_03_ ),
    .Q(\u_datapath/g_wire[3].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[3].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[3].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_03_ ),
    .Q(\u_datapath/g_wire[3].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[3].u_tx/_2_  (.A0(\u_datapath/g_wire[3].u_tx/a1 ),
    .A1(\u_datapath/g_wire[3].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[3].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[3].u_tx/_3_  (.A0(\u_datapath/g_wire[3].u_tx/o_p ),
    .A1(\u_datapath/g_wire[3].u_tx/o_n ),
    .S(clknet_leaf_5_clk),
    .X(tx_wire[3]));
 sg13g2_inv_1 \u_datapath/g_wire[3].u_tx/_4_  (.Y(\u_datapath/g_wire[3].u_tx/_1_ ),
    .A(clknet_4_0_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[3].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[3].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[3].u_tx/o_p ),
    .CLK(clknet_4_2_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[3].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[3].u_tx/a0 ),
    .Q(\u_datapath/g_wire[3].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[3].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[3].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[3]),
    .Q(\u_datapath/g_wire[3].u_tx/a0 ),
    .CLK(clknet_4_0_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[3].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[3]),
    .Q(\u_datapath/g_wire[3].u_tx/a1 ),
    .CLK(clknet_4_3_0_clk_regs));
 sg13g2_inv_2 \u_datapath/g_wire[4].u_rx/_1_  (.Y(\u_datapath/g_wire[4].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[4].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[4].u_rx/r0 ),
    .Q(rx_w0[4]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[4].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[4].u_rx/r1 ),
    .Q(rx_w1[4]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[4].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_04_ ),
    .Q(\u_datapath/g_wire[4].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[4].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[4].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_04_ ),
    .Q(\u_datapath/g_wire[4].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[4].u_tx/_2_  (.A0(\u_datapath/g_wire[4].u_tx/a1 ),
    .A1(\u_datapath/g_wire[4].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[4].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[4].u_tx/_3_  (.A0(\u_datapath/g_wire[4].u_tx/o_p ),
    .A1(\u_datapath/g_wire[4].u_tx/o_n ),
    .S(clknet_leaf_0_clk),
    .X(tx_wire[4]));
 sg13g2_inv_1 \u_datapath/g_wire[4].u_tx/_4_  (.Y(\u_datapath/g_wire[4].u_tx/_1_ ),
    .A(clknet_4_1_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[4].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[4].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[4].u_tx/o_p ),
    .CLK(clknet_4_1_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[4].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[4].u_tx/a0 ),
    .Q(\u_datapath/g_wire[4].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[4].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[4].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[4]),
    .Q(\u_datapath/g_wire[4].u_tx/a0 ),
    .CLK(clknet_4_4_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[4].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[4]),
    .Q(\u_datapath/g_wire[4].u_tx/a1 ),
    .CLK(clknet_4_0_0_clk_regs));
 sg13g2_inv_2 \u_datapath/g_wire[5].u_rx/_1_  (.Y(\u_datapath/g_wire[5].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[5].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[5].u_rx/r0 ),
    .Q(rx_w0[5]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[5].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[5].u_rx/r1 ),
    .Q(rx_w1[5]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[5].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_05_ ),
    .Q(\u_datapath/g_wire[5].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[5].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[5].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_05_ ),
    .Q(\u_datapath/g_wire[5].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[5].u_tx/_2_  (.A0(\u_datapath/g_wire[5].u_tx/a1 ),
    .A1(\u_datapath/g_wire[5].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[5].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[5].u_tx/_3_  (.A0(\u_datapath/g_wire[5].u_tx/o_p ),
    .A1(\u_datapath/g_wire[5].u_tx/o_n ),
    .S(clknet_leaf_0_clk),
    .X(tx_wire[5]));
 sg13g2_inv_1 \u_datapath/g_wire[5].u_tx/_4_  (.Y(\u_datapath/g_wire[5].u_tx/_1_ ),
    .A(clknet_4_3_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[5].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[5].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[5].u_tx/o_p ),
    .CLK(clknet_4_3_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[5].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[5].u_tx/a0 ),
    .Q(\u_datapath/g_wire[5].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[5].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[5].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[5]),
    .Q(\u_datapath/g_wire[5].u_tx/a0 ),
    .CLK(clknet_4_0_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[5].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[5]),
    .Q(\u_datapath/g_wire[5].u_tx/a1 ),
    .CLK(clknet_4_0_0_clk_regs));
 sg13g2_inv_2 \u_datapath/g_wire[6].u_rx/_1_  (.Y(\u_datapath/g_wire[6].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[6].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[6].u_rx/r0 ),
    .Q(rx_w0[6]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[6].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[6].u_rx/r1 ),
    .Q(rx_w1[6]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[6].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_06_ ),
    .Q(\u_datapath/g_wire[6].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[6].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[6].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_06_ ),
    .Q(\u_datapath/g_wire[6].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[6].u_tx/_2_  (.A0(\u_datapath/g_wire[6].u_tx/a1 ),
    .A1(\u_datapath/g_wire[6].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[6].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[6].u_tx/_3_  (.A0(\u_datapath/g_wire[6].u_tx/o_p ),
    .A1(\u_datapath/g_wire[6].u_tx/o_n ),
    .S(clknet_leaf_1_clk),
    .X(tx_wire[6]));
 sg13g2_inv_1 \u_datapath/g_wire[6].u_tx/_4_  (.Y(\u_datapath/g_wire[6].u_tx/_1_ ),
    .A(clknet_4_6_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[6].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[6].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[6].u_tx/o_p ),
    .CLK(clknet_4_6_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[6].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[6].u_tx/a0 ),
    .Q(\u_datapath/g_wire[6].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[6].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[6].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[6]),
    .Q(\u_datapath/g_wire[6].u_tx/a0 ),
    .CLK(clknet_4_5_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[6].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[6]),
    .Q(\u_datapath/g_wire[6].u_tx/a1 ),
    .CLK(clknet_4_5_0_clk_regs));
 sg13g2_inv_2 \u_datapath/g_wire[7].u_rx/_1_  (.Y(\u_datapath/g_wire[7].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[7].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[7].u_rx/r0 ),
    .Q(rx_w0[7]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[7].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[7].u_rx/r1 ),
    .Q(rx_w1[7]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[7].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_07_ ),
    .Q(\u_datapath/g_wire[7].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[7].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[7].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_07_ ),
    .Q(\u_datapath/g_wire[7].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[7].u_tx/_2_  (.A0(\u_datapath/g_wire[7].u_tx/a1 ),
    .A1(\u_datapath/g_wire[7].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[7].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[7].u_tx/_3_  (.A0(\u_datapath/g_wire[7].u_tx/o_p ),
    .A1(\u_datapath/g_wire[7].u_tx/o_n ),
    .S(clknet_leaf_0_clk),
    .X(tx_wire[7]));
 sg13g2_inv_1 \u_datapath/g_wire[7].u_tx/_4_  (.Y(\u_datapath/g_wire[7].u_tx/_1_ ),
    .A(clknet_4_1_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[7].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[7].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[7].u_tx/o_p ),
    .CLK(clknet_4_4_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[7].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[7].u_tx/a0 ),
    .Q(\u_datapath/g_wire[7].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[7].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[7].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[7]),
    .Q(\u_datapath/g_wire[7].u_tx/a0 ),
    .CLK(clknet_4_1_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[7].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[7]),
    .Q(\u_datapath/g_wire[7].u_tx/a1 ),
    .CLK(clknet_4_1_0_clk_regs));
 sg13g2_inv_2 \u_datapath/g_wire[8].u_rx/_1_  (.Y(\u_datapath/g_wire[8].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[8].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[8].u_rx/r0 ),
    .Q(rx_w0[8]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[8].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[8].u_rx/r1 ),
    .Q(rx_w1[8]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[8].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_08_ ),
    .Q(\u_datapath/g_wire[8].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[8].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[8].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_08_ ),
    .Q(\u_datapath/g_wire[8].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[8].u_tx/_2_  (.A0(\u_datapath/g_wire[8].u_tx/a1 ),
    .A1(\u_datapath/g_wire[8].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[8].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[8].u_tx/_3_  (.A0(\u_datapath/g_wire[8].u_tx/o_p ),
    .A1(\u_datapath/g_wire[8].u_tx/o_n ),
    .S(clknet_leaf_1_clk),
    .X(tx_wire[8]));
 sg13g2_inv_1 \u_datapath/g_wire[8].u_tx/_4_  (.Y(\u_datapath/g_wire[8].u_tx/_1_ ),
    .A(clknet_4_6_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[8].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[8].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[8].u_tx/o_p ),
    .CLK(clknet_4_7_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[8].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[8].u_tx/a0 ),
    .Q(\u_datapath/g_wire[8].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[8].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[8].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[8]),
    .Q(\u_datapath/g_wire[8].u_tx/a0 ),
    .CLK(clknet_4_7_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[8].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[8]),
    .Q(\u_datapath/g_wire[8].u_tx/a1 ),
    .CLK(clknet_4_7_0_clk_regs));
 sg13g2_inv_2 \u_datapath/g_wire[9].u_rx/_1_  (.Y(\u_datapath/g_wire[9].u_rx/_0_ ),
    .A(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[9].u_rx/_2_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[9].u_rx/r0 ),
    .Q(rx_w0[9]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[9].u_rx/_3_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[9].u_rx/r1 ),
    .Q(rx_w1[9]),
    .CLK(rx_clk));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[9].u_rx/_4_  (.RESET_B(rst_n),
    .D(\clknet_1_0__leaf_u_datapath/_09_ ),
    .Q(\u_datapath/g_wire[9].u_rx/r1 ),
    .CLK(\u_datapath/g_wire[9].u_rx/_0_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[9].u_rx/_5_  (.RESET_B(rst_n),
    .D(\clknet_1_1__leaf_u_datapath/_09_ ),
    .Q(\u_datapath/g_wire[9].u_rx/r0 ),
    .CLK(rx_clk));
 sg13g2_mux2_1 \u_datapath/g_wire[9].u_tx/_2_  (.A0(\u_datapath/g_wire[9].u_tx/a1 ),
    .A1(\u_datapath/g_wire[9].u_tx/a0 ),
    .S(sdr),
    .X(\u_datapath/g_wire[9].u_tx/_0_ ));
 sg13g2_mux2_1 \u_datapath/g_wire[9].u_tx/_3_  (.A0(\u_datapath/g_wire[9].u_tx/o_p ),
    .A1(\u_datapath/g_wire[9].u_tx/o_n ),
    .S(clknet_leaf_3_clk),
    .X(tx_wire[9]));
 sg13g2_inv_1 \u_datapath/g_wire[9].u_tx/_4_  (.Y(\u_datapath/g_wire[9].u_tx/_1_ ),
    .A(clknet_4_8_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[9].u_tx/_5_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[9].u_tx/_0_ ),
    .Q(\u_datapath/g_wire[9].u_tx/o_p ),
    .CLK(clknet_4_8_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[9].u_tx/_6_  (.RESET_B(rst_n),
    .D(\u_datapath/g_wire[9].u_tx/a0 ),
    .Q(\u_datapath/g_wire[9].u_tx/o_n ),
    .CLK(\u_datapath/g_wire[9].u_tx/_1_ ));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[9].u_tx/_7_  (.RESET_B(rst_n),
    .D(tx_w0[9]),
    .Q(\u_datapath/g_wire[9].u_tx/a0 ),
    .CLK(clknet_4_9_0_clk_regs));
 sg13g2_dfrbpq_1 \u_datapath/g_wire[9].u_tx/_8_  (.RESET_B(rst_n),
    .D(tx_w1[9]),
    .Q(\u_datapath/g_wire[9].u_tx/a1 ),
    .CLK(clknet_4_9_0_clk_regs));
 sg13g2_nor2_1 \u_rx_remap_q0/_061_  (.A(rx_pos[1]),
    .B(rx_pos[0]),
    .Y(\u_rx_remap_q0/_000_ ));
 sg13g2_nor2b_2 \u_rx_remap_q0/_062_  (.A(rx_pos[4]),
    .B_N(rx_en),
    .Y(\u_rx_remap_q0/_001_ ));
 sg13g2_nor2_2 \u_rx_remap_q0/_063_  (.A(rx_pos[3]),
    .B(rx_pos[2]),
    .Y(\u_rx_remap_q0/_002_ ));
 sg13g2_nand3_1 \u_rx_remap_q0/_064_  (.B(\u_rx_remap_q0/net16 ),
    .C(\u_rx_remap_q0/_002_ ),
    .A(\u_rx_remap_q0/_000_ ),
    .Y(\u_rx_remap_q0/_003_ ));
 sg13g2_mux2_1 \u_rx_remap_q0/_065_  (.A0(rx_w0[2]),
    .A1(rx_w0[0]),
    .S(\u_rx_remap_q0/_003_ ),
    .X(rx_q0[0]));
 sg13g2_nand2_1 \u_rx_remap_q0/_066_  (.Y(\u_rx_remap_q0/_004_ ),
    .A(\u_rx_remap_q0/_001_ ),
    .B(\u_rx_remap_q0/_002_ ));
 sg13g2_nor2_1 \u_rx_remap_q0/_067_  (.A(rx_pos[1]),
    .B(\u_rx_remap_q0/_004_ ),
    .Y(\u_rx_remap_q0/_005_ ));
 sg13g2_mux2_1 \u_rx_remap_q0/_068_  (.A0(rx_w0[1]),
    .A1(rx_w0[3]),
    .S(\u_rx_remap_q0/_005_ ),
    .X(rx_q0[1]));
 sg13g2_nand2_1 \u_rx_remap_q0/_069_  (.Y(\u_rx_remap_q0/_006_ ),
    .A(rx_pos[1]),
    .B(rx_pos[0]));
 sg13g2_nand3_1 \u_rx_remap_q0/_070_  (.B(\u_rx_remap_q0/_002_ ),
    .C(\u_rx_remap_q0/_006_ ),
    .A(\u_rx_remap_q0/net16 ),
    .Y(\u_rx_remap_q0/_007_ ));
 sg13g2_mux2_1 \u_rx_remap_q0/_071_  (.A0(rx_w0[4]),
    .A1(rx_w0[2]),
    .S(\u_rx_remap_q0/_007_ ),
    .X(rx_q0[2]));
 sg13g2_mux2_1 \u_rx_remap_q0/_072_  (.A0(rx_w0[5]),
    .A1(rx_w0[3]),
    .S(\u_rx_remap_q0/_004_ ),
    .X(rx_q0[3]));
 sg13g2_or2_1 \u_rx_remap_q0/_073_  (.X(\u_rx_remap_q0/_008_ ),
    .B(rx_pos[0]),
    .A(rx_pos[1]));
 sg13g2_nand2b_2 \u_rx_remap_q0/_074_  (.Y(\u_rx_remap_q0/_009_ ),
    .B(\u_rx_remap_q0/net16 ),
    .A_N(rx_pos[3]));
 sg13g2_a21oi_1 \u_rx_remap_q0/_075_  (.A1(rx_pos[2]),
    .A2(\u_rx_remap_q0/_008_ ),
    .Y(\u_rx_remap_q0/_010_ ),
    .B1(\u_rx_remap_q0/_009_ ));
 sg13g2_mux2_1 \u_rx_remap_q0/_076_  (.A0(rx_w0[4]),
    .A1(rx_w0[6]),
    .S(\u_rx_remap_q0/_010_ ),
    .X(rx_q0[4]));
 sg13g2_a21oi_1 \u_rx_remap_q0/_077_  (.A1(rx_pos[1]),
    .A2(rx_pos[2]),
    .Y(\u_rx_remap_q0/_011_ ),
    .B1(\u_rx_remap_q0/_009_ ));
 sg13g2_mux2_1 \u_rx_remap_q0/_078_  (.A0(rx_w0[5]),
    .A1(rx_w0[7]),
    .S(\u_rx_remap_q0/_011_ ),
    .X(rx_q0[5]));
 sg13g2_and2_1 \u_rx_remap_q0/_079_  (.A(rx_pos[1]),
    .B(rx_pos[0]),
    .X(\u_rx_remap_q0/_012_ ));
 sg13g2_a21oi_1 \u_rx_remap_q0/_080_  (.A1(rx_pos[2]),
    .A2(\u_rx_remap_q0/_012_ ),
    .Y(\u_rx_remap_q0/_013_ ),
    .B1(\u_rx_remap_q0/_009_ ));
 sg13g2_mux2_1 \u_rx_remap_q0/_081_  (.A0(rx_w0[6]),
    .A1(rx_w0[8]),
    .S(\u_rx_remap_q0/_013_ ),
    .X(rx_q0[6]));
 sg13g2_mux2_2 \u_rx_remap_q0/_082_  (.A0(rx_w0[9]),
    .A1(rx_w0[7]),
    .S(\u_rx_remap_q0/_009_ ),
    .X(rx_q0[7]));
 sg13g2_nand2_1 \u_rx_remap_q0/_083_  (.Y(\u_rx_remap_q0/_014_ ),
    .A(rx_pos[3]),
    .B(rx_pos[2]));
 sg13g2_nand2_2 \u_rx_remap_q0/_084_  (.Y(\u_rx_remap_q0/_015_ ),
    .A(\u_rx_remap_q0/net16 ),
    .B(\u_rx_remap_q0/_014_ ));
 sg13g2_a21oi_1 \u_rx_remap_q0/_085_  (.A1(rx_pos[3]),
    .A2(\u_rx_remap_q0/_008_ ),
    .Y(\u_rx_remap_q0/_016_ ),
    .B1(\u_rx_remap_q0/_015_ ));
 sg13g2_mux2_1 \u_rx_remap_q0/_086_  (.A0(rx_w0[8]),
    .A1(rx_w0[10]),
    .S(\u_rx_remap_q0/_016_ ),
    .X(rx_q0[8]));
 sg13g2_a21oi_1 \u_rx_remap_q0/_087_  (.A1(rx_pos[1]),
    .A2(rx_pos[3]),
    .Y(\u_rx_remap_q0/_017_ ),
    .B1(\u_rx_remap_q0/_015_ ));
 sg13g2_mux2_1 \u_rx_remap_q0/_088_  (.A0(rx_w0[9]),
    .A1(rx_w0[11]),
    .S(\u_rx_remap_q0/_017_ ),
    .X(rx_q0[9]));
 sg13g2_a21oi_1 \u_rx_remap_q0/_089_  (.A1(rx_pos[3]),
    .A2(\u_rx_remap_q0/_012_ ),
    .Y(\u_rx_remap_q0/_018_ ),
    .B1(\u_rx_remap_q0/_015_ ));
 sg13g2_mux2_1 \u_rx_remap_q0/_090_  (.A0(rx_w0[10]),
    .A1(rx_w0[12]),
    .S(\u_rx_remap_q0/_018_ ),
    .X(rx_q0[10]));
 sg13g2_mux2_1 \u_rx_remap_q0/_091_  (.A0(rx_w0[13]),
    .A1(rx_w0[11]),
    .S(\u_rx_remap_q0/_015_ ),
    .X(rx_q0[11]));
 sg13g2_o21ai_1 \u_rx_remap_q0/_092_  (.B1(\u_rx_remap_q0/net16 ),
    .Y(\u_rx_remap_q0/_019_ ),
    .A1(\u_rx_remap_q0/_000_ ),
    .A2(\u_rx_remap_q0/_014_ ));
 sg13g2_mux2_1 \u_rx_remap_q0/_093_  (.A0(rx_w0[14]),
    .A1(rx_w0[12]),
    .S(\u_rx_remap_q0/_019_ ),
    .X(rx_q0[12]));
 sg13g2_inv_1 \u_rx_remap_q0/_094_  (.Y(\u_rx_remap_q0/_020_ ),
    .A(rx_pos[1]));
 sg13g2_o21ai_1 \u_rx_remap_q0/_095_  (.B1(\u_rx_remap_q0/net16 ),
    .Y(\u_rx_remap_q0/_021_ ),
    .A1(\u_rx_remap_q0/_020_ ),
    .A2(\u_rx_remap_q0/_014_ ));
 sg13g2_mux2_1 \u_rx_remap_q0/_096_  (.A0(rx_w0[15]),
    .A1(rx_w0[13]),
    .S(\u_rx_remap_q0/_021_ ),
    .X(rx_q0[13]));
 sg13g2_o21ai_1 \u_rx_remap_q0/_097_  (.B1(\u_rx_remap_q0/net16 ),
    .Y(\u_rx_remap_q0/_022_ ),
    .A1(\u_rx_remap_q0/_006_ ),
    .A2(\u_rx_remap_q0/_014_ ));
 sg13g2_mux2_1 \u_rx_remap_q0/_098_  (.A0(rx_w0[16]),
    .A1(rx_w0[14]),
    .S(\u_rx_remap_q0/_022_ ),
    .X(rx_q0[14]));
 sg13g2_mux2_2 \u_rx_remap_q0/_099_  (.A0(rx_w0[15]),
    .A1(rx_w0[17]),
    .S(\u_rx_remap_q0/net16 ),
    .X(rx_q0[15]));
 sg13g2_nand2_1 \u_rx_remap_q0/_100_  (.Y(\u_rx_remap_q0/_023_ ),
    .A(rx_en),
    .B(\u_rx_remap_q0/_002_ ));
 sg13g2_nand2b_1 \u_rx_remap_q0/_101_  (.Y(\u_rx_remap_q0/_024_ ),
    .B(rx_en),
    .A_N(rx_pos[4]));
 sg13g2_o21ai_1 \u_rx_remap_q0/_102_  (.B1(\u_rx_remap_q0/_024_ ),
    .Y(\u_rx_remap_q0/_025_ ),
    .A1(\u_rx_remap_q0/_008_ ),
    .A2(\u_rx_remap_q0/_023_ ));
 sg13g2_mux2_1 \u_rx_remap_q0/_103_  (.A0(rx_w0[16]),
    .A1(rx_w0[18]),
    .S(\u_rx_remap_q0/_025_ ),
    .X(rx_q0[16]));
 sg13g2_o21ai_1 \u_rx_remap_q0/_104_  (.B1(\u_rx_remap_q0/_024_ ),
    .Y(\u_rx_remap_q0/_026_ ),
    .A1(rx_pos[1]),
    .A2(\u_rx_remap_q0/_023_ ));
 sg13g2_mux2_1 \u_rx_remap_q0/_105_  (.A0(rx_w0[17]),
    .A1(rx_w0[19]),
    .S(\u_rx_remap_q0/_026_ ),
    .X(rx_q0[17]));
 sg13g2_o21ai_1 \u_rx_remap_q0/_106_  (.B1(\u_rx_remap_q0/_024_ ),
    .Y(\u_rx_remap_q0/_027_ ),
    .A1(\u_rx_remap_q0/_023_ ),
    .A2(\u_rx_remap_q0/_012_ ));
 sg13g2_mux2_1 \u_rx_remap_q0/_107_  (.A0(rx_w0[18]),
    .A1(rx_w0[20]),
    .S(\u_rx_remap_q0/_027_ ),
    .X(rx_q0[18]));
 sg13g2_nand2_1 \u_rx_remap_q0/_108_  (.Y(\u_rx_remap_q0/_028_ ),
    .A(\u_rx_remap_q0/_024_ ),
    .B(\u_rx_remap_q0/_023_ ));
 sg13g2_mux2_1 \u_rx_remap_q0/_109_  (.A0(rx_w0[19]),
    .A1(rx_w0[21]),
    .S(\u_rx_remap_q0/_028_ ),
    .X(rx_q0[19]));
 sg13g2_tiehi \u_rx_remap_q0/_110_  (.L_HI(\u_rx_remap_q0/_029_ ));
 sg13g2_tiehi \u_rx_remap_q0/_111_  (.L_HI(\u_rx_remap_q0/_030_ ));
 sg13g2_tielo \u_rx_remap_q0/_112_  (.L_LO(\u_rx_remap_q0/_031_ ));
 sg13g2_tielo \u_rx_remap_q0/_113_  (.L_LO(\u_rx_remap_q0/_032_ ));
 sg13g2_tielo \u_rx_remap_q0/_114_  (.L_LO(\u_rx_remap_q0/_033_ ));
 sg13g2_tielo \u_rx_remap_q0/_115_  (.L_LO(\u_rx_remap_q0/_034_ ));
 sg13g2_tielo \u_rx_remap_q0/_116_  (.L_LO(\u_rx_remap_q0/_035_ ));
 sg13g2_tielo \u_rx_remap_q0/_117_  (.L_LO(\u_rx_remap_q0/_036_ ));
 sg13g2_tielo \u_rx_remap_q0/_118_  (.L_LO(\u_rx_remap_q0/_037_ ));
 sg13g2_tielo \u_rx_remap_q0/_119_  (.L_LO(\u_rx_remap_q0/_038_ ));
 sg13g2_tielo \u_rx_remap_q0/_120_  (.L_LO(\u_rx_remap_q0/_039_ ));
 sg13g2_tielo \u_rx_remap_q0/_121_  (.L_LO(\u_rx_remap_q0/_040_ ));
 sg13g2_tielo \u_rx_remap_q0/_122_  (.L_LO(\u_rx_remap_q0/_041_ ));
 sg13g2_tielo \u_rx_remap_q0/_123_  (.L_LO(\u_rx_remap_q0/_042_ ));
 sg13g2_tielo \u_rx_remap_q0/_124_  (.L_LO(\u_rx_remap_q0/_043_ ));
 sg13g2_tielo \u_rx_remap_q0/_125_  (.L_LO(\u_rx_remap_q0/_044_ ));
 sg13g2_tielo \u_rx_remap_q0/_126_  (.L_LO(\u_rx_remap_q0/_045_ ));
 sg13g2_tielo \u_rx_remap_q0/_127_  (.L_LO(\u_rx_remap_q0/_046_ ));
 sg13g2_tielo \u_rx_remap_q0/_128_  (.L_LO(\u_rx_remap_q0/_047_ ));
 sg13g2_tielo \u_rx_remap_q0/_129_  (.L_LO(\u_rx_remap_q0/_048_ ));
 sg13g2_tielo \u_rx_remap_q0/_130_  (.L_LO(\u_rx_remap_q0/_049_ ));
 sg13g2_tielo \u_rx_remap_q0/_131_  (.L_LO(\u_rx_remap_q0/_050_ ));
 sg13g2_tielo \u_rx_remap_q0/_132_  (.L_LO(\u_rx_remap_q0/_051_ ));
 sg13g2_tielo \u_rx_remap_q0/_133_  (.L_LO(\u_rx_remap_q0/_052_ ));
 sg13g2_tielo \u_rx_remap_q0/_134_  (.L_LO(\u_rx_remap_q0/_053_ ));
 sg13g2_tielo \u_rx_remap_q0/_135_  (.L_LO(\u_rx_remap_q0/_054_ ));
 sg13g2_tielo \u_rx_remap_q0/_136_  (.L_LO(\u_rx_remap_q0/_055_ ));
 sg13g2_tielo \u_rx_remap_q0/_137_  (.L_LO(\u_rx_remap_q0/_056_ ));
 sg13g2_tielo \u_rx_remap_q0/_138_  (.L_LO(\u_rx_remap_q0/_057_ ));
 sg13g2_tielo \u_rx_remap_q0/_139_  (.L_LO(\u_rx_remap_q0/_058_ ));
 sg13g2_tielo \u_rx_remap_q0/_140_  (.L_LO(\u_rx_remap_q0/_059_ ));
 sg13g2_tielo \u_rx_remap_q0/_141_  (.L_LO(\u_rx_remap_q0/_060_ ));
 sg13g2_buf_1 \u_rx_remap_q0/place16  (.A(\u_rx_remap_q0/_001_ ),
    .X(\u_rx_remap_q0/net16 ));
 sg13g2_nor2_1 \u_rx_remap_q1/_061_  (.A(rx_pos[1]),
    .B(rx_pos[0]),
    .Y(\u_rx_remap_q1/_000_ ));
 sg13g2_nor2b_2 \u_rx_remap_q1/_062_  (.A(rx_pos[4]),
    .B_N(rx_en),
    .Y(\u_rx_remap_q1/_001_ ));
 sg13g2_nor2_2 \u_rx_remap_q1/_063_  (.A(rx_pos[3]),
    .B(rx_pos[2]),
    .Y(\u_rx_remap_q1/_002_ ));
 sg13g2_nand3_1 \u_rx_remap_q1/_064_  (.B(\u_rx_remap_q1/net15 ),
    .C(\u_rx_remap_q1/_002_ ),
    .A(\u_rx_remap_q1/_000_ ),
    .Y(\u_rx_remap_q1/_003_ ));
 sg13g2_mux2_1 \u_rx_remap_q1/_065_  (.A0(rx_w1[2]),
    .A1(rx_w1[0]),
    .S(\u_rx_remap_q1/_003_ ),
    .X(rx_q1[0]));
 sg13g2_nand2_1 \u_rx_remap_q1/_066_  (.Y(\u_rx_remap_q1/_004_ ),
    .A(\u_rx_remap_q1/net15 ),
    .B(\u_rx_remap_q1/_002_ ));
 sg13g2_nor2_1 \u_rx_remap_q1/_067_  (.A(rx_pos[1]),
    .B(\u_rx_remap_q1/_004_ ),
    .Y(\u_rx_remap_q1/_005_ ));
 sg13g2_mux2_1 \u_rx_remap_q1/_068_  (.A0(rx_w1[1]),
    .A1(rx_w1[3]),
    .S(\u_rx_remap_q1/_005_ ),
    .X(rx_q1[1]));
 sg13g2_nand2_1 \u_rx_remap_q1/_069_  (.Y(\u_rx_remap_q1/_006_ ),
    .A(rx_pos[1]),
    .B(rx_pos[0]));
 sg13g2_nand3_1 \u_rx_remap_q1/_070_  (.B(\u_rx_remap_q1/_002_ ),
    .C(\u_rx_remap_q1/_006_ ),
    .A(\u_rx_remap_q1/net15 ),
    .Y(\u_rx_remap_q1/_007_ ));
 sg13g2_mux2_1 \u_rx_remap_q1/_071_  (.A0(rx_w1[4]),
    .A1(rx_w1[2]),
    .S(\u_rx_remap_q1/_007_ ),
    .X(rx_q1[2]));
 sg13g2_mux2_1 \u_rx_remap_q1/_072_  (.A0(rx_w1[5]),
    .A1(rx_w1[3]),
    .S(\u_rx_remap_q1/_004_ ),
    .X(rx_q1[3]));
 sg13g2_or2_1 \u_rx_remap_q1/_073_  (.X(\u_rx_remap_q1/_008_ ),
    .B(rx_pos[0]),
    .A(rx_pos[1]));
 sg13g2_nand2b_2 \u_rx_remap_q1/_074_  (.Y(\u_rx_remap_q1/_009_ ),
    .B(\u_rx_remap_q1/net15 ),
    .A_N(rx_pos[3]));
 sg13g2_a21oi_1 \u_rx_remap_q1/_075_  (.A1(rx_pos[2]),
    .A2(\u_rx_remap_q1/_008_ ),
    .Y(\u_rx_remap_q1/_010_ ),
    .B1(\u_rx_remap_q1/_009_ ));
 sg13g2_mux2_1 \u_rx_remap_q1/_076_  (.A0(rx_w1[4]),
    .A1(rx_w1[6]),
    .S(\u_rx_remap_q1/_010_ ),
    .X(rx_q1[4]));
 sg13g2_a21oi_1 \u_rx_remap_q1/_077_  (.A1(rx_pos[1]),
    .A2(rx_pos[2]),
    .Y(\u_rx_remap_q1/_011_ ),
    .B1(\u_rx_remap_q1/_009_ ));
 sg13g2_mux2_1 \u_rx_remap_q1/_078_  (.A0(rx_w1[5]),
    .A1(rx_w1[7]),
    .S(\u_rx_remap_q1/_011_ ),
    .X(rx_q1[5]));
 sg13g2_and2_1 \u_rx_remap_q1/_079_  (.A(rx_pos[1]),
    .B(rx_pos[0]),
    .X(\u_rx_remap_q1/_012_ ));
 sg13g2_a21oi_1 \u_rx_remap_q1/_080_  (.A1(rx_pos[2]),
    .A2(\u_rx_remap_q1/_012_ ),
    .Y(\u_rx_remap_q1/_013_ ),
    .B1(\u_rx_remap_q1/_009_ ));
 sg13g2_mux2_1 \u_rx_remap_q1/_081_  (.A0(rx_w1[6]),
    .A1(rx_w1[8]),
    .S(\u_rx_remap_q1/_013_ ),
    .X(rx_q1[6]));
 sg13g2_mux2_2 \u_rx_remap_q1/_082_  (.A0(rx_w1[9]),
    .A1(rx_w1[7]),
    .S(\u_rx_remap_q1/_009_ ),
    .X(rx_q1[7]));
 sg13g2_nand2_1 \u_rx_remap_q1/_083_  (.Y(\u_rx_remap_q1/_014_ ),
    .A(rx_pos[3]),
    .B(rx_pos[2]));
 sg13g2_nand2_2 \u_rx_remap_q1/_084_  (.Y(\u_rx_remap_q1/_015_ ),
    .A(\u_rx_remap_q1/net15 ),
    .B(\u_rx_remap_q1/_014_ ));
 sg13g2_a21oi_1 \u_rx_remap_q1/_085_  (.A1(rx_pos[3]),
    .A2(\u_rx_remap_q1/_008_ ),
    .Y(\u_rx_remap_q1/_016_ ),
    .B1(\u_rx_remap_q1/_015_ ));
 sg13g2_mux2_1 \u_rx_remap_q1/_086_  (.A0(rx_w1[8]),
    .A1(rx_w1[10]),
    .S(\u_rx_remap_q1/_016_ ),
    .X(rx_q1[8]));
 sg13g2_a21oi_1 \u_rx_remap_q1/_087_  (.A1(rx_pos[1]),
    .A2(rx_pos[3]),
    .Y(\u_rx_remap_q1/_017_ ),
    .B1(\u_rx_remap_q1/_015_ ));
 sg13g2_mux2_1 \u_rx_remap_q1/_088_  (.A0(rx_w1[9]),
    .A1(rx_w1[11]),
    .S(\u_rx_remap_q1/_017_ ),
    .X(rx_q1[9]));
 sg13g2_a21oi_1 \u_rx_remap_q1/_089_  (.A1(rx_pos[3]),
    .A2(\u_rx_remap_q1/_012_ ),
    .Y(\u_rx_remap_q1/_018_ ),
    .B1(\u_rx_remap_q1/_015_ ));
 sg13g2_mux2_1 \u_rx_remap_q1/_090_  (.A0(rx_w1[10]),
    .A1(rx_w1[12]),
    .S(\u_rx_remap_q1/_018_ ),
    .X(rx_q1[10]));
 sg13g2_mux2_1 \u_rx_remap_q1/_091_  (.A0(rx_w1[13]),
    .A1(rx_w1[11]),
    .S(\u_rx_remap_q1/_015_ ),
    .X(rx_q1[11]));
 sg13g2_o21ai_1 \u_rx_remap_q1/_092_  (.B1(\u_rx_remap_q1/net15 ),
    .Y(\u_rx_remap_q1/_019_ ),
    .A1(\u_rx_remap_q1/_000_ ),
    .A2(\u_rx_remap_q1/_014_ ));
 sg13g2_mux2_1 \u_rx_remap_q1/_093_  (.A0(rx_w1[14]),
    .A1(rx_w1[12]),
    .S(\u_rx_remap_q1/_019_ ),
    .X(rx_q1[12]));
 sg13g2_inv_1 \u_rx_remap_q1/_094_  (.Y(\u_rx_remap_q1/_020_ ),
    .A(rx_pos[1]));
 sg13g2_o21ai_1 \u_rx_remap_q1/_095_  (.B1(\u_rx_remap_q1/_001_ ),
    .Y(\u_rx_remap_q1/_021_ ),
    .A1(\u_rx_remap_q1/_020_ ),
    .A2(\u_rx_remap_q1/_014_ ));
 sg13g2_mux2_1 \u_rx_remap_q1/_096_  (.A0(rx_w1[15]),
    .A1(rx_w1[13]),
    .S(\u_rx_remap_q1/_021_ ),
    .X(rx_q1[13]));
 sg13g2_o21ai_1 \u_rx_remap_q1/_097_  (.B1(\u_rx_remap_q1/net15 ),
    .Y(\u_rx_remap_q1/_022_ ),
    .A1(\u_rx_remap_q1/_006_ ),
    .A2(\u_rx_remap_q1/_014_ ));
 sg13g2_mux2_1 \u_rx_remap_q1/_098_  (.A0(rx_w1[16]),
    .A1(rx_w1[14]),
    .S(\u_rx_remap_q1/_022_ ),
    .X(rx_q1[14]));
 sg13g2_mux2_2 \u_rx_remap_q1/_099_  (.A0(rx_w1[15]),
    .A1(rx_w1[17]),
    .S(\u_rx_remap_q1/_001_ ),
    .X(rx_q1[15]));
 sg13g2_nand2_1 \u_rx_remap_q1/_100_  (.Y(\u_rx_remap_q1/_023_ ),
    .A(rx_en),
    .B(\u_rx_remap_q1/_002_ ));
 sg13g2_nand2b_1 \u_rx_remap_q1/_101_  (.Y(\u_rx_remap_q1/_024_ ),
    .B(rx_en),
    .A_N(rx_pos[4]));
 sg13g2_o21ai_1 \u_rx_remap_q1/_102_  (.B1(\u_rx_remap_q1/_024_ ),
    .Y(\u_rx_remap_q1/_025_ ),
    .A1(\u_rx_remap_q1/_008_ ),
    .A2(\u_rx_remap_q1/_023_ ));
 sg13g2_mux2_1 \u_rx_remap_q1/_103_  (.A0(rx_w1[16]),
    .A1(rx_w1[18]),
    .S(\u_rx_remap_q1/_025_ ),
    .X(rx_q1[16]));
 sg13g2_o21ai_1 \u_rx_remap_q1/_104_  (.B1(\u_rx_remap_q1/_024_ ),
    .Y(\u_rx_remap_q1/_026_ ),
    .A1(rx_pos[1]),
    .A2(\u_rx_remap_q1/_023_ ));
 sg13g2_mux2_1 \u_rx_remap_q1/_105_  (.A0(rx_w1[17]),
    .A1(rx_w1[19]),
    .S(\u_rx_remap_q1/_026_ ),
    .X(rx_q1[17]));
 sg13g2_o21ai_1 \u_rx_remap_q1/_106_  (.B1(\u_rx_remap_q1/_024_ ),
    .Y(\u_rx_remap_q1/_027_ ),
    .A1(\u_rx_remap_q1/_023_ ),
    .A2(\u_rx_remap_q1/_012_ ));
 sg13g2_mux2_1 \u_rx_remap_q1/_107_  (.A0(rx_w1[18]),
    .A1(rx_w1[20]),
    .S(\u_rx_remap_q1/_027_ ),
    .X(rx_q1[18]));
 sg13g2_nand2_1 \u_rx_remap_q1/_108_  (.Y(\u_rx_remap_q1/_028_ ),
    .A(\u_rx_remap_q1/_024_ ),
    .B(\u_rx_remap_q1/_023_ ));
 sg13g2_mux2_1 \u_rx_remap_q1/_109_  (.A0(rx_w1[19]),
    .A1(rx_w1[21]),
    .S(\u_rx_remap_q1/_028_ ),
    .X(rx_q1[19]));
 sg13g2_tiehi \u_rx_remap_q1/_110_  (.L_HI(\u_rx_remap_q1/_029_ ));
 sg13g2_tiehi \u_rx_remap_q1/_111_  (.L_HI(\u_rx_remap_q1/_030_ ));
 sg13g2_tielo \u_rx_remap_q1/_112_  (.L_LO(\u_rx_remap_q1/_031_ ));
 sg13g2_tielo \u_rx_remap_q1/_113_  (.L_LO(\u_rx_remap_q1/_032_ ));
 sg13g2_tielo \u_rx_remap_q1/_114_  (.L_LO(\u_rx_remap_q1/_033_ ));
 sg13g2_tielo \u_rx_remap_q1/_115_  (.L_LO(\u_rx_remap_q1/_034_ ));
 sg13g2_tielo \u_rx_remap_q1/_116_  (.L_LO(\u_rx_remap_q1/_035_ ));
 sg13g2_tielo \u_rx_remap_q1/_117_  (.L_LO(\u_rx_remap_q1/_036_ ));
 sg13g2_tielo \u_rx_remap_q1/_118_  (.L_LO(\u_rx_remap_q1/_037_ ));
 sg13g2_tielo \u_rx_remap_q1/_119_  (.L_LO(\u_rx_remap_q1/_038_ ));
 sg13g2_tielo \u_rx_remap_q1/_120_  (.L_LO(\u_rx_remap_q1/_039_ ));
 sg13g2_tielo \u_rx_remap_q1/_121_  (.L_LO(\u_rx_remap_q1/_040_ ));
 sg13g2_tielo \u_rx_remap_q1/_122_  (.L_LO(\u_rx_remap_q1/_041_ ));
 sg13g2_tielo \u_rx_remap_q1/_123_  (.L_LO(\u_rx_remap_q1/_042_ ));
 sg13g2_tielo \u_rx_remap_q1/_124_  (.L_LO(\u_rx_remap_q1/_043_ ));
 sg13g2_tielo \u_rx_remap_q1/_125_  (.L_LO(\u_rx_remap_q1/_044_ ));
 sg13g2_tielo \u_rx_remap_q1/_126_  (.L_LO(\u_rx_remap_q1/_045_ ));
 sg13g2_tielo \u_rx_remap_q1/_127_  (.L_LO(\u_rx_remap_q1/_046_ ));
 sg13g2_tielo \u_rx_remap_q1/_128_  (.L_LO(\u_rx_remap_q1/_047_ ));
 sg13g2_tielo \u_rx_remap_q1/_129_  (.L_LO(\u_rx_remap_q1/_048_ ));
 sg13g2_tielo \u_rx_remap_q1/_130_  (.L_LO(\u_rx_remap_q1/_049_ ));
 sg13g2_tielo \u_rx_remap_q1/_131_  (.L_LO(\u_rx_remap_q1/_050_ ));
 sg13g2_tielo \u_rx_remap_q1/_132_  (.L_LO(\u_rx_remap_q1/_051_ ));
 sg13g2_tielo \u_rx_remap_q1/_133_  (.L_LO(\u_rx_remap_q1/_052_ ));
 sg13g2_tielo \u_rx_remap_q1/_134_  (.L_LO(\u_rx_remap_q1/_053_ ));
 sg13g2_tielo \u_rx_remap_q1/_135_  (.L_LO(\u_rx_remap_q1/_054_ ));
 sg13g2_tielo \u_rx_remap_q1/_136_  (.L_LO(\u_rx_remap_q1/_055_ ));
 sg13g2_tielo \u_rx_remap_q1/_137_  (.L_LO(\u_rx_remap_q1/_056_ ));
 sg13g2_tielo \u_rx_remap_q1/_138_  (.L_LO(\u_rx_remap_q1/_057_ ));
 sg13g2_tielo \u_rx_remap_q1/_139_  (.L_LO(\u_rx_remap_q1/_058_ ));
 sg13g2_tielo \u_rx_remap_q1/_140_  (.L_LO(\u_rx_remap_q1/_059_ ));
 sg13g2_tielo \u_rx_remap_q1/_141_  (.L_LO(\u_rx_remap_q1/_060_ ));
 sg13g2_buf_1 \u_rx_remap_q1/place15  (.A(\u_rx_remap_q1/_001_ ),
    .X(\u_rx_remap_q1/net15 ));
 sg13g2_buf_1 \u_tx_remap_d0/_094_  (.A(tx_pos[3]),
    .X(\u_tx_remap_d0/_022_ ));
 sg13g2_nand2b_2 \u_tx_remap_d0/_095_  (.Y(\u_tx_remap_d0/_023_ ),
    .B(tx_en),
    .A_N(tx_pos[4]));
 sg13g2_nor3_1 \u_tx_remap_d0/_096_  (.A(tx_pos[2]),
    .B(\u_tx_remap_d0/net4 ),
    .C(\u_tx_remap_d0/net14 ),
    .Y(\u_tx_remap_d0/_024_ ));
 sg13g2_nor2_1 \u_tx_remap_d0/_097_  (.A(tx_pos[0]),
    .B(tx_pos[1]),
    .Y(\u_tx_remap_d0/_025_ ));
 sg13g2_inv_1 \u_tx_remap_d0/_098_  (.Y(\u_tx_remap_d0/_026_ ),
    .A(tx_d0[0]));
 sg13g2_a21oi_1 \u_tx_remap_d0/_099_  (.A1(\u_tx_remap_d0/_024_ ),
    .A2(\u_tx_remap_d0/_025_ ),
    .Y(tx_w0[0]),
    .B1(\u_tx_remap_d0/_026_ ));
 sg13g2_nor4_1 \u_tx_remap_d0/_100_  (.A(tx_pos[2]),
    .B(tx_pos[1]),
    .C(\u_tx_remap_d0/net4 ),
    .D(\u_tx_remap_d0/_023_ ),
    .Y(\u_tx_remap_d0/_027_ ));
 sg13g2_nor2b_1 \u_tx_remap_d0/_101_  (.A(\u_tx_remap_d0/_027_ ),
    .B_N(tx_d0[1]),
    .Y(tx_w0[1]));
 sg13g2_or3_1 \u_tx_remap_d0/_102_  (.A(tx_pos[2]),
    .B(\u_tx_remap_d0/net4 ),
    .C(\u_tx_remap_d0/net14 ),
    .X(\u_tx_remap_d0/_028_ ));
 sg13g2_and2_1 \u_tx_remap_d0/_103_  (.A(tx_pos[0]),
    .B(tx_pos[1]),
    .X(\u_tx_remap_d0/_029_ ));
 sg13g2_o21ai_1 \u_tx_remap_d0/_104_  (.B1(tx_d0[2]),
    .Y(\u_tx_remap_d0/_030_ ),
    .A1(\u_tx_remap_d0/_028_ ),
    .A2(\u_tx_remap_d0/_029_ ));
 sg13g2_nand3_1 \u_tx_remap_d0/_105_  (.B(\u_tx_remap_d0/_024_ ),
    .C(\u_tx_remap_d0/_025_ ),
    .A(tx_d0[0]),
    .Y(\u_tx_remap_d0/_031_ ));
 sg13g2_nand2_1 \u_tx_remap_d0/_106_  (.Y(tx_w0[2]),
    .A(\u_tx_remap_d0/_030_ ),
    .B(\u_tx_remap_d0/_031_ ));
 sg13g2_a22oi_1 \u_tx_remap_d0/_107_  (.Y(\u_tx_remap_d0/_032_ ),
    .B1(\u_tx_remap_d0/_027_ ),
    .B2(tx_d0[1]),
    .A2(\u_tx_remap_d0/_028_ ),
    .A1(tx_d0[3]));
 sg13g2_inv_1 \u_tx_remap_d0/_108_  (.Y(tx_w0[3]),
    .A(\u_tx_remap_d0/_032_ ));
 sg13g2_nor2b_2 \u_tx_remap_d0/_109_  (.A(tx_pos[4]),
    .B_N(tx_en),
    .Y(\u_tx_remap_d0/_033_ ));
 sg13g2_o21ai_1 \u_tx_remap_d0/_110_  (.B1(tx_pos[2]),
    .Y(\u_tx_remap_d0/_034_ ),
    .A1(tx_pos[0]),
    .A2(tx_pos[1]));
 sg13g2_nand2_1 \u_tx_remap_d0/_111_  (.Y(\u_tx_remap_d0/_035_ ),
    .A(\u_tx_remap_d0/_033_ ),
    .B(\u_tx_remap_d0/_034_ ));
 sg13g2_o21ai_1 \u_tx_remap_d0/_112_  (.B1(tx_d0[4]),
    .Y(\u_tx_remap_d0/_036_ ),
    .A1(\u_tx_remap_d0/net4 ),
    .A2(\u_tx_remap_d0/_035_ ));
 sg13g2_nand2_1 \u_tx_remap_d0/_113_  (.Y(\u_tx_remap_d0/_037_ ),
    .A(tx_pos[0]),
    .B(tx_pos[1]));
 sg13g2_nand3_1 \u_tx_remap_d0/_114_  (.B(\u_tx_remap_d0/_024_ ),
    .C(\u_tx_remap_d0/_037_ ),
    .A(tx_d0[2]),
    .Y(\u_tx_remap_d0/_038_ ));
 sg13g2_nand2_1 \u_tx_remap_d0/_115_  (.Y(tx_w0[4]),
    .A(\u_tx_remap_d0/_036_ ),
    .B(\u_tx_remap_d0/_038_ ));
 sg13g2_and2_1 \u_tx_remap_d0/_116_  (.A(tx_pos[2]),
    .B(tx_pos[1]),
    .X(\u_tx_remap_d0/_039_ ));
 sg13g2_nor3_1 \u_tx_remap_d0/_117_  (.A(\u_tx_remap_d0/net4 ),
    .B(\u_tx_remap_d0/net14 ),
    .C(\u_tx_remap_d0/_039_ ),
    .Y(\u_tx_remap_d0/_040_ ));
 sg13g2_nor2b_1 \u_tx_remap_d0/_118_  (.A(\u_tx_remap_d0/_040_ ),
    .B_N(tx_d0[5]),
    .Y(\u_tx_remap_d0/_041_ ));
 sg13g2_a21o_1 \u_tx_remap_d0/_119_  (.A2(\u_tx_remap_d0/_024_ ),
    .A1(tx_d0[3]),
    .B1(\u_tx_remap_d0/_041_ ),
    .X(tx_w0[5]));
 sg13g2_inv_1 \u_tx_remap_d0/_120_  (.Y(\u_tx_remap_d0/_042_ ),
    .A(tx_d0[6]));
 sg13g2_nand2b_2 \u_tx_remap_d0/_121_  (.Y(\u_tx_remap_d0/_043_ ),
    .B(\u_tx_remap_d0/_033_ ),
    .A_N(tx_pos[3]));
 sg13g2_a21oi_1 \u_tx_remap_d0/_122_  (.A1(tx_pos[2]),
    .A2(\u_tx_remap_d0/_029_ ),
    .Y(\u_tx_remap_d0/_044_ ),
    .B1(\u_tx_remap_d0/_043_ ));
 sg13g2_nor2_1 \u_tx_remap_d0/_123_  (.A(\u_tx_remap_d0/net4 ),
    .B(\u_tx_remap_d0/net14 ),
    .Y(\u_tx_remap_d0/_045_ ));
 sg13g2_nand3_1 \u_tx_remap_d0/_124_  (.B(\u_tx_remap_d0/_045_ ),
    .C(\u_tx_remap_d0/_034_ ),
    .A(tx_d0[4]),
    .Y(\u_tx_remap_d0/_046_ ));
 sg13g2_o21ai_1 \u_tx_remap_d0/_125_  (.B1(\u_tx_remap_d0/_046_ ),
    .Y(tx_w0[6]),
    .A1(\u_tx_remap_d0/_042_ ),
    .A2(\u_tx_remap_d0/_044_ ));
 sg13g2_a22oi_1 \u_tx_remap_d0/_126_  (.Y(\u_tx_remap_d0/_047_ ),
    .B1(\u_tx_remap_d0/_040_ ),
    .B2(tx_d0[5]),
    .A2(\u_tx_remap_d0/_043_ ),
    .A1(tx_d0[7]));
 sg13g2_inv_1 \u_tx_remap_d0/_127_  (.Y(tx_w0[7]),
    .A(\u_tx_remap_d0/_047_ ));
 sg13g2_nand2_1 \u_tx_remap_d0/_128_  (.Y(\u_tx_remap_d0/_048_ ),
    .A(tx_pos[2]),
    .B(tx_pos[3]));
 sg13g2_and2_2 \u_tx_remap_d0/_129_  (.A(\u_tx_remap_d0/_033_ ),
    .B(\u_tx_remap_d0/_048_ ),
    .X(\u_tx_remap_d0/_049_ ));
 sg13g2_o21ai_1 \u_tx_remap_d0/_130_  (.B1(\u_tx_remap_d0/_022_ ),
    .Y(\u_tx_remap_d0/_050_ ),
    .A1(tx_pos[0]),
    .A2(tx_pos[1]));
 sg13g2_inv_1 \u_tx_remap_d0/_131_  (.Y(\u_tx_remap_d0/_051_ ),
    .A(tx_d0[8]));
 sg13g2_a21oi_1 \u_tx_remap_d0/_132_  (.A1(\u_tx_remap_d0/_049_ ),
    .A2(\u_tx_remap_d0/_050_ ),
    .Y(\u_tx_remap_d0/_052_ ),
    .B1(\u_tx_remap_d0/_051_ ));
 sg13g2_a21o_1 \u_tx_remap_d0/_133_  (.A2(\u_tx_remap_d0/_044_ ),
    .A1(tx_d0[6]),
    .B1(\u_tx_remap_d0/_052_ ),
    .X(tx_w0[8]));
 sg13g2_nand2_1 \u_tx_remap_d0/_134_  (.Y(\u_tx_remap_d0/_053_ ),
    .A(tx_pos[1]),
    .B(\u_tx_remap_d0/_022_ ));
 sg13g2_inv_1 \u_tx_remap_d0/_135_  (.Y(\u_tx_remap_d0/_054_ ),
    .A(tx_d0[9]));
 sg13g2_a21oi_1 \u_tx_remap_d0/_136_  (.A1(\u_tx_remap_d0/_049_ ),
    .A2(\u_tx_remap_d0/_053_ ),
    .Y(\u_tx_remap_d0/_055_ ),
    .B1(\u_tx_remap_d0/_054_ ));
 sg13g2_a21o_1 \u_tx_remap_d0/_137_  (.A2(\u_tx_remap_d0/_045_ ),
    .A1(tx_d0[7]),
    .B1(\u_tx_remap_d0/_055_ ),
    .X(tx_w0[9]));
 sg13g2_nand2_1 \u_tx_remap_d0/_138_  (.Y(\u_tx_remap_d0/_056_ ),
    .A(\u_tx_remap_d0/_049_ ),
    .B(\u_tx_remap_d0/_050_ ));
 sg13g2_nand3_1 \u_tx_remap_d0/_139_  (.B(tx_pos[1]),
    .C(\u_tx_remap_d0/net4 ),
    .A(tx_pos[0]),
    .Y(\u_tx_remap_d0/_057_ ));
 sg13g2_nand3_1 \u_tx_remap_d0/_140_  (.B(\u_tx_remap_d0/_048_ ),
    .C(\u_tx_remap_d0/_057_ ),
    .A(\u_tx_remap_d0/_033_ ),
    .Y(\u_tx_remap_d0/_058_ ));
 sg13g2_nand2_1 \u_tx_remap_d0/_141_  (.Y(\u_tx_remap_d0/_059_ ),
    .A(tx_d0[10]),
    .B(\u_tx_remap_d0/_058_ ));
 sg13g2_o21ai_1 \u_tx_remap_d0/_142_  (.B1(\u_tx_remap_d0/_059_ ),
    .Y(tx_w0[10]),
    .A1(\u_tx_remap_d0/_051_ ),
    .A2(\u_tx_remap_d0/_056_ ));
 sg13g2_inv_1 \u_tx_remap_d0/_143_  (.Y(\u_tx_remap_d0/_060_ ),
    .A(tx_d0[11]));
 sg13g2_nand3_1 \u_tx_remap_d0/_144_  (.B(\u_tx_remap_d0/_049_ ),
    .C(\u_tx_remap_d0/_053_ ),
    .A(tx_d0[9]),
    .Y(\u_tx_remap_d0/_061_ ));
 sg13g2_o21ai_1 \u_tx_remap_d0/_145_  (.B1(\u_tx_remap_d0/_061_ ),
    .Y(tx_w0[11]),
    .A1(\u_tx_remap_d0/_060_ ),
    .A2(\u_tx_remap_d0/_049_ ));
 sg13g2_inv_1 \u_tx_remap_d0/_146_  (.Y(\u_tx_remap_d0/_000_ ),
    .A(tx_d0[10]));
 sg13g2_nand3_1 \u_tx_remap_d0/_147_  (.B(\u_tx_remap_d0/_043_ ),
    .C(\u_tx_remap_d0/_035_ ),
    .A(tx_d0[12]),
    .Y(\u_tx_remap_d0/_001_ ));
 sg13g2_o21ai_1 \u_tx_remap_d0/_148_  (.B1(\u_tx_remap_d0/_001_ ),
    .Y(tx_w0[12]),
    .A1(\u_tx_remap_d0/_000_ ),
    .A2(\u_tx_remap_d0/_058_ ));
 sg13g2_a21oi_1 \u_tx_remap_d0/_149_  (.A1(\u_tx_remap_d0/net4 ),
    .A2(\u_tx_remap_d0/_039_ ),
    .Y(\u_tx_remap_d0/_002_ ),
    .B1(\u_tx_remap_d0/net14 ));
 sg13g2_nor2b_1 \u_tx_remap_d0/_150_  (.A(\u_tx_remap_d0/_002_ ),
    .B_N(tx_d0[13]),
    .Y(\u_tx_remap_d0/_003_ ));
 sg13g2_a21o_1 \u_tx_remap_d0/_151_  (.A2(\u_tx_remap_d0/_049_ ),
    .A1(tx_d0[11]),
    .B1(\u_tx_remap_d0/_003_ ),
    .X(tx_w0[13]));
 sg13g2_o21ai_1 \u_tx_remap_d0/_152_  (.B1(\u_tx_remap_d0/_033_ ),
    .Y(\u_tx_remap_d0/_004_ ),
    .A1(\u_tx_remap_d0/_037_ ),
    .A2(\u_tx_remap_d0/_048_ ));
 sg13g2_inv_1 \u_tx_remap_d0/_153_  (.Y(\u_tx_remap_d0/_005_ ),
    .A(tx_d0[12]));
 sg13g2_a21oi_1 \u_tx_remap_d0/_154_  (.A1(\u_tx_remap_d0/_043_ ),
    .A2(\u_tx_remap_d0/_035_ ),
    .Y(\u_tx_remap_d0/_006_ ),
    .B1(\u_tx_remap_d0/_005_ ));
 sg13g2_a21o_1 \u_tx_remap_d0/_155_  (.A2(\u_tx_remap_d0/_004_ ),
    .A1(tx_d0[14]),
    .B1(\u_tx_remap_d0/_006_ ),
    .X(tx_w0[14]));
 sg13g2_a22oi_1 \u_tx_remap_d0/_156_  (.Y(\u_tx_remap_d0/_007_ ),
    .B1(\u_tx_remap_d0/_002_ ),
    .B2(tx_d0[13]),
    .A2(\u_tx_remap_d0/net14 ),
    .A1(tx_d0[15]));
 sg13g2_inv_1 \u_tx_remap_d0/_157_  (.Y(tx_w0[15]),
    .A(\u_tx_remap_d0/_007_ ));
 sg13g2_inv_1 \u_tx_remap_d0/_158_  (.Y(\u_tx_remap_d0/_008_ ),
    .A(tx_d0[14]));
 sg13g2_inv_1 \u_tx_remap_d0/_159_  (.Y(\u_tx_remap_d0/_009_ ),
    .A(tx_pos[2]));
 sg13g2_nor2b_1 \u_tx_remap_d0/_160_  (.A(tx_pos[3]),
    .B_N(tx_en),
    .Y(\u_tx_remap_d0/_010_ ));
 sg13g2_a21oi_2 \u_tx_remap_d0/_161_  (.B1(\u_tx_remap_d0/_033_ ),
    .Y(\u_tx_remap_d0/_011_ ),
    .A2(\u_tx_remap_d0/_010_ ),
    .A1(\u_tx_remap_d0/_009_ ));
 sg13g2_nor2_1 \u_tx_remap_d0/_162_  (.A(\u_tx_remap_d0/_033_ ),
    .B(\u_tx_remap_d0/_025_ ),
    .Y(\u_tx_remap_d0/_012_ ));
 sg13g2_o21ai_1 \u_tx_remap_d0/_163_  (.B1(tx_d0[16]),
    .Y(\u_tx_remap_d0/_013_ ),
    .A1(\u_tx_remap_d0/_011_ ),
    .A2(\u_tx_remap_d0/_012_ ));
 sg13g2_o21ai_1 \u_tx_remap_d0/_164_  (.B1(\u_tx_remap_d0/_013_ ),
    .Y(tx_w0[16]),
    .A1(\u_tx_remap_d0/_008_ ),
    .A2(\u_tx_remap_d0/_004_ ));
 sg13g2_a21o_1 \u_tx_remap_d0/_165_  (.A2(\u_tx_remap_d0/net14 ),
    .A1(tx_pos[1]),
    .B1(\u_tx_remap_d0/_011_ ),
    .X(\u_tx_remap_d0/_014_ ));
 sg13g2_and2_1 \u_tx_remap_d0/_166_  (.A(tx_d0[15]),
    .B(\u_tx_remap_d0/_033_ ),
    .X(\u_tx_remap_d0/_015_ ));
 sg13g2_a21o_1 \u_tx_remap_d0/_167_  (.A2(\u_tx_remap_d0/_014_ ),
    .A1(tx_d0[17]),
    .B1(\u_tx_remap_d0/_015_ ),
    .X(tx_w0[17]));
 sg13g2_inv_1 \u_tx_remap_d0/_168_  (.Y(\u_tx_remap_d0/_016_ ),
    .A(tx_d0[18]));
 sg13g2_a21oi_1 \u_tx_remap_d0/_169_  (.A1(\u_tx_remap_d0/net14 ),
    .A2(\u_tx_remap_d0/_029_ ),
    .Y(\u_tx_remap_d0/_017_ ),
    .B1(\u_tx_remap_d0/_011_ ));
 sg13g2_inv_1 \u_tx_remap_d0/_170_  (.Y(\u_tx_remap_d0/_018_ ),
    .A(tx_d0[16]));
 sg13g2_or3_1 \u_tx_remap_d0/_171_  (.A(\u_tx_remap_d0/_018_ ),
    .B(\u_tx_remap_d0/_011_ ),
    .C(\u_tx_remap_d0/_012_ ),
    .X(\u_tx_remap_d0/_019_ ));
 sg13g2_o21ai_1 \u_tx_remap_d0/_172_  (.B1(\u_tx_remap_d0/_019_ ),
    .Y(tx_w0[18]),
    .A1(\u_tx_remap_d0/_016_ ),
    .A2(\u_tx_remap_d0/_017_ ));
 sg13g2_and2_1 \u_tx_remap_d0/_173_  (.A(tx_d0[18]),
    .B(\u_tx_remap_d0/_017_ ),
    .X(tx_w0[20]));
 sg13g2_inv_1 \u_tx_remap_d0/_174_  (.Y(\u_tx_remap_d0/_020_ ),
    .A(tx_d0[17]));
 sg13g2_nand2_1 \u_tx_remap_d0/_175_  (.Y(\u_tx_remap_d0/_021_ ),
    .A(tx_d0[19]),
    .B(\u_tx_remap_d0/_011_ ));
 sg13g2_o21ai_1 \u_tx_remap_d0/_176_  (.B1(\u_tx_remap_d0/_021_ ),
    .Y(tx_w0[19]),
    .A1(\u_tx_remap_d0/_020_ ),
    .A2(\u_tx_remap_d0/_014_ ));
 sg13g2_nor2b_1 \u_tx_remap_d0/_177_  (.A(\u_tx_remap_d0/_011_ ),
    .B_N(tx_d0[19]),
    .Y(tx_w0[21]));
 sg13g2_tiehi \u_tx_remap_d0/_178_  (.L_HI(\u_tx_remap_d0/_062_ ));
 sg13g2_tiehi \u_tx_remap_d0/_179_  (.L_HI(\u_tx_remap_d0/_063_ ));
 sg13g2_tielo \u_tx_remap_d0/_180_  (.L_LO(\u_tx_remap_d0/_064_ ));
 sg13g2_tielo \u_tx_remap_d0/_181_  (.L_LO(\u_tx_remap_d0/_065_ ));
 sg13g2_tielo \u_tx_remap_d0/_182_  (.L_LO(\u_tx_remap_d0/_066_ ));
 sg13g2_tielo \u_tx_remap_d0/_183_  (.L_LO(\u_tx_remap_d0/_067_ ));
 sg13g2_tielo \u_tx_remap_d0/_184_  (.L_LO(\u_tx_remap_d0/_068_ ));
 sg13g2_tielo \u_tx_remap_d0/_185_  (.L_LO(\u_tx_remap_d0/_069_ ));
 sg13g2_tielo \u_tx_remap_d0/_186_  (.L_LO(\u_tx_remap_d0/_070_ ));
 sg13g2_tielo \u_tx_remap_d0/_187_  (.L_LO(\u_tx_remap_d0/_071_ ));
 sg13g2_tielo \u_tx_remap_d0/_188_  (.L_LO(\u_tx_remap_d0/_072_ ));
 sg13g2_tielo \u_tx_remap_d0/_189_  (.L_LO(\u_tx_remap_d0/_073_ ));
 sg13g2_tielo \u_tx_remap_d0/_190_  (.L_LO(\u_tx_remap_d0/_074_ ));
 sg13g2_tielo \u_tx_remap_d0/_191_  (.L_LO(\u_tx_remap_d0/_075_ ));
 sg13g2_tielo \u_tx_remap_d0/_192_  (.L_LO(\u_tx_remap_d0/_076_ ));
 sg13g2_tielo \u_tx_remap_d0/_193_  (.L_LO(\u_tx_remap_d0/_077_ ));
 sg13g2_tielo \u_tx_remap_d0/_194_  (.L_LO(\u_tx_remap_d0/_078_ ));
 sg13g2_tielo \u_tx_remap_d0/_195_  (.L_LO(\u_tx_remap_d0/_079_ ));
 sg13g2_tielo \u_tx_remap_d0/_196_  (.L_LO(\u_tx_remap_d0/_080_ ));
 sg13g2_tielo \u_tx_remap_d0/_197_  (.L_LO(\u_tx_remap_d0/_081_ ));
 sg13g2_tielo \u_tx_remap_d0/_198_  (.L_LO(\u_tx_remap_d0/_082_ ));
 sg13g2_tielo \u_tx_remap_d0/_199_  (.L_LO(\u_tx_remap_d0/_083_ ));
 sg13g2_tielo \u_tx_remap_d0/_200_  (.L_LO(\u_tx_remap_d0/_084_ ));
 sg13g2_tielo \u_tx_remap_d0/_201_  (.L_LO(\u_tx_remap_d0/_085_ ));
 sg13g2_tielo \u_tx_remap_d0/_202_  (.L_LO(\u_tx_remap_d0/_086_ ));
 sg13g2_tielo \u_tx_remap_d0/_203_  (.L_LO(\u_tx_remap_d0/_087_ ));
 sg13g2_tielo \u_tx_remap_d0/_204_  (.L_LO(\u_tx_remap_d0/_088_ ));
 sg13g2_tielo \u_tx_remap_d0/_205_  (.L_LO(\u_tx_remap_d0/_089_ ));
 sg13g2_tielo \u_tx_remap_d0/_206_  (.L_LO(\u_tx_remap_d0/_090_ ));
 sg13g2_tielo \u_tx_remap_d0/_207_  (.L_LO(\u_tx_remap_d0/_091_ ));
 sg13g2_tielo \u_tx_remap_d0/_208_  (.L_LO(\u_tx_remap_d0/_092_ ));
 sg13g2_tielo \u_tx_remap_d0/_209_  (.L_LO(\u_tx_remap_d0/_093_ ));
 sg13g2_buf_1 \u_tx_remap_d0/fanout4  (.A(\u_tx_remap_d0/_022_ ),
    .X(\u_tx_remap_d0/net4 ));
 sg13g2_buf_1 \u_tx_remap_d0/place14  (.A(\u_tx_remap_d0/_023_ ),
    .X(\u_tx_remap_d0/net14 ));
 sg13g2_buf_1 \u_tx_remap_d1/_094_  (.A(tx_pos[3]),
    .X(\u_tx_remap_d1/_022_ ));
 sg13g2_nand2b_2 \u_tx_remap_d1/_095_  (.Y(\u_tx_remap_d1/_023_ ),
    .B(tx_en),
    .A_N(tx_pos[4]));
 sg13g2_nor3_1 \u_tx_remap_d1/_096_  (.A(tx_pos[2]),
    .B(\u_tx_remap_d1/net2 ),
    .C(\u_tx_remap_d1/net13 ),
    .Y(\u_tx_remap_d1/_024_ ));
 sg13g2_nor2_1 \u_tx_remap_d1/_097_  (.A(tx_pos[0]),
    .B(tx_pos[1]),
    .Y(\u_tx_remap_d1/_025_ ));
 sg13g2_inv_1 \u_tx_remap_d1/_098_  (.Y(\u_tx_remap_d1/_026_ ),
    .A(tx_d1[0]));
 sg13g2_a21oi_1 \u_tx_remap_d1/_099_  (.A1(\u_tx_remap_d1/_024_ ),
    .A2(\u_tx_remap_d1/_025_ ),
    .Y(tx_w1[0]),
    .B1(\u_tx_remap_d1/_026_ ));
 sg13g2_nor4_1 \u_tx_remap_d1/_100_  (.A(tx_pos[2]),
    .B(tx_pos[1]),
    .C(\u_tx_remap_d1/net2 ),
    .D(\u_tx_remap_d1/_023_ ),
    .Y(\u_tx_remap_d1/_027_ ));
 sg13g2_nor2b_1 \u_tx_remap_d1/_101_  (.A(\u_tx_remap_d1/_027_ ),
    .B_N(tx_d1[1]),
    .Y(tx_w1[1]));
 sg13g2_or3_1 \u_tx_remap_d1/_102_  (.A(tx_pos[2]),
    .B(\u_tx_remap_d1/net2 ),
    .C(\u_tx_remap_d1/_023_ ),
    .X(\u_tx_remap_d1/_028_ ));
 sg13g2_and2_1 \u_tx_remap_d1/_103_  (.A(tx_pos[0]),
    .B(tx_pos[1]),
    .X(\u_tx_remap_d1/_029_ ));
 sg13g2_o21ai_1 \u_tx_remap_d1/_104_  (.B1(tx_d1[2]),
    .Y(\u_tx_remap_d1/_030_ ),
    .A1(\u_tx_remap_d1/_028_ ),
    .A2(\u_tx_remap_d1/_029_ ));
 sg13g2_nand3_1 \u_tx_remap_d1/_105_  (.B(\u_tx_remap_d1/_024_ ),
    .C(\u_tx_remap_d1/_025_ ),
    .A(tx_d1[0]),
    .Y(\u_tx_remap_d1/_031_ ));
 sg13g2_nand2_1 \u_tx_remap_d1/_106_  (.Y(tx_w1[2]),
    .A(\u_tx_remap_d1/_030_ ),
    .B(\u_tx_remap_d1/_031_ ));
 sg13g2_a22oi_1 \u_tx_remap_d1/_107_  (.Y(\u_tx_remap_d1/_032_ ),
    .B1(\u_tx_remap_d1/_027_ ),
    .B2(tx_d1[1]),
    .A2(\u_tx_remap_d1/_028_ ),
    .A1(tx_d1[3]));
 sg13g2_inv_1 \u_tx_remap_d1/_108_  (.Y(tx_w1[3]),
    .A(\u_tx_remap_d1/_032_ ));
 sg13g2_nor2b_2 \u_tx_remap_d1/_109_  (.A(tx_pos[4]),
    .B_N(tx_en),
    .Y(\u_tx_remap_d1/_033_ ));
 sg13g2_o21ai_1 \u_tx_remap_d1/_110_  (.B1(tx_pos[2]),
    .Y(\u_tx_remap_d1/_034_ ),
    .A1(tx_pos[0]),
    .A2(tx_pos[1]));
 sg13g2_nand2_1 \u_tx_remap_d1/_111_  (.Y(\u_tx_remap_d1/_035_ ),
    .A(\u_tx_remap_d1/_033_ ),
    .B(\u_tx_remap_d1/_034_ ));
 sg13g2_o21ai_1 \u_tx_remap_d1/_112_  (.B1(tx_d1[4]),
    .Y(\u_tx_remap_d1/_036_ ),
    .A1(\u_tx_remap_d1/net2 ),
    .A2(\u_tx_remap_d1/_035_ ));
 sg13g2_nand2_1 \u_tx_remap_d1/_113_  (.Y(\u_tx_remap_d1/_037_ ),
    .A(tx_pos[0]),
    .B(tx_pos[1]));
 sg13g2_nand3_1 \u_tx_remap_d1/_114_  (.B(\u_tx_remap_d1/_024_ ),
    .C(\u_tx_remap_d1/_037_ ),
    .A(tx_d1[2]),
    .Y(\u_tx_remap_d1/_038_ ));
 sg13g2_nand2_1 \u_tx_remap_d1/_115_  (.Y(tx_w1[4]),
    .A(\u_tx_remap_d1/_036_ ),
    .B(\u_tx_remap_d1/_038_ ));
 sg13g2_and2_1 \u_tx_remap_d1/_116_  (.A(tx_pos[2]),
    .B(tx_pos[1]),
    .X(\u_tx_remap_d1/_039_ ));
 sg13g2_nor3_1 \u_tx_remap_d1/_117_  (.A(\u_tx_remap_d1/net2 ),
    .B(\u_tx_remap_d1/net13 ),
    .C(\u_tx_remap_d1/_039_ ),
    .Y(\u_tx_remap_d1/_040_ ));
 sg13g2_nor2b_1 \u_tx_remap_d1/_118_  (.A(\u_tx_remap_d1/_040_ ),
    .B_N(tx_d1[5]),
    .Y(\u_tx_remap_d1/_041_ ));
 sg13g2_a21o_1 \u_tx_remap_d1/_119_  (.A2(\u_tx_remap_d1/_024_ ),
    .A1(tx_d1[3]),
    .B1(\u_tx_remap_d1/_041_ ),
    .X(tx_w1[5]));
 sg13g2_inv_1 \u_tx_remap_d1/_120_  (.Y(\u_tx_remap_d1/_042_ ),
    .A(tx_d1[6]));
 sg13g2_nand2b_2 \u_tx_remap_d1/_121_  (.Y(\u_tx_remap_d1/_043_ ),
    .B(\u_tx_remap_d1/_033_ ),
    .A_N(tx_pos[3]));
 sg13g2_a21oi_1 \u_tx_remap_d1/_122_  (.A1(tx_pos[2]),
    .A2(\u_tx_remap_d1/_029_ ),
    .Y(\u_tx_remap_d1/_044_ ),
    .B1(\u_tx_remap_d1/_043_ ));
 sg13g2_nor2_1 \u_tx_remap_d1/_123_  (.A(\u_tx_remap_d1/net2 ),
    .B(\u_tx_remap_d1/net13 ),
    .Y(\u_tx_remap_d1/_045_ ));
 sg13g2_nand3_1 \u_tx_remap_d1/_124_  (.B(\u_tx_remap_d1/_045_ ),
    .C(\u_tx_remap_d1/_034_ ),
    .A(tx_d1[4]),
    .Y(\u_tx_remap_d1/_046_ ));
 sg13g2_o21ai_1 \u_tx_remap_d1/_125_  (.B1(\u_tx_remap_d1/_046_ ),
    .Y(tx_w1[6]),
    .A1(\u_tx_remap_d1/_042_ ),
    .A2(\u_tx_remap_d1/_044_ ));
 sg13g2_a22oi_1 \u_tx_remap_d1/_126_  (.Y(\u_tx_remap_d1/_047_ ),
    .B1(\u_tx_remap_d1/_040_ ),
    .B2(tx_d1[5]),
    .A2(\u_tx_remap_d1/_043_ ),
    .A1(tx_d1[7]));
 sg13g2_inv_1 \u_tx_remap_d1/_127_  (.Y(tx_w1[7]),
    .A(\u_tx_remap_d1/_047_ ));
 sg13g2_nand2_1 \u_tx_remap_d1/_128_  (.Y(\u_tx_remap_d1/_048_ ),
    .A(tx_pos[2]),
    .B(tx_pos[3]));
 sg13g2_and2_2 \u_tx_remap_d1/_129_  (.A(\u_tx_remap_d1/_033_ ),
    .B(\u_tx_remap_d1/_048_ ),
    .X(\u_tx_remap_d1/_049_ ));
 sg13g2_o21ai_1 \u_tx_remap_d1/_130_  (.B1(\u_tx_remap_d1/net2 ),
    .Y(\u_tx_remap_d1/_050_ ),
    .A1(tx_pos[0]),
    .A2(tx_pos[1]));
 sg13g2_inv_1 \u_tx_remap_d1/_131_  (.Y(\u_tx_remap_d1/_051_ ),
    .A(tx_d1[8]));
 sg13g2_a21oi_1 \u_tx_remap_d1/_132_  (.A1(\u_tx_remap_d1/_049_ ),
    .A2(\u_tx_remap_d1/_050_ ),
    .Y(\u_tx_remap_d1/_052_ ),
    .B1(\u_tx_remap_d1/_051_ ));
 sg13g2_a21o_1 \u_tx_remap_d1/_133_  (.A2(\u_tx_remap_d1/_044_ ),
    .A1(tx_d1[6]),
    .B1(\u_tx_remap_d1/_052_ ),
    .X(tx_w1[8]));
 sg13g2_nand2_1 \u_tx_remap_d1/_134_  (.Y(\u_tx_remap_d1/_053_ ),
    .A(tx_pos[1]),
    .B(\u_tx_remap_d1/_022_ ));
 sg13g2_inv_1 \u_tx_remap_d1/_135_  (.Y(\u_tx_remap_d1/_054_ ),
    .A(tx_d1[9]));
 sg13g2_a21oi_1 \u_tx_remap_d1/_136_  (.A1(\u_tx_remap_d1/_049_ ),
    .A2(\u_tx_remap_d1/_053_ ),
    .Y(\u_tx_remap_d1/_055_ ),
    .B1(\u_tx_remap_d1/_054_ ));
 sg13g2_a21o_1 \u_tx_remap_d1/_137_  (.A2(\u_tx_remap_d1/_045_ ),
    .A1(tx_d1[7]),
    .B1(\u_tx_remap_d1/_055_ ),
    .X(tx_w1[9]));
 sg13g2_nand2_1 \u_tx_remap_d1/_138_  (.Y(\u_tx_remap_d1/_056_ ),
    .A(\u_tx_remap_d1/_049_ ),
    .B(\u_tx_remap_d1/_050_ ));
 sg13g2_nand3_1 \u_tx_remap_d1/_139_  (.B(tx_pos[1]),
    .C(\u_tx_remap_d1/net2 ),
    .A(tx_pos[0]),
    .Y(\u_tx_remap_d1/_057_ ));
 sg13g2_nand3_1 \u_tx_remap_d1/_140_  (.B(\u_tx_remap_d1/_048_ ),
    .C(\u_tx_remap_d1/_057_ ),
    .A(\u_tx_remap_d1/_033_ ),
    .Y(\u_tx_remap_d1/_058_ ));
 sg13g2_nand2_1 \u_tx_remap_d1/_141_  (.Y(\u_tx_remap_d1/_059_ ),
    .A(tx_d1[10]),
    .B(\u_tx_remap_d1/_058_ ));
 sg13g2_o21ai_1 \u_tx_remap_d1/_142_  (.B1(\u_tx_remap_d1/_059_ ),
    .Y(tx_w1[10]),
    .A1(\u_tx_remap_d1/_051_ ),
    .A2(\u_tx_remap_d1/_056_ ));
 sg13g2_inv_1 \u_tx_remap_d1/_143_  (.Y(\u_tx_remap_d1/_060_ ),
    .A(tx_d1[11]));
 sg13g2_nand3_1 \u_tx_remap_d1/_144_  (.B(\u_tx_remap_d1/_049_ ),
    .C(\u_tx_remap_d1/_053_ ),
    .A(tx_d1[9]),
    .Y(\u_tx_remap_d1/_061_ ));
 sg13g2_o21ai_1 \u_tx_remap_d1/_145_  (.B1(\u_tx_remap_d1/_061_ ),
    .Y(tx_w1[11]),
    .A1(\u_tx_remap_d1/_060_ ),
    .A2(\u_tx_remap_d1/_049_ ));
 sg13g2_inv_1 \u_tx_remap_d1/_146_  (.Y(\u_tx_remap_d1/_000_ ),
    .A(tx_d1[10]));
 sg13g2_nand3_1 \u_tx_remap_d1/_147_  (.B(\u_tx_remap_d1/_043_ ),
    .C(\u_tx_remap_d1/_035_ ),
    .A(tx_d1[12]),
    .Y(\u_tx_remap_d1/_001_ ));
 sg13g2_o21ai_1 \u_tx_remap_d1/_148_  (.B1(\u_tx_remap_d1/_001_ ),
    .Y(tx_w1[12]),
    .A1(\u_tx_remap_d1/_000_ ),
    .A2(\u_tx_remap_d1/_058_ ));
 sg13g2_a21oi_1 \u_tx_remap_d1/_149_  (.A1(\u_tx_remap_d1/_022_ ),
    .A2(\u_tx_remap_d1/_039_ ),
    .Y(\u_tx_remap_d1/_002_ ),
    .B1(\u_tx_remap_d1/net13 ));
 sg13g2_nor2b_1 \u_tx_remap_d1/_150_  (.A(\u_tx_remap_d1/_002_ ),
    .B_N(tx_d1[13]),
    .Y(\u_tx_remap_d1/_003_ ));
 sg13g2_a21o_1 \u_tx_remap_d1/_151_  (.A2(\u_tx_remap_d1/_049_ ),
    .A1(tx_d1[11]),
    .B1(\u_tx_remap_d1/_003_ ),
    .X(tx_w1[13]));
 sg13g2_o21ai_1 \u_tx_remap_d1/_152_  (.B1(\u_tx_remap_d1/_033_ ),
    .Y(\u_tx_remap_d1/_004_ ),
    .A1(\u_tx_remap_d1/_037_ ),
    .A2(\u_tx_remap_d1/_048_ ));
 sg13g2_inv_1 \u_tx_remap_d1/_153_  (.Y(\u_tx_remap_d1/_005_ ),
    .A(tx_d1[12]));
 sg13g2_a21oi_1 \u_tx_remap_d1/_154_  (.A1(\u_tx_remap_d1/_043_ ),
    .A2(\u_tx_remap_d1/_035_ ),
    .Y(\u_tx_remap_d1/_006_ ),
    .B1(\u_tx_remap_d1/_005_ ));
 sg13g2_a21o_1 \u_tx_remap_d1/_155_  (.A2(\u_tx_remap_d1/_004_ ),
    .A1(tx_d1[14]),
    .B1(\u_tx_remap_d1/_006_ ),
    .X(tx_w1[14]));
 sg13g2_a22oi_1 \u_tx_remap_d1/_156_  (.Y(\u_tx_remap_d1/_007_ ),
    .B1(\u_tx_remap_d1/_002_ ),
    .B2(tx_d1[13]),
    .A2(\u_tx_remap_d1/net13 ),
    .A1(tx_d1[15]));
 sg13g2_inv_1 \u_tx_remap_d1/_157_  (.Y(tx_w1[15]),
    .A(\u_tx_remap_d1/_007_ ));
 sg13g2_inv_1 \u_tx_remap_d1/_158_  (.Y(\u_tx_remap_d1/_008_ ),
    .A(tx_d1[14]));
 sg13g2_inv_1 \u_tx_remap_d1/_159_  (.Y(\u_tx_remap_d1/_009_ ),
    .A(tx_pos[2]));
 sg13g2_nor2b_1 \u_tx_remap_d1/_160_  (.A(tx_pos[3]),
    .B_N(tx_en),
    .Y(\u_tx_remap_d1/_010_ ));
 sg13g2_a21oi_2 \u_tx_remap_d1/_161_  (.B1(\u_tx_remap_d1/_033_ ),
    .Y(\u_tx_remap_d1/_011_ ),
    .A2(\u_tx_remap_d1/_010_ ),
    .A1(\u_tx_remap_d1/_009_ ));
 sg13g2_nor2_1 \u_tx_remap_d1/_162_  (.A(\u_tx_remap_d1/_033_ ),
    .B(\u_tx_remap_d1/_025_ ),
    .Y(\u_tx_remap_d1/_012_ ));
 sg13g2_o21ai_1 \u_tx_remap_d1/_163_  (.B1(tx_d1[16]),
    .Y(\u_tx_remap_d1/_013_ ),
    .A1(\u_tx_remap_d1/_011_ ),
    .A2(\u_tx_remap_d1/_012_ ));
 sg13g2_o21ai_1 \u_tx_remap_d1/_164_  (.B1(\u_tx_remap_d1/_013_ ),
    .Y(tx_w1[16]),
    .A1(\u_tx_remap_d1/_008_ ),
    .A2(\u_tx_remap_d1/_004_ ));
 sg13g2_a21o_1 \u_tx_remap_d1/_165_  (.A2(\u_tx_remap_d1/net13 ),
    .A1(tx_pos[1]),
    .B1(\u_tx_remap_d1/_011_ ),
    .X(\u_tx_remap_d1/_014_ ));
 sg13g2_and2_1 \u_tx_remap_d1/_166_  (.A(tx_d1[15]),
    .B(\u_tx_remap_d1/_033_ ),
    .X(\u_tx_remap_d1/_015_ ));
 sg13g2_a21o_1 \u_tx_remap_d1/_167_  (.A2(\u_tx_remap_d1/_014_ ),
    .A1(tx_d1[17]),
    .B1(\u_tx_remap_d1/_015_ ),
    .X(tx_w1[17]));
 sg13g2_inv_1 \u_tx_remap_d1/_168_  (.Y(\u_tx_remap_d1/_016_ ),
    .A(tx_d1[18]));
 sg13g2_a21oi_1 \u_tx_remap_d1/_169_  (.A1(\u_tx_remap_d1/net13 ),
    .A2(\u_tx_remap_d1/_029_ ),
    .Y(\u_tx_remap_d1/_017_ ),
    .B1(\u_tx_remap_d1/_011_ ));
 sg13g2_inv_1 \u_tx_remap_d1/_170_  (.Y(\u_tx_remap_d1/_018_ ),
    .A(tx_d1[16]));
 sg13g2_or3_1 \u_tx_remap_d1/_171_  (.A(\u_tx_remap_d1/_018_ ),
    .B(\u_tx_remap_d1/_011_ ),
    .C(\u_tx_remap_d1/_012_ ),
    .X(\u_tx_remap_d1/_019_ ));
 sg13g2_o21ai_1 \u_tx_remap_d1/_172_  (.B1(\u_tx_remap_d1/_019_ ),
    .Y(tx_w1[18]),
    .A1(\u_tx_remap_d1/_016_ ),
    .A2(\u_tx_remap_d1/_017_ ));
 sg13g2_and2_1 \u_tx_remap_d1/_173_  (.A(tx_d1[18]),
    .B(\u_tx_remap_d1/_017_ ),
    .X(tx_w1[20]));
 sg13g2_inv_1 \u_tx_remap_d1/_174_  (.Y(\u_tx_remap_d1/_020_ ),
    .A(tx_d1[17]));
 sg13g2_nand2_1 \u_tx_remap_d1/_175_  (.Y(\u_tx_remap_d1/_021_ ),
    .A(tx_d1[19]),
    .B(\u_tx_remap_d1/_011_ ));
 sg13g2_o21ai_1 \u_tx_remap_d1/_176_  (.B1(\u_tx_remap_d1/_021_ ),
    .Y(tx_w1[19]),
    .A1(\u_tx_remap_d1/_020_ ),
    .A2(\u_tx_remap_d1/_014_ ));
 sg13g2_nor2b_1 \u_tx_remap_d1/_177_  (.A(\u_tx_remap_d1/_011_ ),
    .B_N(tx_d1[19]),
    .Y(tx_w1[21]));
 sg13g2_tiehi \u_tx_remap_d1/_178_  (.L_HI(\u_tx_remap_d1/_062_ ));
 sg13g2_tiehi \u_tx_remap_d1/_179_  (.L_HI(\u_tx_remap_d1/_063_ ));
 sg13g2_tielo \u_tx_remap_d1/_180_  (.L_LO(\u_tx_remap_d1/_064_ ));
 sg13g2_tielo \u_tx_remap_d1/_181_  (.L_LO(\u_tx_remap_d1/_065_ ));
 sg13g2_tielo \u_tx_remap_d1/_182_  (.L_LO(\u_tx_remap_d1/_066_ ));
 sg13g2_tielo \u_tx_remap_d1/_183_  (.L_LO(\u_tx_remap_d1/_067_ ));
 sg13g2_tielo \u_tx_remap_d1/_184_  (.L_LO(\u_tx_remap_d1/_068_ ));
 sg13g2_tielo \u_tx_remap_d1/_185_  (.L_LO(\u_tx_remap_d1/_069_ ));
 sg13g2_tielo \u_tx_remap_d1/_186_  (.L_LO(\u_tx_remap_d1/_070_ ));
 sg13g2_tielo \u_tx_remap_d1/_187_  (.L_LO(\u_tx_remap_d1/_071_ ));
 sg13g2_tielo \u_tx_remap_d1/_188_  (.L_LO(\u_tx_remap_d1/_072_ ));
 sg13g2_tielo \u_tx_remap_d1/_189_  (.L_LO(\u_tx_remap_d1/_073_ ));
 sg13g2_tielo \u_tx_remap_d1/_190_  (.L_LO(\u_tx_remap_d1/_074_ ));
 sg13g2_tielo \u_tx_remap_d1/_191_  (.L_LO(\u_tx_remap_d1/_075_ ));
 sg13g2_tielo \u_tx_remap_d1/_192_  (.L_LO(\u_tx_remap_d1/_076_ ));
 sg13g2_tielo \u_tx_remap_d1/_193_  (.L_LO(\u_tx_remap_d1/_077_ ));
 sg13g2_tielo \u_tx_remap_d1/_194_  (.L_LO(\u_tx_remap_d1/_078_ ));
 sg13g2_tielo \u_tx_remap_d1/_195_  (.L_LO(\u_tx_remap_d1/_079_ ));
 sg13g2_tielo \u_tx_remap_d1/_196_  (.L_LO(\u_tx_remap_d1/_080_ ));
 sg13g2_tielo \u_tx_remap_d1/_197_  (.L_LO(\u_tx_remap_d1/_081_ ));
 sg13g2_tielo \u_tx_remap_d1/_198_  (.L_LO(\u_tx_remap_d1/_082_ ));
 sg13g2_tielo \u_tx_remap_d1/_199_  (.L_LO(\u_tx_remap_d1/_083_ ));
 sg13g2_tielo \u_tx_remap_d1/_200_  (.L_LO(\u_tx_remap_d1/_084_ ));
 sg13g2_tielo \u_tx_remap_d1/_201_  (.L_LO(\u_tx_remap_d1/_085_ ));
 sg13g2_tielo \u_tx_remap_d1/_202_  (.L_LO(\u_tx_remap_d1/_086_ ));
 sg13g2_tielo \u_tx_remap_d1/_203_  (.L_LO(\u_tx_remap_d1/_087_ ));
 sg13g2_tielo \u_tx_remap_d1/_204_  (.L_LO(\u_tx_remap_d1/_088_ ));
 sg13g2_tielo \u_tx_remap_d1/_205_  (.L_LO(\u_tx_remap_d1/_089_ ));
 sg13g2_tielo \u_tx_remap_d1/_206_  (.L_LO(\u_tx_remap_d1/_090_ ));
 sg13g2_tielo \u_tx_remap_d1/_207_  (.L_LO(\u_tx_remap_d1/_091_ ));
 sg13g2_tielo \u_tx_remap_d1/_208_  (.L_LO(\u_tx_remap_d1/_092_ ));
 sg13g2_tielo \u_tx_remap_d1/_209_  (.L_LO(\u_tx_remap_d1/_093_ ));
 sg13g2_buf_1 \u_tx_remap_d1/fanout2  (.A(\u_tx_remap_d1/_022_ ),
    .X(\u_tx_remap_d1/net2 ));
 sg13g2_buf_1 \u_tx_remap_d1/place13  (.A(\u_tx_remap_d1/_023_ ),
    .X(\u_tx_remap_d1/net13 ));
endmodule

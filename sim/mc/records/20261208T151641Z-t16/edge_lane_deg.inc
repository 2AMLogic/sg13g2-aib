* edge_lane_deg.inc -- NEGATIVE-CONTROL lanes (not design evidence): edge_lane.inc plus `lane_deg`,
* the same lane with a seeded degradation, an extra 1.5 pF at the degraded lane's receiver pad node
* (rxp, the node both skew benches measure; 2.5x the channel's 0.6 pF of distributed capacitance and
* 15x the 0.1 pF far-end load the channel model declares at the receiver pin, T-24: a deliberately
* gross defect, not a channel- or pin-scale one). `lane` and `lane_clk`
* are healthy (the #398 split: lane on aib_rx_data, lane_clk on aib_rx_inv).
* Sized for the direct-drive TX bench (DR-0035) by the single-corner sweep in
* sim/mc/records/20261205T103000Z-ctl-sizing/ (mos_tt, 1.20 V, 27 C): +124 ps on T-15 (2.07x the
* +-60 ps limit) and -108 ps on T-16 (3.61x the +-30 ps limit). The 2026-11 control seeded 500 fF
* at rxi, behind XResd; on this bench that node saturates near 32 ps (8 pF is still inside the T-15
* limit), so no size of it up to 8 pF detects at that corner (no other corner was swept at rxi), and
* the defect moved to the node the benches measure.
.include edge_lane.inc
.subckt lane_deg din dout rxp vtx vrx
Xtx   din vtx vtx 0 txp vtx 0 aib_tx_data
Xesdt txp txi vtx 0 aib_pad_esd
Xlnk  txp rxp 0 link
Xesdr rxp rxi vrx 0 aib_pad_esd
Xrx   rxi dout vrx 0 aib_rx_data
Cdeg  rxp 0 1.5p
Cdout dout 0 5f
.ends lane_deg

* edge_lane_deg.inc -- NEGATIVE-CONTROL lanes (not design evidence): edge_lane.inc plus `lane_deg`,
* the same lane with a seeded degradation, an extra 500 fF of load at the receiver input node
* (about 2.5x the channel's own 0.6 pF). On the promoted pad this seed did NOT detect: it sits
* on `rxi`, behind the RX-side `XResd`, so the shift at the timed node saturates inside the
* limits (DR-0031 "Mismatch controls and item 6"). `lane` and
* `lane_clk` are healthy (the #398 split: lane on aib_rx_data, lane_clk on aib_rx_inv).
.include edge_lane.inc
.subckt lane_deg din dout rxp vtx vrx
Xtx   din vtx vtx 0 txp vtx 0 aib_tx_data
Xesdt txp txi vtx 0 aib_pad_esd
Xlnk  txp rxp 0 link
Xesdr rxp rxi vrx 0 aib_pad_esd
Xrx   rxi dout vrx 0 aib_rx_data
Cdeg  rxi 0 500f
Cdout dout 0 5f
.ends lane_deg

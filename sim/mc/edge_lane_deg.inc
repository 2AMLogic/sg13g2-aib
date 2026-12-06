* edge_lane_deg.inc -- negative control for the T-15/T-16 RX-pad skew measurements.
* Cdeg loads rxi, the receiver input behind XResd. The benches time rxp on the pad side.
* With the direct-drive TX, the 500 fF seed produced mean skews of +22.3 ps (T-15)
* and -15.6 ps (T-16) on DR-0034. Neither control detected the defect (#493).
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

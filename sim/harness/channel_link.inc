* CH-3MM-RC with a receiver attached. ch_kr and ch_kc scale the line only.
* ch_device_load=0 exercises T-12's declared 100 fF total at the far pin.
* The unity-gain source supplies the RX and ESD current while copying the pin
* voltage to their input. Their admittance therefore adds no second load.
* ch_device_load=1 connects the RX and ESD directly for device-loading and
* mismatch studies. The termination then follows the cell's bias and PVT.
.subckt link txp rxp gnd
.if (ch_device_load)
Xch txp rxp gnd chan_rlc len_mm=3 kr={ch_kr} kc={ch_kc} cfar=0
.else
Xch txp far gnd chan_rlc len_mm=3 kr={ch_kr} kc={ch_kc} cfar=100f
Epin rxp gnd far gnd 1
.endif
.ends link

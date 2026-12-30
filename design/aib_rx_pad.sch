v {xschem version=3.4.7 file_version=1.3
* DR-0043 data RX protection. The full-size PDK primary and Mn1 carry the
* positive and negative discharge. Resd feeds the protected input, where
* the drain-to-well junction of rail-tied Mp2 clamps the positive pulse.
}
G {}
K {}
V {}
S {}
E {}
C {sg13g2_pr/diodevdd_2kv.sym} 200 200 0 0 {name=Dp1 model=diodevdd_2kv m=1 spiceprefix=X}
C {lab_pin.sym} 200 230 0 0 {name=l1 lab=PAD}
C {lab_pin.sym} 200 170 0 0 {name=l2 lab=VDDIO}
C {lab_pin.sym} 170 200 0 0 {name=l19 lab=VSS}
C {sg13g2_pr/sg13_lv_nmos.sym} 420 200 0 0 {name=Mn1 model=sg13_lv_nmos w=18.72u l=0.13u ng=8 m=1}
C {lab_pin.sym} 440 170 0 0 {name=l3 lab=PAD}
C {lab_pin.sym} 400 200 0 0 {name=l4 lab=VSS}
C {lab_pin.sym} 440 230 0 0 {name=l17 lab=VSS}
C {lab_pin.sym} 440 200 0 0 {name=l18 lab=VSS}
C {sg13g2_pr/sg13_lv_nmos.sym} 640 200 0 0 {name=Mclamp model=sg13_lv_nmos w=40u l=0.35u ng=20 m=1}
C {lab_pin.sym} 660 170 0 0 {name=l5 lab=VDDIO}
C {lab_pin.sym} 620 200 0 0 {name=l6 lab=VSS}
C {lab_pin.sym} 660 230 0 0 {name=l7 lab=VSS}
C {lab_pin.sym} 660 200 0 0 {name=l8 lab=VSS}
C {sg13g2_pr/rppd.sym} 860 200 0 0 {name=Resd model=rppd w=1u l=3u b=0 m=1 body=VSS spiceprefix=X}
C {lab_pin.sym} 860 170 0 0 {name=l9 lab=PAD}
C {lab_pin.sym} 860 230 0 0 {name=l10 lab=PADI}
C {sg13g2_pr/sg13_lv_pmos.sym} 1080 200 0 0 {name=Mp2 model=sg13_lv_pmos w=1u l=0.13u ng=2 m=1}
C {lab_pin.sym} 1100 230 0 0 {name=l11 lab=PADI}
C {lab_pin.sym} 1060 200 0 0 {name=l12 lab=VDDIO}
C {lab_pin.sym} 1100 170 0 0 {name=l13 lab=VDDIO}
C {lab_pin.sym} 1100 200 0 0 {name=l14 lab=VDDIO}
C {iopin.sym} -100 100 0 0 {name=p1 lab=PAD}
C {iopin.sym} -100 160 0 0 {name=p2 lab=PADI}
C {iopin.sym} -100 220 0 0 {name=p3 lab=VDDIO}
C {iopin.sym} -100 280 0 0 {name=p4 lab=VSS}

"""Net-blind NWell spacing census for NW.b1. Run: klayout -b -r layout/check_nwell_spacing.py

NW.b1 (1.80 um of PWell between NWell regions on different nets) is net-aware and
neither the curated deck nor sg13g2_maximal.drc implements it. This prints how
many pairs of distinct merged NWell regions are closer than 1.80 um. A pair
matters to NW.b1 only when its two wells sit on different nets, so read the
result with the well nets of the LVS-matched reference
(layout/lvs/aib_io_column.ref.spice).
"""
import hashlib
import json
from collections import Counter

import klayout.db as db

SRC, TOP = "layout/aib_io_column.gds", "aib_io_column"
layout = db.Layout()
layout.read(SRC)
dbu = layout.dbu
nwell = db.Region(layout.cell(TOP).begin_shapes_rec(layout.layer(31, 0)))
nwell.merge()
out = {"stream_sha256": hashlib.sha256(open(SRC, "rb").read()).hexdigest(), "top": TOP,
       "layer": "31/0", "merged_nwell_regions": nwell.count()}
for name, limit in (("NW.b", 0.62), ("NW.b1", 1.80)):
    pairs = nwell.space_check(round(limit / dbu))
    hist = Counter(round(pair.distance() * dbu, 3) for pair in pairs.each())
    out[name] = {"limit_um": limit, "edge_pairs_below_limit": pairs.count(),
                 "distance_um_histogram": {str(k): v for k, v in sorted(hist.items())}}
print(json.dumps(out, indent=2))

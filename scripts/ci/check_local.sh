#!/usr/bin/env bash
# The one list of PDK-free checks. Both jobs in .github/workflows/ci.yml call
# this script (`rtl` and `evidence`), so there is no hand-kept copy to drift:
# a new checker is one line here and ci.yml stays byte-stable.
#
#   scripts/ci/check_local.sh            # both parts (what `npm run check:ci` runs)
#   scripts/ci/check_local.sh rtl        # cocotb + Icarus benches and the nine
#                                        # negative controls, through the pinned
#                                        # klt (needs iverilog; uvx or KLT=klt)
#   scripts/ci/check_local.sh evidence   # the python3 -I checkers (stdlib only)
#   scripts/ci/check_local.sh list-checker-suites  # paths loaded by test_checkers.py
#
# Deliberately NOT here, and CI-only: the three `klt signoff` steps (manifest
# re-grade, item 9 re-attest, item 10 re-attest). They need the pinned grader.
set -eu
cd "$(dirname "$0")/../.."

usage() {
  echo "usage: ${0##*/} [rtl|evidence|all|list-checker-suites]" >&2
  exit 2
}

# One collapsible section per check in the CI log; a plain banner locally.
group_begin() {
  if [ -n "${GITHUB_ACTIONS-}" ]; then printf '::group::%s\n' "$1"; else printf '== %s ==\n' "$1"; fi
}

group_end() {
  if [ -n "${GITHUB_ACTIONS-}" ]; then printf '::endgroup::\n'; fi
}

# The failure line is printed outside the group, so a red job names the check
# even with every group still collapsed.
fail() {
  if [ -n "${GITHUB_ACTIONS-}" ]; then printf '::error::%s\n' "$1" >&2; else printf '%s\n' "$1" >&2; fi
  exit 1
}

# run <label> <argv...> — must exit 0.
run() {
  label="$1"; shift
  group_begin "$label"
  rc=0
  "$@" || rc=$?
  group_end
  [ "$rc" = 0 ] || fail "$label exited $rc, expected 0"
}

# run_rc <label> <want> <argv...> — must exit exactly <want>. For a refusal
# path, where the point of the check is the specific code and not just failure.
run_rc() {
  label="$1"; want="$2"; shift 2
  group_begin "$label"
  rc=0
  "$@" || rc=$?
  group_end
  [ "$rc" = "$want" ] || fail "$label exited $rc, expected exactly $want"
}

# Pass each CI group label and suite path to the selected action.
checker_suites() {
  local action="$1"
  "$action" "Self-test the evidence and record-integrity checkers" scripts/ci/test_evidence_checkers.py
  "$action" "Self-test the signoff, attestation and pin checkers" scripts/ci/test_signoff_pins.py
  "$action" "Self-test the sim and generator infrastructure" scripts/ci/test_sim_infra.py
  "$action" "Self-test the CI check list and shared-helper guards" scripts/ci/test_ci_guards.py
}

print_suite_path() { printf '%s\n' "$2"; }
run_suite() { run "$1" python3 -I "$2"; }

[ "$#" -le 1 ] || usage
case "${1-all}" in
  list-checker-suites) checker_suites print_suite_path; exit 0 ;;
  rtl)      want_rtl=1; want_evidence=0 ;;
  evidence) want_rtl=0; want_evidence=1 ;;
  all)      want_rtl=1; want_evidence=1 ;;
  *)        usage ;;
esac

if [ "$want_evidence" = 1 ]; then
  checker_suites run_suite

  # The shared sim record harness, against a stubbed `klt sim`: no PDK and no
  # batch fleet, so it belongs in the PDK-free list like every checker above.
  run "Self-test the shared sim record harness (stubbed klt sim)" \
    python3 -I sim/harness/test_write_record.py
  run "Self-test the shared klt sim row summariser" \
    python3 -I sim/harness/test_row_summary.py
  run "Self-test the sim report-completeness check (cold starts, PR #374)" \
    python3 -I sim/harness/test_check_report_complete.py
  run "Self-test the shared batch record harness (stubbed klt sim)" \
    sim/harness/test_batch_record.sh
  run "Check evidence structure and sim/ record format" \
    python3 -I scripts/ci/check_evidence_format.py
  run "Check no committed record carries a host home-directory path (DR-0030)" \
    python3 -I scripts/ci/check_no_host_paths.py
  run "Check the committed netlist is fresh against the RTL and the attestation chain" \
    python3 -I scripts/ci/check_design_sources.py
  run "Check the bond-pad DRC record against the shipped column and pad rules" \
    python3 -I layout/check_pad_drc.py --check-record layout/records/20261224T110207Z/pad_stack_pdk_drc.json
  # The four mandatory maximum-deck rules the curated deck never evaluates (M1.c1, pSD.i,
  # M2.d, LU.a; #614). The maximal deck needs the pinned PDK, so CI checks the committed
  # record against the shipped stream and the per-rule ceilings in
  # layout/max_drc_ceilings.json; the self-test below drives every refusal with fixtures.
  run "Check the four mandatory maximum-deck rules against the shipped column and their ceilings" \
    python3 -I layout/check_max_drc.py --check-record layout/records/20261224T110207Z/maximal_drc.json
  # The L1 loopback route (#182): the pinned-tool R/C extraction of the 24 lanes must bind
  # the shipped stream and follow from its raw report. It records the measured outcome,
  # in band or out; the signoff grading reads that, this check reads the record's integrity.
  run "Check the L1 loopback route extraction record against the shipped stream" \
    python3 -I layout/l1_route_pex.py --check-record layout/records/20261224T110207Z
  # The lane-to-lane coupling of that route (#635), recorded with klt 0.10.9 because the
  # pin reports the term unmodelled: the supplementary record must bind the shipped stream,
  # its raw report and the pinned record it is read beside, list every adjacent lane pair
  # and follow from the report. The two self-tests drive each refusal on the committed
  # records and in-memory copies of them; the first covers the compensation capacitor.
  run "Check the L1 lane coupling record against the shipped stream and the pinned record it supplements" \
    python3 -I layout/l1_coupling_pex.py --check-record layout/records/20261224T111109Z
  run "Self-test the L1 route extraction record checker (non-zero capacitor, verdict follows)" \
    python3 -I layout/test_l1_route_pex.py layout/records/20261224T110207Z
  run "Self-test the L1 lane coupling record checker (scratch copies, seeded defects)" \
    python3 -I layout/test_l1_coupling_pex.py
  run "Self-test the L1 route plan's lane-spacing guard (synthetic lanes across the 20 um grid lines)" \
    python3 -I layout/test_gen_io_column.py
  # The T-03 slot record the item 8 report cites (layout/stats/io_column_slots.json, #660):
  # the manifest does not cite it, so the citation walk of check_evidence_pins.py below never
  # reaches it. The record must bind the shipped stream by sha256 and every count must follow
  # from the slot labels it lists, or a regenerated stream (#248) leaves a passing record
  # describing a column that no longer exists. Committed JSON only: re-reading the labels
  # needs klayout, which this job does not have.
  run "Check the committed T-03 slot record binds the shipped column stream and follows from its labels" \
    python3 -I layout/check_io_column.py --check-record layout/stats/io_column_slots.json
  run "Check every attested path matches its envelope's content_hash" \
    python3 -I scripts/ci/check_attested_paths.py
  run "Check the item 6 digital not_applicable documents are fresh against the spec" \
    python3 -I scripts/ci/gen_item6_digital.py
  run "Check T-04's clk/clkb arrangement is wired through the clock-path netlists (DR-0027)" \
    python3 -I sim/clock-path/check_clk_pair.py
  # The T-04 record the item 8 report cites (sim/clock-path/clk_pair_structure.json, #660):
  # same gap as the slot record above, for the netlists. Every input must still hash to its
  # pin, the input list must be exactly what the checker reads, and the verdict must reproduce.
  run "Check the committed T-04 structure record is fresh against its input netlists and reproduces" \
    python3 -I sim/clock-path/check_clk_pair.py --check-record sim/clock-path/clk_pair_structure.json

  # The two sim bench self-tests. Each asserts its generated files are fresh
  # against the generator, so neither needs its own `gen_*.py --check` line:
  # test_channel_eye.py compares all channel-eye generated outputs (the shared
  # row summariser is tested under sim/harness/ above) and test_t19.py covers
  # the T-19 aperture post-processor and both T-19 netlists, the same
  # comparison those --check modes make.
  run "Self-test the channel-eye generator and bench" \
    python3 -I sim/channel-eye/test_channel_eye.py
  # The T-01 receiver margin probe's capacitor fixture, request narrowing and
  # sampling-coverage refusal (#591), on the committed request text: no klt,
  # PDK or ngspice, so it belongs here like every checker above.
  run "Self-test the T-01 receiver margin probe (fixture, request narrowing, coverage check)" \
    python3 -I sim/channel-eye/t01_rx_margin_probe.py --selftest
  run "Self-test the T-19 capture-window bench and its aperture post-processor" \
    python3 -I sim/mc/capture_window/test_t19.py
  # The T-19 Monte Carlo runner's record contract, against a stubbed `uvx` answering klt
  # sim / yield-samples / yield: no PDK and no fleet, so it belongs in the PDK-free list
  # like the pex runner's below (the lost-shard refusal, the resume, the scrub, no partial
  # record under records/).
  run "Self-test the T-19 Monte Carlo runner's record contract (stubbed klt)" \
    sim/mc/capture_window/test_run_t19.sh
  run "Check every committed sim/ and layout/ request against the one PVT-FULL corner table" \
    python3 -I scripts/ci/check_corner_bundles.py
  run "Self-test the T-12 channel-model bench (netlist-text solver, seeded netlist edits)" \
    python3 -I sim/channel-model/test_channel_model.py
  run "Self-test the item 7 pex benches (pin lists, one .include, row split)" \
    python3 -I layout/pex/test_pex_benches.py

  # The maximum-deck regression's verdicts, on synthetic reports and the committed record:
  # the pass case, one increased count, a missing rule category, mismatched provenance and
  # an incomplete deck run each fail for their own reason. No PDK and no klayout.
  run "Self-test the maximum-deck rule regression (synthetic reports, seeded defects)" \
    python3 -I layout/test_check_max_drc.py

  # The pex record runner's abort contract, against a stubbed `klt pex`: no PDK
  # and no network, so it belongs in the PDK-free list like every checker above
  # (#315 -- the empty-report refusal and the no-partial-record EXIT trap).
  run "Self-test the pex record runner's abort contract (stubbed klt pex)" \
    layout/pex/test_run_pex.sh

  # The T-15 column-skew probe's bench builder (rail ladder from the drawn strip,
  # the 24-slot plan, one crossing per lane), on a synthetic plan: no klayout, PDK
  # or ngspice, so it belongs here like every checker above.
  run "Self-test the T-15 column-skew probe's bench builder (synthetic plan)" \
    python3 -I layout/pex/column_rail_probe.py --selftest

  # The T-01 localization probe's DUT builder (one drawn cell swapped at a time) and its
  # parasitic ablations, on the committed bench text and a synthetic extraction: no klt,
  # PDK or ngspice, so it belongs here like every checker above.
  run "Self-test the T-01 localization probe's DUT builder and ablations" \
    python3 -I layout/pex/t01_localization_probe.py --selftest

  run "Check the layout/pex README result tables reproduce from the current pin delta record" \
    python3 -I layout/pex/delta_tables.py layout/pex/records/20261213T160125Z --check

  run "Check the layout/pex README result tables reproduce from the archived DR-0040 link delta record" \
    python3 -I layout/pex/delta_tables.py layout/pex/records/20261213T161444Z --check

  run "Check the layout/pex README result tables reproduce from the shipped-stream link delta record" \
    python3 -I layout/pex/delta_tables.py layout/pex/records/20261227T232055Z --check

  run "Check the layout/pex README result tables reproduce from the shipped-stream pin delta record" \
    python3 -I layout/pex/delta_tables.py layout/pex/records/20261228T045443Z --check

  run "Check the layout/pex README result tables reproduce from the shipped-stream column-skew delta record" \
    python3 -I layout/pex/delta_tables.py layout/pex/records/20261228T134223Z --check

  # The assembled I/O-cell LVS reference netlists AND the seeded negative
  # controls under layout/lvs/neg/. #202 made those controls derived rather
  # than hand-copied so that a change to a source is carried into the control;
  # this is the check that the carrying actually happened. It reads committed
  # files only (design/*.spice and layout/pnr/.klt/place-and-route/), so it is
  # PDK-free and belongs in this list rather than beside the klt signoff steps.
  run "Check the LVS reference netlists and the derived neg/ controls are fresh" \
    python3 -I layout/lvs/gen_reference.py --check
  # The DR-0031 positive control for the PDK diodevdd_2kv primitive (#523): the
  # committed reports must bind the committed stream and card, and the positive
  # one must pair PAD/VDDIO/VSS each with its own name while the seeded PAD/VSS
  # swap shows in the negative one. Reads committed JSON only (the live check is
  # `klt lvs --check`, which needs the PDK), so it is PDK-free like the line above.
  run "Check the diodevdd_2kv positive/negative control reports bind their files and pair the pins by name" \
    python3 -I layout/lvs/check_pdk_control.py
  run "Verify the promoted pad LVS reports and column negative control" \
    python3 -I layout/lvs/check_runset_reports.py
  run "Check the derived item 7 SDFs are pinned and reproduce from the routed SDF" \
    python3 -I scripts/ci/check_item7_sdf.py
  run "Check the committed routed SPEF and DEF match their manifest pins" \
    python3 -I scripts/ci/check_pnr_pins.py

  # The #248 incident: a stream regeneration left the cited pex reports
  # declaring the pre-regeneration input hash and the grader re-graded
  # byte-identically (#273). This walks the manifest citations -- not a
  # records/ glob, which would flag the uncited stale and probe records --
  # and fails when a cited record's declared input hash is not the shipped
  # stream's sha256.
  run "Check every cited evidence record binds the shipped stream" \
    python3 -I scripts/ci/check_evidence_pins.py

  # A `klt sim` report pins the sha256 of every netlist in its include closure
  # (environment.netlist_closure) and nothing compared those pins to the tree:
  # #332's XResd edit left cited analog records describing a cell that no
  # longer exists, with every check green (#405). Same citation walk as
  # check_evidence_pins.py -- a cited file under sim/, or the report*.json[.gz]
  # beside it when the cited file carries no closure (item 6 cites yield.json)
  # -- and any `scope: repo` member whose hash moved fails unless the mismatch
  # is on the dated allowlist beside the checker. An entry that stops
  # mismatching fails too, so the list can only shrink.
  run "Check every cited sim record's netlist closure matches the tree" \
    python3 -I scripts/ci/check_netlist_closure.py

  # `klt signoff --attest` records an inventory's tool pins verbatim and its
  # own version as provenance, and never compares the two (#324): a pin left
  # behind by a grader bump attests a version the evidence was not produced
  # with. Each inventory that pins klt is checked against the envelope built
  # from it -- never against signoff/KLT_VERSION, which is the pin for the
  # *next* attestation, not a retroactive truth about landed evidence. The
  # same script compares an inventory's ngspice pin against the newest
  # pdk-smoke record (#368): only the newest, because committed records are
  # append-only and an older record under another simulator is history.
  run "Check each inventory's tool pins match the evidence that used them" \
    python3 -I scripts/ci/check_inventory_klt_pin.py

  # The #260 defect at class level: a tracked evidence file that an ignore
  # rule still matches is a record a plain `git add` silently drops (its
  # committed siblings were only tracked because someone force-added them).
  # One hand-written negation per evidence family, so every rename or new
  # record family can re-open the hole; this is the check that catches it.
  run "Check no tracked record file is matched by an ignore rule" \
    python3 -I scripts/ci/check_record_not_ignored.py

  # CI passes a base SHA in BASE plus the event facts the checker needs to
  # choose between it and the merge-base with the default branch (#255; see the
  # checker's docstring). Locally there is no event, so fall back to the
  # merge-base with origin/main directly -- which is the same question CI now
  # asks on every event. An empty or all-zero base (a new branch) is skipped by
  # the checker, so do not substitute a merge-base for one.
  base="${BASE-}"
  [ -n "$base" ] || base="$(git merge-base origin/main HEAD 2>/dev/null || true)"
  run "Check sim/ records are append-only" \
    python3 -I scripts/ci/check_sim_append_only.py --base "$base" \
      --event-name "${EVENT_NAME-}" --push-ref "${PUSH_REF-}" \
      --default-branch "${DEFAULT_BRANCH:-main}"

  # A record deck is the bench deck copied verbatim, so its .include strings
  # stay relative to the bench staging directory (`sim/<family>/`), not to the
  # record directory it is archived in. #412 deleting a staging-dir sibling
  # (`sim/channel-eye/esd_sz_*.inc`) silently turned two re-runnable records
  # into ones needing a hand-repointed include, and nothing saw it (#414).
  # This resolves every tracked record deck's .include against the record
  # directory, then the staging directory; $variable paths are skipped and the
  # dated in-file allowlist is the census at landing (shrink-only, the
  # netlist_closure_allowlist.json discipline).
  run "Check record decks' includes resolve record-locally or from the bench staging dir" \
    python3 -I scripts/ci/check_record_includes.py

  # The README is hand-written prose carrying one volatile number (the T1 met
  # count); this is the check that the prose and the record cannot drift apart.
  run "Check the README status statement against the signoff record" \
    python3 -I scripts/ci/check_readme_status.py
fi

if [ "$want_rtl" = 1 ]; then
  # Each bench is defined once, by the klt functional-verification request the
  # item 5 digital envelopes cite, and is run by the same pinned klt that graded
  # that evidence (signoff/KLT_VERSION). CI installs it with the
  # functional-verification extra and sets KLT=klt; locally the default fetches
  # the pin with uvx. A klt that cannot be fetched fails loudly, never skips.
  #
  # PDK_ROOT is unset: these seven requests are PDK-free, and a set PDK_ROOT is
  # not something the check should depend on.
  KLT="${KLT:-uvx --from klayout-tools[functional-verification]==$(cat signoff/KLT_VERSION) klt}"
  fv_out="$(mktemp -d)"
  trap 'rm -rf "$fv_out"' EXIT

  # fv <request-stem> — one klt functional-verification run. klt exits 0 when
  # every test passed, 3 when the suite ran and a test failed, and 1 when the
  # bench did not build; the three callers below depend on that split.
  fv() {
    # $KLT is deliberately unquoted: it is a command line, not one word.
    # shellcheck disable=SC2086
    env -u PDK_ROOT $KLT functional-verification "verification/klt/$1.json" \
      -o "$fv_out/$1" --format json > "$fv_out/$1.stdout"
  }

  # run_neg_fv <label> <stem> — must exit exactly 3: the suite ran and a test
  # failed. A build error exits 1 and proves nothing, so it must not satisfy a
  # negative control.
  run_neg_fv() {
    run_rc "$1" 3 fv "$2"
  }

  # fv_counted <request-stem> <want> — fv, then the suite must have run exactly
  # <want> tests and passed all of them. Exit 0 from klt alone does not say the
  # bench still has its tests: a bench shrunk to fewer (non-zero) tests still
  # exits 0. A report with missing keys or non-JSON stdout fails, never passes.
  # The count lives here, once, and the run label below is built from it.
  fv_counted() {
    fv "$1" || return $?
    python3 -I - "$1" "$2" "$fv_out/$1.stdout" <<'PY'
import json, sys
stem, want, path = sys.argv[1], int(sys.argv[2]), sys.argv[3]
try:
    with open(path) as f:
        r = json.load(f)
    got = {k: r[k] for k in ("test_count", "passed_count", "failed_count")}
except (OSError, ValueError, KeyError, TypeError) as e:
    sys.exit(f"{stem}: no usable test counts in klt report ({e!r})")
if got["test_count"] != want or got["passed_count"] != want or got["failed_count"] != 0:
    sys.exit(f"{stem}: expected {want}/{want} passed, 0 failed; klt reported "
             f"test_count={got['test_count']} passed_count={got['passed_count']} "
             f"failed_count={got['failed_count']}")
PY
  }

  want_shift=41
  run "Run the shift-redundancy bench (expect $want_shift/$want_shift)" \
    fv_counted shift_redundancy "$want_shift"
  run_neg_fv "Negative control must exit exactly 3" neg_shift_edge

  want_dp=8
  for req in datapath_n20 datapath_n8; do
    run "Run the datapath bench from $req.json (expect $want_dp/$want_dp)" \
      fv_counted "$req" "$want_dp"
  done
  run_neg_fv "Latency negative control must exit exactly 3" neg_extra_stage

  want_cd=94
  run "Run the channel-direction bench from channel_dir.json (expect $want_cd/$want_cd)" \
    fv_counted channel_dir "$want_cd"
  run_neg_fv "Channel-direction negative control must exit exactly 3" neg_channel_dir_shift_edge

  want_wg=6
  for req in wire_group wire_group_n8 wire_group_n22; do
    run "Run the wire-group bench from $req.json (expect $want_wg/$want_wg)" \
      fv_counted "$req" "$want_wg"
  done
  run_neg_fv "Tied-enable negative control must exit exactly 3" neg_wire_group_tied_oe
  run_neg_fv "No-release negative control must exit exactly 3" neg_wire_group_no_release
  run_neg_fv "Tied-pull negative control must exit exactly 3" neg_wire_group_tied_pull
  run_neg_fv "Pull-ignores-oe negative control must exit exactly 3" neg_wire_group_pull_ignores_oe
  run_neg_fv "Both-pulls negative control must exit exactly 3" neg_wire_group_both_pulls
  run_neg_fv "Skewed-pulls negative control must exit exactly 3" neg_wire_group_skewed_pulls
fi

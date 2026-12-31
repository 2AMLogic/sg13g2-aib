#!/usr/bin/env python3
"""Check every cited evidence record binds the stream the repo ships.

Stdlib only; PDK-free. Usage: python3 -I scripts/ci/check_evidence_pins.py [--root DIR]

The invariant: for every record cited under `evidence` in
signoff/block-manifest.json that declares an input hash
(`provenance.input.content_hash`), verify the declaration against the named
repo-scoped inputs in the working tree.

This closes the gap #253 named and #273 sized: when #248 (PR #254) regenerated
`layout/aib_io_column.gds`, the four cited `klt pex --extract-only` reports kept
declaring the pre-regeneration hash and `klt signoff --manifest` re-graded
byte-identically. The manifest's evidence `content_hash` pins the record's
*declared* hash, so no manifest pin can see a stream that moved underneath a
record; this check compares the declaration against the shipped bytes.

The population is citation-driven, not a path glob: `layout/pex/records/`
holds superseded and probe directories that still declare the stale hash by
design (one is "history, not evidence" per the README, one is the never-cited
netlist-load probe), so a glob would report failures on a correct tree.

Stream resolution is a fixed key order, not `provenance.input.role`: role is
not reliable (`layout/lvs/digital.report.json` declares `role: "netlist"` but
its hash names the file in its `.layout` field). The first of
`provenance.input.path`, `file`, `layout`, `netlist`, `verilog_path`,
`def_path` whose
value is a `{path, scope}` object with `scope == "repo"` and a non-null path
names the stream; the scope/null filter is what makes the order safe (a PEX
report carries both `.layout`, repo-scoped, and `.netlist`, external with a
null path, while the P&R report's top-level `verilog_path` is a bare string a
scratch worktree left behind). `def_path` is last because a `klt sta` run on
a routed DEF (`geometry_source: routed`) names its input -- the DEF, whose
sha256 is the declared hash, `role: layout` -- only there; its `spef_path`
is deliberately not in the table, since the hash is not the SPEF's (#247).

The multi-source attest shape (`provenance.input.paths[]`, item 1 analog) is
verified per path, whether or not the envelope also declares an aggregate
`provenance.input.content_hash`: the aggregate is klt's field, so its
presence must not gate the per-path checks -- a future klt that drops or
renames it must not leave the pins unverified with no error. The aggregate
for this attest shape stays owned by the envelope because its digest recipe
requires more than the paths alone.

klt 0.10.0 Icarus functional-verification records with input role `source`
name their sources in `environment.sources[]`. Verify each repo-scoped
entry's sha256 and recompute the input aggregate from the working tree with
the same path-ordered digest recipe as synthesis. The sole exception is
`fv_post_route.json` when every source is marked external with a redacted
path. The runner pins its routed netlist and SDF in `run_evidence.py`, and
`check_item7_sdf.py` checks the derived SDF pins.

Any other record with an input hash and no supported resolution produces an
error naming the record and the keys tried. Older records with neither an
input hash nor a `paths` list, including the item 6 spec/statement inputs
(signoff/README.md), declare no pins for this checker.
"""
import gzip
import json
import re
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import manifest_pins  # noqa: E402  (the one manifest pin definition, #283)
from check_design_sources import klt_combined  # noqa: E402

INPUT_KEY = "provenance.input.path"
TOP_KEYS = ("file", "layout", "netlist", "verilog_path", "def_path")
RESOLUTION_KEYS = (INPUT_KEY,) + TOP_KEYS
POST_ROUTE_FV = "signoff/attest/item7-digital/fv_post_route.json"
SOURCE_SHA256 = re.compile(r"[0-9a-f]{64}")


def repo_scoped(value):
    """The path a `{path, scope}` object names, when that path is repo-scoped."""
    if isinstance(value, dict) and value.get("scope") == "repo" and value.get("path"):
        return value["path"]
    return None


def citations(node):
    """Every `{file, ...}` citation leaf under one evidence row.

    Rows are lists of envelopes, single envelopes, or `not_applicable` maps
    whose leaves are envelopes; descend until a dict carries `file`.
    """
    if isinstance(node, dict):
        if "file" in node:
            yield node
        else:
            for value in node.values():
                yield from citations(value)
    elif isinstance(node, list):
        for item in node:
            yield from citations(item)


def cited_files(evidence):
    """Each cited path under the manifest's `evidence` map, once, in first-citation order.

    Each row is walked separately: a row named `file` is a row, not a citation.
    """
    seen = set()
    for row in evidence.values():
        for entry in citations(row):
            name = entry["file"]
            if name and name not in seen:
                seen.add(name)
                yield name


def stream_of(record):
    """(key, path) of the repo-scoped stream the record names; (None, None) if no key matches."""
    spots = [(INPUT_KEY, (record.get("provenance") or {}).get("input") or {}, "path")]
    spots += [(key, record, key) for key in TOP_KEYS]
    for key, obj, field in spots:
        path = repo_scoped(obj.get(field))
        if path is not None:
            return key, path
    return None, None


def check_stream(root: Path, record_name: str, stream: str, declared: str) -> list:
    stream_path = root / stream
    if not stream_path.is_file():
        return [f"{record_name}: names stream {stream}, which is missing"]
    actual = manifest_pins.sha(stream_path.read_bytes())
    if actual != declared:
        return [f"{record_name}: declares input {declared} but {stream} hashes to {actual}; "
                "the record binds a superseded stream -- re-run it from the shipped "
                "stream and re-cite it"]
    return []


def check_paths_entry(root: Path, record_name: str, entry) -> list:
    if not isinstance(entry, dict):
        return [f"{record_name}: a provenance.input.paths entry is not an object"]
    stream = repo_scoped(entry.get("path"))
    declared = entry.get("content_hash")
    if stream is None:
        return [f"{record_name}: a provenance.input.paths entry names no repo-scoped path"]
    if not declared:
        return [f"{record_name}: pins {stream} with no content_hash"]
    return check_stream(root, record_name, stream, declared)


def check_fv_sources(root: Path, name: str, record: dict, declared: str) -> list:
    environment = record.get("environment")
    sources = environment.get("sources") if isinstance(environment, dict) else None
    if not isinstance(sources, list) or not sources:
        return [f"{name}: declares {declared} and requires a nonempty environment.sources list"]

    errors = []
    paths = []
    for index, source in enumerate(sources):
        key = f"environment.sources[{index}]"
        if not isinstance(source, dict):
            errors.append(f"{name}: {key} is not an object")
            continue
        digest = source.get("sha256")
        if not isinstance(digest, str) or not SOURCE_SHA256.fullmatch(digest):
            errors.append(f"{name}: {key} has no valid sha256")
            continue
        if (name == POST_ROUTE_FV and source.get("scope") == "external"
                and "path" in source and source["path"] is None):
            continue
        stream = repo_scoped(source)
        if (not isinstance(stream, str) or Path(stream).is_absolute()
                or ".." in Path(stream).parts):
            errors.append(f"{name}: {key} names no repo-scoped path")
            continue
        errors.extend(check_stream(root, name, stream, f"sha256:{digest}"))
        paths.append(root / stream)

    if errors:
        return errors
    if not paths:
        # The post-route runner and check_item7_sdf.py pin the routed inputs.
        return []
    if len(paths) != len(sources):
        return [f"{name}: cannot verify the source aggregate with mixed repo and external sources"]
    actual = klt_combined(paths)
    if actual != declared:
        return [f"{name}: declares source aggregate {declared} but the named sources hash to "
                f"{actual}; re-run it from the shipped sources and re-cite it"]
    return []


def check_record(root: Path, name: str) -> list:
    path = root / name
    if not path.is_file():
        return [f"{name}: cited record file is missing"]
    try:
        raw = path.read_bytes()
        if path.name.endswith(".gz"):
            raw = gzip.decompress(raw)
        record = json.loads(raw.decode())
    except (OSError, EOFError, zlib.error, json.JSONDecodeError, UnicodeDecodeError) as exc:
        return [f"{name}: not valid JSON ({exc})"]
    input_block = (record.get("provenance") or {}).get("input") or {}
    declared = input_block.get("content_hash")
    paths = input_block.get("paths")
    if paths is not None:
        if not isinstance(paths, list):
            return [f"{name}: provenance.input.paths is not a list"]
        if paths:
            return [err for entry in paths for err in check_paths_entry(root, name, entry)]
        if declared:
            return [f"{name}: declares {declared} but provenance.input.paths is empty"]
        # An empty paths list with no aggregate declares no pins at all:
        # nothing to verify, so it is skipped like a record with no input hash.
        return []
    if not declared:
        return []
    _, stream = stream_of(record)
    if stream is None:
        if record.get("engine") == "icarus" and input_block.get("role") == "source":
            return check_fv_sources(root, name, record, declared)
        return [f"{name}: declares {declared} but names no repo-scoped stream "
                f"(tried {', '.join(RESOLUTION_KEYS)}); extend the resolution table"]
    return check_stream(root, name, stream, declared)


def check(root: Path) -> list:
    manifest = root / manifest_pins.MANIFEST
    if not manifest.is_file():
        return [f"{manifest_pins.MANIFEST}: file is missing"]
    evidence = json.loads(manifest.read_text()).get("evidence") or {}
    errs = []
    for name in cited_files(evidence):
        errs += check_record(root, name)
    return errs


if __name__ == "__main__":
    sys.exit(manifest_pins.cli("evidence input pins", check))

#!/usr/bin/env python3
"""Build the catalog of fault codes the app ships (``carassistant/app/carassistant/faultdata/obdex-generic.db``).

The source is the OBD-II code data of OBDex (https://github.com/foerbsnavi/obdex, data CC0-1.0, code MIT): ``generic.min.json`` of the project site
(https://foerbsnavi.github.io/OBDex/generic.min.json) - about 32 MB, 9,533 generic codes (P0, P2, P3, U0, U3, B0, C0) in English and German. It is far too big
to ship as it is, so this tool keeps what the Security page shows - the title, the description, the common causes, the symptoms, the flags and a first
hint on the repair - in English and German, and packs 32 neighbouring codes into one compressed block (neighbours share most of their words):

    python tools/build_faultcodes.py generic.min.json --meta meta.json --sha256 <the hash you downloaded>

Nothing is fetched here and nothing is fetched while the app runs: the app only READS the file this tool wrote (``faultcodes.py``). Run it again when the
project publishes new data, then change the source line in ``NOTICE.md`` and the changelog.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
import zlib
from pathlib import Path

BLOCK = 32  # codes per compressed block
SCHEMA = 1
OUT = Path(__file__).resolve().parent.parent / "carassistant" / "app" / "carassistant" / "faultdata" / "obdex-generic.db"
SOURCE_URL = "https://foerbsnavi.github.io/OBDex/generic.min.json"
CODE_SHAPE = "PCBU"


def shrink(item: dict) -> dict:
    """What the app keeps of one code: ``k`` code, ``t`` title, ``d`` description, ``c`` causes ``[likelihood, en, de]``, ``s`` symptoms ``[en, de]``,
    ``f`` the flags that are true, ``r`` the first hints on the repair ``[difficulty, diy possible, hours]``. English first, German second."""
    title, text = item["title"], item["description"]
    out: dict = {
        "k": item["code"],
        "t": [title["en"], title.get("de", "")],
        "d": [text["en"], text.get("de", "")],
        "c": [[(c.get("likelihood") or "medium")[0], c["label"]["en"], c["label"].get("de", "")] for c in item.get("common_causes", [])],
        "s": [[s["en"], s.get("de", "")] for s in item.get("symptoms", [])],
        "f": sorted(k for k, v in (item.get("flags") or {}).items() if v),
    }
    repair = item.get("repair") or {}
    if repair.get("difficulty"):
        out["r"] = [repair["difficulty"], bool(repair.get("diy_possible")), repair.get("estimated_hours")]
    return out


def build(items: list[dict], out: Path, meta: dict, source_sha256: str) -> int:
    """Write ``out`` from the items of the source; returns the number of codes."""
    items = sorted(items, key=lambda x: x["code"])
    codes = [x["code"] for x in items]
    if len(set(codes)) != len(codes):
        raise SystemExit("the source has a code twice")
    bad = [c for c in codes if len(c) != 5 or c[0] not in CODE_SHAPE]
    if bad:
        raise SystemExit(f"codes of an unexpected shape: {bad[:5]}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    conn = sqlite3.connect(out)
    conn.executescript(
        "PRAGMA page_size = 4096;"
        "CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL) WITHOUT ROWID;"
        "CREATE TABLE blocks(first TEXT PRIMARY KEY, last TEXT NOT NULL, n INTEGER NOT NULL, data BLOB NOT NULL) WITHOUT ROWID;"
    )
    for i in range(0, len(items), BLOCK):
        part = items[i : i + BLOCK]
        raw = "\n".join(json.dumps(shrink(x), ensure_ascii=False, separators=(",", ":")) for x in part).encode()
        conn.execute("INSERT INTO blocks VALUES (?,?,?,?)", (part[0]["code"], part[-1]["code"], len(part), zlib.compress(raw, 9)))
    facts = {
        "schema": str(SCHEMA),
        "codes": str(len(items)),
        "block": str(BLOCK),
        "languages": "en,de",
        "source": "OBDex (https://github.com/foerbsnavi/obdex)",
        "source_url": SOURCE_URL,
        "source_sha256": source_sha256,
        "source_generated_at": str(meta.get("generated_at", "")),
        "license": str(meta.get("license", "CC0-1.0")),
        "attribution": str(
            (meta.get("attribution") or {}).get("text", "OBD-II code data: obdex (https://github.com/foerbsnavi/obdex), CC0-1.0")
        ),
    }
    conn.executemany("INSERT INTO meta VALUES (?,?)", facts.items())
    conn.commit()
    conn.execute("VACUUM")
    conn.close()
    return len(items)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("source", type=Path, help="generic.min.json of OBDex")
    ap.add_argument("--meta", type=Path, help="meta.json of OBDex (license, attribution, date)")
    ap.add_argument("--sha256", help="the hash the source must have (refuses a different file)")
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args(argv)
    raw = args.source.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if args.sha256 and digest != args.sha256.lower():
        print(f"the source has the hash {digest}, not {args.sha256}", file=sys.stderr)
        return 2
    items = json.loads(raw)
    meta = json.loads(args.meta.read_text(encoding="utf-8")) if args.meta else {}
    n = build(items, args.out, meta, digest)
    print(f"{n} codes -> {args.out} ({args.out.stat().st_size / 1e6:.2f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

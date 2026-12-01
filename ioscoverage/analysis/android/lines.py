"""Strict all-contributor instruction line decisions over immutable source roots."""

import csv
import io

from .origins import SourceOrigins


def normalize(bundle, rows_text, metadata_text, exclusions):
    """Aggregate by root/path/line; keep class/method/SMAP origin on each contributor."""
    origins = SourceOrigins(bundle,metadata_text,exclusions)
    classes = origins.classes
    result = {}
    seen = set()
    for row in csv.DictReader(io.StringIO(rows_text),delimiter="\t"):
        name,method = row["class"],row["method"]
        entry = classes[name]
        if entry["source_status"] not in ('bound','inline/no_source') or name in exclusions:
            continue
        line,covered,missed = (int(row[k]) for k in ("line","covered","missed"))
        if min(line,covered,missed) < 0 or line == 0 or covered + missed <= 0:
            raise ValueError("invalid instruction counter")
        original_line = line
        origin = origins.resolve(name,line,row['source'])
        if origin is None:
            continue
        root,path,line = origin
        key = root,path
        smap_sha = origins.metadata[name][3]
        contributor = (name,method,original_line)
        if contributor in seen:
            raise ValueError("duplicate helper method line")
        seen.add(contributor)
        item = result.setdefault((*key,line),dict(source_root_id=key[0],path=key[1],line=line,covered=0,missed=0,contributors=[]))
        item["covered"] += covered
        item["missed"] += missed
        item["contributors"].append(dict(class_name=name,class_id=entry["class_id"],class_sha256=entry["sha256"],
            method=method,original_line=original_line,smap_sha256=smap_sha,covered=covered,missed=missed))
    if not result:
        raise ValueError("no bound measurable source evidence")
    for item in result.values():
        item["state"] = "covered" if item["covered"] > 0 and item["missed"] == 0 else "uncovered"
    return sorted(result.values(),key=lambda item:(item["source_root_id"],item["path"],item["line"]))

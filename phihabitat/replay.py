"""Recompute an exported synthetic scenario; do not modify its original bytes."""
import argparse
import json
from pathlib import Path
from .habitat import run, verify
from .observatory import unique


def replay(path):
    with Path(path).open("rb") as f: raw=f.read(768*1024+1)
    if len(raw)>768*1024:raise ValueError("Over replay byte budget")
    old=json.loads(raw.decode("utf-8"),object_pairs_hook=unique)
    if not verify(old):raise ValueError("Invalid export integrity")
    new=run(old["configuration"])
    return {"authority":"none","exact_result_match":new["receipt"]["result_sha256"]==old["receipt"]["result_sha256"],
            "new_receipt":new["receipt"]}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file",type=Path)
    args=parser.parse_args()
    try:print(json.dumps(replay(args.file),indent=2))
    except (ValueError,TypeError,KeyError,OSError,RecursionError):parser.exit(2,"Refused: invalid or corrupt synthetic artifact.\n")


if __name__=="__main__":main()

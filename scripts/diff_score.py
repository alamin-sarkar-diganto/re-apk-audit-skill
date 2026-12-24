#!/usr/bin/env python3
"""Phase 6 automated screenshot diff scoring for the re-apk-audit skill.

Compares a reference screenshot with a rebuild screenshot and reports a
similarity score, so "looks close" becomes a number. Optionally writes a
diff heatmap image (red = changed pixels).

Usage:
    python3 scripts/diff_score.py reference.png rebuild.png
    python3 scripts/diff_score.py reference.png rebuild.png --diff-out diff.png
    python3 scripts/diff_score.py reference.png rebuild.png --json
    python3 scripts/diff_score.py ref.png new.png --threshold 16 --min-score 95

Score = 100 * (1 - mean_absolute_channel_difference / 255), after resizing
the second image to the first (aspect mismatch is reported, not hidden).
Also reports % of pixels whose max channel delta exceeds --threshold.
Exit codes: 0 ok (and >= --min-score if given), 1 below --min-score, 2 error.
Requires: Pillow (pip install pillow).
"""
import argparse, json, sys

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("reference")
    ap.add_argument("rebuild")
    ap.add_argument("--diff-out", help="write diff heatmap PNG here")
    ap.add_argument("--threshold", type=int, default=24,
                    help="channel delta counted as 'changed' (default 24)")
    ap.add_argument("--min-score", type=float,
                    help="exit 1 if similarity score is below this")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        from PIL import Image
    except ImportError:
        print("error: Pillow required — pip install pillow", file=sys.stderr)
        return 2
    try:
        ref = Image.open(a.reference).convert("RGB")
        new = Image.open(a.rebuild).convert("RGB")
    except Exception as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    size_mismatch = ref.size != new.size
    if size_mismatch:
        new = new.resize(ref.size, Image.LANCZOS)

    rp, np_ = list(ref.getdata()), list(new.getdata())
    total_delta, changed = 0, 0
    diff = Image.new("RGB", ref.size) if a.diff_out else None
    dp = []
    for (r1, g1, b1), (r2, g2, b2) in zip(rp, np_):
        d = (abs(r1 - r2), abs(g1 - g2), abs(b1 - b2))
        total_delta += sum(d)
        if max(d) > a.threshold:
            changed += 1
            dp.append((255, 40, 40))
        else:
            dp.append((int(r1 * 0.35), int(g1 * 0.35), int(b1 * 0.35)))
    n = len(rp)
    mean_delta = total_delta / (n * 3)
    score = round(100 * (1 - mean_delta / 255), 2)
    changed_pct = round(100 * changed / n, 2)
    if diff is not None:
        diff.putdata(dp)
        diff.save(a.diff_out)

    result = {"reference": a.reference, "rebuild": a.rebuild,
              "size": list(ref.size), "size_mismatch_resized": size_mismatch,
              "similarity_score": score,
              "mean_channel_delta": round(mean_delta, 2),
              "changed_pixels_pct": changed_pct,
              "threshold": a.threshold,
              "diff_image": a.diff_out}
    if a.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"similarity score : {score}/100")
        print(f"mean channel Δ   : {mean_delta:.2f} / 255")
        print(f"changed pixels   : {changed_pct}% (Δ > {a.threshold})")
        if size_mismatch:
            print("note: sizes differed; rebuild was resized to reference")
        if a.diff_out:
            print(f"diff heatmap     : {a.diff_out}")
    if a.min_score is not None and score < a.min_score:
        print(f"FAIL: score {score} < min-score {a.min_score}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    sys.exit(main())

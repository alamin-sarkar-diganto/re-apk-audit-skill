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
    python3 scripts/diff_score.py ref.png new.png --allow-resize

Score = 100 * (1 - mean_absolute_channel_difference / 255).

Safety / honesty rules:
  * Images over --max-pixels (default 40 MP) are rejected from the header,
    before decoding, with exit 2 (decompression-bomb guard).
  * --threshold must be 0-255 and --min-score 0-100.
  * If the aspect ratios differ the comparison fails (exit 2) instead of
    silently stretching one image, unless --allow-resize is given.  Same
    aspect ratio at a different size is resized and reported.
  * Per-region scores (default 4x4 grid) are reported, including the worst
    region, so one badly broken corner cannot hide in a good average.
  * Scoring uses ImageChops + histograms, never Python lists of all pixels.

Exit codes: 0 ok (and >= --min-score if given), 1 below --min-score, 2 error.
Requires: Pillow (pip install pillow).
"""
import argparse
import json
import sys
import warnings

SCHEMA_VERSION = 2
DEFAULT_MAX_PIXELS = 40_000_000     # 40 MP
DEFAULT_GRID = 4


def _threshold(value):
    try:
        v = int(value, 10)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"threshold must be an integer 0-255 (got {value!r})")
    if not 0 <= v <= 255:
        raise argparse.ArgumentTypeError(
            f"threshold must be 0-255 (got {v})")
    return v


def _min_score(value):
    try:
        v = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"min-score must be a number 0-100 (got {value!r})")
    if not 0 <= v <= 100:
        raise argparse.ArgumentTypeError(
            f"min-score must be 0-100 (got {v})")
    return v


def _positive_int(name):
    def parse(value):
        try:
            v = int(value, 10)
        except ValueError:
            raise argparse.ArgumentTypeError(
                f"{name} must be a positive integer (got {value!r})")
        if v <= 0:
            raise argparse.ArgumentTypeError(
                f"{name} must be positive (got {v})")
        return v
    return parse


def _grid(value):
    v = _positive_int("grid")(value)
    if v > 16:
        raise argparse.ArgumentTypeError(f"grid must be 1-16 (got {v})")
    return v


class DiffError(ValueError):
    """Predictable, user-facing diff failure (exit code 2)."""


def _open_capped(Image, path, max_pixels):
    """Open an image, rejecting oversize from the header before decoding."""
    Image.MAX_IMAGE_PIXELS = max_pixels
    try:
        with warnings.catch_warnings():
            # We do our own explicit cap check below; Pillow's warning
            # would only duplicate it (its hard error is at 2x the cap).
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            img = Image.open(path)
            width, height = img.size
            if width <= 0 or height <= 0:
                raise DiffError(f"{path}: invalid image size {img.size}")
            if width * height > max_pixels:
                raise DiffError(
                    f"{path}: {width}x{height} = {width * height} pixels "
                    f"exceeds cap {max_pixels} (--max-pixels); refusing "
                    "to decode")
            return img.convert("RGB")
    except DiffError:
        raise
    except Exception as e:  # unreadable / not an image / bomb error
        raise DiffError(f"{path}: {e}")


def _stats(diff, changed_mask):
    """(mean_channel_delta, changed_pct) from histograms, no pixel lists."""
    width, height = diff.size
    n = width * height
    if n == 0:
        return 0.0, 0.0
    hist = diff.histogram()          # 256 bins x R,G,B
    total_delta = sum((i % 256) * count for i, count in enumerate(hist))
    changed = changed_mask.histogram()[255]
    return total_delta / (n * 3), 100.0 * changed / n


def score_images(ref, new, threshold=24, grid=DEFAULT_GRID):
    """Score two same-size RGB images.  Returns the result dict fields."""
    from PIL import Image, ImageChops

    if ref.size != new.size:
        raise DiffError(f"size mismatch inside scoring: {ref.size} vs "
                        f"{new.size}")
    if not 0 <= threshold <= 255:
        raise DiffError(f"threshold must be 0-255 (got {threshold})")
    diff = ImageChops.difference(ref, new)
    # changed = any channel delta > threshold, via 256-entry LUTs.
    lut = [255 if v > threshold else 0 for v in range(256)]
    channels = [channel.point(lut) for channel in diff.split()]
    changed_mask = channels[0]
    for channel in channels[1:]:
        changed_mask = ImageChops.lighter(changed_mask, channel)

    mean_delta, changed_pct = _stats(diff, changed_mask)
    score = round(100 * (1 - mean_delta / 255), 2)

    width, height = ref.size
    cols, rows = min(grid, width), min(grid, height)
    regions = []
    for row in range(rows):
        y0, y1 = row * height // rows, (row + 1) * height // rows
        for col in range(cols):
            x0, x1 = col * width // cols, (col + 1) * width // cols
            box = (x0, y0, x1, y1)
            r_mean, r_changed = _stats(diff.crop(box),
                                       changed_mask.crop(box))
            regions.append({
                "row": row, "col": col, "box": [x0, y0, x1, y1],
                "similarity_score": round(100 * (1 - r_mean / 255), 2),
                "mean_channel_delta": round(r_mean, 2),
                "changed_pixels_pct": round(r_changed, 2),
            })
    worst = min(regions, key=lambda r: r["similarity_score"]) if regions \
        else None
    return {
        "similarity_score": score,
        "mean_channel_delta": round(mean_delta, 2),
        "changed_pixels_pct": round(changed_pct, 2),
        "regions": regions,
        "worst_region": worst,
        "_diff": diff,
        "_changed_mask": changed_mask,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("reference")
    ap.add_argument("rebuild")
    ap.add_argument("--diff-out", help="write diff heatmap PNG here")
    ap.add_argument("--threshold", type=_threshold, default=24,
                    help="channel delta counted as 'changed', 0-255 "
                         "(default 24)")
    ap.add_argument("--min-score", type=_min_score,
                    help="exit 1 if similarity score is below this (0-100)")
    ap.add_argument("--max-pixels", type=_positive_int("max-pixels"),
                    default=DEFAULT_MAX_PIXELS,
                    help=f"reject images over this many pixels "
                         f"(default {DEFAULT_MAX_PIXELS})")
    ap.add_argument("--grid", type=_grid, default=DEFAULT_GRID,
                    help=f"per-region grid, NxN (default {DEFAULT_GRID})")
    ap.add_argument("--allow-resize", action="store_true",
                    help="allow resizing even when aspect ratios differ "
                         "(default: aspect mismatch is an error)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        from PIL import Image
    except ImportError:
        print("error: Pillow required — pip install pillow", file=sys.stderr)
        return 2
    try:
        ref = _open_capped(Image, a.reference, a.max_pixels)
        new = _open_capped(Image, a.rebuild, a.max_pixels)
        size_mismatch = ref.size != new.size
        # Exact aspect comparison via cross-multiplication.
        aspect_mismatch = ref.size[0] * new.size[1] != \
            new.size[0] * ref.size[1]
        resized = False
        if size_mismatch:
            if aspect_mismatch and not a.allow_resize:
                raise DiffError(
                    f"aspect ratio mismatch: reference {ref.size[0]}x"
                    f"{ref.size[1]} vs rebuild {new.size[0]}x{new.size[1]}; "
                    "refusing to stretch — pass --allow-resize to compare "
                    "anyway")
            new = new.resize(ref.size, Image.LANCZOS)
            resized = True
        scored = score_images(ref, new, threshold=a.threshold, grid=a.grid)
        diff = scored.pop("_diff")
        changed_mask = scored.pop("_changed_mask")
        if a.diff_out:
            dim_lut = [int(v * 0.35) for v in range(256)]
            dimmed = ref.point(dim_lut * 3)
            red = Image.new("RGB", ref.size, (255, 40, 40))
            heatmap = Image.composite(red, dimmed, changed_mask)
            heatmap.save(a.diff_out)
    except DiffError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except OSError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    result = {"schema_version": SCHEMA_VERSION,
              "reference": a.reference, "rebuild": a.rebuild,
              "size": list(ref.size),
              "size_mismatch_resized": resized,
              "aspect_mismatch": aspect_mismatch,
              "threshold": a.threshold,
              "diff_image": a.diff_out}
    result.update(scored)
    if a.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"similarity score : {result['similarity_score']}/100")
        print(f"mean channel Δ   : {result['mean_channel_delta']:.2f} / 255")
        print(f"changed pixels   : {result['changed_pixels_pct']}% "
              f"(Δ > {a.threshold})")
        worst = result["worst_region"]
        if worst:
            print(f"worst region     : row {worst['row']} col {worst['col']} "
                  f"score {worst['similarity_score']}/100 "
                  f"({worst['changed_pixels_pct']}% changed)")
        if resized:
            print("note: sizes differed; rebuild was resized to reference"
                  + (" (aspect ratios differed; --allow-resize given)"
                     if aspect_mismatch else ""))
        if a.diff_out:
            print(f"diff heatmap     : {a.diff_out}")
    if a.min_score is not None and result["similarity_score"] < a.min_score:
        print(f"FAIL: score {result['similarity_score']} < min-score "
              f"{a.min_score}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

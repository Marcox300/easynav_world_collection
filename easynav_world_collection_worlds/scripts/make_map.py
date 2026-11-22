#!/usr/bin/env python3
# Copyright 2026 Marcos Moreno
# SPDX-License-Identifier: Apache-2.0
"""Rasterize world-collection worlds into ROS occupancy maps (PGM + YAML, 0.05 m).

Reads <worlds>/<folder>/review/world.json and writes <out>/<folder>.pgm/.yaml.
Only what a 2D lidar sees (obstacles touching z in [0.03, 0.35] m) is marked occupied;
moving objects are left out. Needs numpy and Pillow. Maps up to --max-pixels are built
(LS1 and RP3 exceed the default); outputs newer than their world.json are kept."""
import argparse
import json
import math
import pathlib
import sys

import numpy as np
from PIL import Image

RES = 0.05
SLAB = (0.03, 0.35)


def height(p):
    k, s = p['kind'], p['size']
    return s[2] if k == 'box' else s[1] if k == 'cylinder' else s[0]   # polygon: [height]


def reach(p):
    """Radius of a circle around (x, y) that contains the primitive."""
    if p['kind'] == 'box':
        return math.hypot(p['size'][0], p['size'][1]) / 2
    if p['kind'] == 'cylinder':
        return p['size'][0]                        # size = [radius, length]
    return max(math.hypot(vx - p['x'], vy - p['y']) for vx, vy in p['vertices'])


def inside_polygon(X, Y, verts):
    """Even-odd ray casting, vectorized over the pixel centres X, Y."""
    res = np.zeros(X.shape, bool)
    n = len(verts)
    for i in range(n):
        (x1, y1), (x2, y2) = verts[i], verts[(i + 1) % n]
        if y1 == y2:
            continue
        cond = (y1 > Y) != (y2 > Y)
        xi = x1 + (Y - y1) * (x2 - x1) / (y2 - y1)
        res ^= cond & (X < xi)
    return res


def paint(occ, p, x0, y0):
    ny, nx = occ.shape
    rad = reach(p)
    c0, c1 = max(0, int((p['x'] - rad - x0) / RES) - 1), min(nx, int((p['x'] + rad - x0) / RES) + 2)
    r0, r1 = max(0, int((p['y'] - rad - y0) / RES) - 1), min(ny, int((p['y'] + rad - y0) / RES) + 2)
    if c0 >= c1 or r0 >= r1:
        return
    X, Y = np.meshgrid(x0 + (np.arange(c0, c1) + 0.5) * RES, y0 + (np.arange(r0, r1) + 0.5) * RES)
    if p['kind'] == 'polygon':                     # vertices are already in the world frame
        m = inside_polygon(X, Y, p['vertices'])
    else:
        cs, sn = math.cos(p['yaw']), math.sin(p['yaw'])
        dx, dy = X - p['x'], Y - p['y']
        lx, ly = cs * dx + sn * dy, -sn * dx + cs * dy
        if p['kind'] == 'box':
            m = (abs(lx) <= p['size'][0] / 2) & (abs(ly) <= p['size'][1] / 2)
        else:
            m = lx ** 2 + ly ** 2 <= p['size'][0] ** 2
    occ[r0:r1, c0:c1] |= m


def build(world_dir, out_dir, max_pixels):
    w = json.load(open(world_dir / 'review' / 'world.json'))
    xmin, xmax, ymin, ymax = w['bounds']
    x0 = math.floor((xmin - 1.0) / RES) * RES
    y0 = math.floor((ymin - 1.0) / RES) * RES
    nx, ny = math.ceil((xmax + 1.0 - x0) / RES), math.ceil((ymax + 1.0 - y0) / RES)
    if nx * ny > max_pixels:
        return f'{world_dir.name}: skipped ({nx}x{ny} px, use --include-heavy)'
    occ = np.zeros((ny, nx), bool)
    for p in w['primitives']:
        if p.get('role') == 'moving':
            continue
        z0 = p.get('z_min', 0.0)
        if z0 + height(p) < SLAB[0] or z0 > SLAB[1]:
            continue
        paint(occ, p, x0, y0)
    img = np.where(occ, 0, 254).astype(np.uint8)[::-1]      # PGM row 0 = max y
    name = world_dir.name
    out_dir.mkdir(parents=True, exist_ok=True)
    Image.fromarray(img).save(out_dir / f'{name}.pgm')
    (out_dir / f'{name}.yaml').write_text(
        f'image: {name}.pgm\nmode: trinary\nresolution: {RES}\n'
        f'origin: [{x0:.2f}, {y0:.2f}, 0]\nnegate: 0\noccupied_thresh: 0.65\nfree_thresh: 0.196\n')
    return f'{name}: {nx}x{ny} px'


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--worlds', required=True, help='world_collection/worlds directory')
    ap.add_argument('--out', required=True, help='output directory for the maps')
    ap.add_argument('--include-heavy', action='store_true',
                    help='also build LS1 and RP3 (about 120 MB of PGM)')
    ap.add_argument('--force', action='store_true', help='rebuild up-to-date maps too')
    a = ap.parse_args()
    worlds, out = pathlib.Path(a.worlds), pathlib.Path(a.out)
    max_pixels = 10 ** 12 if a.include_heavy else 20_000_000
    n = 0
    for wj in sorted(worlds.glob('*/review/world.json')):
        d = wj.parent.parent
        pgm = out / f'{d.name}.pgm'
        if not a.force and pgm.exists() and pgm.stat().st_mtime >= wj.stat().st_mtime:
            continue
        print(build(d, out, max_pixels))
        n += 1
    print(f'make_map: {n} map(s) processed in {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())

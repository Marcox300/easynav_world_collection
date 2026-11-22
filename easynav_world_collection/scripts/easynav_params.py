#!/usr/bin/env python3
# Copyright 2026 Intelligent Robotics Lab
# SPDX-License-Identifier: Apache-2.0
"""Print the path of an EasyNav params file pointed at a world-collection world and spawn.

Same as the launch files do, for running EasyNav by hand:

  ros2 run easynav_system system_main --ros-args --params-file \\
    $(ros2 run easynav_world_collection easynav_params --world P2 --spawn S1 --params rpp)
"""
import argparse
import pathlib
import sys
import tempfile

from ament_index_python.packages import get_package_share_directory
from easynav_world_collection_worlds.resolve import resolve, write_patched_params


def find_params(name):
    p = pathlib.Path(name)
    if p.is_file():
        return p
    share = pathlib.Path(get_package_share_directory('easynav_world_collection')) / 'params'
    for c in (name, f'{name}.params.yaml', f'costmap.{name}.params.yaml'):
        if (share / c).is_file():
            return share / c
    raise ValueError(f"No params '{name}'. Available: "
                     f"{', '.join(sorted(f.name for f in share.glob('*.yaml')))}")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--world', default='SC1', help='world id or folder name (default SC1)')
    ap.add_argument('--spawn', default='S1', help='spawn id (default S1)')
    ap.add_argument('--params', default='rpp',
                    help="params file: a path, a file name, or a short name like 'rpp', "
                         "'mppi', 'rpp.mhamcl', 'mapping' (default rpp)")
    ap.add_argument('--out-dir', default=str(pathlib.Path(tempfile.gettempdir()) /
                                             'easynav_world_collection'))
    a = ap.parse_args()
    try:
        info = resolve(a.world, a.spawn)
        out = write_patched_params(find_params(a.params), info, a.out_dir)
    except (ValueError, FileNotFoundError) as e:
        print(f'easynav_params: {e}', file=sys.stderr)
        return 1
    print(out)                       # the only thing on stdout, so $(...) works
    return 0


if __name__ == '__main__':
    sys.exit(main())

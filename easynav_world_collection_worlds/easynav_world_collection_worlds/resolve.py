# Copyright 2026 Intelligent Robotics Lab
# SPDX-License-Identifier: Apache-2.0
"""Find a world-collection world by id and read its spawn points."""
import pathlib
import re
from dataclasses import dataclass

import yaml

PKG = 'easynav_world_collection_worlds'


@dataclass
class WorldInfo:
    id: str
    folder: str
    sdf: str
    map_yaml: str          # path relative to the package share directory
    spawn_id: str
    x: float
    y: float
    yaw: float


def share_dir():
    from ament_index_python.packages import get_package_share_directory
    return pathlib.Path(get_package_share_directory(PKG))


def _key(text):
    return re.sub(r'[^a-z0-9]', '', str(text).lower())


def list_worlds(share=None):
    """{id: (folder_path, world.yaml content)} for every installed world."""
    share = pathlib.Path(share) if share else share_dir()
    found = {}
    for wy in sorted((share / 'worlds').glob('*/world.yaml')):
        data = yaml.safe_load(wy.read_text())
        found[data['id']] = (wy.parent, data)
    return found


def resolve(world, spawn='S1', share=None):
    """`world` is an id ('SC1', 'F1-01', 'mo2') or a folder name ('SC1_square_loop')."""
    share = pathlib.Path(share) if share else share_dir()
    worlds = list_worlds(share)
    want = _key(world)
    match = [(wid, f, d) for wid, (f, d) in worlds.items()
             if want in (_key(wid), _key(f.name))]
    if not match:
        raise ValueError(f"Unknown world '{world}'. Available ids: {', '.join(sorted(worlds))}")
    wid, folder, data = match[0]
    spawns = {s['id'].lower(): s for s in data.get('spawns') or []}
    if not spawns:
        raise ValueError(f"World '{wid}' has no spawn points in its world.yaml")
    sp = spawns.get(str(spawn).lower())
    if sp is None:
        raise ValueError(f"World '{wid}' has no spawn '{spawn}'. Available: "
                         f"{', '.join(s['id'] for s in data['spawns'])}")
    sdfs = sorted(folder.glob('*.sdf'))
    if not sdfs:
        raise ValueError(f"World '{wid}' has no .sdf file in {folder}")
    info = WorldInfo(wid, folder.name, str(sdfs[0]), f'maps/{folder.name}.yaml',
                     sp['id'], float(sp['x']), float(sp['y']), float(sp['yaw']))
    return info


def check_map(info, share=None):
    share = pathlib.Path(share) if share else share_dir()
    if not (share / info.map_yaml).exists():
        raise FileNotFoundError(
            f"No occupancy map for world '{info.id}' ({info.map_yaml}). Large worlds (LS1, RP3) "
            "are skipped by default: rebuild with "
            "`colcon build --packages-select easynav_world_collection_worlds "
            "--cmake-args -DWC_HEAVY_MAPS=ON`.")


def patch_params(params, info):
    """Point every costmap map and initial pose of an EasyNav params dict to this world."""
    def walk(d):
        if isinstance(d, dict):
            if d.get('package') == PKG and 'map_path_file' in d:
                d['map_path_file'] = info.map_yaml
            ip = d.get('initial_pose')
            if isinstance(ip, dict):
                ip.update(x=info.x, y=info.y, yaw=info.yaw)
            for v in d.values():
                walk(v)
        elif isinstance(d, list):
            for v in d:
                walk(v)
    walk(params)
    return params


def uses_world_map(params):
    """True if the params dict loads a map from this package (so a map must exist)."""
    def walk(d):
        if isinstance(d, dict):
            if d.get('package') == PKG and 'map_path_file' in d:
                return True
            return any(walk(v) for v in d.values())
        if isinstance(d, list):
            return any(walk(v) for v in d)
        return False
    return walk(params)


def write_patched_params(params_file, info, out_dir):
    """Write a copy of an EasyNav params file pointed at this world and spawn.

    Returns the path of the copy. Raises FileNotFoundError if the params load a map
    of this package and the world has no map."""
    params_file = pathlib.Path(params_file)
    params = yaml.safe_load(params_file.read_text())
    if uses_world_map(params):
        check_map(info)
    patch_params(params, info)
    out = pathlib.Path(out_dir) / f'{params_file.stem}.{info.id}.{info.spawn_id}.yaml'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(yaml.safe_dump(params, sort_keys=False))
    return out

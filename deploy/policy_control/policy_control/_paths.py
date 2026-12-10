"""The single place that puts the sibling code trees on ``sys.path``.

The pure logic this package reuses lives outside it: ``sim2real/scripts`` (obs
builders, decoders, jtc bridge core, policy loader), ``robot_control/src``
(kinematics, safety) and hdgp's Fabrics package. Every module that imports from
those trees does ``from . import _paths`` first, so there is exactly one
definition of where they are. Nothing here imports Isaac/omni.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SIM2REAL = Path(__file__).resolve().parents[3]            # deploy/policy_control/policy_control/_paths.py
if not (SIM2REAL / "config").is_dir() or not (SIM2REAL / "scripts").is_dir():   # 깊이가 틀리면 여기서 멈춘다
    raise ImportError(f"sim2real 루트를 잘못 잡았다: {SIM2REAL} (config/·scripts/ 가 없다)")
RL_WS = SIM2REAL.parent
SCRIPTS = SIM2REAL / "scripts"
ROBOT_CONTROL_SRC = RL_WS / "robot_driver" / "src"
FABRICS_SRC = RL_WS / "learning_ws/drl_ws" / "source" / "FABRICS" / "src"
HDGP_OPENARM = RL_WS / "learning_ws/drl_ws" / "source" / "openarm"

# 12.10 저장소 개편: 기록(URDF mesh·env.yaml)에 남은 옛 ~/learning_ws/<이름> → 새 배치(홈 기준)
_LEGACY_TOP = {
    "hdgp": "learning_ws/drl_ws", "ril": "learning_ws/il_ws",
    "urdf": "r2s/robot_descriptions", "motion_acq": "r2s/tel_acq",
    "sim2real": "drl_s2r", "robot_control": "robot_driver",
    "dynamixel-tools": "robot_driver/oa_neck",
    "perception_plus_plus": "vision/FoundationPose_plus_plus",
}


# 12.09 drl_ws assets 개편(obj/env/robot) 전 기록의 옛 assets 경로 → 새 경로
# (learning_ws/drl_ws/scripts/tools/run_cfg_restore.py 의 _LEGACY_PATH_RULES 와 같은 규칙)
_OBJ = "cup_holder|cyl_60mm|cyl_cap|bead|cocktail|shaker|source_cup|p5_cups|general_objects|iker_shoe|cup"
_ASSET_RULES = [
    (re.compile(r"(?<![\w.-])assets/multi_obj/(visdex_objects|primitives|object_pc_features)(?![\w])"), r"assets/obj/\1"),
    (re.compile(r"(?<![\w.-])assets/multi_obj/scene_objects(?![\w])"), "assets/env/table"),
    (re.compile(r"(?<![\w.-])assets/multi_obj/curated_table_textures(?![\w])"), "assets/env/curated_table_textures"),
    (re.compile(r"(?<![\w.-])assets/simulation_setting/env_v1(?![\w])"), "assets/env/env_v1"),
    (re.compile(r"(?<![\w.-])assets/simulation_setting/shaker(?![\w])"), "assets/obj/cocktail"),
    (re.compile(r"(?<![\w.-])assets/object_bbox\.json"), "assets/obj/object_bbox.json"),
    (re.compile(r"(?<![\w.-])assets/(%s)(?![\w])" % _OBJ), r"assets/obj/\1"),
]


def _new_assets(s: str) -> str:
    if "learning_ws/drl_ws/assets/" not in s:
        return s
    for rx, rp in _ASSET_RULES:
        s = rx.sub(rp, s)
    return s


def rebase_recorded(path: str) -> Path:
    """다른 호스트·옛 배치의 절대경로를 이 호스트 경로로. /rl_ws/<옛이름>/…, /learning_ws/…, /<새 최상위>/… 모두."""
    s = str(path).replace("file://", "")
    if "/rl_ws/" in s:
        head, _, tail = s.split("/rl_ws/", 1)[1].partition("/")
        return Path(_new_assets(str(RL_WS / _LEGACY_TOP.get(head, "learning_ws/" + head) / tail)))
    for top in ("learning_ws", "r2s", "drl_s2r", "robot_driver", "vision"):
        mark = f"/{top}/"
        if s.startswith("/home/") and mark in s:
            return Path(_new_assets(str(RL_WS / top / s.split(mark, 1)[1])))
    return Path(_new_assets(s))


def ws_path(rel) -> Path:
    """설정에 적힌 홈(~) 기준 경로 → 이 호스트 경로. 옛 최상위 이름(hdgp/, urdf/, robot_control/ …)은 새 배치로."""
    p = Path(str(rel)).expanduser()
    if p.is_absolute():
        return rebase_recorded(str(p))
    head, _, tail = str(p).partition("/")
    if head in _LEGACY_TOP:
        return Path(_new_assets(str(RL_WS / _LEGACY_TOP[head] / tail)))
    return Path(_new_assets(str(RL_WS / p)))


_SKIP = {"__pycache__", ".pytest_cache", ".ruff_cache"}


def _script_dirs() -> list[Path]:
    subdirs = sorted(d for d in SCRIPTS.iterdir() if d.is_dir() and d.name not in _SKIP)
    return [SCRIPTS, *subdirs]


def install() -> None:
    """Idempotently prepend the sibling trees (scripts/ first, like tests/conftest.py)."""
    for path in [*_script_dirs(), ROBOT_CONTROL_SRC, FABRICS_SRC, HDGP_OPENARM]:
        text = str(path)
        if path.is_dir() and text not in sys.path:
            sys.path.insert(0, text)


install()

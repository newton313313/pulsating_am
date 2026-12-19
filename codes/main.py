"""
main.py —— pulsating_am 的場景入口與連續播放（在 codes\\ 裡執行）

    manimgl main.py                 列出所有場景
    manimgl main.py PamDemo -w -m   全部場景連續播放（720p），輸出到 renders\\PamDemo.mp4
"""
import importlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "combkit"))   # 和本專案並排的 projects\combkit

from manimlib import *  # noqa: E402,F403

from scene_list import SCENES, DEMO  # noqa: E402


def play_sequence(scene, classes):
    for k, cls in enumerate(classes):
        cls.construct(scene)
        if k < len(classes) - 1:
            scene.fade_all(run_time=0.8)
            scene.frame.to_default_state()
            scene.wait(0.4)


_loaded = []
for _code, _file, _name in SCENES:
    if not (HERE / _file).exists():
        continue
    _base = getattr(importlib.import_module("scenes." + Path(_file).stem), _name)
    globals()[_name] = type(_name, (_base,), {"__module__": __name__, "__doc__": _base.__doc__})
    if _code in DEMO:
        _loaded.append(_base)

if _loaded:
    PamDemo = type("PamDemo", (_loaded[0],), {
        "__module__": __name__, "__doc__": "全部場景連續播放。",
        "construct": lambda self, seq=tuple(_loaded): play_sequence(self, seq)})

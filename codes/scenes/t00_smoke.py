"""
t00_smoke.py —— 試跑：粒子影片（VideoMobject）、色輪指針、會呼吸的粒子、配音、音效能不能一起用（不是正式場景）
執行（在 combkit\\ 內）：python tools/render_check.py <codes>/scenes/t00_smoke.py T00Smoke --config <codes>/custom_config.yml --tile 480
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "combkit"))   # 和本專案並排的 projects\combkit

from manimlib import *  # noqa: E402,F403

from combkit.draw.scene_base import ChuScene  # noqa: E402
from utils import pam_draw as PD  # noqa: E402
from utils import pam_sound as PS  # noqa: E402
from utils import pam_voice as PV  # noqa: E402


class T00Smoke(ChuScene):
    def construct(self):
        self.show_header("試跑")
        PV.say(self, "一盒會脹縮的粒子：", "$\\rho_0=1.7$")
        vid = PD.video(PD.clip("p06_turb", 54, 58, defects=True), height=5.6).to_edge(LEFT, buff=0.6)
        th = ValueTracker(0.0)
        wheel = PD.phase_wheel(1.1).move_to(RIGHT * 4 + UP * 1.2)
        ptr = PD.wheel_pointer(wheel, th)
        disc = PD.breathing_disc(th, r0=0.8, lam=0.2, center=RIGHT * 4 + DOWN * 1.6)
        self.add(vid, wheel, ptr, disc)
        dur = vid.get_duration()
        PS.beats(self, t0=1.4286 / 4, period=1.4286, n=int(dur / 1.4286))
        self.play(vid.animate_set_time(dur), th.animate.set_value(TAU * dur / 1.4286), run_time=dur, rate_func=linear)
        PV.say(self, "收束：測試完成")
        self.wait(0.5)

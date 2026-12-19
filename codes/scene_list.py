r"""
scene_list.py —— pulsating_am 的場景登記表（main.py、render_all.py 共用）。代號 P01…；計畫與場景卡寫在 ..\notes\plan.md。
"""
SCENES = [
    ("P01", "scenes/p01_breathing.py", "P01BreathingParticles"),
    ("P02", "scenes/p02_two_rules.py", "P02TwoRules"),
    ("P03", "scenes/p03_quadrature.py", "P03Quadrature"),
    ("P04", "scenes/p04_washboard.py", "P04Washboard"),
    ("P05", "scenes/p05_phase_diagram.py", "P05PhaseDiagram"),
    ("P06", "scenes/p06_waves.py", "P06Waves"),
    ("P07", "scenes/p07_hydrodynamics.py", "P07Hydrodynamics"),
    ("P08", "scenes/p08_noisy_hydro.py", "P08NoisyHydro"),
    ("P09", "scenes/p09_solid_fluid.py", "P09SolidOrFluid"),
]
# 連續播放版 PamDemo 只串這幾幕（P09 是 2026-12-19 加拍的獨立一集，不進 PamDemo_v2，免得和已完成的版本、混音的分段對不上）
DEMO = ["P01", "P02", "P03", "P04", "P05", "P06", "P07", "P08"]

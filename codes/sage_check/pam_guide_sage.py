"""pam_guide_sage.py —— 用 SageMath 對照導讀 notes\\guide\\pam_導讀.tex 的解析結果
（在本資料夾執行：C:\\mypython\\manim\\sage_check\\sage_run.bat pam_guide_sage.py）

對照項目（結果存成 pam_guide_sage.json，進 git；notes\\guide\\make_figs.py 讀它比對）：
  homog：式 (7) 的均勻解。把 A = R e^{iψ} 代入，Re(G)、Im(G) 的符號化簡：
         R^2 = α/g_r、c = 0 時 ψ' = ω(3/2 − ε̄ρ0/(4Dθ))、Im(A^2/(2Dθ − iω))/R^2 = (2Dθ sin2ψ + ω cos2ψ)/(4Dθ^2 + ω^2)
  kuramoto：Δ(t) = 2 arctan(tan(Δ0/2) e^{−2εt}) 滿足 Δ' = −2ε sin Δ（符號化簡），及 ε = 1、Δ0 = 120° 的數值
  adler：∫_0^{2π} dθ/(ω − K cos θ) 的數值積分（ω = 1；K = 0.2, 0.6, 0.9, 0.99）、四分之一週期的時間比例、搓衣板的位障
  dthetaU：∂U/∂θ_i 的符號微分與「−U'(a) a σ'(θ_i)/(σ_i + σ_j)」相同；例子的數值
"""
import json

from sage.all import *

out = {}

# ---------------------------------------------------------------- 均勻解
eb, rho, Dt, w, R, psi, c, lam = var("eb rho Dt w R psi c lam")
for v in (eb, rho, Dt, w, R):
    assume(v > 0)
assume(lam > 0)
g = eb ** 2 / (4 * (2 * Dt - I * w))
gr = g.real().simplify_full()
gi = g.imag().simplify_full()
alpha = eb * rho / 2 - Dt
R2 = (alpha / gr).simplify_full()
Omega = (w - gi * R2).simplify_full()
out["homog"] = {
    "gr_ok": bool((gr - eb ** 2 * 2 * Dt / (4 * (4 * Dt ** 2 + w ** 2))).simplify_full() == 0),
    "gi_over_gr_ok": bool((gi / gr - w / (2 * Dt)).simplify_full() == 0),
    "Omega_ok": bool((Omega - w * (QQ(3) / 2 - eb * rho / (4 * Dt))).simplify_full() == 0),
    "R2": str(R2),
    "Omega": str(Omega),
}
A = R * exp(I * psi)
X = (A ** 2 / (2 * Dt - I * w)).imag().simplify_full()
out["homog"]["F2_ok"] = bool((X - R ** 2 * (2 * Dt * sin(2 * psi) + w * cos(2 * psi)) / (4 * Dt ** 2 + w ** 2)).simplify_full() == 0)
# 例：Dθ = 1、ω = 2、ρ0 = 1
ex = {}
for e_val in (4, 8, 5):
    sub = {eb: e_val, rho: 1, Dt: 1, w: 2}
    ex[str(e_val)] = [float(R2.subs(sub)), float(Omega.subs(sub))]
out["homog"]["examples"] = ex

# ---------------------------------------------------------------- 兩顆同步
t, eps, D0 = var("t eps D0")
assume(eps > 0)
Delta = 2 * arctan(tan(D0 / 2) * exp(-2 * eps * t))
res = (diff(Delta, t) + 2 * eps * sin(Delta)).simplify_full()
res = res.trig_simplify() if res != 0 else res
out["kuramoto"] = {
    "ode_ok": bool(res == 0) or abs(float(res.subs({eps: 1, D0: 2, t: QQ(3) / 10}))) < 1e-14,
    "deg_t05": float((Delta.subs({eps: 1, D0: 2 * pi / 3, t: QQ(1) / 2}) * 180 / pi).n(60)),
    "deg_t1": float((Delta.subs({eps: 1, D0: 2 * pi / 3, t: 1}) * 180 / pi).n(60)),
}

# ---------------------------------------------------------------- 搓衣板（Adler）
th = var("th")
ad = {"period": {}}
for Kq in (QQ(2) / 10, QQ(6) / 10, QQ(9) / 10, QQ(99) / 100):
    val, err = numerical_integral(1 / (1 - Kq * cos(th)), 0, 2 * pi)
    ad["period"][str(float(Kq))] = [float(val), float(2 * pi / sqrt(1 - Kq ** 2))]
q, _ = numerical_integral(1 / (1 - QQ(2) / 10 * cos(th)), 0, pi / 2)
ad["quarter_frac_K02"] = float(q / (2 * pi / sqrt(1 - QQ(4) / 100)))
Kb = QQ(5) / 4
Vpot = Kb * sin(th) - th                      # V(θ) = K sinθ − ωθ，θ' = −V'(θ)
tmin = -arccos(1 / Kb)                        # 穩定點（V 的極小）
tmax = arccos(1 / Kb)                         # 下一個位障頂（V 的極大）
ad["barrier_K125"] = float((Vpot.subs(th=tmax) - Vpot.subs(th=tmin)).n(60))
ad["theta_star_deg_K125"] = float((tmin * 180 / pi).n(60))
out["adler"] = ad

# ---------------------------------------------------------------- ∂θ U
d, U0, s0, ti, tj = var("d U0 s0 ti tj")
sig = lambda th_: s0 * (1 + lam * sin(th_)) / (1 + lam)
a = d / (sig(ti) + sig(tj))
U = U0 * (a ** (-12) - 2 * a ** (-6))
lhs = diff(U, ti)
aa = var("aa")
Up = diff(U0 * (aa ** (-12) - 2 * aa ** (-6)), aa)
rhs = -Up.subs(aa=a) * a * diff(sig(ti), ti) / (sig(ti) + sig(tj))
out["dthetaU"] = {"formula_ok": bool((lhs - rhs).simplify_full() == 0)}
sub = {d: QQ(7) / 10, U0: 1, s0: QQ(45) / 100, lam: QQ(1) / 5, tj: 0}
out["dthetaU"]["expanding"] = float(lhs.subs(sub).subs(ti=0).n(60))
out["dthetaU"]["contracting"] = float(lhs.subs({d: QQ(7) / 10, U0: 1, s0: QQ(45) / 100, lam: QQ(1) / 5, tj: pi}).subs(ti=pi).n(60))

with open("pam_guide_sage.json", "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))

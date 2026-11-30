# -*- coding: utf-8 -*-
"""18_apc.py — Age-period-cohort 分析 (Global + 5 SDI quintiles), Deaths。

数据: 聚合级官方年龄别下载 (eb342066)。矩阵: 17 个 5 岁年龄组
(10-14 … 90-94, 丢开放组 95+) × 6 个 5 年期 (1994-1998 … 2019-2023);
队列 = 期中点 − 龄中点, 共 22 个 5 年出生队列。
人年 = Σ 年人口 (人口 = Number/Rate × 1e5); 死亡 = Σ 年死亡数。

模型 (Poisson GLM, offset=log 人年), 全部为可估函数:
  M1 (drift):  log λ = age_a + δ·t̃ + PD(p) + CD(c)
               PD/CD 为去均值去线性的 deviations (基由投影构造)
               net drift = 100·(exp(δ/5)−1) [δ 为每期=5年的斜率, 换算成年化]
  local drift_a: M1 的可估函数 — 固定年龄 a, 拟合 log rate 沿期间的
               OLS 斜率 = δ + Σ_p s_p·CD(c(a,p)) (该龄队列窗口的局部斜率),
               线性组合 + delta method 给 CI; 年化同 net drift
  period RR_p = exp(PD_p − PD_ref), cohort RR_c = exp(CD_c − CD_ref)
               (ref = 中位期间/中位队列; 去趋势 deviations, 文中注明)
  age curve   = exp(α_a) at t̃=0, deviations=0 (每 10 万人年率)
内验: M1 的 net drift ≈ M2 local drifts 的死亡数加权平均。

输出: output/tables/apc_netdrift.csv (Global+5 SDI)
      output/tables/apc_global_detail.csv (local drift / period RR / cohort RR / age curve)
      output/tables/apc_check_log.txt
"""
import os

import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "output", "tables")
SRC = os.path.join(ROOT, "date", "IHME-GBD_2023_DATA-eb342066-1补充下载.csv")

AGES = [f"{a}-{a+4} years" for a in range(10, 95, 5)]  # 17 组, 丢 95+
AGE_MID = np.arange(12.5, 95, 5)
PERIODS = [(1994, 1998), (1999, 2003), (2004, 2008),
           (2009, 2013), (2014, 2018), (2019, 2023)]
PER_MID = np.array([(a + b) / 2 for a, b in PERIODS])
LOCS = ["Global", "High SDI", "High-middle SDI", "Middle SDI",
        "Low-middle SDI", "Low SDI"]

log = []


def detrend_basis(k):
    """k 水平因子的去均值去线性 deviations 基 (k×(k-2))。"""
    idx = np.arange(k, dtype=float)
    X = np.column_stack([np.ones(k), idx])
    P = np.eye(k) - X @ np.linalg.solve(X.T @ X, X.T)  # 投影到 [1,t] 正交补
    q, r = np.linalg.qr(P)
    keep = np.abs(np.diag(r)) > 1e-10
    B = q[:, keep]
    assert B.shape[1] == k - 2
    return B


def build_matrix(df, loc):
    """返回 D[a,p], N[a,p] (17×6)。"""
    sub = df[df.location_name == loc]
    piv_n = sub[sub.metric_name == "Number"].pivot_table(
        index="age_name", columns="year", values="val")
    piv_r = sub[sub.metric_name == "Rate"].pivot_table(
        index="age_name", columns="year", values="val")
    pop = piv_n / piv_r * 1e5
    D = np.zeros((len(AGES), len(PERIODS)))
    N = np.zeros_like(D)
    for j, (y1, y2) in enumerate(PERIODS):
        yrs = list(range(y1, y2 + 1))
        D[:, j] = piv_n.loc[AGES, yrs].sum(axis=1)
        N[:, j] = pop.loc[AGES, yrs].sum(axis=1)
    return D, N


def fit_apc(D, N):
    """返回 dict: net drift, local drifts, period RR, cohort RR, age curve (均含CI)。"""
    A, P = D.shape
    aa, pp = np.meshgrid(np.arange(A), np.arange(P), indexing="ij")
    aa, pp = aa.ravel(), pp.ravel()
    cc = pp - aa + (A - 1)          # 队列指数 0..A+P-2
    C = A + P - 1
    y = D.ravel()
    off = np.log(N.ravel())
    t = pp - pp.mean()              # 期间中心化 (单位: 1 期 = 5 年)

    Xage = np.zeros((len(y), A))
    Xage[np.arange(len(y)), aa] = 1.0
    Bp = detrend_basis(P)
    Bc = detrend_basis(C)
    Xpd = Bp[pp, :]
    Xcd = Bc[cc, :]

    # ---- M1: 共同 drift ----
    X1 = np.column_stack([Xage, t, Xpd, Xcd])
    m1 = sm.GLM(y, X1, family=sm.families.Poisson(), offset=off).fit()
    i_d = A
    delta, se = m1.params[i_d], m1.bse[i_d]
    nd = lambda b: 100 * (np.exp(b / 5) - 1)
    net = (nd(delta), nd(delta - 1.96 * se), nd(delta + 1.96 * se))

    cov1 = m1.cov_params()
    # period RR vs 中位期间 (PD_p - PD_ref)
    ref_p = P // 2
    pr = []
    for p in range(P):
        w = np.zeros(X1.shape[1])
        w[A + 1: A + 1 + Bp.shape[1]] = Bp[p] - Bp[ref_p]
        est = w @ m1.params
        v = np.sqrt(w @ cov1 @ w)
        pr.append((np.exp(est), np.exp(est - 1.96 * v), np.exp(est + 1.96 * v)))
    # cohort RR vs 中位队列
    ref_c = C // 2
    cr = []
    i0 = A + 1 + Bp.shape[1]
    for c in range(C):
        w = np.zeros(X1.shape[1])
        w[i0: i0 + Bc.shape[1]] = Bc[c] - Bc[ref_c]
        est = w @ m1.params
        v = np.sqrt(w @ cov1 @ w)
        cr.append((np.exp(est), np.exp(est - 1.96 * v), np.exp(est + 1.96 * v)))
    # age curve: exp(α_a) at t=0, deviations=0 (率 per 1e5 人年)
    ac = []
    for a in range(A):
        w = np.zeros(X1.shape[1])
        w[a] = 1.0
        est = w @ m1.params
        v = np.sqrt(w @ cov1 @ w)
        ac.append((1e5 * np.exp(est), 1e5 * np.exp(est - 1.96 * v),
                   1e5 * np.exp(est + 1.96 * v)))

    # ---- local drifts: M1 可估函数 (固定龄沿期间的拟合斜率) ----
    tp = np.arange(P, dtype=float)
    s_p = (tp - tp.mean()) / np.sum((tp - tp.mean()) ** 2)  # OLS 斜率算子
    ld = []
    for a in range(A):
        w = np.zeros(X1.shape[1])
        w[i_d] = 1.0  # δ 项 (Σ_p s_p·t_p = 1)
        for p in range(P):
            c = p - a + (A - 1)
            w[i0: i0 + Bc.shape[1]] += s_p[p] * Bc[c]
            # Bp 去趋势 ⇒ Σ_p s_p·Bp[p]=0, 无需加
        b = w @ m1.params
        s = np.sqrt(w @ cov1 @ w)
        ld.append((nd(b), nd(b - 1.96 * s), nd(b + 1.96 * s)))

    # 内验: 死亡加权平均 local drift ≈ net drift
    wts = D.sum(axis=1) / D.sum()
    avg_ld = float(np.sum(wts * np.array([x[0] for x in ld])))
    return {"net": net, "local": ld, "period_rr": pr, "cohort_rr": cr,
            "age_curve": ac, "avg_local": avg_ld,
            "dev_m1": m1.deviance,
            "ref_p": ref_p, "ref_c": ref_c}


def main():
    df = pd.read_csv(SRC, encoding="utf-8-sig")
    assert list(df["cause_name"].unique()) == [
        "Liver cancer due to hepatitis B"]

    rows_net = []
    detail = []
    for loc in LOCS:
        D, N = build_matrix(df, loc)
        assert not np.isnan(D).any() and (N > 0).all(), loc
        r = fit_apc(D, N)
        rows_net.append({
            "location": loc,
            "net_drift": r["net"][0], "net_lo": r["net"][1],
            "net_hi": r["net"][2], "avg_local_drift": r["avg_local"],
            "deviance_m1": r["dev_m1"],
        })
        log.append(f"{loc}: net drift {r['net'][0]:.2f} "
                   f"({r['net'][1]:.2f} to {r['net'][2]:.2f}); "
                   f"加权 local drift 均值 {r['avg_local']:.2f} (内验)")
        if loc == "Global":
            for a, (v, lo, hi) in enumerate(r["local"]):
                detail.append({"component": "local_drift", "index": AGES[a],
                               "x": AGE_MID[a], "est": v, "lo": lo, "hi": hi})
            for p, (v, lo, hi) in enumerate(r["period_rr"]):
                lab = f"{PERIODS[p][0]}-{PERIODS[p][1]}"
                detail.append({"component": "period_rr", "index": lab,
                               "x": PER_MID[p], "est": v, "lo": lo, "hi": hi})
            cohort_mid = [PER_MID[0] - AGE_MID[-1] + 5 * k
                          for k in range(len(r["cohort_rr"]))]
            for c, (v, lo, hi) in enumerate(r["cohort_rr"]):
                detail.append({"component": "cohort_rr",
                               "index": f"c{cohort_mid[c]:.0f}",
                               "x": cohort_mid[c], "est": v, "lo": lo,
                               "hi": hi})
            for a, (v, lo, hi) in enumerate(r["age_curve"]):
                detail.append({"component": "age_curve", "index": AGES[a],
                               "x": AGE_MID[a], "est": v, "lo": lo, "hi": hi})
            log.append(f"Global 参考期间: {PERIODS[r['ref_p']]}, "
                       f"参考队列中点: {cohort_mid[r['ref_c']]:.0f}")

    pd.DataFrame(rows_net).to_csv(os.path.join(OUT, "apc_netdrift.csv"),
                                  index=False, encoding="utf-8-sig")
    pd.DataFrame(detail).to_csv(os.path.join(OUT, "apc_global_detail.csv"),
                                index=False, encoding="utf-8-sig")
    with open(os.path.join(OUT, "apc_check_log.txt"), "w",
              encoding="utf-8") as f:
        f.write("\n".join(log) + "\n")
    print("\n".join(log))
    print("OK")


if __name__ == "__main__":
    main()

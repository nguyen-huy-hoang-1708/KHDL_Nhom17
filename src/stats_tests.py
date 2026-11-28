"""
BƯỚC 3b - KIỂM ĐỊNH GIẢ THUYẾT THỐNG KÊ (mức ý nghĩa α = 0.05)
PM2.5 lệch phải và không chuẩn -> ưu tiên kiểm định PHI THAM SỐ, báo cáo kèm kiểm định tham số để đối chiếu.
  H1. PM2.5 có khác nhau giữa 4 mùa?             ANOVA một nhân tố  |  Kruskal–Wallis + hậu kiểm Mann–Whitney (Bonferroni)
  H2. Cuối tuần có ít bụi hơn ngày thường?        Welch t-test       |  Mann–Whitney U (một phía)
  H3. Ngày có mưa (≥ 1 mm) có ít bụi hơn?          Welch t-test       |  Mann–Whitney U (một phía)
  H4. Gió mạnh làm PM2.5 ngày hôm sau giảm?        Tương quan Spearman + kiểm định ý nghĩa
  H5. Tỉ lệ ngày vượt QCVN phụ thuộc mùa?          Chi-bình phương độc lập
"""
import json
from itertools import combinations
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
ALPHA = 0.05
SEASONS = ["Xuân", "Hè", "Thu", "Đông"]


def verdict(p, alpha=ALPHA):
    return "Bác bỏ H0" if p < alpha else "Chưa đủ cơ sở bác bỏ H0"


def cliffs_delta(a, b):
    """Độ lớn hiệu ứng phi tham số: |δ| < .147 rất nhỏ, < .33 nhỏ, < .474 vừa, còn lại lớn."""
    a, b = np.asarray(a), np.asarray(b)
    gt = (a[:, None] > b[None, :]).mean()
    lt = (a[:, None] < b[None, :]).mean()
    return gt - lt


def size_label(d):
    d = abs(d)
    return "rất nhỏ" if d < .147 else "nhỏ" if d < .33 else "vừa" if d < .474 else "lớn"


def main():
    d = pd.read_csv(ROOT / "data/processed/daily_features.csv", parse_dates=["date"], index_col="date")
    pm = d["pm2_5"]
    out, rows = [], []

    # Kiểm tra giả định
    sh = stats.shapiro(pm.sample(500, random_state=0))
    out.append(f"Kiểm tra phân phối chuẩn (Shapiro–Wilk, n=500): W={sh.statistic:.3f}, p={sh.pvalue:.2e} "
               f"-> {'không' if sh.pvalue < ALPHA else ''} chuẩn, skewness = {pm.skew():.2f}")
    groups = [pm[d.season == s] for s in SEASONS]
    lev = stats.levene(*groups)
    out.append(f"Đồng nhất phương sai giữa các mùa (Levene): p={lev.pvalue:.2e}")

    # H1 – mùa
    an = stats.f_oneway(*groups)
    kw = stats.kruskal(*groups)
    eps2 = (kw.statistic - len(groups) + 1) / (len(pm) - len(groups))  # epsilon² cho Kruskal–Wallis
    rows.append({"id": "H1", "question": "PM2.5 khác nhau giữa các mùa?",
                 "test": "Kruskal–Wallis", "stat": round(kw.statistic, 2), "p": float(kw.pvalue),
                 "effect": f"ε² = {eps2:.3f}", "result": verdict(kw.pvalue)})
    out.append(f"H1: ANOVA F={an.statistic:.2f}, p={an.pvalue:.2e} | Kruskal–Wallis H={kw.statistic:.2f}, "
               f"p={kw.pvalue:.2e}, ε²={eps2:.3f} -> {verdict(kw.pvalue)}")
    pairs = list(combinations(SEASONS, 2))
    post = []
    for a, b in pairs:
        u = stats.mannwhitneyu(pm[d.season == a], pm[d.season == b])
        p_adj = min(u.pvalue * len(pairs), 1)
        post.append({"Cặp": f"{a} – {b}", "Trung vị": f"{pm[d.season == a].median():.1f} vs {pm[d.season == b].median():.1f}",
                     "p (Bonferroni)": p_adj, "Kết luận": "khác biệt" if p_adj < ALPHA else "không khác biệt"})
    out.append("Hậu kiểm từng cặp mùa (Mann–Whitney, hiệu chỉnh Bonferroni):\n" +
               pd.DataFrame(post).to_string(index=False, formatters={"p (Bonferroni)": "{:.2e}".format}))

    # H2 – cuối tuần
    we, wd = pm[d.is_weekend == 1], pm[d.is_weekend == 0]
    t = stats.ttest_ind(we, wd, equal_var=False, alternative="less")
    u = stats.mannwhitneyu(we, wd, alternative="less")
    cd = cliffs_delta(we, wd)
    rows.append({"id": "H2", "question": "Cuối tuần ít bụi hơn ngày thường?", "test": "Mann–Whitney U (1 phía)",
                 "stat": float(u.statistic), "p": float(u.pvalue), "effect": f"δ = {cd:.3f} ({size_label(cd)})",
                 "result": verdict(u.pvalue)})
    out.append(f"H2: TB cuối tuần {we.mean():.1f} vs ngày thường {wd.mean():.1f} | Welch t p={t.pvalue:.3f} | "
               f"Mann–Whitney p={u.pvalue:.3f}, Cliff's δ={cd:.3f} -> {verdict(u.pvalue)}")

    # H3 – mưa
    rain, dry = pm[d.precipitation >= 1], pm[d.precipitation < 1]
    t = stats.ttest_ind(rain, dry, equal_var=False, alternative="less")
    u = stats.mannwhitneyu(rain, dry, alternative="less")
    cd = cliffs_delta(rain, dry)
    rows.append({"id": "H3", "question": "Ngày mưa (≥1 mm) ít bụi hơn?", "test": "Mann–Whitney U (1 phía)",
                 "stat": float(u.statistic), "p": float(u.pvalue), "effect": f"δ = {cd:.3f} ({size_label(cd)})",
                 "result": verdict(u.pvalue)})
    out.append(f"H3: TB ngày mưa {rain.mean():.1f} (n={len(rain)}) vs không mưa {dry.mean():.1f} (n={len(dry)}) | "
               f"Welch t p={t.pvalue:.2e} | Mann–Whitney p={u.pvalue:.2e}, δ={cd:.3f} -> {verdict(u.pvalue)}")

    # H4 – gió hôm nay vs PM2.5 ngày mai
    rho = stats.spearmanr(d.wind_speed, d.target_pm25_next, alternative="less")
    rows.append({"id": "H4", "question": "Gió mạnh hôm nay → ngày mai ít bụi?", "test": "Spearman (1 phía)",
                 "stat": round(rho.statistic, 3), "p": float(rho.pvalue), "effect": f"ρ = {rho.statistic:.3f}",
                 "result": verdict(rho.pvalue)})
    out.append(f"H4: Spearman ρ(gió hôm nay, PM2.5 ngày mai) = {rho.statistic:.3f}, p={rho.pvalue:.2e} -> {verdict(rho.pvalue)}")

    # H5 – chi-square
    ct = pd.crosstab(d.season, d.pm2_5 > 50).reindex(SEASONS)
    chi = stats.chi2_contingency(ct)
    v = np.sqrt(chi.statistic / (ct.values.sum() * (min(ct.shape) - 1)))
    rows.append({"id": "H5", "question": "Tỉ lệ ngày vượt QCVN phụ thuộc mùa?", "test": "Chi-bình phương",
                 "stat": round(chi.statistic, 2), "p": float(chi.pvalue), "effect": f"Cramér V = {v:.3f}",
                 "result": verdict(chi.pvalue)})
    out.append(f"H5: bảng chéo mùa × vượt QCVN:\n{ct.to_string()}\nχ²={chi.statistic:.2f}, dof={chi.dof}, "
               f"p={chi.pvalue:.2e}, Cramér V={v:.3f} -> {verdict(chi.pvalue)}")

    # Biểu đồ
    fig, ax = plt.subplots(1, 3, figsize=(14, 4))
    sns.violinplot(data=d, x="season", y="pm2_5", order=SEASONS, ax=ax[0], hue="season", palette="coolwarm",
                   legend=False, inner="quartile")
    ax[0].set(title=f"H1 – Theo mùa (Kruskal p={kw.pvalue:.1e})", xlabel="", ylabel="PM2.5")
    sns.boxplot(x=d.is_weekend.map({0: "Ngày thường", 1: "Cuối tuần"}), y=pm, ax=ax[1], hue=d.is_weekend, legend=False)
    ax[1].set(title=f"H2 – Cuối tuần (p={rows[1]['p']:.2f})", xlabel="", ylabel="")
    sns.boxplot(x=np.where(d.precipitation >= 1, "Có mưa", "Không mưa"), y=pm, ax=ax[2], hue=d.precipitation >= 1, legend=False)
    ax[2].set(title=f"H3 – Mưa (p={rows[2]['p']:.1e})", xlabel="", ylabel="")
    plt.tight_layout(); plt.savefig(ROOT / "figures/13_hypothesis_tests.png", dpi=120); plt.close()

    text = "\n\n".join(out)
    (ROOT / "report/stats_tests.txt").write_text(text, encoding="utf-8")
    json.dump({"tests": rows, "posthoc": post,
               "groups": {"weekend": [round(we.mean(), 1), round(wd.mean(), 1)],
                          "rain": [round(rain.mean(), 1), round(dry.mean(), 1)]}},
              open(ROOT / "report/stats_tests.json", "w"), ensure_ascii=False, indent=2)
    print(text)


if __name__ == "__main__":
    main()

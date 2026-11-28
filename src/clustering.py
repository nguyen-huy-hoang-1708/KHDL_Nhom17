"""
BƯỚC 3c - HỌC KHÔNG GIÁM SÁT: PHÂN CỤM "KIỂU THỜI TIẾT" BẰNG K-MEANS + PCA
Chỉ dùng biến KHÍ TƯỢNG (không dùng PM2.5) để phân cụm, sau đó mới xem PM2.5 khác nhau thế nào giữa các cụm
-> trả lời: "kiểu thời tiết nào gây ô nhiễm nặng nhất?"
  1. Chuẩn hoá (StandardScaler)
  2. Chọn k bằng Elbow (inertia) + Silhouette, k = 2..8
  3. K-Means (n_init=20)
  4. PCA 2 chiều để trực quan + xem các thành phần chính
  5. Mô tả & đặt tên từng cụm, so sánh PM2.5 (Kruskal–Wallis)
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
SEED = 42
FEATURES = ["temp", "humidity", "precipitation", "pressure", "cloud_cover", "wind_speed", "wind_u", "wind_v", "blh", "temp_range"]
VI = {"temp": "Nhiệt độ", "humidity": "Độ ẩm", "precipitation": "Mưa", "pressure": "Áp suất", "cloud_cover": "Mây",
      "wind_speed": "Tốc độ gió", "wind_u": "Gió Đông–Tây", "wind_v": "Gió Bắc–Nam", "blh": "Lớp biên", "temp_range": "Biên độ nhiệt"}


def name_cluster(z: pd.Series) -> str:
    """Đặt tên dựa trên đặc điểm nổi bật của tâm cụm (z-score).
    Lưu ý: wind_v > 0 là gió thổi TỪ phía Nam lên, wind_v < 0 là gió từ phía Bắc xuống."""
    if z.wind_v < -0.6 and z.temp < -0.3:
        return "Gió mùa Đông Bắc"
    if z.wind_v > 0.5:
        return "Gió Nam, ấm"
    if z.precipitation > 0.4 and z.temp > 0.3:
        return "Nóng ẩm, mưa nhiều"
    if z.temp < -0.3 and z.humidity < -0.3:
        return "Hanh khô, lặng gió" if z.wind_speed < 0 else "Lạnh khô"
    if z.precipitation > 0.8:
        return "Mưa nhiều"
    if z.wind_speed < -0.4 and z.blh < -0.3:
        return "Lặng gió, lớp biên thấp"
    return "Ôn hoà"


def main():
    d = pd.read_csv(ROOT / "data/processed/daily_features.csv", parse_dates=["date"], index_col="date")
    X = StandardScaler().fit_transform(d[FEATURES])
    out = []

    # Chọn k
    ks, inertia, sil = range(2, 9), [], []
    for k in ks:
        km = KMeans(k, n_init=20, random_state=SEED).fit(X)
        inertia.append(km.inertia_)
        sil.append(silhouette_score(X, km.labels_))
    sel = pd.DataFrame({"k": ks, "inertia": inertia, "silhouette": sil})
    out.append("Chọn số cụm:\n" + sel.round(3).to_string(index=False))
    # ưu tiên k trong khoảng 3–6 (dễ diễn giải) có silhouette cao nhất
    K = int(sel[sel.k.between(3, 6)].sort_values("silhouette").iloc[-1].k)
    out.append(f"-> chọn k = {K}")

    km = KMeans(K, n_init=20, random_state=SEED).fit(X)
    d["cluster"] = km.labels_
    centers = pd.DataFrame(km.cluster_centers_, columns=FEATURES)
    names = {i: name_cluster(centers.loc[i]) for i in range(K)}
    # tránh trùng tên
    seen = {}
    for i, n in names.items():
        seen[n] = seen.get(n, 0) + 1
        if seen[n] > 1:
            names[i] = f"{n} ({seen[n]})"

    pca = PCA(2, random_state=SEED).fit(X)
    P = pca.transform(X)
    d["pc1"], d["pc2"] = P[:, 0], P[:, 1]
    load = pd.DataFrame(pca.components_.T, index=[VI[f] for f in FEATURES], columns=["PC1", "PC2"])
    out.append(f"PCA: PC1 giải thích {pca.explained_variance_ratio_[0]:.1%}, PC2 {pca.explained_variance_ratio_[1]:.1%} "
               f"phương sai\nHệ số tải (loadings):\n{load.round(2).to_string()}")

    prof = d.groupby("cluster").agg(
        n=("pm2_5", "size"), pm25=("pm2_5", "mean"), pm25_median=("pm2_5", "median"),
        exceed=("pm2_5", lambda s: (s > 50).mean() * 100), temp=("temp", "mean"), humidity=("humidity", "mean"),
        rain=("precipitation", "mean"), wind=("wind_speed", "mean"), blh=("blh", "mean"))
    prof["name"] = prof.index.map(names)
    prof["months"] = [", ".join(f"T{m}" for m in d[d.cluster == c].month.value_counts().index[:3]) for c in prof.index]
    prof = prof.sort_values("pm25", ascending=False)
    out.append("Hồ sơ các cụm (sắp theo PM2.5 giảm dần):\n" + prof.round(1).to_string())
    kw = stats.kruskal(*[d[d.cluster == c].pm2_5 for c in range(K)])
    out.append(f"Kruskal–Wallis PM2.5 giữa các cụm: H={kw.statistic:.1f}, p={kw.pvalue:.2e}")

    # Biểu đồ
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    ax[0].plot(sel.k, sel.inertia, "o-"); ax[0].set(title="Elbow", xlabel="k", ylabel="Inertia")
    ax[1].plot(sel.k, sel.silhouette, "o-", color="#e67e22"); ax[1].axvline(K, ls="--", color="grey")
    ax[1].set(title="Silhouette", xlabel="k")
    plt.tight_layout(); plt.savefig(ROOT / "figures/14_cluster_selection.png", dpi=120); plt.close()

    order = list(prof.index)
    pal = dict(zip(order, sns.color_palette("Set2", K)))
    fig, ax = plt.subplots(1, 2, figsize=(14, 5))
    for c in order:
        s = d[d.cluster == c]
        ax[0].scatter(s.pc1, s.pc2, s=8, alpha=.6, color=pal[c], label=names[c])
    ax[0].set(title="Các kiểu thời tiết trên mặt phẳng PCA", xlabel=f"PC1 ({pca.explained_variance_ratio_[0]:.0%})",
              ylabel=f"PC2 ({pca.explained_variance_ratio_[1]:.0%})")
    ax[0].legend(fontsize=8, markerscale=2)
    sns.boxplot(data=d, x=d.cluster.map(names), y="pm2_5", order=[names[c] for c in order], ax=ax[1],
                hue=d.cluster.map(names), palette={names[c]: pal[c] for c in order}, legend=False)
    ax[1].axhline(50, ls="--", color="k", lw=1)
    ax[1].set(title="PM2.5 theo kiểu thời tiết", xlabel="", ylabel="PM2.5 (µg/m³)")
    ax[1].tick_params(axis="x", rotation=20, labelsize=8)
    plt.tight_layout(); plt.savefig(ROOT / "figures/15_clusters_pca.png", dpi=120); plt.close()

    zc = centers.rename(columns=VI).rename(index=names).loc[[names[c] for c in order]]
    fig, ax = plt.subplots(figsize=(10, 3 + K * .3))
    sns.heatmap(zc, annot=True, fmt=".1f", cmap="RdBu_r", center=0, ax=ax)
    ax.set(title="Tâm cụm (z-score): đỏ = cao hơn trung bình, xanh = thấp hơn", ylabel="")
    plt.tight_layout(); plt.savefig(ROOT / "figures/16_cluster_centers.png", dpi=120); plt.close()

    d[["cluster", "pc1", "pc2"]].assign(cluster_name=d.cluster.map(names)).to_csv(
        ROOT / "data/processed/clusters.csv", index_label="date")
    json.dump({"k": K, "selection": sel.round(4).to_dict("records"),
               "explained": [round(float(v), 4) for v in pca.explained_variance_ratio_],
               "profiles": prof.reset_index().round(2).to_dict("records"),
               "centers": {names[c]: {VI[f]: round(float(centers.loc[c, f]), 2) for f in FEATURES} for c in order},
               "kruskal_p": float(kw.pvalue)},
              open(ROOT / "report/clustering.json", "w"), ensure_ascii=False, indent=2)
    text = "\n\n".join(out)
    (ROOT / "report/clustering.txt").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()

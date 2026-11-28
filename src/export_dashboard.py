"""
Xuất toàn bộ dữ liệu cho Web Dashboard -> dashboard/data.js
Chạy lại script này để cập nhật dự báo mới nhất (không cần build lại giao diện).
"""
import json
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

import live

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dashboard" / "data.js"
LIMIT = 50
NAMES = {"pm10": "PM10", "co": "CO", "no2": "NO₂", "so2": "SO₂", "o3": "O₃", "temp": "Nhiệt độ",
         "humidity": "Độ ẩm", "precipitation": "Lượng mưa", "pressure": "Áp suất", "cloud_cover": "Mây",
         "wind_speed": "Tốc độ gió", "blh": "Lớp biên"}
FEAT_VI = {"pm2_5_max": "PM2.5 max hôm nay", "pm2_5": "PM2.5 hôm nay", "pm2_5_diff1": "Δ PM2.5 vs hôm qua",
           "wind_v": "Gió Bắc–Nam", "wind_speed": "Tốc độ gió", "month_sin": "Mùa (sin tháng)",
           "wind_u": "Gió Đông–Tây", "cloud_cover": "Mây", "pm2_5_roll3": "PM2.5 TB 3 ngày",
           "pressure": "Áp suất", "month": "Tháng", "pm10": "PM10", "dew_point": "Điểm sương", "so2": "SO₂",
           "temp_range": "Biên độ nhiệt", "temp": "Nhiệt độ", "humidity": "Độ ẩm", "precipitation": "Mưa",
           "blh": "Lớp biên", "blh_min": "Lớp biên min", "co": "CO", "no2": "NO₂", "o3": "O₃",
           "pm2_5_lag1": "PM2.5 hôm qua", "pm2_5_roll7": "PM2.5 TB 7 ngày", "rain_3d": "Mưa 3 ngày"}


def feat_vi(k):
    if k.endswith("_next"):
        return f"{FEAT_VI.get(k[:-5], k[:-5])} ngày mai"
    return FEAT_VI.get(k, k)


def r(x, n=1):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), n)


def main():
    d = pd.read_csv(ROOT / "data/processed/daily_features.csv", parse_dates=["date"], index_col="date")
    h = pd.read_csv(ROOT / "data/processed/hourly_clean.csv", parse_dates=["time"], index_col="time")
    summ = json.load(open(ROOT / "report/results_summary.json", encoding="utf-8"))
    reg, clf = joblib.load(ROOT / "models/regressor.joblib"), joblib.load(ROOT / "models/classifier.joblib")
    reg_tab = pd.read_csv(ROOT / "report/results_regression.csv")
    clf_tab = pd.read_csv(ROOT / "report/results_classification.csv")

    roll = d.pm2_5.rolling(30, min_periods=1).mean()
    series = [{"d": i.strftime("%Y-%m-%d"), "pm": r(v), "ma": r(m), "wind": r(w), "temp": r(t)}
              for i, v, m, w, t in zip(d.index, d.pm2_5, roll, d.wind_speed, d.temp)]

    monthly = [{"m": f"T{m}", "pm": r(v), "exceed": r((d[d.month == m].pm2_5 > LIMIT).mean() * 100)}
               for m, v in d.groupby("month").pm2_5.mean().items()]
    dry = h.index.month.isin([11, 12, 1, 2])
    hourly = [{"h": f"{k}h", "dry": r(a), "other": r(b)} for k, a, b in
              zip(range(24), h[dry].groupby(h[dry].index.hour).pm2_5.mean(),
                  h[~dry].groupby(h[~dry].index.hour).pm2_5.mean())]
    seasons = [{"s": s, "pm": r(d[d.season == s].pm2_5.mean()), "exceed": r((d[d.season == s].pm2_5 > LIMIT).mean() * 100)}
               for s in ["Xuân", "Hè", "Thu", "Đông"]]
    corr = d[["pm2_5", *NAMES]].corr("spearman")["pm2_5"].drop("pm2_5").sort_values()
    correlation = [{"k": NAMES[k], "v": r(v, 2)} for k, v in corr.items()]

    test = d[d.index >= summ["split_date"]]
    pred = reg["model"].predict(test[reg["features"]])
    prob = clf["model"].predict_proba(test[clf["features"]])[:, 1]
    test_series = [{"d": i.strftime("%Y-%m-%d"), "actual": r(a), "pred": r(p), "prob": r(q, 3),
                    "y": int(y)} for i, a, p, q, y in
                   zip(test.index, test.target_pm25_next, pred, prob, test.target_polluted_next)]
    importance = [{"k": feat_vi(k), "v": r(v, 2)} for k, v in summ["top_features"].items()][:10]

    forecast = None
    try:
        recent = live.fetch_recent_daily()
        f = live.predict_tomorrow(recent, reg, clf)
        lvl, color, advice = live.vn_aqi_level(f["pm25_pred"])
        t = f["today"]
        forecast = {"base": str(f["base_date"]), "target": str(f["target_date"]), "pm": r(f["pm25_pred"]),
                    "prob": r(f["prob_polluted"], 3), "level": lvl, "color": color, "advice": advice,
                    "today": {k: r(t[k]) for k in ["pm2_5", "temp", "humidity", "wind_speed", "precipitation", "blh"]},
                    "tomorrowWeather": {k: r(v) for k, v in f["tomorrow_weather"].items()},
                    "recent": [{"d": i.strftime("%Y-%m-%d"), "pm": r(v)} for i, v in f["history"].items()]}
        print(f"Dự báo {forecast['target']}: {forecast['pm']} µg/m³ ({lvl})")
    except Exception as e:
        print("Không lấy được dữ liệu thời gian thực:", e)

    # Kiểm định giả thuyết, phân cụm, so sánh kịch bản
    st = json.load(open(ROOT / "report/stats_tests.json", encoding="utf-8"))
    cl = json.load(open(ROOT / "report/clustering.json", encoding="utf-8"))
    cpts = pd.read_csv(ROOT / "data/processed/clusters.csv", parse_dates=["date"]).merge(
        d[["pm2_5"]], left_on="date", right_index=True)
    names = {p["cluster"]: p["name"] for p in cl["profiles"]}
    clusters = {
        "k": cl["k"], "explained": cl["explained"], "kruskalP": cl["kruskal_p"],
        "selection": cl["selection"],
        "profiles": [{"id": p["cluster"], "name": p["name"], "n": p["n"], "pm": r(p["pm25"]), "exceed": r(p["exceed"]),
                      "temp": r(p["temp"]), "humidity": r(p["humidity"], 0), "rain": r(p["rain"]), "wind": r(p["wind"]),
                      "blh": r(p["blh"], 0), "months": p["months"]} for p in cl["profiles"]],
        "points": [{"x": r(x, 2), "y": r(y, 2), "c": int(c), "pm": r(v), "d": t.strftime("%Y-%m-%d")}
                   for x, y, c, v, t in zip(cpts.pc1, cpts.pc2, cpts.cluster, cpts.pm2_5, cpts.date)],
    }
    scen = pd.read_csv(ROOT / "report/results_scenarios.csv").replace({np.nan: None}).to_dict("records")
    reg_a = pd.read_csv(ROOT / "report/results_regression_A.csv")

    worst = d.pm2_5.idxmax()
    best_reg = reg_tab[reg_tab["Mô hình"] == summ["best_regressor"]].iloc[0]
    base_mae = reg_tab.iloc[0]["MAE"]
    data = {
        "generated": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "range": [d.index.min().strftime("%Y-%m-%d"), d.index.max().strftime("%Y-%m-%d")],
        "kpi": {"mean": r(d.pm2_5.mean()), "who": r(d.pm2_5.mean() / 15), "exceed": r((d.pm2_5 > LIMIT).mean() * 100),
                "worstDate": worst.strftime("%Y-%m-%d"), "worstVal": r(d.pm2_5.max()), "days": len(d),
                "hours": len(h), "mae": r(best_reg["MAE"], 2), "maeGain": r((1 - best_reg["MAE"] / base_mae) * 100),
                "r2": r(best_reg["R2"], 2)},
        "series": series, "monthly": monthly, "hourly": hourly, "seasons": seasons, "correlation": correlation,
        "regression": reg_tab.to_dict("records"), "classification": clf_tab.replace({np.nan: None}).to_dict("records"),
        "bestReg": summ["best_regressor"], "bestClf": summ["best_classifier"], "split": summ["split_date"],
        "nTrain": summ["n_train"], "nTest": summ["n_test"],
        "test": test_series, "importance": importance, "forecast": forecast,
        "tests": st["tests"], "posthoc": st["posthoc"], "clusters": clusters, "scenarios": scen,
        "scenarioGain": {"maeA": r(reg_a.iloc[1:].MAE.min(), 2), "maeB": r(best_reg["MAE"], 2),
                         "r2A": r(reg_a.iloc[1:].R2.max(), 2), "r2B": r(best_reg["R2"], 2)},
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("window.PM25_DATA = " + json.dumps(data, ensure_ascii=False) + ";\n", encoding="utf-8")
    print(f"Đã ghi {OUT.relative_to(ROOT)} ({OUT.stat().st_size/1024:.0f} KB)")


if __name__ == "__main__":
    main()

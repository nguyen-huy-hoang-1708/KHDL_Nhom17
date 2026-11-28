#!/usr/bin/env bash
# Chạy toàn bộ pipeline: thu thập -> tiền xử lý -> EDA -> mô hình
set -e
cd "$(dirname "$0")"
python src/collect_data.py
python src/preprocess.py
python src/eda.py
python src/stats_tests.py        # kiểm định giả thuyết
python src/clustering.py         # K-Means + PCA
python src/train.py
python src/export_dashboard.py   # xuất dữ liệu + dự báo mới nhất cho dashboard/

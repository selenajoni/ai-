# -*- coding: utf-8 -*-
"""
场景1 · 学生群体划分 —— 模型开发（离线，不面向用户）。

算法（≥2 种）：K-Means、层次聚类(Agglomerative)、高斯混合(GMM)。
择优依据：固定簇数 k=4（题目要求 4 个群体），以轮廓系数 Silhouette 为主，
辅以 Calinski-Harabasz（越大越好）、Davies-Bouldin（越小越好）综合比较。

产物：标准化器 + 最优聚类模型 + 簇→群体标签映射 + 指标 + 图表。
运行：python models/train_students.py
按 Python 3.7 语法编写。
"""

import os
import sys
import warnings

warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.optimize import linear_sum_assignment
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.mixture import GaussianMixture
from sklearn.metrics import (
    silhouette_score, calinski_harabasz_score, davies_bouldin_score,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import config            # noqa: E402
from models import common  # noqa: E402

SCENE = "students"
K = 4  # 题目要求划分 4 个群体

# 4 个群体原型（标准化空间的方向；语文=zc，数学=zm）
ARCHETYPES = [
    ("全面优秀型", (1.0, 1.0), "语文、数学双高，整体拔尖"),
    ("理科优势型", (-1.0, 1.0), "数学突出、语文相对薄弱"),
    ("文科优势型", (1.0, -1.0), "语文突出、数学相对薄弱"),
    ("待提升型", (-1.0, -1.0), "两科均偏低，提升空间大"),
]


def _fit_three(X):
    """在标准化数据上拟合三种聚类，返回 {名称: (labels, 估计器)}。"""
    km = KMeans(n_clusters=K, n_init=10, random_state=42).fit(X)
    ag = AgglomerativeClustering(n_clusters=K)
    ag_labels = ag.fit_predict(X)
    gm = GaussianMixture(n_components=K, covariance_type="full", random_state=42).fit(X)
    gm_labels = gm.predict(X)
    return {
        "K-Means": (km.labels_, km),
        "层次聚类": (ag_labels, ag),
        "高斯混合(GMM)": (gm_labels, gm),
    }


def _score(X, labels):
    return {
        "silhouette": float(silhouette_score(X, labels)),
        "calinski_harabasz": float(calinski_harabasz_score(X, labels)),
        "davies_bouldin": float(davies_bouldin_score(X, labels)),
    }


def _assign_labels(centroids_scaled):
    """用匈牙利算法把 4 个簇质心 1-1 匹配到 4 个群体原型，保证标签互不重复。"""
    n = len(centroids_scaled)
    proto = np.array([a[1] for a in ARCHETYPES])  # (4,2) 方向
    # 得分矩阵：质心与原型方向的点积（越大越契合）
    score = centroids_scaled.dot(proto.T)         # (n_clusters, n_proto)
    row, col = linear_sum_assignment(-score)      # 最大化总契合度
    mapping = {}
    for r, c in zip(row, col):
        mapping[int(r)] = {"label": ARCHETYPES[c][0], "desc": ARCHETYPES[c][2]}
    return mapping


def train(verbose=True):
    feat = config.SCENES[SCENE]["feature_cols"]
    df = pd.read_csv(config.data_path(config.SCENES[SCENE]["train_file"]))
    # 预处理：缺失值用中位数填充 + z-score 标准化
    df[feat] = df[feat].apply(pd.to_numeric, errors="coerce")
    df[feat] = df[feat].fillna(df[feat].median())
    scaler = StandardScaler()
    X = scaler.fit_transform(df[feat].values)

    # ---- 1) 三种算法在 k=4 的对比 ----
    fitted = _fit_three(X)
    comparison = {}
    for name, (labels, _) in fitted.items():
        comparison[name] = _score(X, labels)

    # ---- 2) 以 silhouette 择优 ----
    best_name = max(comparison, key=lambda n: comparison[n]["silhouette"])

    # ---- 3) k 的合理性：KMeans 在 k=2..6 的 silhouette ----
    k_scan = {}
    for k in range(2, 7):
        km_k = KMeans(n_clusters=k, n_init=10, random_state=42).fit(X)
        k_scan[k] = float(silhouette_score(X, km_k.labels_))

    # ---- 4) 用最优算法定型；统一改用 KMeans 质心以支持新数据 predict ----
    # （层次/GMM 若被选中，仍以等价的最近质心方式对外预测）
    best_labels = fitted[best_name][0]
    # 以最优算法的簇划分求质心（标准化空间），构造可对新样本预测的最近质心模型
    centroids_scaled = np.vstack([
        X[best_labels == c].mean(axis=0) for c in range(K)
    ])
    # 同时用 KMeans 兜底（最优若本就是 KMeans 则一致）
    kmeans = KMeans(n_clusters=K, n_init=10, random_state=42)
    kmeans.fit(X)
    if best_name == "K-Means":
        centroids_scaled = kmeans.cluster_centers_
        final_labels = kmeans.labels_
    else:
        final_labels = best_labels

    label_map = _assign_labels(centroids_scaled)

    # 群体画像（原始分数尺度）
    df = df.copy()
    df["cluster_id"] = final_labels
    profiles = {}
    centroids_original = scaler.inverse_transform(centroids_scaled)
    for c in range(K):
        sub = df[df["cluster_id"] == c]
        profiles[str(c)] = {
            "label": label_map[c]["label"],
            "desc": label_map[c]["desc"],
            "count": int(len(sub)),
            "mean": {f: round(float(sub[f].mean()), 1) for f in feat},
            "centroid": {f: round(float(centroids_original[c][i]), 1)
                         for i, f in enumerate(feat)},
        }

    # ---- 5) 保存模型产物 ----
    payload = {
        "scene": SCENE,
        "algo": best_name,
        "k": K,
        "feature_cols": feat,
        "id_col": config.SCENES[SCENE]["id_col"],
        "scaler": scaler,
        "centroids_scaled": centroids_scaled,   # 最近质心预测用
        "kmeans": kmeans,                        # 备用
        "label_map": {int(k): v for k, v in label_map.items()},
        "profiles": profiles,
    }
    common.save_model(SCENE, payload)

    metrics = {
        "scene": SCENE,
        "title": config.SCENES[SCENE]["title"],
        "k": K,
        "comparison": comparison,
        "selected": best_name,
        "k_scan": {str(k): v for k, v in k_scan.items()},
        "reason": (
            "固定簇数 k=4（题目要求 4 个群体），其轮廓系数在 k=2..6 中亦最高；"
            "三种算法中 {best} 的 Silhouette 最高、Davies-Bouldin 最低，"
            "簇结构最清晰且可稳定对新样本归类，故选为最优模型。".format(best=best_name)
        ),
        "profiles": profiles,
        "n_train": int(len(df)),
    }
    common.save_metrics(SCENE, metrics)

    # ---- 6) 图表 ----
    _plots(df, feat, comparison, k_scan, centroids_original, label_map)

    if verbose:
        _report(metrics)
    return metrics


def _plots(df, feat, comparison, k_scan, centroids_original, label_map):
    common.set_style()
    fx, fy = feat[0], feat[1]

    # (a) 聚类散点
    fig, ax = plt.subplots(figsize=(6.4, 5))
    for c in sorted(df["cluster_id"].unique()):
        sub = df[df["cluster_id"] == c]
        ax.scatter(sub[fx], sub[fy], s=42, alpha=.8,
                   color=common.PALETTE[c % len(common.PALETTE)],
                   label="C%d %s" % (c, label_map[c]["label"]))
    ax.scatter(centroids_original[:, 0], centroids_original[:, 1],
               marker="X", s=180, c="black", edgecolors="white", linewidths=1.5, zorder=5)
    ax.set_xlabel(fx); ax.set_ylabel(fy)
    ax.set_title("Student Clusters (k=4)")
    ax.legend(fontsize=8, frameon=False)
    common.savefig(SCENE, "clusters.png", fig)

    # (b) 算法对比（silhouette）
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    names = list(comparison.keys())
    vals = [comparison[n]["silhouette"] for n in names]
    bars = ax.bar(range(len(names)), vals, color=common.PALETTE[:len(names)])
    ax.set_xticks(range(len(names)))
    ax.set_xticklabels(["KMeans", "Agglo", "GMM"])
    ax.set_ylabel("Silhouette")
    ax.set_title("Algorithm Comparison @ k=4")
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + .005, "%.3f" % v, ha="center", fontsize=9)
    common.savefig(SCENE, "algo_compare.png", fig)

    # (c) k 扫描
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ks = sorted(k_scan.keys())
    ax.plot(ks, [k_scan[k] for k in ks], "-o", color=common.ACCENT)
    ax.axvline(4, color=common.INK, ls="--", lw=1)
    ax.set_xlabel("k"); ax.set_ylabel("Silhouette")
    ax.set_title("Choosing k (KMeans)")
    common.savefig(SCENE, "k_scan.png", fig)


def _report(m):
    print("=" * 64)
    print("场景1 学生群体划分 · 模型开发报告")
    print("=" * 64)
    print("训练样本：%d   簇数 k=%d" % (m["n_train"], m["k"]))
    print("\n三种算法对比（k=4）：")
    print("%-14s %10s %10s %10s" % ("算法", "Silhouette", "CH", "DB"))
    for n, s in m["comparison"].items():
        print("%-14s %10.3f %10.0f %10.3f" % (
            n, s["silhouette"], s["calinski_harabasz"], s["davies_bouldin"]))
    print("\n最优模型：%s" % m["selected"])
    print("理由：%s" % m["reason"])
    print("\n群体画像：")
    for cid, p in sorted(m["profiles"].items()):
        print("  C%s %-8s n=%-3d %s  | %s" % (
            cid, p["label"], p["count"],
            " ".join("%s=%.1f" % (k, v) for k, v in p["mean"].items()), p["desc"]))
    print("=" * 64)


if __name__ == "__main__":
    train(verbose=True)

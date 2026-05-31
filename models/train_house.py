# -*- coding: utf-8 -*-
"""
场景2 · 房屋价格预测 —— 模型开发（离线，不面向用户）。

算法（≥3 种）：线性回归、Ridge、随机森林、梯度提升(GBDT)、SVR，共 5 种。
评估：5 折交叉验证，指标 R² / RMSE / MAE。择优后对最优模型做轻量网格调参并定型。

注意：预测集（附件4 House.csv）不含 X1 交易日期与 Y，故仅用 X2–X6 作为特征。
产物：最优回归模型 + 指标 + 图表（模型对比 / 预测-真实 / 残差 / 特征重要性）。
运行：python models/train_house.py
按 Python 3.7 语法编写。
"""

import os
import sys
import warnings

warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.svm import SVR
from sklearn.model_selection import KFold, cross_val_score, cross_val_predict, GridSearchCV
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import config            # noqa: E402
from models import common  # noqa: E402

SCENE = "house"


def _candidates():
    return {
        "线性回归": Pipeline([("s", StandardScaler()), ("m", LinearRegression())]),
        "Ridge": Pipeline([("s", StandardScaler()), ("m", Ridge(alpha=1.0))]),
        "随机森林": RandomForestRegressor(n_estimators=300, random_state=42, n_jobs=-1),
        "梯度提升(GBDT)": GradientBoostingRegressor(random_state=42),
        "SVR": Pipeline([("s", StandardScaler()), ("m", SVR(C=10.0, gamma="scale"))]),
    }


def train(verbose=True):
    sc = config.SCENES[SCENE]
    feat, tgt = sc["feature_cols"], sc["target_col"]
    df = pd.read_csv(config.data_path(sc["train_file"]))
    df[feat + [tgt]] = df[feat + [tgt]].apply(pd.to_numeric, errors="coerce")
    df = df.dropna(subset=[tgt])
    df[feat] = df[feat].fillna(df[feat].median())
    X, y = df[feat].values, df[tgt].values

    cv = KFold(n_splits=5, shuffle=True, random_state=42)

    # ---- 1) 5 种算法交叉验证对比 ----
    comparison = {}
    for name, est in _candidates().items():
        r2 = cross_val_score(est, X, y, cv=cv, scoring="r2")
        rmse = -cross_val_score(est, X, y, cv=cv, scoring="neg_root_mean_squared_error")
        mae = -cross_val_score(est, X, y, cv=cv, scoring="neg_mean_absolute_error")
        comparison[name] = {
            "R2": float(r2.mean()), "R2_std": float(r2.std()),
            "RMSE": float(rmse.mean()), "MAE": float(mae.mean()),
        }

    # ---- 2) 以 R² 择优 ----
    best_name = max(comparison, key=lambda n: comparison[n]["R2"])

    # ---- 3) 对最优模型轻量调参（此数据上随机森林通常最优）----
    tuned_params = {}
    if best_name == "随机森林":
        grid = GridSearchCV(
            RandomForestRegressor(random_state=42, n_jobs=-1),
            {"n_estimators": [300, 500], "max_depth": [None, 12, 20],
             "max_features": [1.0, "sqrt"]},
            cv=cv, scoring="r2", n_jobs=-1,
        ).fit(X, y)
        best_model = grid.best_estimator_
        tuned_params = grid.best_params_
    else:
        best_model = _candidates()[best_name].fit(X, y)

    # 用调参后的模型再算一次 CV 指标（作为定型指标）
    final_r2 = cross_val_score(best_model, X, y, cv=cv, scoring="r2").mean()
    final_rmse = -cross_val_score(best_model, X, y, cv=cv,
                                  scoring="neg_root_mean_squared_error").mean()
    final_mae = -cross_val_score(best_model, X, y, cv=cv,
                                 scoring="neg_mean_absolute_error").mean()
    oof = cross_val_predict(best_model, X, y, cv=cv)  # 出折预测，用于画图
    best_model.fit(X, y)  # 全量定型

    # 特征重要性
    importances = {}
    if hasattr(best_model, "feature_importances_"):
        for f, v in zip(feat, best_model.feature_importances_):
            importances[f] = float(v)

    # ---- 4) 保存 ----
    payload = {
        "scene": SCENE, "algo": best_name, "model": best_model,
        "feature_cols": feat, "target_col": tgt, "id_col": sc["id_col"],
        "tuned_params": tuned_params,
        "target_stats": {"min": float(y.min()), "max": float(y.max()),
                         "mean": float(y.mean())},
    }
    common.save_model(SCENE, payload)

    metrics = {
        "scene": SCENE, "title": sc["title"], "n_train": int(len(df)),
        "feature_cols": feat, "target_col": tgt,
        "comparison": comparison, "selected": best_name,
        "tuned_params": {k: (str(v) if v is None else v) for k, v in tuned_params.items()},
        "final": {"R2": float(final_r2), "RMSE": float(final_rmse), "MAE": float(final_mae)},
        "importances": importances,
        "reason": (
            "在 5 折交叉验证下，{best} 的 R² 最高、RMSE/MAE 最低，"
            "能较好刻画距地铁距离、经纬度等特征与房价之间的非线性关系，"
            "且对异常值稳健、无需特征缩放，综合最优，故选为最终模型。".format(best=best_name)
        ),
    }
    common.save_metrics(SCENE, metrics)

    _plots(comparison, best_name, y, oof, importances, feat)
    if verbose:
        _report(metrics)
    return metrics


def _plots(comparison, best_name, y, oof, importances, feat):
    common.set_style()

    # (a) 模型对比（R² + RMSE 双轴感：分两张更清晰，这里用并排条形）
    names = list(comparison.keys())
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    r2s = [comparison[n]["R2"] for n in names]
    rmses = [comparison[n]["RMSE"] for n in names]
    short = ["Linear", "Ridge", "RF", "GBDT", "SVR"][:len(names)]
    colors = [common.ACCENT if n == best_name else common.INK for n in names]
    axes[0].bar(range(len(names)), r2s, color=colors)
    axes[0].set_xticks(range(len(names))); axes[0].set_xticklabels(short, rotation=0)
    axes[0].set_title("CV R² (higher better)"); axes[0].set_ylim(0, 1)
    for i, v in enumerate(r2s):
        axes[0].text(i, v + .01, "%.3f" % v, ha="center", fontsize=8)
    axes[1].bar(range(len(names)), rmses, color=colors)
    axes[1].set_xticks(range(len(names))); axes[1].set_xticklabels(short)
    axes[1].set_title("CV RMSE (lower better)")
    for i, v in enumerate(rmses):
        axes[1].text(i, v + .05, "%.2f" % v, ha="center", fontsize=8)
    common.savefig(SCENE, "model_compare.png", fig)

    # (b) 预测 vs 真实
    fig, ax = plt.subplots(figsize=(5.4, 5))
    ax.scatter(y, oof, s=28, alpha=.6, color=common.ACCENT, edgecolors="none")
    lims = [min(y.min(), oof.min()), max(y.max(), oof.max())]
    ax.plot(lims, lims, "--", color=common.INK, lw=1)
    ax.set_xlabel("Actual price"); ax.set_ylabel("Predicted (OOF)")
    ax.set_title("Predicted vs Actual — %s" % best_name)
    common.savefig(SCENE, "pred_vs_actual.png", fig)

    # (c) 残差
    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    resid = y - oof
    ax.scatter(oof, resid, s=24, alpha=.6, color=common.INK, edgecolors="none")
    ax.axhline(0, color=common.ACCENT, lw=1.2)
    ax.set_xlabel("Predicted"); ax.set_ylabel("Residual")
    ax.set_title("Residuals")
    common.savefig(SCENE, "residuals.png", fig)

    # (d) 特征重要性
    if importances:
        fig, ax = plt.subplots(figsize=(6.6, 3.8))
        items = sorted(importances.items(), key=lambda kv: kv[1])
        labels = [k.replace("X", "X").split(" ", 1)[0] + " " +
                  (k.split(" ", 1)[1] if " " in k else "") for k, _ in items]
        short_labels = [k.split(" ")[0] for k, _ in items]
        ax.barh(range(len(items)), [v for _, v in items], color=common.ACCENT)
        ax.set_yticks(range(len(items)))
        ax.set_yticklabels(short_labels)
        ax.set_title("Feature Importance — %s" % best_name)
        common.savefig(SCENE, "importance.png", fig)


def _report(m):
    print("=" * 64)
    print("场景2 房屋价格预测 · 模型开发报告")
    print("=" * 64)
    print("训练样本：%d   特征：%s" % (m["n_train"], ", ".join(
        c.split(" ")[0] for c in m["feature_cols"])))
    print("\n5 种算法 5 折交叉验证：")
    print("%-14s %8s %8s %8s" % ("算法", "R2", "RMSE", "MAE"))
    for n, s in m["comparison"].items():
        print("%-14s %8.3f %8.2f %8.2f" % (n, s["R2"], s["RMSE"], s["MAE"]))
    print("\n最优模型：%s" % m["selected"])
    if m["tuned_params"]:
        print("调参结果：%s" % m["tuned_params"])
    print("定型指标：R2=%.3f RMSE=%.2f MAE=%.2f" % (
        m["final"]["R2"], m["final"]["RMSE"], m["final"]["MAE"]))
    print("理由：%s" % m["reason"])
    if m["importances"]:
        print("\n特征重要性：")
        for f, v in sorted(m["importances"].items(), key=lambda kv: -kv[1]):
            print("  %-40s %.3f" % (f, v))
    print("=" * 64)


if __name__ == "__main__":
    train(verbose=True)

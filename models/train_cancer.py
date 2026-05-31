# -*- coding: utf-8 -*-
"""
场景3 · 癌症复发研判 —— 模型开发（离线，不面向用户）。

算法（≥3 种）：逻辑回归、SVM、随机森林、梯度提升(GBDT)，共 4 种。
特征：年龄段/绝经/肿瘤大小/受累淋巴结/淋巴结包膜/恶性程度/患侧/象限/放疗，
      除 deg-malig 为数值外其余为类别型 → 独热编码（StandardScaler 处理数值）。
评估：分层 5 折交叉验证，指标 准确率/精确率/召回率/F1/AUC-ROC。
择优：以 AUC-ROC 为主（阈值无关、医诊常用），综合 F1/召回。

产物：最优分类器 + 指标 + 图表（ROC / 混淆矩阵 / 模型对比 / 特征重要性）。
运行：python models/train_cancer.py
按 Python 3.7 语法编写。
"""

import os
import sys
import warnings

warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import StratifiedKFold, cross_val_score, cross_val_predict, GridSearchCV
from sklearn.metrics import roc_curve, auc, confusion_matrix

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import config            # noqa: E402
from models import common  # noqa: E402

SCENE = "cancer"


def _make_ohe():
    """兼容不同 sklearn 版本的 OneHotEncoder(dense 输出)。"""
    try:
        return OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    except TypeError:  # 旧版本参数名为 sparse
        return OneHotEncoder(handle_unknown="ignore", sparse=False)


def _preprocessor(cat_cols, num_cols):
    return ColumnTransformer([
        ("oh", _make_ohe(), cat_cols),
        ("sc", StandardScaler(), num_cols),
    ])


def _candidates(pre):
    def pipe(model):
        return Pipeline([("pre", pre), ("m", model)])
    return {
        "逻辑回归": pipe(LogisticRegression(max_iter=2000, class_weight="balanced")),
        "SVM": pipe(SVC(probability=True, class_weight="balanced", random_state=42)),
        "随机森林": pipe(RandomForestClassifier(
            n_estimators=300, class_weight="balanced", random_state=42, n_jobs=-1)),
        "梯度提升(GBDT)": pipe(GradientBoostingClassifier(random_state=42)),
    }


def _cv_metrics(est, X, y, cv):
    out = {}
    for key, scoring in [("accuracy", "accuracy"), ("precision", "precision"),
                         ("recall", "recall"), ("f1", "f1"), ("roc_auc", "roc_auc")]:
        out[key] = float(cross_val_score(est, X, y, cv=cv, scoring=scoring).mean())
    return out


def train(verbose=True):
    sc = config.SCENES[SCENE]
    feat = sc["feature_cols"]
    num = sc["num_cols"]
    cat = [c for c in feat if c not in num]
    tgt, pos = sc["target_col"], sc["pos_label"]

    df = pd.read_csv(config.data_path(sc["train_file"]))
    df[feat] = df[feat].astype(str)
    df = df.dropna(subset=[tgt])
    y = (df[tgt].astype(str) == pos).astype(int).values
    X = df[feat]

    pre = _preprocessor(cat, num)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    # ---- 1) 四种算法交叉验证对比 ----
    comparison = {}
    for name, est in _candidates(pre).items():
        comparison[name] = _cv_metrics(est, X, y, cv)

    # ---- 2) 以 AUC 为主择优（并列看 F1）----
    best_name = max(comparison, key=lambda n: (comparison[n]["roc_auc"], comparison[n]["f1"]))

    # ---- 3) 轻量调参（若最优为随机森林）----
    tuned_params = {}
    if best_name == "随机森林":
        grid = GridSearchCV(
            Pipeline([("pre", pre), ("m", RandomForestClassifier(
                class_weight="balanced", random_state=42, n_jobs=-1))]),
            {"m__n_estimators": [300, 500], "m__max_depth": [None, 6, 10],
             "m__min_samples_leaf": [1, 2, 3]},
            cv=cv, scoring="roc_auc", n_jobs=-1,
        ).fit(X, y)
        best_model = grid.best_estimator_
        tuned_params = {k: (str(v) if v is None else v) for k, v in grid.best_params_.items()}
    else:
        best_model = _candidates(pre)[best_name]

    final = _cv_metrics(best_model, X, y, cv)
    oof_proba = cross_val_predict(best_model, X, y, cv=cv, method="predict_proba")[:, 1]
    oof_pred = (oof_proba >= 0.5).astype(int)
    best_model.fit(X, y)  # 全量定型

    # 各模型 OOF 概率（画 ROC 用）
    roc_data = {}
    for name, est in _candidates(pre).items():
        proba = cross_val_predict(est, X, y, cv=cv, method="predict_proba")[:, 1]
        fpr, tpr, _ = roc_curve(y, proba)
        roc_data[name] = (fpr.tolist(), tpr.tolist(), float(auc(fpr, tpr)))

    # 特征重要性（聚合回原始特征）
    importances = _agg_importance(best_model, cat, num)

    # 类别取值（供前端下拉框）
    levels = {c: sorted(df[c].astype(str).unique().tolist()) for c in feat}

    # ---- 4) 保存 ----
    payload = {
        "scene": SCENE, "algo": best_name, "model": best_model,
        "feature_cols": feat, "cat_cols": cat, "num_cols": num,
        "target_col": tgt, "pos_label": pos, "id_col": sc["id_col"],
        "levels": levels, "tuned_params": tuned_params,
        "label_text": {0: "无复发", 1: "复发"},
    }
    common.save_model(SCENE, payload)

    cm = confusion_matrix(y, oof_pred).tolist()
    metrics = {
        "scene": SCENE, "title": sc["title"], "n_train": int(len(df)),
        "pos_rate": float(y.mean()), "comparison": comparison,
        "selected": best_name, "tuned_params": tuned_params,
        "final": final, "confusion_matrix": cm, "importances": importances,
        "reason": (
            "以 AUC-ROC 为主（阈值无关、医学诊断常用）综合比较：{best} 的 AUC 最高，"
            "兼顾召回与 F1，对复发病例的识别与排序能力最强；同时可输出特征重要性、"
            "对类别特征与噪声稳健，故选为最终诊断模型。".format(best=best_name)
        ),
    }
    common.save_metrics(SCENE, metrics)

    _plots(comparison, best_name, roc_data, cm, importances)
    if verbose:
        _report(metrics)
    return metrics


def _agg_importance(pipe, cat, num):
    """把独热后的重要性聚合回原始特征。"""
    try:
        model = pipe.named_steps["m"]
        if not hasattr(model, "feature_importances_"):
            return {}
        pre = pipe.named_steps["pre"]
        ohe = pre.named_transformers_["oh"]
        cats = ohe.categories_  # 与 cat 对齐
        imp = model.feature_importances_
        agg, idx = {}, 0
        for col, levels in zip(cat, cats):
            k = len(levels)
            agg[col] = float(imp[idx:idx + k].sum()); idx += k
        for col in num:
            agg[col] = float(imp[idx]); idx += 1
        s = sum(agg.values()) or 1.0
        return {k: v / s for k, v in agg.items()}
    except Exception:
        return {}


def _plots(comparison, best_name, roc_data, cm, importances):
    common.set_style()
    name_en = {"逻辑回归": "LogReg", "SVM": "SVM", "随机森林": "RandForest", "梯度提升(GBDT)": "GBDT"}

    # (a) ROC 曲线（4 模型）
    fig, ax = plt.subplots(figsize=(5.6, 5))
    for i, (name, (fpr, tpr, a)) in enumerate(roc_data.items()):
        lw = 2.4 if name == best_name else 1.3
        ax.plot(fpr, tpr, lw=lw, color=common.PALETTE[i % len(common.PALETTE)],
                label="%s (AUC=%.3f)" % (name_en.get(name, name), a))
    ax.plot([0, 1], [0, 1], "--", color=common.SOFT, lw=1)
    ax.set_xlabel("False Positive Rate"); ax.set_ylabel("True Positive Rate")
    ax.set_title("ROC Curves (5-fold OOF)")
    ax.legend(fontsize=8, frameon=False, loc="lower right")
    common.savefig(SCENE, "roc.png", fig)

    # (b) 模型对比（AUC / F1 / Acc）
    names = list(comparison.keys())
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    w = 0.26; x = np.arange(len(names))
    for j, (key, lab) in enumerate([("roc_auc", "AUC"), ("f1", "F1"), ("accuracy", "Acc")]):
        ax.bar(x + (j - 1) * w, [comparison[n][key] for n in names], w,
               label=lab, color=common.PALETTE[j])
    ax.set_xticks(x); ax.set_xticklabels([name_en.get(n, n) for n in names])
    ax.set_ylim(0, 1); ax.set_title("Model Comparison"); ax.legend(fontsize=8, frameon=False)
    common.savefig(SCENE, "model_compare.png", fig)

    # (c) 混淆矩阵（最优，OOF）
    fig, ax = plt.subplots(figsize=(4.4, 4))
    cm = np.array(cm)
    ax.imshow(cm, cmap="Reds")
    ax.set_xticks([0, 1]); ax.set_yticks([0, 1])
    ax.set_xticklabels(["No-recur", "Recur"]); ax.set_yticklabels(["No-recur", "Recur"])
    ax.set_xlabel("Predicted"); ax.set_ylabel("Actual")
    ax.set_title("Confusion Matrix — %s" % name_en.get(best_name, best_name))
    for i in range(2):
        for j in range(2):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center",
                    color="white" if cm[i, j] > cm.max() / 2 else common.INK, fontsize=14)
    common.savefig(SCENE, "confusion.png", fig)

    # (d) 特征重要性
    if importances:
        fig, ax = plt.subplots(figsize=(6.6, 4))
        items = sorted(importances.items(), key=lambda kv: kv[1])
        ax.barh(range(len(items)), [v for _, v in items], color=common.ACCENT)
        ax.set_yticks(range(len(items))); ax.set_yticklabels([k for k, _ in items])
        ax.set_title("Feature Importance — %s" % name_en.get(best_name, best_name))
        common.savefig(SCENE, "importance.png", fig)


def _report(m):
    print("=" * 64)
    print("场景3 癌症复发研判 · 模型开发报告")
    print("=" * 64)
    print("训练样本：%d   复发占比：%.1f%%" % (m["n_train"], m["pos_rate"] * 100))
    print("\n4 种算法 5 折交叉验证：")
    print("%-12s %6s %6s %6s %6s %6s" % ("模型", "Acc", "Prec", "Rec", "F1", "AUC"))
    for n, s in m["comparison"].items():
        print("%-12s %6.3f %6.3f %6.3f %6.3f %6.3f" % (
            n, s["accuracy"], s["precision"], s["recall"], s["f1"], s["roc_auc"]))
    print("\n最优模型：%s" % m["selected"])
    if m["tuned_params"]:
        print("调参结果：%s" % m["tuned_params"])
    print("定型指标：Acc=%.3f F1=%.3f AUC=%.3f Recall=%.3f" % (
        m["final"]["accuracy"], m["final"]["f1"], m["final"]["roc_auc"], m["final"]["recall"]))
    print("理由：%s" % m["reason"])
    if m["importances"]:
        print("\n特征重要性：")
        for f, v in sorted(m["importances"].items(), key=lambda kv: -kv[1]):
            print("  %-14s %.3f" % (f, v))
    print("=" * 64)


if __name__ == "__main__":
    train(verbose=True)

# -*- coding: utf-8 -*-
"""
模型开发公共工具（离线，不面向用户）。

负责：训练产物的读写路径、保存/加载、matplotlib 统一风格。
图表标签用英文以规避容器无中文字体导致的乱码；配色沿用 Editorial 砖红/墨黑。
按 Python 3.7 语法编写。
"""

import os
import json

import joblib
import matplotlib

matplotlib.use("Agg")  # 无界面后端，供离线出图
import matplotlib.pyplot as plt  # noqa: E402

import config  # noqa: E402

# Editorial 配色（图表用）
INK = "#1A1A1A"
ACCENT = "#C0392B"
SOFT = "#55524C"
RULE = "#D9D3C7"
PALETTE = ["#C0392B", "#1A1A1A", "#1F6F78", "#B7791F", "#5B5BD6", "#777"]


def scene_dir(scene_key):
    d = os.path.join(config.ARTIFACTS_DIR, scene_key)
    if not os.path.isdir(d):
        os.makedirs(d)
    return d


def model_path(scene_key):
    return os.path.join(scene_dir(scene_key), "model.joblib")


def metrics_path(scene_key):
    return os.path.join(scene_dir(scene_key), "metrics.json")


def save_model(scene_key, payload):
    joblib.dump(payload, model_path(scene_key), compress=3)


def load_model(scene_key):
    return joblib.load(model_path(scene_key))


def has_model(scene_key):
    return os.path.isfile(model_path(scene_key))


def save_metrics(scene_key, metrics):
    with open(metrics_path(scene_key), "w", encoding="utf-8") as f:
        json.dump(metrics, f, ensure_ascii=False, indent=2)


def load_metrics(scene_key):
    p = metrics_path(scene_key)
    if not os.path.isfile(p):
        return {}
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def set_style():
    """统一的极简出图风格。"""
    plt.rcParams.update({
        "figure.facecolor": "#FAF8F3",
        "axes.facecolor": "#FAF8F3",
        "savefig.facecolor": "#FAF8F3",
        "axes.edgecolor": RULE,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": SOFT,
        "ytick.color": SOFT,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "font.size": 10,
        "axes.grid": True,
        "grid.color": RULE,
        "grid.linewidth": 0.7,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "figure.autolayout": True,
    })


def savefig(scene_key, name, fig=None):
    set_style()
    p = os.path.join(scene_dir(scene_key), name)
    (fig or plt.gcf()).savefig(p, dpi=130, bbox_inches="tight")
    plt.close(fig or plt.gcf())
    return p

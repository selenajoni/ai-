# -*- coding: utf-8 -*-
"""
场景1 · 学生群体划分 —— 推理与入库管线（前端调用）。

职责：加载离线训练好的聚类模型 → 对新成绩数据预处理并分群打标签 →
写入数据库 → 提供按群体/按学号/全量查询。
按 Python 3.7 语法编写。
"""

import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import config                  # noqa: E402
from models import common, train_students  # noqa: E402
from pipeline import common as pcommon      # noqa: E402

SCENE = "students"
TABLE = config.SCENES[SCENE]["table"]
FEAT = config.SCENES[SCENE]["feature_cols"]   # ["Chinese","Math"]
ID = config.SCENES[SCENE]["id_col"]           # "sno"

# 数据列名 → 数据库列名
DB_COLS = {ID: "sno", "Chinese": "chinese", "Math": "math"}

TABLE_DDL = (
    "sno INTEGER PRIMARY KEY, "
    "chinese DOUBLE, math DOUBLE, "
    "cluster_id INTEGER, group_label VARCHAR(32), "
    "created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
)

_MODEL = None  # 进程级缓存（Streamlit 多次 rerun 共用）


def get_model():
    global _MODEL
    if _MODEL is None:
        if not common.has_model(SCENE):
            train_students.train(verbose=False)  # 兜底：缺产物则离线训练一次
        _MODEL = common.load_model(SCENE)
    return _MODEL


def model_info():
    """返回给界面展示的模型信息与指标。"""
    get_model()
    return common.load_metrics(SCENE)


def predict(df_new):
    """对新成绩数据分群打标签。要求含特征列（学号列可选）。

    返回带 cluster_id / group_label 的 DataFrame（保留原列）。
    """
    m = get_model()
    df = df_new.copy()
    # 学号列：若无则自动生成
    if ID not in df.columns:
        df[ID] = ["S%05d" % (i + 1) for i in range(len(df))]
    # 特征：数值化 + 缺失中位数填充
    for c in FEAT:
        if c not in df.columns:
            raise ValueError("缺少特征列：%s（需要 %s）" % (c, FEAT))
    df[FEAT] = df[FEAT].apply(pd.to_numeric, errors="coerce")
    df[FEAT] = df[FEAT].fillna(df[FEAT].median())

    X = m["scaler"].transform(df[FEAT].values)
    # 最近质心归类（与最优算法的簇结构一致，且天然支持新样本）
    cents = np.asarray(m["centroids_scaled"])
    dist = np.linalg.norm(X[:, None, :] - cents[None, :, :], axis=2)
    cluster = dist.argmin(axis=1)
    df["cluster_id"] = cluster.astype(int)
    df["group_label"] = [m["label_map"][int(c)]["label"] for c in cluster]
    return df


def to_db_frame(df_pred):
    """把预测结果整理成与数据表对应的 DataFrame。"""
    out = pd.DataFrame()
    out["sno"] = df_pred[ID]
    out["chinese"] = pd.to_numeric(df_pred["Chinese"], errors="coerce")
    out["math"] = pd.to_numeric(df_pred["Math"], errors="coerce")
    out["cluster_id"] = df_pred["cluster_id"].astype(int)
    out["group_label"] = df_pred["group_label"].astype(str)
    return out


def save_results(df_pred):
    pcommon.ensure_table(TABLE, TABLE_DDL)
    return pcommon.save_df(TABLE, to_db_frame(df_pred), "sno")


# -------- 查询 --------
def ensure_table():
    pcommon.ensure_table(TABLE, TABLE_DDL)


def query_all():
    ensure_table()
    return pcommon.read_all(TABLE, order_by="sno")


def query_by_sno(sno):
    ensure_table()
    return pcommon.read_by(TABLE, "sno", sno)


def query_by_group(label):
    ensure_table()
    return pcommon.read_by(TABLE, "group_label", label)


def group_options():
    """返回所有群体标签（按模型定义顺序）。"""
    m = get_model()
    seen, opts = set(), []
    for cid in sorted(m["label_map"]):
        lab = m["label_map"][cid]["label"]
        if lab not in seen:
            seen.add(lab); opts.append(lab)
    return opts

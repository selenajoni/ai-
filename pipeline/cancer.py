# -*- coding: utf-8 -*-
"""
场景3 · 癌症复发研判 —— 推理与入库管线（前端调用）。

职责：加载最优分类模型 → 对新病例体检数据研判复发与否（含概率）→
写入数据库 → 提供按病例编号/全量查询。
按 Python 3.7 语法编写。
"""

import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import config                  # noqa: E402
from models import common, train_cancer  # noqa: E402
from pipeline import common as pcommon     # noqa: E402

SCENE = "cancer"
TABLE = config.SCENES[SCENE]["table"]
FEAT = config.SCENES[SCENE]["feature_cols"]
ID = config.SCENES[SCENE]["id_col"]          # "pno"
DB_COLS = config.CANCER_DB_COLS              # 特征列 → 数据库列名

TABLE_DDL = (
    "pno INTEGER PRIMARY KEY, "
    "age VARCHAR(16), menopause VARCHAR(16), tumor_size VARCHAR(16), "
    "inv_nodes VARCHAR(16), node_caps VARCHAR(8), deg_malig VARCHAR(8), "
    "breast VARCHAR(8), breast_quad VARCHAR(16), irradiat VARCHAR(8), "
    "recurrence INTEGER, recurrence_label VARCHAR(16), recur_proba DOUBLE, "
    "created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
)

_MODEL = None


def get_model():
    global _MODEL
    if _MODEL is None:
        if not common.has_model(SCENE):
            train_cancer.train(verbose=False)
        _MODEL = common.load_model(SCENE)
    return _MODEL


def model_info():
    get_model()
    return common.load_metrics(SCENE)


def levels():
    """各特征可选取值（供前端下拉框）。"""
    return get_model().get("levels", {})


def predict(df_new):
    """研判复发。要求含特征列（pno 可选，无则自动生成）。"""
    m = get_model()
    df = df_new.copy()
    if ID not in df.columns:
        df[ID] = list(range(1, len(df) + 1))
    missing = [c for c in FEAT if c not in df.columns]
    if missing:
        raise ValueError("缺少特征列：%s" % missing)
    df[FEAT] = df[FEAT].astype(str)
    proba = m["model"].predict_proba(df[FEAT])[:, 1]
    pred = (proba >= 0.5).astype(int)
    df["recur_proba"] = proba.round(4)
    df["recurrence"] = pred.astype(int)
    df["recurrence_label"] = [m["label_text"][int(p)] for p in pred]
    return df


def to_db_frame(df_pred):
    out = pd.DataFrame()
    out["pno"] = pd.to_numeric(df_pred[ID], errors="coerce").astype("Int64")
    for src, dst in DB_COLS.items():
        out[dst] = df_pred[src].astype(str)
    out["recurrence"] = df_pred["recurrence"].astype(int)
    out["recurrence_label"] = df_pred["recurrence_label"].astype(str)
    out["recur_proba"] = pd.to_numeric(df_pred["recur_proba"], errors="coerce")
    return out


def save_results(df_pred):
    pcommon.ensure_table(TABLE, TABLE_DDL)
    return pcommon.save_df(TABLE, to_db_frame(df_pred), "pno")


# -------- 查询 --------
def ensure_table():
    pcommon.ensure_table(TABLE, TABLE_DDL)


def query_all():
    ensure_table()
    return pcommon.read_all(TABLE, order_by="pno")


def query_by_pno(pno):
    ensure_table()
    return pcommon.read_by(TABLE, "pno", pno)

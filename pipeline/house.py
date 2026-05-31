# -*- coding: utf-8 -*-
"""
场景2 · 房屋价格预测 —— 推理与入库管线（前端调用）。

职责：加载最优回归模型 → 对新房屋参数预处理并预测价格 →
写入数据库 → 提供按房屋编号/全量查询。
按 Python 3.7 语法编写。
"""

import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import config                  # noqa: E402
from models import common, train_house  # noqa: E402
from pipeline import common as pcommon    # noqa: E402

SCENE = "house"
TABLE = config.SCENES[SCENE]["table"]
FEAT = config.SCENES[SCENE]["feature_cols"]
ID = config.SCENES[SCENE]["id_col"]          # "house_id"

# 数据特征列 → 数据库列名
DB_COLS = {
    "X2 house age": "x2_house_age",
    "X3 distance to the nearest MRT station": "x3_distance_mrt",
    "X4 number of convenience stores": "x4_convenience_stores",
    "X5 latitude": "x5_latitude",
    "X6 longitude": "x6_longitude",
}

TABLE_DDL = (
    "house_id INTEGER PRIMARY KEY, "
    "x2_house_age DOUBLE, x3_distance_mrt DOUBLE, x4_convenience_stores INTEGER, "
    "x5_latitude DOUBLE, x6_longitude DOUBLE, "
    "predicted_price DOUBLE, "
    "created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
)

_MODEL = None


def get_model():
    global _MODEL
    if _MODEL is None:
        if not common.has_model(SCENE):
            train_house.train(verbose=False)
        _MODEL = common.load_model(SCENE)
    return _MODEL


def model_info():
    get_model()
    return common.load_metrics(SCENE)


def predict(df_new):
    """预测房价。要求含 FEAT 特征列（house_id 可选，无则自动生成）。"""
    m = get_model()
    df = df_new.copy()
    if ID not in df.columns:
        df[ID] = ["H%05d" % (i + 1) for i in range(len(df))]
    missing = [c for c in FEAT if c not in df.columns]
    if missing:
        raise ValueError("缺少特征列：%s" % missing)
    df[FEAT] = df[FEAT].apply(pd.to_numeric, errors="coerce")
    df[FEAT] = df[FEAT].fillna(df[FEAT].median())
    preds = m["model"].predict(df[FEAT].values)
    df["predicted_price"] = preds.round(2)
    return df


def to_db_frame(df_pred):
    out = pd.DataFrame()
    out["house_id"] = df_pred[ID]
    for src, dst in DB_COLS.items():
        out[dst] = pd.to_numeric(df_pred[src], errors="coerce")
    out["predicted_price"] = pd.to_numeric(df_pred["predicted_price"], errors="coerce")
    return out


def save_results(df_pred):
    pcommon.ensure_table(TABLE, TABLE_DDL)
    return pcommon.save_df(TABLE, to_db_frame(df_pred), "house_id")


# -------- 查询 --------
def ensure_table():
    pcommon.ensure_table(TABLE, TABLE_DDL)


def query_all():
    ensure_table()
    return pcommon.read_all(TABLE, order_by="house_id")


def query_by_id(house_id):
    ensure_table()
    return pcommon.read_by(TABLE, "house_id", house_id)

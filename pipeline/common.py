# -*- coding: utf-8 -*-
"""
推理/入库管线公共工具：建表、写入（按主键 upsert）、查询。

跨后端可用（MySQL / SQLite），仅依赖 db 连接层。
按 Python 3.7 语法编写。
"""

import os
import sys

import pandas as pd
from sqlalchemy import text

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import db  # noqa: E402


def ensure_table(table, columns_ddl):
    """建表（若不存在）。columns_ddl 为列定义字符串（不含外层括号）。"""
    db.execute("CREATE TABLE IF NOT EXISTS {t} ({c})".format(t=table, c=columns_ddl))


def save_df(table, df, pk_col):
    """按主键 upsert：先删同主键旧行，再追加写入（MySQL / SQLite 通用）。"""
    if df is None or len(df) == 0:
        return 0
    engine = db.get_engine()
    with engine.begin() as conn:
        for pk_val in df[pk_col].tolist():
            conn.execute(
                text("DELETE FROM {t} WHERE {pk} = :v".format(t=table, pk=pk_col)),
                {"v": _py(pk_val)},
            )
        df.to_sql(table, conn, if_exists="append", index=False)
    return len(df)


def read_all(table, order_by=None):
    sql = "SELECT * FROM {t}".format(t=table)
    if order_by:
        sql += " ORDER BY {o}".format(o=order_by)
    return db.run_query(sql)


def read_by(table, col, value):
    return db.run_query(
        "SELECT * FROM {t} WHERE {c} = :v".format(t=table, c=col), {"v": _py(value)})


def read_where_in(table, col, values):
    if not values:
        return pd.DataFrame()
    marks = ", ".join(":v%d" % i for i in range(len(values)))
    params = {"v%d" % i: _py(v) for i, v in enumerate(values)}
    return db.run_query(
        "SELECT * FROM {t} WHERE {c} IN ({m})".format(t=table, c=col, m=marks), params)


def count_rows(table):
    try:
        return int(db.run_query("SELECT COUNT(*) AS n FROM {t}".format(t=table)).iloc[0]["n"])
    except Exception:
        return 0


def _py(v):
    """把 numpy 标量转成原生 Python 类型，避免驱动报错。"""
    try:
        import numpy as np
        if isinstance(v, np.generic):
            return v.item()
    except Exception:
        pass
    return v

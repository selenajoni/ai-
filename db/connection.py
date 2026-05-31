# -*- coding: utf-8 -*-
"""
数据库连接层 —— MySQL 为主，SQLite 兜底。

设计目标：
  1) 满足“使用 MySQL 数据库”的要求：默认连接 config.MYSQL 指定的 MySQL，
     并能在缺库时自动 CREATE DATABASE（与手工执行 schema.sql 等价）。
  2) 远程容器 / 无 MySQL 环境也能跑：连不上 MySQL 时自动回退到本地 SQLite。
  3) 上层调用方无需关心后端差异，统一用 run_query / execute。

仅依赖 SQLAlchemy + PyMySQL，按 Python 3.7 语法编写。
"""

import threading

import pandas as pd
from sqlalchemy import create_engine, text

import config

# ---- 模块级单例（懒加载 + 线程安全）----
_engine = None
_backend = None          # "mysql" / "sqlite"
_backend_detail = None   # 给界面展示的细节描述
_lock = threading.Lock()


def _try_mysql():
    """尝试建立 MySQL 引擎；成功返回 engine，失败返回 None。"""
    connect_args = {"connect_timeout": config.DB_CONNECT_TIMEOUT}
    # 1) 先连到服务器（不指定库），确保目标库存在
    server_engine = create_engine(
        config.mysql_url(with_db=False),
        connect_args=connect_args,
        pool_pre_ping=True,
    )
    db_name = config.MYSQL["database"]
    with server_engine.connect() as conn:
        conn.execute(text(
            "CREATE DATABASE IF NOT EXISTS `{db}` "
            "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci".format(db=db_name)
        ))
        try:
            conn.commit()  # SQLAlchemy 2.x 需要显式提交
        except Exception:
            pass
    server_engine.dispose()

    # 2) 再连到目标库，并做一次探活
    engine = create_engine(
        config.mysql_url(with_db=True),
        connect_args=connect_args,
        pool_pre_ping=True,
        pool_recycle=3600,
    )
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return engine


def _build_engine():
    """根据策略构建引擎：先 MySQL，失败再 SQLite。"""
    global _backend, _backend_detail
    # ---- 优先 MySQL ----
    try:
        engine = _try_mysql()
        _backend = "mysql"
        _backend_detail = "MySQL @ {host}:{port}/{db}".format(
            host=config.MYSQL["host"], port=config.MYSQL["port"],
            db=config.MYSQL["database"],
        )
        return engine
    except (KeyboardInterrupt, SystemExit):
        raise
    except BaseException as exc:  # noqa: BLE001
        # 用 BaseException 是为了兼容某些环境下 DB 驱动加载抛出的非标准异常
        # （例如本机 cryptography 的 rust 绑定损坏会抛 pyo3 PanicException，
        #  它继承自 BaseException 而非 Exception）。这些情况一律走 SQLite 兜底。
        mysql_error = (str(exc).split("\n")[0][:160] or exc.__class__.__name__)

    # ---- 兜底 SQLite ----
    if not config.ALLOW_SQLITE_FALLBACK:
        raise RuntimeError(
            "无法连接 MySQL，且已禁用 SQLite 兜底。请检查 config.MYSQL 配置。"
        )
    engine = create_engine(
        config.sqlite_url(),
        connect_args={"check_same_thread": False},
    )
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    _backend = "sqlite"
    _backend_detail = "SQLite 兜底（{path}）｜MySQL 不可用：{err}".format(
        path=config.SQLITE_PATH, err=mysql_error,
    )
    return engine


def get_engine():
    """返回全局唯一的 SQLAlchemy 引擎（懒加载）。"""
    global _engine
    if _engine is None:
        with _lock:
            if _engine is None:
                _engine = _build_engine()
    return _engine


def active_backend():
    """返回当前后端标识：'mysql' 或 'sqlite'。"""
    get_engine()
    return _backend


def backend_label():
    """返回供界面展示的后端描述。"""
    get_engine()
    return _backend_detail


# --------------------------------------------------------------------------
# 通用读写辅助
# --------------------------------------------------------------------------
def run_query(sql, params=None):
    """执行 SELECT，返回 DataFrame。"""
    engine = get_engine()
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params or {})


def execute(sql, params=None):
    """执行写操作（INSERT/UPDATE/DDL 等）。"""
    engine = get_engine()
    with engine.begin() as conn:  # begin() 自动提交/回滚
        conn.execute(text(sql), params or {})


def table_exists(table_name):
    """判断表是否存在（兼容 MySQL / SQLite）。"""
    from sqlalchemy import inspect
    engine = get_engine()
    try:
        return inspect(engine).has_table(table_name)
    except Exception:
        return False

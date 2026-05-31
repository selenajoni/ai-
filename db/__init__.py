# -*- coding: utf-8 -*-
"""数据库包：MySQL 为主，SQLite 兜底。"""
from .connection import (
    get_engine,
    active_backend,
    backend_label,
    run_query,
    execute,
    table_exists,
)

__all__ = [
    "get_engine",
    "active_backend",
    "backend_label",
    "run_query",
    "execute",
    "table_exists",
]

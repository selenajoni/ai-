# -*- coding: utf-8 -*-
"""
全局配置：路径、数据库连接、三大场景元信息。

数据库策略（用户已确认）：MySQL 为主 + SQLite 兜底。
  - 优先使用 MySQL（连接信息见下方 MYSQL，可被同名环境变量覆盖）；
  - 若 MySQL 不可连（无实例 / 网络不通 / 缺驱动），自动回退到本地 SQLite，
    保证任何环境都能直接运行，界面顶部会提示当前实际使用的数据库。

兼容性：本文件按 Python 3.7 语法编写。
"""

import os

# --------------------------------------------------------------------------
# 一、目录路径
# --------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")          # 原始数据（附件 1-6 的 CSV）
ARTIFACTS_DIR = os.path.join(BASE_DIR, "artifacts")  # 训练产物：模型 / 图表 / 指标
SQLITE_PATH = os.path.join(BASE_DIR, "app_fallback.db")  # 兜底数据库文件

for _d in (DATA_DIR, ARTIFACTS_DIR):
    if not os.path.isdir(_d):
        os.makedirs(_d)


# --------------------------------------------------------------------------
# 二、数据库配置（环境变量优先，便于部署时覆盖）
# --------------------------------------------------------------------------
MYSQL = {
    "host": os.environ.get("AISYS_DB_HOST", "127.0.0.1"),
    "port": int(os.environ.get("AISYS_DB_PORT", "3306")),
    "user": os.environ.get("AISYS_DB_USER", "root"),
    "password": os.environ.get("AISYS_DB_PASSWORD", "root"),
    "database": os.environ.get("AISYS_DB_NAME", "ai_three_scenes"),
    "charset": "utf8mb4",
}

# 是否允许在 MySQL 不可用时回退到 SQLite（用户选择：允许兜底）
ALLOW_SQLITE_FALLBACK = os.environ.get("AISYS_ALLOW_SQLITE", "1") == "1"

# 数据库连接探活超时（秒）
DB_CONNECT_TIMEOUT = int(os.environ.get("AISYS_DB_TIMEOUT", "4"))


def mysql_url(with_db=True):
    """构造 SQLAlchemy 用的 MySQL 连接串（驱动：PyMySQL）。"""
    m = MYSQL
    if with_db:
        tail = "/{db}".format(db=m["database"])
    else:
        tail = "/"
    return (
        "mysql+pymysql://{user}:{password}@{host}:{port}{tail}"
        "?charset={charset}".format(
            user=m["user"], password=m["password"], host=m["host"],
            port=m["port"], tail=tail, charset=m["charset"],
        )
    )


def sqlite_url():
    return "sqlite:///{path}".format(path=SQLITE_PATH)


# --------------------------------------------------------------------------
# 三、三大场景元信息（品牌、副标题、配色锚点，供 UI 与建模共享）
#     真实列名将在数据上传后补全到各自的 pipeline 模块中。
# --------------------------------------------------------------------------
APP_NAME = "智衡 · AI 三场景决策台"
APP_TAGLINE = "聚类分群 · 价格预测 · 复发研判"
APP_EDITION = "Editorial Edition"

# Editorial 主题色（与数据库无关，UI 用）
THEME = {
    "paper": "#FAF8F3",     # 米白纸面
    "ink": "#1A1A1A",       # 墨黑正文
    "ink_soft": "#55524C",  # 次级灰
    "accent": "#C0392B",    # 砖红强调
    "rule": "#E4DFD5",      # 分隔线
    "serif_zh": "'Noto Serif SC','Source Han Serif SC','Songti SC','SimSun',serif",
    "serif_en": "'Playfair Display','Source Serif 4',Georgia,serif",
}

SCENES = {
    "students": {
        "no": "01",
        "title": "学生群体划分",
        "kicker": "CLUSTERING / 无监督聚类",
        "summary": "依据考试成绩，将学生自动划分为 4 个特点各异的群体并打标签入库。",
        "task": "≥ 2 种算法，择优定型并说明理由。",
        "algos": "K-Means · 层次聚类 · 高斯混合 (GMM)",
        "n_groups": 4,
        "table": "students",
        "train_file": "Score_train.csv",   # 附件1：训练（无 ID）
        "new_file": "Score.csv",           # 附件2：待分群（含 sno）
        "feature_cols": ["Chinese", "Math"],
        "id_col": "sno",
    },
    "house": {
        "no": "02",
        "title": "房屋价格预测",
        "kicker": "REGRESSION / 回归预测",
        "summary": "依据历史房屋参数与成交价，预测新房屋的可能价格并入库。",
        "task": "≥ 3 种算法，择优定型并说明理由。",
        "algos": "线性/Ridge · 随机森林 · 梯度提升 (GBDT) · SVR",
        "table": "houses",
        "train_file": "House_Training.csv",  # 附件3：训练（含 X1、Y）
        "new_file": "House.csv",             # 附件4：待预测（含 house_id，无 X1、Y）
        # 仅用预测集也具备的特征（剔除 X1 交易日期）
        "feature_cols": [
            "X2 house age",
            "X3 distance to the nearest MRT station",
            "X4 number of convenience stores",
            "X5 latitude",
            "X6 longitude",
        ],
        "target_col": "Y house price of unit area",
        "id_col": "house_id",
    },
    "cancer": {
        "no": "03",
        "title": "癌症复发研判",
        "kicker": "CLASSIFICATION / 二分类",
        "summary": "依据体检与诊断指标，研判新病例是否存在癌症复发可能并入库。",
        "task": "≥ 3 种算法，择优定型并说明理由。",
        "algos": "逻辑回归 · SVM · 随机森林 · 梯度提升 (GBDT)",
        "table": "cancer_cases",
        "train_file": "breastcancertrain.txt",  # 附件5：训练（含 Class）
        "new_file": "Cancer.txt",               # 附件6：待研判（含 pno，无 Class）
        "feature_cols": [
            "age", "menopause", "tumor-size", "inv-nodes", "node-caps",
            "deg-malig", "breast", "breast-quad", "irradiat",
        ],
        "num_cols": ["deg-malig"],              # 数值（恶性程度 1/2/3）
        # 其余特征为类别型，做独热编码
        "target_col": "Class",
        "pos_label": "recurrence-events",       # 正类=复发
        "id_col": "pno",
    },
}

# 癌症场景：数据特征列 → 数据库列名（去连字符）
CANCER_DB_COLS = {
    "age": "age", "menopause": "menopause", "tumor-size": "tumor_size",
    "inv-nodes": "inv_nodes", "node-caps": "node_caps", "deg-malig": "deg_malig",
    "breast": "breast", "breast-quad": "breast_quad", "irradiat": "irradiat",
}


def data_path(filename):
    """返回 data/ 下某文件的绝对路径。"""
    return os.path.join(DATA_DIR, filename)


def has_file(filename):
    return os.path.isfile(os.path.join(DATA_DIR, filename))

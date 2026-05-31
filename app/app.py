# -*- coding: utf-8 -*-
"""
智衡 · AI 三场景决策台 —— Streamlit 前端入口（Editorial 杂志极简风）。

运行：  streamlit run app/app.py

说明：模型开发（训练/调参/选型）不属于用户功能，放在 models/ 中离线完成；
本前端只承载三大场景的“批量/单条录入 → 自动判别 → 入库 → 查询”用户功能。

当前为工程地基 + 界面外壳：建模与表单将在真实数据（附件1-6）上传后按真实列名补全。
按 Python 3.7 语法编写。
"""

import os
import sys
import datetime as dt

import streamlit as st

# 把仓库根目录与本目录都放上 sys.path，兼容多种启动方式
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import config           # noqa: E402

# theme 既可能作为包模块(app.theme)，也可能作为同目录模块(theme)导入
try:
    import theme        # noqa: E402  `streamlit run app/app.py` 时 app/ 在 sys.path
except ModuleNotFoundError:
    from app import theme  # type: ignore # noqa: E402

import db               # noqa: E402


# --------------------------------------------------------------------------
# 页面基础设置
# --------------------------------------------------------------------------
st.set_page_config(
    page_title=config.APP_NAME,
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="expanded",
)
theme.inject()


def data_status_chip(scene_key):
    """返回某场景两个附件的就绪情况文本。"""
    sc = config.SCENES[scene_key]
    train_ok = config.has_file(sc["train_file"])
    new_ok = config.has_file(sc["new_file"])
    return train_ok, new_ok


def awaiting_data_notice(scene_key):
    """统一的“等待数据上传”提示块。"""
    sc = config.SCENES[scene_key]
    train_ok, new_ok = data_status_chip(scene_key)
    theme.card(
        "数据待接入",
        "本场景的录入表单、模型推理与入库逻辑，将在真实数据上传后按其真实列名生成。"
        "请把训练数据放到 <code>data/{tf}</code>，把待预测数据放到 <code>data/{nf}</code>。"
        "<br/><br/>当前状态：训练数据 <b>{ts}</b>　·　待预测数据 <b>{ns}</b>".format(
            tf=sc["train_file"], nf=sc["new_file"],
            ts="✓ 已就绪" if train_ok else "○ 待上传",
            ns="✓ 已就绪" if new_ok else "○ 待上传",
        ),
        accent=True,
    )


# --------------------------------------------------------------------------
# 侧边栏：报头 + 目录式导航
# --------------------------------------------------------------------------
def sidebar():
    with st.sidebar:
        st.markdown(
            '<div style="font-family:var(--serif-zh);font-weight:900;font-size:1.5rem;'
            'border-top:3px solid #1A1A1A;padding-top:10px;">智衡 <span style="color:#C0392B">·</span> '
            'Equilibrium</div>'
            '<div style="font-size:.7rem;letter-spacing:.2em;text-transform:uppercase;'
            'color:#55524C;margin:6px 0 16px;">AI 三场景决策台</div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div style="font-size:.7rem;letter-spacing:.2em;color:#55524C;'
                    'text-transform:uppercase;margin-bottom:4px;">目录 · Contents</div>',
                    unsafe_allow_html=True)
        choice = st.radio(
            "导航",
            options=[
                "卷首 · 总览",
                "壹 · 学生群体划分",
                "贰 · 房屋价格预测",
                "叁 · 癌症复发研判",
                "尾 · 系统与数据库",
            ],
            label_visibility="collapsed",
        )

        st.markdown('<div class="ed-hr"></div>', unsafe_allow_html=True)

        # 数据库后端状态
        backend = db.active_backend()
        dot = "#2E7D32" if backend == "mysql" else "#C0392B"
        st.markdown(
            '<div style="font-size:.72rem;letter-spacing:.14em;text-transform:uppercase;'
            'color:#55524C;">数据库 · Storage</div>'
            '<div style="margin-top:6px;font-size:.9rem;">'
            '<span style="display:inline-block;width:8px;height:8px;border-radius:50%;'
            'background:{dot};margin-right:7px;"></span>{name}</div>'.format(
                dot=dot, name="MySQL" if backend == "mysql" else "SQLite（兜底）"),
            unsafe_allow_html=True,
        )

        # 数据就绪概览
        st.markdown('<div class="ed-hr"></div>', unsafe_allow_html=True)
        st.markdown('<div style="font-size:.72rem;letter-spacing:.14em;text-transform:uppercase;'
                    'color:#55524C;margin-bottom:6px;">数据 · Datasets</div>', unsafe_allow_html=True)
        for key in ("students", "house", "cancer"):
            sc = config.SCENES[key]
            t_ok, n_ok = data_status_chip(key)
            mark = "✓✓" if (t_ok and n_ok) else ("✓·" if t_ok else "··")
            st.markdown(
                '<div style="font-size:.82rem;color:#1A1A1A;padding:2px 0;">'
                '<span style="color:#C0392B;font-family:var(--serif-en);">{no}</span> '
                '{title} <span style="float:right;color:#55524C;">{mark}</span></div>'.format(
                    no=sc["no"], title=sc["title"], mark=mark),
                unsafe_allow_html=True,
            )

        st.markdown('<div class="ed-hr"></div>', unsafe_allow_html=True)
        st.caption("VOL.01 · Editorial Edition\nPython · scikit-learn · Streamlit · MySQL")
    return choice


# --------------------------------------------------------------------------
# 页面：卷首 · 总览
# --------------------------------------------------------------------------
def page_overview():
    today = dt.date.today().strftime("%Y 年 %m 月 %d 日")
    theme.masthead(date_str=today, issue="VOL. 01 · NO.1")

    theme.kicker("Editorial · 三场景智能决策")
    st.markdown(
        '<div style="font-family:var(--serif-zh);font-size:1.55rem;font-weight:700;'
        'line-height:1.5;max-width:780px;margin:6px 0 4px;">'
        '一套界面，三类智能：把<span style="color:#C0392B;">考试成绩</span>归并为群体、'
        '为<span style="color:#C0392B;">房屋参数</span>定价、对<span style="color:#C0392B;">体检指标</span>研判复发。'
        '</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<p style="color:#55524C;max-width:760px;">模型在后台离线训练与择优，前台只保留清晰的'
        '“录入 → 判别 → 入库 → 查询”用户动线。下方为三大栏目导览。</p>',
        unsafe_allow_html=True,
    )

    theme.stats([
        ("3", "应用场景 / Scenes", "聚类·回归·分类"),
        ("≥8", "AI 算法 / Models", "2 + 3 + 3"),
        ("4", "学生群体 / Groups", "Scene 01"),
        ("MySQL", "数据存储 / DB", "SQLite 兜底"),
    ])

    st.write("")
    cols = st.columns(3, gap="large")
    for col, key in zip(cols, ("students", "house", "cancer")):
        sc = config.SCENES[key]
        with col:
            st.markdown(
                '<div class="ed-card">'
                '<div style="font-family:var(--serif-en);font-weight:900;font-size:2.2rem;'
                'color:#C0392B;line-height:.9;">{no}</div>'
                '<p class="ct" style="margin-top:8px;">{title}</p>'
                '<div style="font-size:.68rem;letter-spacing:.18em;text-transform:uppercase;'
                'color:#55524C;margin-bottom:8px;">{kicker}</div>'
                '<div class="cd">{summary}</div>'
                '<div style="margin-top:12px;font-size:.8rem;color:#1A1A1A;">'
                '<b>算法</b>：{algos}<br/><b>要求</b>：{task}</div>'
                '</div>'.format(
                    no=sc["no"], title=sc["title"], kicker=sc["kicker"],
                    summary=sc["summary"], algos=sc["algos"], task=sc["task"]),
                unsafe_allow_html=True,
            )

    theme.rule()
    theme.quote("“模型开发不面向用户；面向用户的，是把复杂判别收敛成一次清爽的录入与一次可追溯的查询。”")

    theme.kicker("如何接入真实数据")
    c1, c2 = st.columns(2, gap="large")
    with c1:
        theme.card("第一步 · 放置数据", _datasets_help_html(), accent=False)
    with c2:
        theme.card("第二步 · 离线建模 → 上线",
                   "数据就位后运行 <code>models/</code> 下的训练脚本完成多算法对比与择优，"
                   "再回到本界面即可执行批量判别与入库查询。各场景的录入表单会依据真实列名自动生成。")

    theme.footer(db.backend_label())


def _datasets_help_html():
    rows = []
    for key in ("students", "house", "cancer"):
        sc = config.SCENES[key]
        rows.append(
            "<li><b>{title}</b>：训练 → <code>data/{tf}</code>；待预测 → <code>data/{nf}</code></li>".format(
                title=sc["title"], tf=sc["train_file"], nf=sc["new_file"]))
    return ("把附件 CSV 按下列文件名放进 <code>data/</code> 目录："
            "<ul style='margin:8px 0 0;padding-left:18px;line-height:1.9;'>"
            + "".join(rows) + "</ul>")


# --------------------------------------------------------------------------
# 场景页（外壳，等数据上传后补全推理/表单/入库）
# --------------------------------------------------------------------------
def _scene_workflow(scene_key):
    steps = [
        ("01", "批量 / 单条录入", "上传 CSV 或表单填写，按真实列名校验"),
        ("02", "自动预处理", "缺失值填充 · 标准化 / 归一化 · 编码"),
        ("03", "模型判别", config.SCENES[scene_key]["kicker"].split("/")[-1].strip()),
        ("04", "写入数据库", "带标签/预测/诊断结果落库（MySQL）"),
        ("05", "按编号 / 全量查询", "可追溯、可导出 CSV"),
    ]
    cells = []
    for no, t, d in steps:
        cells.append(
            '<div style="flex:1;min-width:150px;border-top:2px solid #1A1A1A;padding:10px 12px;">'
            '<div style="font-family:var(--serif-en);color:#C0392B;font-weight:700;">{no}</div>'
            '<div style="font-family:var(--serif-zh);font-weight:700;margin:2px 0;">{t}</div>'
            '<div style="font-size:.8rem;color:#55524C;">{d}</div></div>'.format(no=no, t=t, d=d))
    st.markdown('<div style="display:flex;gap:14px;flex-wrap:wrap;">{}</div>'.format("".join(cells)),
                unsafe_allow_html=True)


def page_scene(scene_key):
    sc = config.SCENES[scene_key]
    theme.section(sc["no"], sc["title"], sc["kicker"])
    theme.badges([(a.strip(), "red" if i == 0 else "") for i, a in enumerate(sc["algos"].split("·"))])
    st.markdown('<p style="color:#55524C;max-width:760px;margin-top:12px;">{}</p>'.format(sc["summary"]),
                unsafe_allow_html=True)

    theme.kicker("用户动线 · Workflow")
    _scene_workflow(scene_key)

    theme.rule()
    tab_in, tab_q = st.tabs(["⮕ 录入与判别", "⌕ 查询"])
    with tab_in:
        awaiting_data_notice(scene_key)
    with tab_q:
        awaiting_data_notice(scene_key)

    theme.footer(db.backend_label())


# --------------------------------------------------------------------------
# 尾 · 系统与数据库
# --------------------------------------------------------------------------
def page_system():
    theme.section("尾", "系统与数据库", "SYSTEM / STORAGE")

    backend = db.active_backend()
    theme.stats([
        ("MySQL" if backend == "mysql" else "SQLite", "当前后端", "兜底已启用" if backend == "sqlite" else "主库"),
        (config.MYSQL["host"], "MySQL Host", "端口 {}".format(config.MYSQL["port"])),
        (config.MYSQL["database"], "数据库名", ""),
        ("utf8mb4", "字符集", ""),
    ])

    st.write("")
    theme.card("连接说明", db.backend_label())

    theme.kicker("数据表 · Tables")
    tables = []
    for key in ("students", "house", "cancer"):
        tname = config.SCENES[key]["table"]
        exists = db.table_exists(tname)
        tables.append((config.SCENES[key]["title"], tname, "存在" if exists else "未创建"))
    import pandas as pd
    st.dataframe(
        pd.DataFrame(tables, columns=["场景", "数据表", "状态"]),
        use_container_width=True, hide_index=True,
    )

    theme.card("MySQL 手工建库（满足“可手工创建数据库及数据表”的要求）",
               "数据上传、确定真实列名后，将在 <code>db/schema.sql</code> 提供完整 DDL，"
               "可直接在 MySQL 客户端执行；程序首次运行也会自动建库建表。")

    theme.footer(db.backend_label())


# --------------------------------------------------------------------------
# 路由
# --------------------------------------------------------------------------
def main():
    choice = sidebar()
    if choice.startswith("卷首"):
        page_overview()
    elif choice.startswith("壹"):
        page_scene("students")
    elif choice.startswith("贰"):
        page_scene("house")
    elif choice.startswith("叁"):
        page_scene("cancer")
    else:
        page_system()


if __name__ == "__main__":
    main()

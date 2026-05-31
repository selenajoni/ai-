# -*- coding: utf-8 -*-
"""
智衡 · AI 三场景决策台 —— Streamlit 前端入口（Editorial 杂志极简风）。

运行：  streamlit run app/app.py

模型开发（训练/调参/选型）属离线工作，放在 models/，不在本界面进行；
前端只承载三大场景的“批量/单条录入 → 自动判别 → 入库 → 查询”用户功能。
按 Python 3.7 语法编写。
"""

import os
import io
import sys
import datetime as dt

import pandas as pd
import streamlit as st

# 把仓库根目录与本目录都放上 sys.path，兼容多种启动方式
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (ROOT, HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import config           # noqa: E402

try:
    import theme        # noqa: E402  `streamlit run app/app.py` 时 app/ 在 sys.path
except ModuleNotFoundError:
    from app import theme  # type: ignore # noqa: E402

import db               # noqa: E402
from pipeline import students as stu_pipe  # noqa: E402
from pipeline import house as house_pipe   # noqa: E402
from pipeline import cancer as cancer_pipe  # noqa: E402


st.set_page_config(
    page_title=config.APP_NAME, page_icon="◆",
    layout="wide", initial_sidebar_state="expanded",
)
theme.inject()


# ======================================================================
# 通用小工具
# ======================================================================
def read_uploaded_csv(uploaded):
    """稳健读取上传的 CSV（自动尝试编码）。"""
    raw = uploaded.getvalue()
    for enc in ("utf-8-sig", "utf-8", "gbk", "gb18030", "latin1"):
        try:
            return pd.read_csv(io.BytesIO(raw), encoding=enc)
        except Exception:
            continue
    return pd.read_csv(io.BytesIO(raw))


def download_csv_button(df, filename, label="导出 CSV"):
    st.download_button(
        label, df.to_csv(index=False).encode("utf-8-sig"),
        file_name=filename, mime="text/csv",
    )


def resolve_input(state_key, uploaded, use_demo, demo_path):
    """把“上传/载入演示”得到的数据持久化到 session_state，跨 rerun 保留。

    （否则点击“执行”按钮时本次 rerun 的载入按钮已复位，数据会丢失。）
    """
    if uploaded is not None:
        st.session_state[state_key] = read_uploaded_csv(uploaded)
    elif use_demo:
        st.session_state[state_key] = pd.read_csv(demo_path)
    return st.session_state.get(state_key)


def data_status_chip(scene_key):
    sc = config.SCENES[scene_key]
    return config.has_file(sc["train_file"]), config.has_file(sc["new_file"])


def show_image_if_exists(scene_key, name, caption=""):
    p = os.path.join(config.ARTIFACTS_DIR, scene_key, name)
    if os.path.isfile(p):
        st.image(p, caption=caption, use_container_width=True)


# ======================================================================
# 侧边栏：报头 + 目录式导航
# ======================================================================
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


# ======================================================================
# 卷首 · 总览
# ======================================================================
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
        ("12", "AI 算法 / Models", "3 + 5 + 4"),
        ("4", "学生群体 / Groups", "Scene 01"),
        ("MySQL", "数据存储 / DB", "SQLite 兜底"),
    ])

    st.write("")
    cols = st.columns(3, gap="large")
    for col, key in zip(cols, ("students", "house", "cancer")):
        sc = config.SCENES[key]
        t_ok, n_ok = data_status_chip(key)
        ready = "● 已就绪" if (t_ok and n_ok) else "○ 待数据"
        ready_color = "#2E7D32" if (t_ok and n_ok) else "#55524C"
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
                '<div style="margin-top:10px;font-size:.78rem;color:{rc};font-weight:600;">{ready}</div>'
                '</div>'.format(
                    no=sc["no"], title=sc["title"], kicker=sc["kicker"],
                    summary=sc["summary"], algos=sc["algos"], task=sc["task"],
                    ready=ready, rc=ready_color),
                unsafe_allow_html=True,
            )

    theme.rule()
    theme.quote("“模型开发不面向用户；面向用户的，是把复杂判别收敛成一次清爽的录入与一次可追溯的查询。”")
    theme.footer(db.backend_label())


# ======================================================================
# 场景标题 + 模型摘要（共用）
# ======================================================================
def scene_header(scene_key):
    sc = config.SCENES[scene_key]
    theme.section(sc["no"], sc["title"], sc["kicker"])
    theme.badges([(a.strip(), "red" if i == 0 else "")
                  for i, a in enumerate(sc["algos"].split("·"))])
    st.markdown('<p style="color:#55524C;max-width:760px;margin-top:12px;">{}</p>'.format(
        sc["summary"]), unsafe_allow_html=True)


# ======================================================================
# 壹 · 学生群体划分（聚类，已接入真实数据）
# ======================================================================
def page_students():
    scene_header("students")
    try:
        info = stu_pipe.model_info()
    except Exception as e:
        st.error("模型加载失败：%s" % e); return

    sel = info.get("selected", "K-Means")
    profiles = info.get("profiles", {})
    theme.stats([
        (sel, "最优模型", "Silhouette 最高"),
        ("%d" % info.get("k", 4), "群体数 / Groups", ""),
        ("%d" % info.get("n_train", 0), "训练样本", ""),
        ("%.3f" % info.get("comparison", {}).get(sel, {}).get("silhouette", 0), "轮廓系数", ""),
    ])

    tab_in, tab_q, tab_m = st.tabs(["⮕ 录入与分群", "⌕ 查询", "❖ 模型说明"])

    # ---------- 录入与分群 ----------
    with tab_in:
        theme.kicker("批量录入 · 自动分群入库")
        st.write("上传含 **sno, Chinese, Math** 列的成绩 CSV；或直接载入附件2（Score.csv）演示。")
        c1, c2 = st.columns([3, 2])
        with c1:
            up = st.file_uploader("上传学生成绩 CSV", type=["csv"], key="stu_up")
        with c2:
            use_demo = st.button("载入附件2（Score.csv）", key="stu_demo")

        df_in = resolve_input("stu_df", up, use_demo,
                              config.data_path(config.SCENES["students"]["new_file"]))
        if df_in is not None:
            st.markdown('<div class="ed-hr"></div>', unsafe_allow_html=True)
            st.caption("待分群数据预览（共 %d 行）" % len(df_in))
            st.dataframe(df_in.head(12), use_container_width=True, hide_index=True)
            if st.button("执行分群并写入数据库", type="primary", key="stu_run"):
                try:
                    pred = stu_pipe.predict(df_in)
                    n = stu_pipe.save_results(pred)
                    st.success("已完成分群并入库 %d 条（按学号 upsert，重复学号自动更新）。" % n)
                    a, b = st.columns([3, 2])
                    with a:
                        st.caption("分群结果")
                        st.dataframe(pred[[stu_pipe.ID, "Chinese", "Math",
                                           "cluster_id", "group_label"]],
                                     use_container_width=True, hide_index=True, height=320)
                    with b:
                        st.caption("成绩散点（按群体着色）")
                        st.scatter_chart(pred, x="Chinese", y="Math", color="group_label",
                                         height=320)
                    st.caption("各群体人数")
                    st.bar_chart(pred["group_label"].value_counts(), height=220, color="#C0392B")
                    download_csv_button(pred, "students_clustered.csv", "导出分群结果 CSV")
                except Exception as e:
                    st.error("分群失败：%s" % e)

        st.markdown('<div class="ed-hr"></div>', unsafe_allow_html=True)
        theme.kicker("单条录入")
        with st.form("stu_single"):
            cc = st.columns(3)
            sno = cc[0].number_input("学号 sno", min_value=1, value=99001, step=1)
            chinese = cc[1].number_input("语文 Chinese", 0, 150, 85)
            math = cc[2].number_input("数学 Math", 0, 150, 80)
            ok = st.form_submit_button("判别并入库", type="primary")
        if ok:
            one = pd.DataFrame([{stu_pipe.ID: int(sno), "Chinese": chinese, "Math": math}])
            pred = stu_pipe.predict(one)
            stu_pipe.save_results(pred)
            lab = pred.iloc[0]["group_label"]
            cid = int(pred.iloc[0]["cluster_id"])
            desc = stu_pipe.get_model()["label_map"][cid]["desc"]
            theme.card("学号 %d → %s" % (int(sno), lab),
                       "语文 %d · 数学 %d　|　%s（已写入数据库）" % (chinese, math, desc),
                       accent=True)

    # ---------- 查询 ----------
    with tab_q:
        total = len(stu_pipe.query_all())
        if total == 0:
            st.info("数据库暂无学生记录，请先在「录入与分群」中执行一次分群入库。")
        else:
            theme.kicker("按群体标签查询")
            g = st.selectbox("群体标签", stu_pipe.group_options(), key="stu_qg")
            dfg = stu_pipe.query_by_group(g)
            st.caption("『%s』群体共 %d 人" % (g, len(dfg)))
            st.dataframe(dfg, use_container_width=True, hide_index=True, height=260)
            download_csv_button(dfg, "group_%s.csv" % g, "导出该群体 CSV")

            st.markdown('<div class="ed-hr"></div>', unsafe_allow_html=True)
            theme.kicker("按学号查询")
            qs = st.number_input("输入学号 sno", min_value=1, value=10007, step=1, key="stu_qs")
            if st.button("查询该学生", key="stu_qbtn"):
                d = stu_pipe.query_by_sno(int(qs))
                if len(d) == 0:
                    st.warning("未找到学号 %d。" % int(qs))
                else:
                    r = d.iloc[0]
                    theme.card("学号 %s → %s" % (r["sno"], r["group_label"]),
                               "语文 %s · 数学 %s · 群体编号 C%s" % (
                                   r["chinese"], r["math"], r["cluster_id"]), accent=True)

            st.markdown('<div class="ed-hr"></div>', unsafe_allow_html=True)
            theme.kicker("全量查询")
            dfall = stu_pipe.query_all()
            st.dataframe(dfall, use_container_width=True, hide_index=True, height=300)
            download_csv_button(dfall, "students_all.csv", "导出全部 CSV")

    # ---------- 模型说明 ----------
    with tab_m:
        theme.quote(info.get("reason", ""))
        comp = info.get("comparison", {})
        if comp:
            dfc = pd.DataFrame(comp).T.rename(columns={
                "silhouette": "轮廓系数↑", "calinski_harabasz": "CH↑", "davies_bouldin": "DB↓"})
            dfc.insert(0, "算法", dfc.index)
            st.caption("三种算法对比（k=4）")
            st.dataframe(dfc.round(3), use_container_width=True, hide_index=True)
        c1, c2 = st.columns(2)
        with c1:
            show_image_if_exists("students", "clusters.png", "聚类散点（含质心）")
            show_image_if_exists("students", "k_scan.png", "簇数 k 的选择")
        with c2:
            show_image_if_exists("students", "algo_compare.png", "算法对比（Silhouette）")
        st.caption("群体画像")
        for cid in sorted(profiles, key=lambda x: int(x)):
            p = profiles[cid]
            mean_txt = " · ".join("%s %.1f" % (k, v) for k, v in p["mean"].items())
            theme.card("C%s · %s（%d 人）" % (cid, p["label"], p["count"]),
                       "%s　|　均值：%s" % (p["desc"], mean_txt))

    theme.footer(db.backend_label())


# ======================================================================
# 贰 · 房屋价格预测（回归，已接入真实数据）
# ======================================================================
def page_house():
    scene_header("house")
    try:
        info = house_pipe.model_info()
    except Exception as e:
        st.error("模型加载失败：%s" % e); return

    sel = info.get("selected", "随机森林")
    fin = info.get("final", {})
    theme.stats([
        (sel, "最优模型", "CV R² 最高"),
        ("%.3f" % fin.get("R2", 0), "R² ↑", ""),
        ("%.2f" % fin.get("RMSE", 0), "RMSE ↓", ""),
        ("%.2f" % fin.get("MAE", 0), "MAE ↓", ""),
    ])

    tab_in, tab_q, tab_m = st.tabs(["⮕ 录入与预测", "⌕ 查询", "❖ 模型说明"])
    feat = house_pipe.FEAT

    # ---------- 录入与预测 ----------
    with tab_in:
        theme.kicker("批量录入 · 自动预测入库")
        st.write("上传含 **house_id 及 X2–X6** 列的房屋 CSV；或直接载入附件4（House.csv）演示。")
        c1, c2 = st.columns([3, 2])
        with c1:
            up = st.file_uploader("上传房屋参数 CSV", type=["csv"], key="h_up")
        with c2:
            use_demo = st.button("载入附件4（House.csv）", key="h_demo")

        df_in = resolve_input("h_df", up, use_demo,
                              config.data_path(config.SCENES["house"]["new_file"]))
        if df_in is not None:
            st.caption("待预测数据预览（共 %d 行）" % len(df_in))
            st.dataframe(df_in.head(12), use_container_width=True, hide_index=True)
            if st.button("执行预测并写入数据库", type="primary", key="h_run"):
                try:
                    pred = house_pipe.predict(df_in)
                    n = house_pipe.save_results(pred)
                    st.success("已完成价格预测并入库 %d 条。" % n)
                    show_cols = [house_pipe.ID] + feat + ["predicted_price"]
                    st.dataframe(pred[show_cols], use_container_width=True,
                                 hide_index=True, height=320)
                    st.caption("各房屋预测单价")
                    st.bar_chart(pred.set_index(house_pipe.ID)["predicted_price"],
                                 height=240, color="#C0392B")
                    download_csv_button(pred[show_cols], "house_predicted.csv", "导出预测结果 CSV")
                except Exception as e:
                    st.error("预测失败：%s" % e)

        st.markdown('<div class="ed-hr"></div>', unsafe_allow_html=True)
        theme.kicker("单条录入")
        with st.form("h_single"):
            cc = st.columns(3)
            hid = cc[0].number_input("房屋编号 house_id", min_value=1, value=99001, step=1)
            age = cc[1].number_input("房龄 X2", 0.0, 100.0, 15.0, step=0.1)
            mrt = cc[2].number_input("距地铁 X3(米)", 0.0, 8000.0, 300.0, step=1.0)
            cc2 = st.columns(3)
            store = cc2[0].number_input("便利店数 X4", 0, 30, 5)
            lat = cc2[1].number_input("纬度 X5", 24.0, 25.5, 24.97, format="%.5f")
            lon = cc2[2].number_input("经度 X6", 121.0, 122.5, 121.54, format="%.5f")
            ok = st.form_submit_button("预测并入库", type="primary")
        if ok:
            row = {house_pipe.ID: int(hid), feat[0]: age, feat[1]: mrt,
                   feat[2]: store, feat[3]: lat, feat[4]: lon}
            pred = house_pipe.predict(pd.DataFrame([row]))
            house_pipe.save_results(pred)
            price = float(pred.iloc[0]["predicted_price"])
            theme.card("房屋 %d → 预测单价 %.2f" % (int(hid), price),
                       "房龄 %.1f · 距地铁 %.0f 米 · 便利店 %d 家（已写入数据库）" % (
                           age, mrt, store), accent=True)

    # ---------- 查询 ----------
    with tab_q:
        total = len(house_pipe.query_all())
        if total == 0:
            st.info("数据库暂无房屋记录，请先在「录入与预测」中执行一次预测入库。")
        else:
            theme.kicker("按房屋编号查询")
            qid = st.number_input("输入房屋编号 house_id", min_value=1, value=20003, step=1, key="h_qid")
            if st.button("查询该房屋", key="h_qbtn"):
                d = house_pipe.query_by_id(int(qid))
                if len(d) == 0:
                    st.warning("未找到房屋编号 %d。" % int(qid))
                else:
                    r = d.iloc[0]
                    theme.card("房屋 %s → 预测单价 %.2f" % (r["house_id"], r["predicted_price"]),
                               "房龄 %s · 距地铁 %s 米 · 便利店 %s 家 · 经纬度(%.4f, %.4f)" % (
                                   r["x2_house_age"], r["x3_distance_mrt"],
                                   r["x4_convenience_stores"], r["x5_latitude"],
                                   r["x6_longitude"]), accent=True)

            st.markdown('<div class="ed-hr"></div>', unsafe_allow_html=True)
            theme.kicker("全量查询")
            dfall = house_pipe.query_all()
            st.dataframe(dfall, use_container_width=True, hide_index=True, height=320)
            download_csv_button(dfall, "houses_all.csv", "导出全部 CSV")

    # ---------- 模型说明 ----------
    with tab_m:
        theme.quote(info.get("reason", ""))
        if info.get("tuned_params"):
            st.caption("最优模型调参结果：%s" % info["tuned_params"])
        comp = info.get("comparison", {})
        if comp:
            dfc = pd.DataFrame(comp).T
            keep = [c for c in ["R2", "RMSE", "MAE"] if c in dfc.columns]
            dfc = dfc[keep].rename(columns={"R2": "R²↑", "RMSE": "RMSE↓", "MAE": "MAE↓"})
            dfc.insert(0, "算法", dfc.index)
            st.caption("5 种算法 5 折交叉验证对比")
            st.dataframe(dfc.round(3), use_container_width=True, hide_index=True)
        c1, c2 = st.columns(2)
        with c1:
            show_image_if_exists("house", "model_compare.png", "模型对比（R² / RMSE）")
            show_image_if_exists("house", "residuals.png", "残差分布")
        with c2:
            show_image_if_exists("house", "pred_vs_actual.png", "预测 vs 真实（出折）")
            show_image_if_exists("house", "importance.png", "特征重要性")

    theme.footer(db.backend_label())


# ======================================================================
# 叁 · 癌症复发研判（二分类，已接入真实数据）
# ======================================================================
def page_cancer():
    scene_header("cancer")
    try:
        info = cancer_pipe.model_info()
    except Exception as e:
        st.error("模型加载失败：%s" % e); return

    sel = info.get("selected", "随机森林")
    fin = info.get("final", {})
    theme.stats([
        (sel, "最优模型", "AUC-ROC 最高"),
        ("%.3f" % fin.get("roc_auc", 0), "AUC ↑", ""),
        ("%.3f" % fin.get("f1", 0), "F1 ↑", ""),
        ("%.3f" % fin.get("recall", 0), "召回率 ↑", ""),
    ])

    tab_in, tab_q, tab_m = st.tabs(["⮕ 录入与研判", "⌕ 查询", "❖ 模型说明"])
    FEAT = cancer_pipe.FEAT
    lv = cancer_pipe.levels()

    # ---------- 录入与研判 ----------
    with tab_in:
        theme.kicker("批量录入 · 自动研判入库")
        st.write("上传含 **pno 及体检指标** 列的 CSV/TXT；或直接载入附件6（Cancer.txt）演示。")
        c1, c2 = st.columns([3, 2])
        with c1:
            up = st.file_uploader("上传病例数据 CSV/TXT", type=["csv", "txt"], key="c_up")
        with c2:
            use_demo = st.button("载入附件6（Cancer.txt）", key="c_demo")

        df_in = resolve_input("c_df", up, use_demo,
                              config.data_path(config.SCENES["cancer"]["new_file"]))
        if df_in is not None:
            st.caption("待研判数据预览（共 %d 行）" % len(df_in))
            st.dataframe(df_in.head(12), use_container_width=True, hide_index=True)
            if st.button("执行研判并写入数据库", type="primary", key="c_run"):
                try:
                    pred = cancer_pipe.predict(df_in)
                    n = cancer_pipe.save_results(pred)
                    st.success("已完成复发研判并入库 %d 条。" % n)
                    show = [cancer_pipe.ID, "age", "tumor-size", "inv-nodes", "deg-malig",
                            "recurrence_label", "recur_proba"]
                    st.dataframe(pred[show], use_container_width=True, hide_index=True, height=320)
                    a, b = st.columns(2)
                    with a:
                        st.caption("研判结果分布")
                        st.bar_chart(pred["recurrence_label"].value_counts(),
                                     height=240, color="#C0392B")
                    with b:
                        st.caption("各病例复发概率")
                        st.bar_chart(pred.set_index(cancer_pipe.ID)["recur_proba"],
                                     height=240, color="#1A1A1A")
                    download_csv_button(pred[show], "cancer_diagnosed.csv", "导出研判结果 CSV")
                except Exception as e:
                    st.error("研判失败：%s" % e)

        st.markdown('<div class="ed-hr"></div>', unsafe_allow_html=True)
        theme.kicker("单条录入")
        with st.form("c_single"):
            pno = st.number_input("病例编号 pno", min_value=1, value=99001, step=1)
            cols = st.columns(3)
            vals = {}
            for i, f in enumerate(FEAT):
                opts = lv.get(f, [])
                vals[f] = cols[i % 3].selectbox(f, opts, key="c_%s" % f) if opts \
                    else cols[i % 3].text_input(f, key="c_%s" % f)
            ok = st.form_submit_button("研判并入库", type="primary")
        if ok:
            row = {cancer_pipe.ID: int(pno)}
            row.update(vals)
            pred = cancer_pipe.predict(pd.DataFrame([row]))
            cancer_pipe.save_results(pred)
            r = pred.iloc[0]
            accent = int(r["recurrence"]) == 1
            theme.card("病例 %d → %s（复发概率 %.1f%%）" % (
                int(pno), r["recurrence_label"], float(r["recur_proba"]) * 100),
                "%s · 肿瘤 %s · 受累淋巴结 %s · 恶性度 %s（已写入数据库）" % (
                    vals.get("age", ""), vals.get("tumor-size", ""),
                    vals.get("inv-nodes", ""), vals.get("deg-malig", "")),
                accent=accent)

    # ---------- 查询 ----------
    with tab_q:
        total = len(cancer_pipe.query_all())
        if total == 0:
            st.info("数据库暂无病例记录，请先在「录入与研判」中执行一次研判入库。")
        else:
            theme.kicker("按病例编号查询")
            qid = st.number_input("输入病例编号 pno", min_value=1, value=1009, step=1, key="c_qid")
            if st.button("查询该病例", key="c_qbtn"):
                d = cancer_pipe.query_by_pno(int(qid))
                if len(d) == 0:
                    st.warning("未找到病例编号 %d。" % int(qid))
                else:
                    r = d.iloc[0]
                    theme.card("病例 %s → %s（复发概率 %.1f%%）" % (
                        r["pno"], r["recurrence_label"], float(r["recur_proba"]) * 100),
                        "年龄 %s · 绝经 %s · 肿瘤 %s · 受累淋巴结 %s · 淋巴结包膜 %s · "
                        "恶性度 %s · 患侧 %s · 象限 %s · 放疗 %s" % (
                            r["age"], r["menopause"], r["tumor_size"], r["inv_nodes"],
                            r["node_caps"], r["deg_malig"], r["breast"],
                            r["breast_quad"], r["irradiat"]),
                        accent=int(r["recurrence"]) == 1)

            st.markdown('<div class="ed-hr"></div>', unsafe_allow_html=True)
            theme.kicker("全量查询")
            dfall = cancer_pipe.query_all()
            st.dataframe(dfall, use_container_width=True, hide_index=True, height=320)
            download_csv_button(dfall, "cancer_all.csv", "导出全部 CSV")

    # ---------- 模型说明 ----------
    with tab_m:
        theme.quote(info.get("reason", ""))
        if info.get("tuned_params"):
            st.caption("最优模型调参结果：%s" % info["tuned_params"])
        comp = info.get("comparison", {})
        if comp:
            dfc = pd.DataFrame(comp).T
            order = ["accuracy", "precision", "recall", "f1", "roc_auc"]
            dfc = dfc[[c for c in order if c in dfc.columns]].rename(columns={
                "accuracy": "准确率", "precision": "精确率", "recall": "召回率",
                "f1": "F1", "roc_auc": "AUC"})
            dfc.insert(0, "算法", dfc.index)
            st.caption("4 种算法 5 折交叉验证对比")
            st.dataframe(dfc.round(3), use_container_width=True, hide_index=True)
        c1, c2 = st.columns(2)
        with c1:
            show_image_if_exists("cancer", "roc.png", "ROC 曲线（出折）")
            show_image_if_exists("cancer", "confusion.png", "混淆矩阵（最优模型）")
        with c2:
            show_image_if_exists("cancer", "model_compare.png", "模型对比（AUC/F1/Acc）")
            show_image_if_exists("cancer", "importance.png", "特征重要性")

    theme.footer(db.backend_label())


# ======================================================================
# 尾 · 系统与数据库
# ======================================================================
def page_system():
    theme.section("尾", "系统与数据库", "SYSTEM / STORAGE")
    backend = db.active_backend()
    theme.stats([
        ("MySQL" if backend == "mysql" else "SQLite", "当前后端",
         "兜底已启用" if backend == "sqlite" else "主库"),
        (config.MYSQL["host"], "MySQL Host", "端口 %d" % config.MYSQL["port"]),
        (config.MYSQL["database"], "数据库名", ""),
        ("utf8mb4", "字符集", ""),
    ])
    st.write("")
    theme.card("连接说明", db.backend_label())

    theme.kicker("数据表 · Tables")
    rows = []
    counts = {"students": _safe_count(stu_pipe.query_all),
              "house": _safe_count(house_pipe.query_all),
              "cancer": _safe_count(cancer_pipe.query_all)}
    for key in ("students", "house", "cancer"):
        tname = config.SCENES[key]["table"]
        exists = db.table_exists(tname)
        cnt = counts[key]
        rows.append((config.SCENES[key]["title"], tname,
                     "存在" if exists else "未创建",
                     "" if cnt is None else str(cnt)))
    st.dataframe(pd.DataFrame(rows, columns=["场景", "数据表", "状态", "记录数"]),
                 use_container_width=True, hide_index=True)

    theme.card("MySQL 手工建库建表",
               "完整 DDL 见 <code>db/schema.sql</code>，可直接在 MySQL 客户端执行；"
               "程序首次运行也会自动建库建表（满足“可手工创建数据库及数据表”的要求）。")
    theme.footer(db.backend_label())


def _safe_count(fn):
    try:
        return len(fn())
    except Exception:
        return 0


# ======================================================================
# 路由
# ======================================================================
def main():
    choice = sidebar()
    if choice.startswith("卷首"):
        page_overview()
    elif choice.startswith("壹"):
        page_students()
    elif choice.startswith("贰"):
        page_house()
    elif choice.startswith("叁"):
        page_cancer()
    else:
        page_system()


if __name__ == "__main__":
    main()

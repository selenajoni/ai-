# -*- coding: utf-8 -*-
"""
Editorial 主题 —— 杂志极简风的自定义视觉系统。

不走 Streamlit 默认面板：米白纸面 + 大号衬线标题 + 墨黑正文 + 砖红强调 +
发丝分隔线 + 大量留白 + 编号栏目（01/02/03）。所有样式以注入 CSS 实现，
并提供一组排版组件（报头 / 栏目标题 / 数据块 / 卡片 / 引文 等）。

按 Python 3.7 语法编写。
"""

import streamlit as st

import config

T = config.THEME

# --------------------------------------------------------------------------
# 核心 CSS（一次性注入）
# --------------------------------------------------------------------------
_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,500;0,700;0,900;1,500&family=Noto+Serif+SC:wght@400;500;600;700;900&family=Inter:wght@400;500;600&display=swap');

:root {{
  --paper:{paper}; --ink:{ink}; --ink-soft:{ink_soft};
  --accent:{accent}; --rule:{rule};
  --serif-zh:{serif_zh}; --serif-en:{serif_en};
  --sans:'Inter','PingFang SC','Microsoft YaHei',sans-serif;
}}

/* ---- 全局纸面 ---- */
.stApp {{
  background:
    radial-gradient(1200px 600px at 100% -5%, #FFFDF8 0%, rgba(255,253,248,0) 55%),
    var(--paper);
  color: var(--ink);
}}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stToolbar"] {{ right: 1.2rem; }}
#MainMenu, footer, [data-testid="stStatusWidget"] {{ visibility: hidden; }}

/* 内容区：收窄宽度、增大留白，像杂志版心 */
.block-container, [data-testid="stMainBlockContainer"] {{
  max-width: 1080px;
  padding-top: 2.2rem;
  padding-bottom: 4rem;
}}

/* ---- 正文与标题字体 ---- */
html, body, [class*="css"], .stMarkdown, p, li, label, span, div {{
  font-family: var(--sans);
}}
.stMarkdown p {{ color: var(--ink); line-height: 1.85; font-size: 1.02rem; }}
h1, h2, h3, h4 {{
  font-family: var(--serif-zh);
  color: var(--ink);
  letter-spacing: .2px;
  font-weight: 700;
}}

/* ============ 自定义排版组件 ============ */

/* 报头 / 刊名 */
.ed-masthead {{
  border-top: 3px solid var(--ink);
  border-bottom: 1px solid var(--rule);
  padding: 18px 0 14px;
  margin-bottom: 26px;
}}
.ed-masthead .row {{ display:flex; align-items:flex-end; justify-content:space-between; gap:20px; flex-wrap:wrap; }}
.ed-title {{
  font-family: var(--serif-zh);
  font-weight: 900;
  font-size: 2.7rem;
  line-height: 1.05;
  margin: 0;
  letter-spacing: 1px;
}}
.ed-title .en {{ font-family: var(--serif-en); font-style: italic; color: var(--accent); }}
.ed-meta {{
  text-align: right;
  font-family: var(--sans);
  font-size: .72rem;
  letter-spacing: .22em;
  text-transform: uppercase;
  color: var(--ink-soft);
  line-height: 1.8;
}}
.ed-tagline {{
  font-family: var(--serif-en);
  font-style: italic;
  font-size: 1.05rem;
  color: var(--ink-soft);
  margin-top: 8px;
}}

/* 眉题 kicker：小号大写 + 字距 + 红点 */
.ed-kicker {{
  display:inline-flex; align-items:center; gap:9px;
  font-size:.72rem; letter-spacing:.26em; text-transform:uppercase;
  color:var(--accent); font-weight:600; margin-bottom:10px;
}}
.ed-kicker::before {{ content:""; width:7px; height:7px; background:var(--accent); border-radius:50%; display:inline-block; }}

/* 栏目标题：超大编号 + 标题 + 发丝线 */
.ed-section {{ margin: 30px 0 18px; }}
.ed-section .head {{ display:flex; align-items:baseline; gap:18px; }}
.ed-section .no {{
  font-family: var(--serif-en);
  font-weight: 900;
  font-size: 3.1rem;
  line-height: .8;
  color: var(--accent);
  opacity:.92;
}}
.ed-section .titles {{ flex:1; }}
.ed-section .titles .t {{ font-family:var(--serif-zh); font-weight:800; font-size:1.7rem; margin:0; }}
.ed-section .titles .k {{ font-size:.72rem; letter-spacing:.22em; text-transform:uppercase; color:var(--ink-soft); margin-top:4px; }}
.ed-section .rule {{ height:1px; background:var(--rule); margin-top:14px; }}

/* 发丝分隔线 */
.ed-hr {{ height:1px; background:var(--rule); border:0; margin:26px 0; }}
.ed-hr.thick {{ height:3px; background:var(--ink); }}

/* 数据块（替代默认 metric 观感的栏目化统计） */
.ed-stats {{ display:flex; gap:0; border-top:1px solid var(--rule); border-bottom:1px solid var(--rule); }}
.ed-stat {{ flex:1; padding:16px 18px; border-right:1px solid var(--rule); }}
.ed-stat:last-child {{ border-right:0; }}
.ed-stat .v {{ font-family:var(--serif-en); font-weight:700; font-size:2rem; color:var(--ink); line-height:1; }}
.ed-stat .v .unit {{ font-size:.9rem; color:var(--ink-soft); margin-left:3px; }}
.ed-stat .l {{ font-size:.72rem; letter-spacing:.16em; text-transform:uppercase; color:var(--ink-soft); margin-top:8px; }}
.ed-stat .d {{ font-size:.82rem; color:var(--accent); margin-top:4px; }}

/* 卡片：极简描边块，不要重阴影 */
.ed-card {{
  background:#FFFFFFAA;
  border:1px solid var(--rule);
  border-top:3px solid var(--ink);
  padding:20px 22px;
  margin: 6px 0 14px;
}}
.ed-card.accent {{ border-top-color: var(--accent); }}
.ed-card .ct {{ font-family:var(--serif-zh); font-weight:700; font-size:1.12rem; margin:0 0 6px; }}
.ed-card .cd {{ color:var(--ink-soft); font-size:.92rem; line-height:1.7; }}

/* 引文 / 要点 */
.ed-quote {{
  border-left:3px solid var(--accent);
  padding:6px 0 6px 18px;
  font-family:var(--serif-zh);
  font-size:1.12rem;
  color:var(--ink);
  margin:18px 0;
}}

/* 角标 / 标签 */
.ed-badge {{
  display:inline-block; font-size:.7rem; letter-spacing:.14em; text-transform:uppercase;
  border:1px solid var(--ink); padding:3px 10px; margin-right:6px; color:var(--ink);
}}
.ed-badge.red {{ border-color:var(--accent); color:var(--accent); }}
.ed-badge.solid {{ background:var(--ink); color:var(--paper); }}

/* 页脚版权条 */
.ed-foot {{
  border-top:1px solid var(--rule); margin-top:40px; padding-top:14px;
  font-size:.74rem; letter-spacing:.12em; text-transform:uppercase; color:var(--ink-soft);
  display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px;
}}

/* ============ 覆写 Streamlit 控件观感 ============ */

/* 侧边栏 = 目录 / 报头 */
[data-testid="stSidebar"] {{
  background: #F3EFE6;
  border-right: 1px solid var(--rule);
}}
[data-testid="stSidebar"] .block-container {{ padding-top: 1.4rem; }}
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3 {{ font-family: var(--serif-zh); }}

/* 单选导航做成目录条目 */
[data-testid="stSidebar"] [role="radiogroup"] label {{
  border-bottom:1px solid var(--rule);
  padding:9px 4px; margin:0;
  font-family: var(--serif-zh); font-size:1.02rem;
}}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {{ color: var(--accent); }}

/* 按钮：墨黑描边，悬停转砖红 */
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] button {{
  font-family: var(--sans); font-weight:600; letter-spacing:.04em;
  border-radius:0; border:1.5px solid var(--ink); background:var(--paper); color:var(--ink);
  padding:.5rem 1.1rem; transition:all .15s ease;
}}
.stButton > button:hover, .stDownloadButton > button:hover, [data-testid="stFormSubmitButton"] button:hover {{
  background:var(--accent); border-color:var(--accent); color:#fff;
}}
.stButton > button[kind="primary"], [data-testid="stFormSubmitButton"] button {{
  background:var(--ink); color:var(--paper);
}}

/* 输入控件：方正、发丝描边 */
[data-baseweb="input"] input, [data-baseweb="select"] > div, .stNumberInput input, textarea {{
  border-radius:0 !important;
}}
[data-testid="stWidgetLabel"] p {{ font-weight:600; color:var(--ink); letter-spacing:.02em; }}

/* 选项卡：下划线式 */
[data-baseweb="tab-list"] {{ gap:4px; border-bottom:1px solid var(--rule); }}
[data-baseweb="tab"] {{ font-family:var(--serif-zh); font-weight:600; background:transparent; }}
[data-baseweb="tab"][aria-selected="true"] {{ color:var(--accent); }}
[data-baseweb="tab-highlight"] {{ background:var(--accent); }}

/* 默认 metric 也顺色（部分场景仍会用到） */
[data-testid="stMetricValue"] {{ font-family: var(--serif-en); color: var(--ink); }}
[data-testid="stMetric"] {{ border-left:3px solid var(--accent); padding-left:12px; }}

/* 数据表格：去圆角、发丝线 */
[data-testid="stDataFrame"], [data-testid="stTable"] {{ border:1px solid var(--rule); border-radius:0; }}

/* 提示框顺色 */
[data-testid="stAlert"] {{ border-radius:0; }}

/* 进度条 / 滑块用砖红 */
[data-testid="stProgress"] > div > div > div {{ background:var(--accent); }}
</style>
"""


def inject():
    """注入 Editorial 主题（每个页面调用一次）。"""
    st.markdown(_CSS.format(**T), unsafe_allow_html=True)


# --------------------------------------------------------------------------
# 排版组件（返回/渲染 HTML 片段）
# --------------------------------------------------------------------------
def masthead(date_str="", issue=""):
    """报头：刊名 + 期次/日期。"""
    st.markdown(
        """
        <div class="ed-masthead">
          <div class="row">
            <div>
              <h1 class="ed-title">智衡<span class="en"> · Equilibrium</span></h1>
              <div class="ed-tagline">A Three-Scene Machine Intelligence Desk —— 聚类 · 回归 · 分类</div>
            </div>
            <div class="ed-meta">
              {issue}<br/>{date}<br/>EDITORIAL EDITION
            </div>
          </div>
        </div>
        """.format(issue=issue or "VOL. 01", date=date_str),
        unsafe_allow_html=True,
    )


def kicker(text):
    st.markdown('<div class="ed-kicker">{}</div>'.format(text), unsafe_allow_html=True)


def section(no, title, kicker_text):
    """编号栏目标题。"""
    st.markdown(
        """
        <div class="ed-section">
          <div class="head">
            <div class="no">{no}</div>
            <div class="titles">
              <p class="t">{title}</p>
              <div class="k">{kicker}</div>
            </div>
          </div>
          <div class="rule"></div>
        </div>
        """.format(no=no, title=title, kicker=kicker_text),
        unsafe_allow_html=True,
    )


def rule(thick=False):
    st.markdown('<hr class="ed-hr {}"/>'.format("thick" if thick else ""), unsafe_allow_html=True)


def stats(items):
    """栏目化统计条。items: [(value, label, delta_or_None), ...]"""
    cells = []
    for it in items:
        value = it[0]
        label = it[1]
        delta = it[2] if len(it) > 2 else ""
        d_html = '<div class="d">{}</div>'.format(delta) if delta else ""
        cells.append(
            '<div class="ed-stat"><div class="v">{v}</div>'
            '<div class="l">{l}</div>{d}</div>'.format(v=value, l=label, d=d_html)
        )
    st.markdown('<div class="ed-stats">{}</div>'.format("".join(cells)), unsafe_allow_html=True)


def card(title, desc, accent=False):
    st.markdown(
        '<div class="ed-card {a}"><p class="ct">{t}</p>'
        '<div class="cd">{d}</div></div>'.format(
            a="accent" if accent else "", t=title, d=desc),
        unsafe_allow_html=True,
    )


def quote(text):
    st.markdown('<div class="ed-quote">{}</div>'.format(text), unsafe_allow_html=True)


def badges(items):
    """items: [(text, style), ...]  style in {'', 'red', 'solid'}"""
    html = "".join(
        '<span class="ed-badge {s}">{t}</span>'.format(s=s, t=t) for t, s in items
    )
    st.markdown(html, unsafe_allow_html=True)


def footer(backend_label_text=""):
    st.markdown(
        """
        <div class="ed-foot">
          <span>智衡 · AI 三场景决策台 · Editorial Edition</span>
          <span>{backend}</span>
          <span>Python · scikit-learn · Streamlit · MySQL</span>
        </div>
        """.format(backend=backend_label_text),
        unsafe_allow_html=True,
    )

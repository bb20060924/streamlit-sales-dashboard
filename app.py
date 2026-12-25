# -*- coding: utf-8 -*-
"""销售数据洞察仪表盘

一个用 Streamlit + Plotly 搭建的多视图数据分析 Web 应用：
数据为内置的可复现示例数据（固定随机种子），无需外部数据源，可直接部署。
"""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------------- 页面配置
st.set_page_config(
    page_title="销售数据洞察仪表盘",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

PRIMARY = "#4F46E5"
ACCENT = "#22C55E"
WARN = "#F59E0B"
PALETTE = ["#4F46E5", "#22C55E", "#F59E0B", "#EC4899", "#06B6D4", "#8B5CF6"]

REGION_LIST = ["华东", "华南", "华北", "西南", "华中"]
CATEGORY_PRICE = {
    "数码": (1200, 4800),
    "家电": (800, 3600),
    "服饰": (150, 900),
    "美妆": (120, 780),
    "食品": (30, 260),
    "图书": (25, 180),
}
CATEGORY_BASE = {"数码": 1.0, "家电": 0.8, "服饰": 1.6, "美妆": 1.4, "食品": 2.2, "图书": 0.9}


# ---------------------------------------------------------------- 数据生成
@st.cache_data(show_spinner=False)
def load_data() -> pd.DataFrame:
    """生成 2024-01 至 2026-12 的月度销售示例数据。"""
    rng = np.random.default_rng(20261224)
    months = pd.period_range("2024-01", "2026-12", freq="M")
    rows = []
    for i, month in enumerate(months):
        # 长期增长趋势 + 年度季节性（双十一/年货节）+ 随机波动
        trend = 1 + 0.018 * i
        season = 1 + 0.28 * np.sin(2 * np.pi * (month.month - 3) / 12)
        promo = 1.45 if month.month in (6, 11) else 1.0
        for region in REGION_LIST:
            region_factor = {"华东": 1.35, "华南": 1.15, "华北": 1.05, "西南": 0.85, "华中": 0.95}[region]
            for cat, (low, high) in CATEGORY_PRICE.items():
                price = float(rng.uniform(low, high))
                base = 260 * CATEGORY_BASE[cat] * region_factor * trend * season * promo
                volume = int(max(5, rng.normal(base, base * 0.12)))
                rows.append(
                    {
                        "月份": month.to_timestamp(),
                        "地区": region,
                        "品类": cat,
                        "销量": volume,
                        "单价": round(price, 2),
                        "客户数": int(max(3, volume * rng.uniform(0.55, 0.85))),
                    }
                )
    df = pd.DataFrame(rows)
    df["销售额"] = (df["销量"] * df["单价"]).round(2)
    return df.sort_values("月份").reset_index(drop=True)


df_all = load_data()


# ---------------------------------------------------------------- 侧边栏筛选
with st.sidebar:
    st.markdown("### 📊 销售数据洞察")
    st.caption("示例数据 · 2024.01 – 2026.12")
    st.divider()

    view = st.radio(
        "视图",
        ["总览", "趋势分析", "结构对比", "明细数据"],
        captions=["核心指标与月度走势", "时间维度拆解与环比", "品类 × 地区结构", "逐行查看与导出"],
    )
    st.divider()

    month_options = sorted(df_all["月份"].unique())
    date_range = st.select_slider(
        "统计区间",
        options=month_options,
        value=(month_options[-15], month_options[-1]),
        format_func=lambda x: pd.Timestamp(x).strftime("%Y年%m月"),
    )
    regions = st.multiselect("地区", REGION_LIST, default=REGION_LIST)
    categories = st.multiselect("品类", list(CATEGORY_PRICE.keys()), default=list(CATEGORY_PRICE.keys()))
    st.divider()
    st.caption("数据由公众固定的随机种子生成，仅用于演示。")


start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
mask = (
    df_all["月份"].between(start, end)
    & df_all["地区"].isin(regions if regions else REGION_LIST)
    & df_all["品类"].isin(categories if categories else list(CATEGORY_PRICE.keys()))
)
df = df_all[mask].copy()

if df.empty:
    st.warning("当前筛选条件下没有数据，请在左侧放宽筛选范围。")
    st.stop()


# ---------------------------------------------------------------- 指标计算
def kpi(frame: pd.DataFrame) -> dict:
    total = frame["销售额"].sum()
    units = frame["销量"].sum()
    customers = frame["客户数"].sum()
    return {
        "销售额": total,
        "销量": units,
        "客单价": total / customers if customers else 0,
        "客户数": customers,
    }


cur_kpi = kpi(df)

monthly = (
    df.groupby("月份", as_index=False)
    .agg(销售额=("销售额", "sum"), 销量=("销量", "sum"), 客户数=("客户数", "sum"))
    .sort_values("月份")
)
monthly["环比"] = monthly["销售额"].pct_change() * 100


def fmt_money(v: float) -> str:
    if v >= 1e8:
        return f"{v / 1e8:.2f} 亿"
    if v >= 1e4:
        return f"{v / 1e4:.1f} 万"
    return f"{v:,.0f}"


st.title("📊 销售数据洞察仪表盘")
st.caption(
    f"统计区间：{start:%Y年%m月} – {end:%Y年%m月} ｜ 地区 {len(regions or REGION_LIST)} 个 ｜ "
    f"品类 {len(categories or CATEGORY_PRICE)} 个 ｜ 记录 {len(df):,} 行"
)

c1, c2, c3, c4 = st.columns(4)
delta_sales = None
if len(monthly) >= 2 and pd.notna(monthly["环比"].iloc[-1]):
    delta_sales = f"{monthly['环比'].iloc[-1]:+.1f}% 环比"
c1.metric("总销售额（元）", fmt_money(cur_kpi["销售额"]), delta_sales)
c2.metric("总销量（件）", f"{cur_kpi['销量']:,}")
c3.metric("客单价（元）", f"{cur_kpi['客单价']:,.0f}")
c4.metric("客户数（人）", f"{cur_kpi['客户数']:,}")

st.divider()


# ---------------------------------------------------------------- 视图一：总览
def layout(fig: go.Figure, height: int = 380, legend: bool = False) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=48, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="PingFang SC, Microsoft YaHei, sans-serif", size=13),
        showlegend=legend,
        hoverlabel=dict(font_size=13),
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="rgba(148,163,184,0.25)", zeroline=False)
    return fig


if view == "总览":
    left, right = st.columns([1.6, 1])
    with left:
        fig = px.area(
            monthly,
            x="月份",
            y="销售额",
            title="月度销售额走势",
            color_discrete_sequence=[PRIMARY],
            labels={"销售额": "销售额（元）", "月份": ""},
        )
        fig.update_traces(line=dict(width=2.5), fillcolor="rgba(79,70,229,0.16)")
        st.plotly_chart(layout(fig), width="stretch")
    with right:
        by_cat = (
            df.groupby("品类", as_index=False)["销售额"].sum().sort_values("销售额", ascending=False)
        )
        fig = px.pie(
            by_cat,
            names="品类",
            values="销售额",
            hole=0.55,
            title="品类销售占比",
            color_discrete_sequence=PALETTE,
        )
        fig.update_traces(textposition="inside", textinfo="percent")
        st.plotly_chart(layout(fig), width="stretch")

    left, right = st.columns(2)
    with left:
        by_region = df.groupby("地区", as_index=False)["销售额"].sum().sort_values("销售额")
        fig = px.bar(
            by_region,
            x="销售额",
            y="地区",
            orientation="h",
            title="地区销售额（元）",
            color="销售额",
            color_continuous_scale=["#C7D2FE", PRIMARY],
            text_auto=".2s",
        )
        fig.update_layout(coloraxis_showscale=False)
        st.plotly_chart(layout(fig), width="stretch")
    with right:
        pivot = (
            df.pivot_table(index="品类", columns="地区", values="销售额", aggfunc="sum")
            .reindex(list(CATEGORY_PRICE.keys()))
            .reindex(REGION_LIST, axis=1)
        )
        fig = go.Figure(
            go.Heatmap(
                z=pivot.values,
                x=list(pivot.columns),
                y=list(pivot.index),
                colorscale=[[0, "#EEF2FF"], [0.5, "#818CF8"], [1, "#3730A3"]],
                hovertemplate="品类 %{y}<br>地区 %{x}<br>销售额 %{z:,.0f} 元<extra></extra>",
                colorbar=dict(title="元", thickness=12),
            )
        )
        fig.update_layout(title="品类 × 地区 销售热力")
        st.plotly_chart(layout(fig), width="stretch")

# ---------------------------------------------------------------- 视图二：趋势分析
elif view == "趋势分析":
    left, right = st.columns([1.6, 1])
    with left:
        fig = go.Figure()
        fig.add_bar(x=monthly["月份"], y=monthly["销量"], name="销量（件）", marker_color="rgba(148,163,184,0.55)")
        fig.add_scatter(
            x=monthly["月份"],
            y=monthly["销量"].rolling(3, min_periods=1).mean(),
            name="销量 3 月移动平均",
            line=dict(color=ACCENT, width=2.5),
            mode="lines",
        )
        fig.update_layout(title="销量与移动平均", hovermode="x unified")
        st.plotly_chart(layout(fig, height=420, legend=True), width="stretch")
    with right:
        fig = px.bar(
            monthly,
            x="月份",
            y="环比",
            title="销售额环比增速（%）",
            color="环比",
            color_continuous_scale=["#FCA5A5", "#F3F4F6", ACCENT],
            labels={"环比": "环比 %", "月份": ""},
        )
        fig.update_layout(coloraxis_showscale=False)
        st.plotly_chart(layout(fig, height=420), width="stretch")

    st.markdown("##### 月度明细")
    show = monthly.copy()
    show["月份"] = show["月份"].dt.strftime("%Y-%m")
    st.dataframe(
        show.rename(columns={"销售额": "销售额（元）", "销量": "销量（件）", "客户数": "客户数（人）"}),
        width="stretch",
        hide_index=True,
        column_config={
            "销售额（元）": st.column_config.NumberColumn(format="%.0f"),
            "环比 %": st.column_config.NumberColumn(format="%.1f%%"),
        },
    )

# ---------------------------------------------------------------- 视图三：结构对比
elif view == "结构对比":
    metric = st.segmented_control("对比指标", ["销售额", "销量", "客户数"], default="销售额")
    metric = metric or "销售额"

    pivot = (
        df.pivot_table(index="品类", columns="地区", values=metric, aggfunc="sum")
        .reindex(list(CATEGORY_PRICE.keys()))
        .reindex(REGION_LIST, axis=1)
        .fillna(0)
    )
    fig = go.Figure()
    for idx, region in enumerate(pivot.columns):
        fig.add_bar(name=region, x=list(pivot.index), y=pivot[region], marker_color=PALETTE[idx % len(PALETTE)])
    fig.update_layout(title=f"各品类按地区的{metric}构成", barmode="group", bargap=0.25)
    st.plotly_chart(layout(fig, height=440, legend=True), width="stretch")

    left, right = st.columns([1, 1])
    with left:
        share = pivot.div(pivot.sum(axis=0), axis=1) * 100
        fig = px.imshow(
            share.values.round(1),
            x=list(share.columns),
            y=list(share.index),
            text_auto=".1f",
            aspect="auto",
            color_continuous_scale=["#F8FAFC", "#A5B4FC", PRIMARY],
            title=f"品类在各省区{metric}中的占比（%）",
        )
        fig.update_layout(coloraxis_showscale=False)
        st.plotly_chart(layout(fig, height=400), width="stretch")
    with right:
        scatter = df.groupby(["品类", "地区"], as_index=False).agg(
            单价=("单价", "mean"), 销量=("销量", "sum"), 销售额=("销售额", "sum")
        )
        fig = px.scatter(
            scatter,
            x="单价",
            y="销量",
            size="销售额",
            color="品类",
            hover_name="地区",
            title="平均单价 × 销量（气泡=销售额）",
            color_discrete_sequence=PALETTE,
            size_max=42,
        )
        st.plotly_chart(layout(fig, height=400), width="stretch")

# ---------------------------------------------------------------- 视图四：明细数据
else:
    st.markdown("##### 明细数据")
    left, right = st.columns([1, 1])
    with left:
        only = st.multiselect("只看品类", sorted(df["品类"].unique()), default=list(sorted(df["品类"].unique())))
    with right:
        sort_by = st.selectbox("排序字段", ["销售额", "销量", "单价", "月份"], index=0)
    detail = df[df["品类"].isin(only)] if only else df
    detail = detail.sort_values(sort_by, ascending=False)
    st.dataframe(
        detail,
        width="stretch",
        hide_index=True,
        height=520,
        column_config={
            "月份": st.column_config.DateColumn("月份", format="YYYY-MM"),
            "销售额": st.column_config.NumberColumn("销售额（元）", format="%.0f"),
            "单价": st.column_config.NumberColumn("单价（元）", format="%.2f"),
        },
    )
    st.download_button(
        "⬇️ 导出筛选结果 CSV",
        detail.to_csv(index=False).encode("utf-8-sig"),
        file_name="销售明细.csv",
        mime="text/csv",
    )
    st.caption(f"共 {len(detail):,} 行 · 导出文件使用 UTF-8 BOM 编码，Excel 打开不乱码")

st.divider()
st.caption("由 Streamlit + Plotly 构建 · 可直接运行于 Streamlit Community Cloud")

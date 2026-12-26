# 邯郸气候变化数据分析可视化软件 V1.0
# 实现气象数据加载校验、年份与指标筛选、趋势可视化、滑动平均、
# 相关性分析、统计结论生成及筛选数据导出功能。

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

DATA_FILE = "handan.csv"
COL_YEAR = "年份"
COL_TEMP = "年平均气温(℃)"
COL_PRECIP = "年降水量(mm)"
REQUIRED_COLUMNS = [COL_YEAR, COL_TEMP, COL_PRECIP]
METRIC_LABELS = [COL_TEMP, COL_PRECIP]
CHART_TYPES = ["折线图", "柱状图", "面积图"]


def resolve_data_path(file_name):
    candidates = []
    script_file = globals().get("__file__")
    if script_file:
        candidates.append(Path(script_file).resolve().parent / file_name)
    candidates.append(Path.cwd() / file_name)
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def load_climate_data(file_name):
    path = resolve_data_path(file_name)
    if path is None:
        return None, "未检测到数据文件 handan.csv，请将文件放置于程序所在目录后刷新页面。"

    try:
        frame = pd.read_csv(path)
    except Exception as exc:
        return None, f"数据文件读取失败：{exc}"

    missing = [col for col in REQUIRED_COLUMNS if col not in frame.columns]
    if missing:
        return None, f"数据文件缺少必要字段：{'、'.join(missing)}"

    frame = frame[REQUIRED_COLUMNS].copy()
    for col in REQUIRED_COLUMNS:
        frame[col] = pd.to_numeric(frame[col], errors="coerce")
    frame = frame.dropna(subset=REQUIRED_COLUMNS)
    if frame.empty:
        return None, "数据文件中没有可用的有效记录。"

    frame[COL_YEAR] = frame[COL_YEAR].astype(int)
    frame = frame.drop_duplicates(subset=[COL_YEAR], keep="last")
    frame = frame.sort_values(COL_YEAR).reset_index(drop=True)
    return frame, None


def filter_by_years(frame, year_range):
    return frame[
        (frame[COL_YEAR] >= year_range[0]) & (frame[COL_YEAR] <= year_range[1])
    ].copy()


def describe_temperature_change(diff):
    if diff > 0.5:
        return "呈明显上升趋势（变暖）"
    if diff > 0.05:
        return "呈轻微上升趋势"
    if diff < -0.5:
        return "呈明显下降趋势（变冷）"
    if diff < -0.05:
        return "呈轻微下降趋势"
    return "总体基本持平"


def describe_correlation(value):
    if pd.isna(value):
        return "样本数量不足或数据无变化，无法计算相关系数。"
    strength = abs(value)
    if strength >= 0.7:
        level = "强"
    elif strength >= 0.4:
        level = "中等"
    elif strength >= 0.2:
        level = "弱"
    else:
        return f"气温与降水的皮尔逊相关系数为 {value:.2f}，无明显线性相关。"
    direction = "正" if value > 0 else "负"
    return f"气温与降水的皮尔逊相关系数为 {value:.2f}，呈{level}{direction}相关。"


def build_summary_text(frame, start_year, end_year):
    mean_temp = frame[COL_TEMP].mean()
    mean_precip = frame[COL_PRECIP].mean()
    peak_row = frame.loc[frame[COL_PRECIP].idxmax()]
    if len(frame) > 1:
        temp_diff = frame[COL_TEMP].iloc[-1] - frame[COL_TEMP].iloc[0]
        trend = describe_temperature_change(temp_diff)
        change_desc = f"气温累计变化 {temp_diff:+.2f} ℃，{trend}"
        precip_std = frame[COL_PRECIP].std()
        precip_desc = f"年降水量标准差为 {precip_std:.1f} mm，年际波动明显"
    else:
        change_desc = "所选时段仅含单一年份，无法计算累计变化趋势"
        precip_desc = "单一年份无法计算年际波动"
    return (
        f"根据 {start_year} 年 — {end_year} 年邯郸气象数据，统计结论如下：\n\n"
        f"1. 气温变化：年平均气温为 {mean_temp:.2f} ℃；从期初（{start_year} 年）到期末（{end_year} 年），{change_desc}。\n"
        f"2. 降水特征：年平均降水量为 {mean_precip:.1f} mm；最高降水量出现在 {int(peak_row[COL_YEAR])} 年，"
        f"为 {peak_row[COL_PRECIP]:.1f} mm，{precip_desc}。"
    )


def build_scatter_chart(frame):
    return (
        alt.Chart(frame)
        .mark_circle(size=100, color="#1f77b4")
        .encode(
            x=alt.X(COL_TEMP, type="quantitative", scale=alt.Scale(zero=False), title=COL_TEMP),
            y=alt.Y(COL_PRECIP, type="quantitative", scale=alt.Scale(zero=False), title=COL_PRECIP),
            tooltip=[
                alt.Tooltip(f"{COL_YEAR}:O", title="年份"),
                alt.Tooltip(f"{COL_TEMP}:Q", title="年平均气温(℃)"),
                alt.Tooltip(f"{COL_PRECIP}:Q", title="年降水量(mm)"),
            ],
        )
        .interactive()
    )


def render_sidebar(frame):
    min_year = int(frame[COL_YEAR].min())
    max_year = int(frame[COL_YEAR].max())
    st.sidebar.header("数据筛选与设置")
    if min_year == max_year:
        st.sidebar.caption(f"当前数据仅包含 {min_year} 年")
        year_range = (min_year, max_year)
    else:
        year_range = st.sidebar.slider("选择年份范围", min_year, max_year, (min_year, max_year))

    selected_metrics = st.sidebar.multiselect("选择要查看的指标", METRIC_LABELS, default=METRIC_LABELS)
    chart_type = st.sidebar.radio("选择图表类型", CHART_TYPES, horizontal=True)
    show_rolling = st.sidebar.checkbox("显示 5 年滑动平均趋势")
    window = st.sidebar.slider("滑动窗口大小 (年)", 2, 10, 5) if show_rolling else 5
    return year_range, selected_metrics, chart_type, show_rolling, window


def render_charts(frame, selected_metrics, chart_type, show_rolling, window):
    if not selected_metrics:
        st.warning("请在左侧边栏至少选择一个指标。")
        return
    for metric in selected_metrics:
        st.subheader(f"{metric} 趋势变化")
        plot_df = frame.set_index(COL_YEAR)[[metric]].copy()
        if show_rolling:
            effective_window = min(window, len(plot_df))
            plot_df["滑动平均"] = plot_df[metric].rolling(window=effective_window, min_periods=1).mean()
        if chart_type == "折线图":
            st.line_chart(plot_df)
        elif chart_type == "柱状图":
            st.bar_chart(plot_df)
        else:
            st.area_chart(plot_df)


def render_export(frame, start_year, end_year):
    st.divider()
    st.subheader("数据下载与预览")
    csv_bytes = frame.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="下载筛选后的 CSV 数据",
        data=csv_bytes,
        file_name=f"邯郸气候数据_{start_year}_{end_year}.csv",
        mime="text/csv",
    )
    with st.expander("查看原始数据表"):
        st.dataframe(frame, hide_index=True)


def main():
    st.set_page_config(page_title="邯郸气候变化看板", layout="wide")
    st.title("邯郸气候变化数据看板")
    st.markdown("本看板用于展示和分析邯郸地区长期的气候变化趋势。")

    frame, error_message = load_climate_data(DATA_FILE)
    if error_message:
        st.error(error_message)
        st.stop()
    st.success("成功加载本地 handan.csv 数据。")

    year_range, selected_metrics, chart_type, show_rolling, window = render_sidebar(frame)
    filtered = filter_by_years(frame, year_range)
    if filtered.empty:
        st.error("当前筛选条件下没有可用数据。")
        st.stop()

    start_year, end_year = int(year_range[0]), int(year_range[1])
    st.subheader("核心气候指标")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric(label="平均气温", value=f"{filtered[COL_TEMP].mean():.2f} ℃")
    with col2:
        st.metric(label="平均年降水量", value=f"{filtered[COL_PRECIP].mean():.1f} mm")
    with col3:
        st.metric(label="数据跨度", value=f"{end_year - start_year + 1} 年")
    st.divider()

    render_charts(filtered, selected_metrics, chart_type, show_rolling, window)
    render_export(filtered, start_year, end_year)

    st.divider()
    st.subheader("数据自动分析结论")
    st.success(build_summary_text(filtered, start_year, end_year))

    st.divider()
    st.subheader("气温与降水量相关性散点图")
    st.markdown("每个点代表一个年份，可缩放、拖拽并悬浮查看具体数值。")
    correlation = filtered[COL_TEMP].corr(filtered[COL_PRECIP])
    st.info(describe_correlation(correlation))
    scatter = build_scatter_chart(filtered)
    try:
        st.altair_chart(scatter, width="stretch")
    except TypeError:
        st.altair_chart(scatter, use_container_width=True)


if __name__ == "__main__":
    main()

import streamlit as st
import pandas as pd
import numpy as np
import os

# ================= 1. 页面基础设置 =================
st.set_page_config(page_title="邯郸气候变化看板", page_icon="🌤️", layout="wide")
st.title("🌤️ 邯郸气候变化数据看板")
st.markdown("本看板用于展示和分析邯郸地区长期的气候变化趋势。")

# ================= 2. 数据加载 =================
@st.cache_data
def load_data():
    file_path = "handan.csv"
    if os.path.exists(file_path):
        df = pd.read_csv(file_path)
        return df, True
    else:
        np.random.seed(42)
        years = list(range(1974, 2025))
        temps = 13.5 + 0.035 * (np.array(years) - 1974) + np.random.normal(0, 0.7, len(years))
        precip = 550 + np.random.normal(0, 80, len(years))
        df = pd.DataFrame({
            "年份": years,
            "年平均气温(℃)": temps.round(2),
            "年降水量(mm)": precip.round(1)
        })
        return df, False

df, is_real_data = load_data()
if not is_real_data:
    st.info("💡 提示：当前未检测到 `handan.csv` 文件，页面展示的是**模拟数据**。")
else:
    st.success("✅ 成功加载本地 `handan.csv` 真实数据！")

# ================= 3. 侧边栏：增加更多选择 =================
st.sidebar.header("⚙️ 数据筛选与设置")

# 选择年份范围
min_year = int(df["年份"].min())
max_year = int(df["年份"].max())
year_range = st.sidebar.slider("选择年份范围", min_year, max_year, (min_year, max_year))

# 新增：选择要显示的指标
metrics = ["年平均气温(℃)", "年降水量(mm)"]
selected_metrics = st.sidebar.multiselect("选择要查看的指标", metrics, default=metrics)

# 新增：图表类型选择
chart_type = st.sidebar.radio("选择图表类型", ["折线图", "柱状图", "面积图"], horizontal=True)

# 新增：滑动平均开关
show_rolling = st.sidebar.checkbox("显示 5 年滑动平均趋势")
window = st.sidebar.slider("滑动窗口大小 (年)", 2, 10, 5) if show_rolling else 5

# 根据滑块筛选数据
filtered_df = df[(df["年份"] >= year_range[0]) & (df["年份"] <= year_range[1])]

# ================= 4. 核心指标卡片 =================
st.subheader("📊 核心气候指标")
col1, col2, col3 = st.columns(3)
avg_temp = filtered_df["年平均气温(℃)"].mean()
avg_precip = filtered_df["年降水量(mm)"].mean()
temp_change = filtered_df["年平均气温(℃)"].iloc[-1] - filtered_df["年平均气温(℃)"].iloc[0]

with col1:
    st.metric(label="平均气温", value=f"{avg_temp:.2f} ℃", delta=f"{temp_change:+.2f} ℃ (较起始年)")
with col2:
    st.metric(label="平均年降水量", value=f"{avg_precip:.1f} mm")
with col3:
    st.metric(label="数据跨度", value=f"{year_range[1] - year_range[0] + 1} 年")

st.divider()

# ================= 5. 动态图表展示区 =================
if not selected_metrics:
    st.warning("⚠️ 请在左侧边栏至少选择一个指标。")
else:
    for metric in selected_metrics:
        st.subheader(f"📈 {metric} 趋势变化")
        
        # 准备画图的数据
        plot_df = filtered_df.set_index("年份")[[metric]]
        
        # 如果勾选了滑动平均，计算平滑数据
        if show_rolling:
            plot_df["滑动平均"] = plot_df[metric].rolling(window=window, min_periods=1).mean()
        
        # 根据用户选择的类型绘制图表
        if chart_type == "折线图":
            st.line_chart(plot_df)
        elif chart_type == "柱状图":
            st.bar_chart(plot_df)
        elif chart_type == "面积图":
            st.area_chart(plot_df)
        
        st.write("") # 加个空行美观一点

# ================= 6. 数据表与下载 =================
st.divider()
st.subheader("📥 数据下载与预览")

# 新增：下载按钮
csv = filtered_df.to_csv(index=False).encode('utf-8-sig') # utf-8-sig 解决中文乱码
st.download_button(
    label="📥 点击下载筛选后的 CSV 数据",
    data=csv,
    file_name=f"邯郸气候数据_{year_range[0]}_{year_range[1]}.csv",
    mime="text/csv",
)

with st.expander("🔍 点击查看原始数据表"):
    st.dataframe(filtered_df, use_container_width=True, hide_index=True)
# ================= 7. 自动生成研究结论 =================
st.divider()
st.subheader("📝 数据自动分析结论")

# 获取起止年份和数据
start_year = int(year_range[0])
end_year = int(year_range[1])
start_temp = filtered_df["年平均气温(℃)"].iloc[0]
end_temp = filtered_df["年平均气温(℃)"].iloc[-1]
temp_diff = end_temp - start_temp
mean_temp = filtered_df["年平均气温(℃)"].mean()

# 获取降水最大值所在的年份
max_precip_row = filtered_df.loc[filtered_df["年降水量(mm)"].idxmax()]
max_precip_year = int(max_precip_row["年份"])
max_precip_val = max_precip_row["年降水量(mm)"]
mean_precip = filtered_df["年降水量(mm)"].mean()

# 判断趋势词汇
if temp_diff > 0.5:
    trend_text = "呈现较为**明显的上升（变暖）**趋势"
elif temp_diff > 0:
    trend_text = "呈现**轻微上升**趋势"
elif temp_diff < -0.5:
    trend_text = "呈现较为**明显的下降（变冷）**趋势"
else:
    trend_text = "呈现**轻微下降**趋势"

# 用 Markdown 格式写出这段话，并放在一个带背景色的框里
summary_text = f"""
根据所选时段（**{start_year}年 — {end_year}年**）的邯郸气象数据，分析结论如下：

1. **气温变化**：该时段内，邯郸市年平均气温为 **{mean_temp:.2f} ℃**。从期初（{start_year}年）到期末（{end_year}年），气温累计变化了 **{temp_diff:+.2f} ℃**，整体{trend_text}。
2. **降水特征**：该时段内，年平均降水量为 **{mean_precip:.1f} mm**。其中，降水量最高出现在 **{max_precip_year}年**，达到了 **{max_precip_val:.1f} mm**，表现出明显的年际波动特征。
"""
st.success(summary_text)
# ================= 8. 气温与降水相关性散点图 =================
st.divider()
st.subheader("🎯 气温与降水量相关性散点图")
st.markdown("通过散点图可以观察邯郸市气温与降水之间是否存在某种关联（每个点代表一年）。")

# 使用 Streamlit 原生散点图绘制
# 简单的数据相关性提示
# 计算皮尔逊相关系数 (-1 到 1 之间)
correlation = filtered_df["年平均气温(℃)"].corr(filtered_df["年降水量(mm)"])
if correlation > 0.3:
    st.info(f"💡 分析提示：气温与降水呈现**弱正相关**（系数 {correlation:.2f}），说明气温偏高的年份，降水量可能偏多。")
elif correlation < -0.3:
    st.info(f"💡 分析提示：气温与降水呈现**弱负相关**（系数 {correlation:.2f}），说明气温偏高的年份，降水量可能偏少。")
else:
    st.info(f"💡 分析提示：气温与降水呈现**无明显线性相关**（系数 {correlation:.2f}），说明降水受气温影响较小，受其他气象因素（如大气环流）影响更大。")
# 需要引入 Altair 库（如果文件开头没写的话，加上这一句）
import altair as alt

# ...（前面的 st.subheader 和 st.markdown 保持不变）...

# 使用 Altair 绘制高级散点图
scatter_plot = alt.Chart(filtered_df).mark_circle(size=100, color='#1f77b4').encode(
    x=alt.X('年平均气温(℃)', scale=alt.Scale(zero=False)), # zero=False 让坐标轴从数据附近开始，不强制从0开始，更容易看清分布
    y=alt.Y('年降水量(mm)', scale=alt.Scale(zero=False)),
    # 核心魔法在这里：定义悬浮框显示的内容
    tooltip=[
        alt.Tooltip('年份:O', title='年份'), 
        alt.Tooltip('年平均气温(℃):Q', title='气温(℃)'), 
        alt.Tooltip('年降水量(mm):Q', title='降水量(mm)')
    ]
).interactive() # 开启交互模式，允许鼠标滚轮缩放、拖拽

# 显示图表
st.altair_chart(scatter_plot, use_container_width=True)

# ...（下面的 correlation 计算和 st.info 保持不动）...
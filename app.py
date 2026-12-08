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
            st.line_chart(plot_df, color=["#ff4b4b"] if metric == "年平均气温(℃)" else ["#1f77b4"])
        elif chart_type == "柱状图":
            st.bar_chart(plot_df, color=["#ff4b4b"] if metric == "年平均气温(℃)" else ["#1f77b4"])
        elif chart_type == "面积图":
            st.area_chart(plot_df, color=["#ff4b4b"] if metric == "年平均气温(℃)" else ["#1f77b4"])
        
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
import streamlit as st
import pandas as pd
import numpy as np
import os

# ================= 1. 页面基础设置 =================
st.set_page_config(page_title="邯郸气候变化看板", page_icon="🌤️", layout="wide")
st.title("🌤️ 邯郸气候变化数据看板")
st.markdown("本看板用于展示和分析邯郸地区长期的气候变化趋势。")

# ================= 2. 数据加载与处理 =================
# 使用 cache_data 缓存数据，避免每次滑动滑块都重新读取文件
@st.cache_data
def load_data():
    file_path = "handan.csv"
    
    # 如果找到了真实的 CSV 文件，就读取它
    if os.path.exists(file_path):
        df = pd.read_csv(file_path)
        return df, True
    else:
        # 如果没找到，生成一份模拟数据，保证页面不会报错
        np.random.seed(42)
        years = list(range(1974, 2025))
        # 模拟一个随年份缓慢上升的趋势，加上随机波动
        temps = 13.5 + 0.035 * (np.array(years) - 1974) + np.random.normal(0, 0.7, len(years))
        precip = 550 + np.random.normal(0, 80, len(years)) # 模拟降水量
        
        df = pd.DataFrame({
            "年份": years,
            "年平均气温(℃)": temps.round(2),
            "年降水量(mm)": precip.round(1)
        })
        return df, False

df, is_real_data = load_data()

# 提示当前数据状态
if not is_real_data:
    st.info("💡 提示：当前未检测到 `handan.csv` 文件，页面展示的是**模拟数据**。把真实的 CSV 文件放到同目录下即可自动替换。")
else:
    st.success("✅ 成功加载本地 `handan.csv` 真实数据！")

# ================= 3. 侧边栏交互 =================
st.sidebar.header("⚙️ 数据筛选")
# 获取数据中的最小和最大年份
min_year = int(df["年份"].min())
max_year = int(df["年份"].max())

# 年份滑块
year_range = st.sidebar.slider(
    "选择年份范围",
    min_value=min_year,
    max_value=max_year,
    value=(min_year, max_year)
)

# 根据滑块筛选数据
filtered_df = df[(df["年份"] >= year_range[0]) & (df["年份"] <= year_range[1])]

# ================= 4. 核心指标卡片 =================
st.subheader("📊 核心气候指标")
col1, col2, col3 = st.columns(3)

# 计算选中时间段内的平均数据
avg_temp = filtered_df["年平均气温(℃)"].mean()
avg_precip = filtered_df["年降水量(mm)"].mean()
# 计算温度的趋势斜率（简单用首尾年份差代替展示）
temp_change = filtered_df["年平均气温(℃)"].iloc[-1] - filtered_df["年平均气温(℃)"].iloc[0]

with col1:
    st.metric(label="平均气温", value=f"{avg_temp:.2f} ℃", delta=f"{temp_change:+.2f} ℃ (较起始年)")
with col2:
    st.metric(label="平均年降水量", value=f"{avg_precip:.1f} mm")
with col3:
    st.metric(label="数据跨度", value=f"{year_range[1] - year_range[0] + 1} 年")

st.divider()

# ================= 5. 图表展示 =================
# 使用 Streamlit 原生的宽屏折线图
st.subheader("📈 气温趋势变化")
st.line_chart(data=filtered_df, x="年份", y="年平均气温(℃)", color="#ff4b4b")

st.subheader("🌧️ 降水量变化")
st.bar_chart(data=filtered_df, x="年份", y="年降水量(mm)", color="#1f77b4")

# ================= 6. 原始数据表格 =================
with st.expander("🔍 点击查看原始数据表"):
    st.dataframe(filtered_df, use_container_width=True, hide_index=True)
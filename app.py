import streamlit as st
import pandas as pd
import plotly.express as px
import os
from datetime import datetime

# ==========================================
# 1. 页面配置与样式 (UI Setup)
# ==========================================
st.set_page_config(
    page_title="OKX vs Binance 声量监控看板",
    page_icon="🚀",
    layout="wide"
)

# 自定义CSS，让界面更像内部SaaS工具
st.markdown("""
<style>
    .metric-card {background-color: #f0f2f6; padding: 15px; border-radius: 10px; border-left: 5px solid #000;}
    .big-font {font-size:20px !important;}
</style>
""", unsafe_allow_html=True)

# ==========================================
# 2. 数据层 (Data Layer - Local CSV)
# ==========================================
FILE_NAME = 'okx_growth_data.csv'

def load_data():
    if not os.path.exists(FILE_NAME):
        # 如果文件不存在，创建一个空的DataFrame
        df = pd.DataFrame(columns=['Date', 'OKX_Vol', 'Binance_Vol', 'Notes'])
        df.to_csv(FILE_NAME, index=False)
    return pd.read_csv(FILE_NAME)

def save_data(date, okx, binance, notes):
    df = load_data()
    # 检查日期是否重复，如果重复则覆盖
    if date in df['Date'].astype(str).values:
        df.loc[df['Date'] == date, ['OKX_Vol', 'Binance_Vol', 'Notes']] = [okx, binance, notes]
        st.toast(f"📅 日期 {date} 数据已更新!", icon="✅")
    else:
        new_row = pd.DataFrame({'Date': [date], 'OKX_Vol': [okx], 'Binance_Vol': [binance], 'Notes': [notes]})
        df = pd.concat([df, new_row], ignore_index=True)
        st.toast(f"📅 日期 {date} 数据已新增!", icon="✅")
    
    # 按日期排序
    df = df.sort_values(by='Date')
    df.to_csv(FILE_NAME, index=False)
    return df

# ==========================================
# 3. 侧边栏：数据录入 (Data Entry)
# ==========================================
with st.sidebar:
    st.header("📝 每日数据录入")
    st.caption("数据源建议：千瓜数据 / 新红 / 手动搜索结果数")
    
    input_date = st.date_input("选择日期", datetime.now())
    with st.form("entry_form"):
        col_a, col_b = st.columns(2)
        in_okx = col_a.number_input("OKX 笔记/互动数", min_value=0, step=1)
        in_binance = col_b.number_input("Binance 笔记/互动数", min_value=0, step=1)
        in_note = st.text_area("增长备注 (例如: 上线了Web3新活动)", height=80)
        
        submitted = st.form_submit_button("💾 提交/更新数据")
        
        if submitted:
            save_data(input_date, in_okx, in_binance, in_note)

# ==========================================
# 4. 主看板逻辑 (Main Dashboard)
# ==========================================
st.title("🚀 OKX 小红书声量增长看板")
st.markdown("---")

df = load_data()

if df.empty:
    st.info("👈 请在左侧侧边栏录入第一条数据以开始监控。")
else:
    # --- 核心计算 ---
    df['Total'] = df['OKX_Vol'] + df['Binance_Vol']
    # 避免除以0
    df['OKX_SOV'] = df.apply(lambda x: (x['OKX_Vol'] / x['Total'] * 100) if x['Total'] > 0 else 0, axis=1)
    
    # 获取最新一天的数据
    latest = df.iloc[-1]
    
    # 获取环比数据 (上一天)
    if len(df) > 1:
        prev = df.iloc[-2]
        delta_okx = int(latest['OKX_Vol'] - prev['OKX_Vol'])
        delta_sov = float(latest['OKX_SOV'] - prev['OKX_SOV'])
    else:
        delta_okx = 0
        delta_sov = 0.0

    # --- 第一部分：KPI 概览 ---
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("📊 OKX 最新声量", f"{int(latest['OKX_Vol'])}", f"{delta_okx} (DoD)")
    c2.metric("🛡️ Binance 最新声量", f"{int(latest['Binance_Vol'])}", f"{int(latest['Binance_Vol'] - (prev['Binance_Vol'] if len(df)>1 else 0))}")
    c3.metric("🔥 OKX 声量份额 (SOV)", f"{latest['OKX_SOV']:.1f}%", f"{delta_sov:.1f}%")
    
    # 简单的判定逻辑
    status = "健康 🟢" if latest['OKX_SOV'] > 40 else ("预警 🔴" if latest['OKX_SOV'] < 20 else "需努力 🟡")
    c4.metric("当前状态", status)

    # --- 第二部分：趋势可视化 ---
    st.markdown("### 📈 竞争态势趋势")
    
    tab1, tab2 = st.tabs(["声量绝对值对比", "SOV (份额) 走势"])
    
    with tab1:
        fig_vol = px.line(df, x='Date', y=['OKX_Vol', 'Binance_Vol'], 
                          markers=True, title="每日声量/提及数对比",
                          color_discrete_map={"OKX_Vol": "black", "Binance_Vol": "#F0B90B"}) # OKX黑，币安黄
        st.plotly_chart(fig_vol, use_container_width=True)
        
    with tab2:
        fig_sov = px.area(df, x='Date', y='OKX_SOV', 
                          title="OKX Share of Voice (%)", markers=True)
        # 添加一条50%的基准线
        fig_sov.add_hline(y=50, line_dash="dot", annotation_text="50% 份额线", annotation_position="bottom right")
        st.plotly_chart(fig_sov, use_container_width=True)

    # --- 第三部分：详细数据与复盘 ---
    st.markdown("### 📝 历史数据与增长备注")
    st.dataframe(
        df.sort_values(by='Date', ascending=False),
        column_config={
            "OKX_SOV": st.column_config.ProgressColumn("OKX 份额", format="%.1f%%", min_value=0, max_value=100),
            "Notes": "运营备注"
        },
        use_container_width=True
    )

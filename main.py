import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.integrate import odeint

# 페이지 기본 설정
st.set_page_config(page_title="생태계 평형 시뮬레이터", page_icon="🌲", layout="wide")

st.title("🌲 대한민국 산림 생태계 평형 회복 시뮬레이션")
st.caption("고등학교 통합과학: 먹이사슬 피드백에 의한 생태계 피라미드의 일시적 파괴와 회복 과정")

# 1. 생태계 대상 선택
st.sidebar.header("⚙️ 생태계 설정")
ecosystem_type = st.sidebar.selectbox(
    "생태계 모델 선택",
    ["🌳 산림 생태계 (도토리 ➔ 다람쥐 ➔ 담비)", "🌾 초원 생태계 (풀 ➔ 토끼 ➔ 여우)"]
)

if "산림" in ecosystem_type:
    producer, primary, secondary = "도토리 (생산자)", "다람쥐 (1차)", "담비 (2차)"
else:
    producer, primary, secondary = "풀 (생산자)", "토끼 (1차)", "여우 (2차)"

# 2. 파괴 변수 조작
st.sidebar.subheader("🚨 일시적 생태계 파괴 조작")
target_species = st.sidebar.radio("자극을 줄 개체군", [primary, producer, secondary])
change_type = st.sidebar.radio("변화 방향", ["일시적 증가 📈", "일시적 감소 📉"])
event_time = st.sidebar.slider("변화 발생 시점 (Step)", 10, 50, 20)

# Lotka-Volterra 3종 모델 방정식
def eco_model(y, t, event_t, target, is_increase):
    R, C, P = y # R: 생산자, C: 1차소비자, P: 2차소비자
    
    # 기본 환경 수용력 및 반응계수
    r, K = 0.8, 1000.0  # 생산자 성장률, 환경수용력
    a, b = 0.002, 0.001 # C가 R을 소비, P가 C를 소비
    e1, d1 = 0.5, 0.2   # C의 전환율, 사망률
    e2, d2 = 0.5, 0.3   # P의 전환율, 사망률

    # 일시적 자극 충격 효과 (Event point)
    if int(t) == event_t:
        factor = 2.2 if is_increase else 0.3
        if target == primary: C *= factor
        elif target == producer: R *= factor
        elif target == secondary: P *= factor

    dRdt = r * R * (1 - R / K) - a * R * C
    dCdt = e1 * a * R * C - d1 * C - b * C * P
    dPdt = e2 * b * C * P - d2 * P
    
    return [max(0, dRdt), max(0, dCdt), max(0, dPdt)]

# 시간축 생성 및 미분방정식 풀이
t = np.linspace(0, 100, 200)
is_inc = True if "증가" in change_type else False
init_state = [500.0, 150.0, 40.0] # 평형 초기값

# 시뮬레이션 계산
results = []
state = init_state
dt = t[1] - t[0]
for i in range(len(t)):
    curr_t = t[i]
    # 이벤트 지점 순간 변화 적용
    if i > 0 and int(curr_t) == event_time and int(t[i-1]) != event_time:
        factor = 2.5 if is_inc else 0.2
        if target_species == primary: state[1] *= factor
        elif target_species == producer: state[0] *= factor
        elif target_species == secondary: state[2] *= factor
        
    sol = odeint(eco_model, state, [curr_t, curr_t + dt], args=(event_time, target_species, is_inc))
    state = sol[-1]
    results.append(state)

df = pd.DataFrame(results, columns=[producer, primary, secondary])
df['Time'] = t

# UI 화면 레이아웃 (2개 컬럼)
col1, col2 = st.columns([1.2, 1])

with col1:
    st.subheader("📈 개체 수 변화 시계열 그래프")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df['Time'], y=df[producer], name=producer, line=dict(color='green', width=3)))
    fig.add_trace(go.Scatter(x=df['Time'], y=df[primary], name=primary, line=dict(color='orange', width=3)))
    fig.add_trace(go.Scatter(x=df['Time'], y=df[secondary], name=secondary, line=dict(color='purple', width=3)))
    
    # 충격 시점 가로선 표시
    fig.add_vline(x=event_time, line_dash="dash", line_color="red", annotation_text="일시적 파괴 시점")
    fig.update_layout(xaxis_title="시간 (Time Step)", yaxis_title="개체수 (Population)", height=450)
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("🔺 생태계 피라미드 단계별 변화")
    
    selected_step = st.slider("🔍 관찰할 시점 선택", 0, 100, event_time + 5)
    idx = (np.abs(t - selected_step)).argmin()
    
    curr_p = df.iloc[idx][producer]
    curr_c = df.iloc[idx][primary]
    curr_s = df.iloc[idx][secondary]

    # 깔끔한 Funnel/Pyramid 차트 시각화
    fig_pyramid = go.Figure(go.Funnel(
        y = [secondary, primary, producer],
        x = [curr_s, curr_c, curr_p],
        textinfo = "value+percent initial",
        marker = {"color": ["purple", "orange", "green"]}
    ))
    fig_pyramid.update_layout(height=400, margin=dict(l=20, r=20, t=20, b=20))
    st.plotly_chart(fig_pyramid, use_container_width=True)

# 단계별 생태계 피드백 해설 박스
st.info(f"""
### 💡 피드백 과정 분석
1. **[초기 상태]:** 생태계 피라미드가 안정적인 평형 비율을 유지합니다.
2. **[파괴 발생 (t={event_time})]:** `{target_species}` 개체군이 **{change_type}**하였습니다.
3. **[순차적 반응]:** 먹이사슬 전파에 따라 먹이 수 부족/증가 및 포식 압력 변화로 피라미드 균형이 붕괴됩니다.
4. **[평형 회복]:** 음성 피드백(Negative Feedback) 작용으로 개체수가 다시 원래의 평형 상태로 회복됩니다.
""")

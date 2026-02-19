import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import plotly.graph_objects as go

st.set_page_config(page_title="유진로지스틱스 배차 최적화", layout="wide")

# --- 1. 기본 데이터 설정 ---
vehicles = [
    {'차량': '1번차량', '위치': '군포', '공차시간': '08:00', 'lat': 37.3617, 'lon': 126.9242},
    {'차량': '2번차량', '위치': '시흥', '공차시간': '09:00', 'lat': 37.3801, 'lon': 126.8030},
    {'차량': '3번차량', '위치': '인천', '공차시간': '07:00', 'lat': 37.4563, 'lon': 126.7052},
    {'차량': '4번차량', '위치': '용인', '공차시간': '07:30', 'lat': 37.2410, 'lon': 127.1774}
]

travel_times = {
    "군포": {"군포": 0, "시흥": 30, "인천": 60, "용인": 40},
}

# --- 사이드바 메뉴 ---
st.sidebar.title("🚚 스마트 배차 시스템")
menu = st.sidebar.radio("기능 선택", ["노선 수익 시뮬레이션", "공차 매칭 최적화"])

# ---------------------------------------------------------
# 메뉴 1: 노선 수익 시뮬레이션
# ---------------------------------------------------------
if menu == "노선 수익 시뮬레이션":
    routes = {
        "부산 (남구)": [390, 5.5],
        "대구 (북구)": [280, 4.0],
        "광주 (북구)": [270, 3.5],
        "대전 (대덕)": [140, 2.0],
        "인천 (중구)": [45, 1.0]
    }

    st.title("💰 노선별 배차 손익 시뮬레이터")
    st.caption("📍 출발지: 군포센터 / 🚛 차량: 5톤 윙바디 (연비 4.2km/L 기준)")

    st.subheader("📍 노선 및 단가 설정")
    col1, col2 = st.columns(2)

    with col1:
        destination = st.selectbox("도착지 선택", list(routes.keys()))
        distance = routes[destination][0]
        duration = routes[destination][1]
        st.info(f"🛣️ 편도: {distance}km / 🕒 예상: 약 {duration}시간")

    with col2:
        fuel_price = st.number_input("⛽ 현재 경유가 (원)", value=1580)
        unit_price = st.number_input("💵 km당 운임 단가 (원)", value=1100)

    revenue = distance * unit_price
    fuel_efficiency = 4.2
    toll_fee = 25000 if distance > 100 else 5000
    fuel_cost = (distance / fuel_efficiency * fuel_price)
    total_cost = fuel_cost + toll_fee
    profit = revenue - total_cost
    margin_rate = (profit / revenue) * 100 if revenue > 0 else 0

    fig = go.Figure(go.Indicator(
        mode = "gauge+number",
        value = margin_rate,
        title = {'text': f"{destination} 수익률 (%)"},
        gauge = {
            'axis': {'range': [-10, 40]},
            'bar': {'color': "#003366"},
            'steps': [
                {'range': [-10, 0], 'color': "#FF4B4B"},
                {'range': [0, 15], 'color': "#FFA500"},
                {'range': [15, 40], 'color': "#2CA02C"}
            ],
        }
    ))
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    st.subheader("📋 상세 분석 결과")
    c1, c2, c3 = st.columns(3)
    c1.metric("예상 매출", f"{int(revenue):,}원", help=f"공식: 거리({distance}km) × 단가({unit_price}원)")
    c2.metric("실행 원가", f"{int(total_cost):,}원", help=f"공식: 유류비({int(fuel_cost):,}원) + 통행료({toll_fee:,}원)")
    c3.metric("최종 마진", f"{int(profit):,}원", help="공식: 예상 매출 - 실행 원가")
    st.success(f"💡 {destination} 노선 운행 시 수익률은 {margin_rate:.1f}% 입니다.")

# ---------------------------------------------------------
# 메뉴 2: 공차 매칭 최적화
# ---------------------------------------------------------
elif menu == "공차 매칭 최적화":
    st.title("🎯 상차지별 최적 차량 매칭")
    st.caption("공차 시간과 이동 경로를 분석하여 시각화합니다.")

    st.subheader("📋 신규 화물 오더 입력")
    col1, col2 = st.columns(2)
    with col1:
        pickup_loc = st.selectbox("상차지(현 위치)", ["군포"]) 
    with col2:
        pickup_time = st.time_input("상차 희망 시간", value=datetime.strptime("10:00", "%H:%M").time())

    results = []
    for v in vehicles:
        empty_dt = datetime.combine(datetime.today(), datetime.strptime(v['공차시간'], "%H:%M").time())
        move_time = travel_times[pickup_loc].get(v['위치'], 0)
        eta_dt = empty_dt + timedelta(minutes=move_time)
        eta_str = eta_dt.strftime("%H:%M")
        possible_val = 1 if eta_dt.time() <= pickup_time else 0
        status_text = "✅ 가능" if possible_val == 1 else "❌ 지연"
        
        results.append({
            "possible_val": possible_val, "추천순위": "", "차량": v['차량'], "현재위치": v['위치'],
            "공차 발생": v['공차시간'], "이동시간": f"{move_time}분", "도착예정(ETA)": eta_str,
            "상태": status_text, "dist": move_time, "lat": v['lat'], "lon": v['lon']
        })

    res_df = pd.DataFrame(results)
    res_df = res_df.sort_values(by=["possible_val", "dist"], ascending=[False, True])
    
    rank_list = []
    current_rank = 1
    for i, row in res_df.iterrows():
        if row['possible_val'] == 1:
            rank_list.append(f"{current_rank}위"); current_rank += 1
        else: rank_list.append("-")
    res_df['추천순위'] = rank_list

    # --- 지도 시각화 (범례 하단 배치 버전) ---
    st.subheader("📍 차량 위치 현황")
    fig_map = go.Figure()

    # 1. 차량들 표시
    fig_map.add_trace(go.Scattermapbox(
        lat=res_df['lat'], lon=res_df['lon'],
        mode='markers+text',
        marker=go.scattermapbox.Marker(size=12, color='rgb(0, 51, 102)'),
        text=res_df['차량'], 
        textposition="top center", 
        name="공차 차량"
    ))

    # 2. 상차지(군포) 표시
    fig_map.add_trace(go.Scattermapbox(
        lat=[37.3617], lon=[126.9242],
        mode='markers',
        marker=go.scattermapbox.Marker(size=18, color='rgb(255, 75, 75)'),
        name="상차지(군포)"
    ))

    fig_map.update_layout(
        mapbox_style="carto-positron",
        mapbox=dict(center=dict(lat=37.35, lon=126.95), zoom=9),
        margin={"r":0,"t":20,"l":0,"b":0}, 
        height=450, # 범례 공간을 위해 높이를 살짝 키웠습니다
        showlegend=True,
        # --- 범례를 하단 중앙으로 이동 ---
        legend=dict(
            orientation="h",      # 가로 방향 배치
            yanchor="bottom",
            y=-0.15,              # 지도 아래쪽으로 위치 조정
            xanchor="center",
            x=0.5                 # 중앙 정렬
        )
    )
    st.plotly_chart(fig_map, use_container_width=True)

    st.subheader("📊 배차 우선순위 결과")
    display_df = res_df[['추천순위', '차량', '현재위치', '공차 발생', '이동시간', '도착예정(ETA)', '상태']]
    st.dataframe(display_df, hide_index=True, use_container_width=True)

    if res_df.iloc[0]['possible_val'] == 1:
        best_v = res_df.iloc[0]
        st.success(f"💡 **최적 추천:** 현재 **{best_v['차량']}**이 {best_v['공차 발생']}에 종료 후 가장 빠르게 투입 가능합니다.")
    else:
        st.error(f"⚠️ **주의:** 상차 시간 내에 도착 가능한 공차 차량이 없습니다.")
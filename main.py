import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
import koreanize_matplotlib  # 스트림릿 클라우드(리눅스) 환경 한글 깨짐 방지

# 페이지 기본 설정
st.set_page_config(page_title="연령별 자전거 교통사고 군집화 분석", layout="wide")

st.title("🚲 2025년 연령대별 자전거 교통사고 K-평균 군집화 분석")

# 1. 별표(**)가 그대로 보이지 않도록 HTML <b> 태그로 굵은 글씨 처리
st.markdown(
    "정제된 16개 데이터를 바탕으로 <b>사고건수(빈도)</b>와 <b>치사율(치명도)</b>을 표준화한 뒤, "
    "<b>K-평균 군집화(K=3)</b>를 적용한 사분면 산점도입니다.",
    unsafe_allow_html=True
)

# 2. CSV 파일 없이 코드에 직접 데이터 내장
data = {
    "운전자구분": [
        "가해운전자", "가해운전자", "가해운전자", "가해운전자",
        "가해운전자", "가해운전자", "가해운전자", "가해운전자",
        "피해운전자", "피해운전자", "피해운전자", "피해운전자",
        "피해운전자", "피해운전자", "피해운전자", "피해운전자"
    ],
    "연령대": [
        "12세 이하", "13-20세", "21-30세", "31-40세",
        "41-50세", "51-60세", "61-64세", "65세 이상",
        "12세 이하", "13-20세", "21-30세", "31-40세",
        "41-50세", "51-60세", "61-64세", "65세 이상"
    ],
    "사고건수": [558, 1101, 420, 338, 406, 620, 313, 1346,
                 907, 1127, 671, 583, 685, 1000, 561, 2405],
    "사망자수": [0, 5, 0, 2, 10, 11, 2, 55,
                 1, 2, 2, 3, 2, 9, 7, 80],
    "치사율": [0.0, 0.5, 0.0, 0.6, 2.5, 1.8, 0.6, 4.1,
               0.1, 0.2, 0.3, 0.5, 0.3, 0.9, 1.2, 3.3],
    "부상자수": [614, 1220, 458, 370, 448, 689, 342, 1380,
                 939, 1200, 704, 602, 740, 1039, 573, 2393]
}

df = pd.DataFrame(data)

# 3. 데이터 표준화 및 K-평균 군집화 (K=3)
features = df[["사고건수", "치사율"]].values
scaler = StandardScaler()
features_scaled = scaler.fit_transform(features)

kmeans = KMeans(n_clusters=3, random_state=42, n_init=10)
df["cluster"] = kmeans.fit_predict(features_scaled)

# 군집별 평균을 기준으로 직관적인 그룹 이름 자동 매핑
cluster_means = df.groupby("cluster")[["사고건수", "치사율"]].mean()
cluster_high = cluster_means["치사율"].idxmax()  # 고위험·고빈도 (65세 이상)
cluster_low = cluster_means["치사율"].idxmin()   # 일반·저치사
cluster_mid = [c for c in [0, 1, 2] if c not in [cluster_high, cluster_low]][0]  # 주의·중고치사

cluster_names = {
    cluster_high: "그룹 A: 고위험·고빈도 (65세 이상)",
    cluster_mid: "그룹 B: 주의·중고치사 (중장년 일부)",
    cluster_low: "그룹 C: 일반·저치사 (청소년·청장년 등)"
}
cluster_colors = {
    cluster_high: "#EF4444",  # 빨강
    cluster_mid: "#F59E0B",   # 주황
    cluster_low: "#3B82F6"    # 파랑
}
df["그룹"] = df["cluster"].map(cluster_names)

# 4. 사분면 산점도 그래프 그리기
mean_acc = df["사고건수"].mean()
mean_fat = df["치사율"].mean()

fig, ax = plt.subplots(figsize=(12, 8.2), dpi=150)

# 평균 기준선
ax.axvline(mean_acc, color="#6B7280", linestyle="--", linewidth=1.2, alpha=0.8)
ax.axhline(mean_fat, color="#6B7280", linestyle="--", linewidth=1.2, alpha=0.8)

# 사분면 안내 라벨 (제3사분면 박스를 빈 공간인 좌측 상단 근처로 이동)
ax.text(2520, 4.6, "제1사분면\n고빈도 · 고치사\n(최우선 관리)", fontsize=10, color="#B91C1C",
        fontweight="bold", ha="right

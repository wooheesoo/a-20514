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
        fontweight="bold", ha="right", va="top",
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#FEE2E2", edgecolor="none", alpha=0.75))
ax.text(210, 4.6, "제2사분면\n저빈도 · 고치사\n(치명도 주의)", fontsize=10, color="#B45309",
        fontweight="bold", ha="left", va="top",
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#FEF3C7", edgecolor="none", alpha=0.75))
ax.text(210, 0.96, "제3사분면\n저빈도 · 저치사\n(상대적 안전)", fontsize=9.5, color="#1D4ED8",
        fontweight="bold", ha="left", va="top",
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#DBEAFE", edgecolor="none", alpha=0.75))
ax.text(2520, 0.02, "제4사분면\n고빈도 · 저치사\n(사고 예방 교육)", fontsize=10, color="#047857",
        fontweight="bold", ha="right", va="bottom",
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#D1FAE5", edgecolor="none", alpha=0.75))

# 점 찍기 (가해=동그라미, 피해=네모)
for c in [cluster_high, cluster_mid, cluster_low]:
    sub = df[df["cluster"] == c]
    for role, marker in [("가해운전자", "o"), ("피해운전자", "s")]:
        r_sub = sub[sub["운전자구분"] == role]
        if len(r_sub) > 0:
            ax.scatter(
                r_sub["사고건수"], r_sub["치사율"],
                c=cluster_colors[c], marker=marker, s=160,
                edgecolors="white", linewidth=1.2, alpha=0.9, zorder=4
            )

# 범례 설정 (그래프 바깥 상단으로 충분히 띄워 점과 가려지지 않도록 수정)
legend_elements = [
    Line2D([0], [0], marker="o", color="w", label=cluster_names[cluster_high], markerfacecolor=cluster_colors[cluster_high], markersize=10),
    Line2D([0], [0], marker="o", color="w", label=cluster_names[cluster_mid], markerfacecolor=cluster_colors[cluster_mid], markersize=10),
    Line2D([0], [0], marker="o", color="w", label=cluster_names[cluster_low], markerfacecolor=cluster_colors[cluster_low], markersize=10),
    Line2D([0], [0], marker="o", color="w", label="가해운전자 (●)", markerfacecolor="#374151", markersize=9),
    Line2D([0], [0], marker="s", color="w", label="피해운전자 (■)", markerfacecolor="#374151", markersize=9),
]
ax.legend(handles=legend_elements, loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=3, fontsize=9.5, frameon=True)

# 각 점의 이름표 배치 (겹침 방지 조정)
offsets = {
    ("가해운전자", "65세 이상"): (0, 13),
    ("피해운전자", "65세 이상"): (-10, 12),
    ("가해운전자", "41-50세"): (12, 8),
    ("가해운전자", "51-60세"): (12, 8),
    ("피해운전자", "61-64세"): (10, 10),
    ("피해운전자", "51-60세"): (10, 10),
    ("가해운전자", "13-20세"): (-10, 12),
    ("피해운전자", "13-20세"): (10, -14),
    ("피해운전자", "12세 이하"): (10, -13),
    ("피해운전자", "41-50세"): (14, 8),
    ("피해운전자", "21-30세"): (10, -14),
    ("피해운전자", "31-40세"): (-8, 12),
    ("가해운전자", "12세 이하"): (0, -15),
    ("가해운전자", "21-30세"): (0, 13),
    ("가해운전자", "31-40세"): (-10, 12),
    ("가해운전자", "61-64세"): (-12, -14),
}

for _, row in df.iterrows():
    role_short = "가해" if row["운전자구분"] == "가해운전자" else "피해"
    txt = f"{row['연령대']}({role_short})"
    dx, dy = offsets.get((row["운전자구분"], row["연령대"]), (8, 8))
    ax.annotate(
        txt, (row["사고건수"], row["치사율"]),
        xytext=(dx, dy), textcoords="offset points",
        fontsize=8.5, color="#1F2937",
        ha="center", va="center", zorder=5
    )

# 평균선 수치 표시
ax.text(mean_acc + 20, 4.65, f"평균 사고건수 ({mean_acc:.0f}건)", fontsize=8.5, color="#4B5563", va="top")
ax.text(2520, mean_fat + 0.08, f"평균 치사율 ({mean_fat:.2f}%)", fontsize=8.5, color="#4B5563", ha="right")

ax.set_title("2025년 연령대별 자전거 교통사고 K-평균 군집화 (K=3) 사분면 산점도", fontsize=14, fontweight="bold", pad=55)
ax.set_xlabel("사고건수 (건)", fontsize=11, labelpad=8)
ax.set_ylabel("치사율 (%)", fontsize=11, labelpad=8)
ax.set_xlim(180, 2560)
ax.set_ylim(-0.3, 4.8)
ax.grid(True, linestyle=":", alpha=0.5)

plt.tight_layout()

# 스트림릿 화면에 그래프 출력
st.pyplot(fig)

# 5. 하단 요약 정보 및 데이터 표 표시
st.subheader("그룹별 요약 통계 및 데이터")
summary_df = df.groupby("그룹")[["사고건수", "치사율", "사망자수", "부상자수"]].mean().round(2)
st.dataframe(summary_df, use_container_width=True)

with st.expander("전체 16행 군집화 결과 데이터 보기"):
    st.dataframe(df[["운전자구분", "연령대", "사고건수", "사망자수", "치사율", "부상자수", "그룹"]], use_container_width=True)

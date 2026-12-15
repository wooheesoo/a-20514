import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.metrics import (
    mean_squared_error,
    mean_absolute_error,
    r2_score,
    mean_absolute_percentage_error,
)

# 1. 페이지 기본 설정
st.set_page_config(
    page_title="다이아몬드 가격 예측 분석 보고서",
    page_icon="💎",
    layout="wide",
)

# 등급 서열 정의 (최하위 -> 최상위)
CUT_ORDER = ["Fair", "Good", "Very Good", "Premium", "Ideal"]
COLOR_ORDER = ["J", "I", "H", "G", "F", "E", "D"]
CLARITY_ORDER = ["I1", "SI2", "SI1", "VS2", "VS1", "VVS2", "VVS1", "IF"]


@st.cache_data
def load_and_preprocess_data(filepath: str = "diamonds.csv"):
    raw_df = pd.read_csv(filepath)
    raw_count = len(raw_df)

    # 1) 중복 제거 (146건)
    dedup_df = raw_df.drop_duplicates().reset_index(drop=True)
    dup_removed = raw_count - len(dedup_df)

    # 2) 물리적 치수 0 오류(19건) 및 극단치(3건) 제거
    cond_zero = (dedup_df["x"] == 0) | (dedup_df["y"] == 0) | (dedup_df["z"] == 0)
    cond_extreme = (dedup_df["y"] > 20) | (dedup_df["z"] > 10)
    clean_df = dedup_df[~(cond_zero | cond_extreme)].reset_index(drop=True)
    outlier_removed = len(dedup_df) - len(clean_df)

    # 3) 4C 범주형 순서 지정 및 원-핫 인코딩 (Baseline: Fair, J, I1)
    model_df = clean_df[["carat", "cut", "color", "clarity", "price"]].copy()
    model_df["cut"] = pd.Categorical(model_df["cut"], categories=CUT_ORDER)
    model_df["color"] = pd.Categorical(model_df["color"], categories=COLOR_ORDER)
    model_df["clarity"] = pd.Categorical(model_df["clarity"], categories=CLARITY_ORDER)

    ohe = pd.get_dummies(
        model_df[["cut", "color", "clarity"]], drop_first=True, dtype=int
    )
    X = pd.concat(
        [np.log(model_df[["carat"]]).rename(columns={"carat": "log_carat"}), ohe],
        axis=1,
    )
    y_log = np.log(model_df["price"])

    # 4) 8:2 층화 분할 (log_price 10분위 기준)
    price_bins = pd.qcut(y_log, q=10, labels=False)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y_log, test_size=0.2, random_state=42, stratify=price_bins
    )

    stats = {
        "raw_count": raw_count,
        "dup_removed": dup_removed,
        "outlier_removed": outlier_removed,
        "final_count": len(clean_df),
    }
    return raw_df, clean_df, X_train, X_test, y_train, y_test, stats


@st.cache_resource
def train_loglog_model(_X_train, _y_train, _X_test, _y_test):
    model = LinearRegression()
    model.fit(_X_train, _y_train)

    # Duan's Smearing 보정 계수
    train_pred_log = model.predict(_X_train)
    smearing_factor = float(np.mean(np.exp(_y_train - train_pred_log)))

    # 테스트셋 예측 및 달러 환산
    test_pred_log = model.predict(_X_test)
    test_pred_dollar = np.exp(test_pred_log) * smearing_factor
    test_actual_dollar = np.exp(_y_test)

    metrics = {
        "log_r2": r2_score(_y_test, test_pred_log),
        "log_rmse": np.sqrt(mean_squared_error(_y_test, test_pred_log)),
        "dollar_r2": r2_score(test_actual_dollar, test_pred_dollar),
        "dollar_rmse": np.sqrt(
            mean_squared_error(test_actual_dollar, test_pred_dollar)
        ),
        "dollar_mae": mean_absolute_error(test_actual_dollar, test_pred_dollar),
        "dollar_mape": mean_absolute_percentage_error(
            test_actual_dollar, test_pred_dollar
        )
        * 100,
        "smearing_factor": smearing_factor,
    }

    eval_df = pd.DataFrame(
        {
            "Actual_Log": _y_test.values,
            "Predicted_Log": test_pred_log,
            "Residual_Log": _y_test.values - test_pred_log,
            "Actual_Dollar": test_actual_dollar.values,
            "Predicted_Dollar": test_pred_dollar,
        }
    )

    coef_df = pd.DataFrame(
        {
            "피처명": ["Intercept"] + list(_X_train.columns),
            "회귀계수 (β)": [model.intercept_] + list(model.coef_),
            "가격 배수 exp(β)": [np.exp(model.intercept_)] + list(np.exp(model.coef_)),
        }
    )

    return model, smearing_factor, metrics, eval_df, coef_df


# 데이터 및 모델 로드
try:
    raw_df, clean_df, X_train, X_test, y_train, y_test, stats = (
        load_and_preprocess_data("diamonds.csv")
    )
    model, smearing_factor, metrics, eval_df, coef_df = train_loglog_model(
        X_train, y_train, X_test, y_test
    )
except FileNotFoundError:
    st.error(
        "저장소 루트 경로에 `diamonds.csv` 파일이 없습니다. GitHub 저장소에 `diamonds.csv`를 함께 업로드해 주세요."
    )
    st.stop()

# 상단 타이틀
st.title("💎 다이아몬드 가격 예측 데이터 분석 및 모델링 보고서")
st.markdown(
    "Kaggle 다이아몬드 데이터셋의 **정제 과정, 4C 변수 선정 근거, Log-Log 다중 선형 회귀 모델 성능 및 실시간 가격 시뮬레이터**를 정리한 대시보드입니다."
)

# 탭 구성
tab1, tab2, tab3, tab4 = st.tabs(
    [
        "1. 데이터 요약 및 전처리",
        "2. 상관관계 및 변수 선정",
        "3. 선형 회귀 모델 학습 결과",
        "4. 실시간 가격 예측 시뮬레이터",
    ]
)

# ==========================================
# TAB 1: 데이터 요약 및 전처리
# ==========================================
with tab1:
    st.subheader("데이터 정제 파이프라인 요약")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("원본 데이터", f"{stats['raw_count']:,} 건")
    c2.metric("중복 행 제거", f"-{stats['dup_removed']:,} 건")
    c3.metric("치수 0 · 극단치 제거", f"-{stats['outlier_removed']:,} 건")
    c4.metric("최종 분석 데이터", f"{stats['final_count']:,} 건")

    st.markdown(
        """
        * **중복 데이터 처리:** 모든 열이 완전히 일치하는 중복 행 146건을 삭제했습니다.
        * **이상치 일괄 삭제 기준:** 물리적으로 불가능한 치수(`x=0`, `y=0`, `z=0`) 19건과 소수점 오기입으로 추정되는 극단치(`y > 20mm` 또는 `z > 10mm`) 3건은 전체 표본의 0.04% 수준이므로 인위적 대체 대신 일괄 삭제했습니다.
        """
    )

    col_left, col_right = st.columns(2)
    with col_left:
        st.markdown("**정제 후 수치형 변수 기초 통계**")
        desc = (
            clean_df[["carat", "depth", "table", "x", "y", "z", "price"]]
            .describe()
            .T[["count", "mean", "50%", "std", "min", "max"]]
        )
        desc.columns = ["개수", "평균", "중앙값", "표준편차", "최솟값", "최댓값"]
        st.dataframe(desc.style.format("{:.2f}"), use_container_width=True)

    with col_right:
        st.markdown("**가격(`price`) 분포의 우측 편향과 로그 변환 효과**")
        fig_hist = px.histogram(
            clean_df,
            x="price",
            nbins=50,
            title=f"원본 가격 분포 (왜도 Skewness = {clean_df['price'].skew():.2f})",
            labels={"price": "가격 (USD)"},
            color_discrete_sequence=["#2b5c8f"],
        )
        fig_hist.update_layout(height=360, margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig_hist, use_container_width=True)

# ==========================================
# TAB 2: 상관관계 및 변수 선정
# ==========================================
with tab2:
    st.subheader("독립변수와 가격(`price`) 간 상관관계 및 4C 변수 선정 근거")

    # 순서형 매핑 후 상관계수 계산
    temp_df = clean_df.copy()
    temp_df["cut_ord"] = temp_df["cut"].map({v: i + 1 for i, v in enumerate(CUT_ORDER)})
    temp_df["color_ord"] = temp_df["color"].map(
        {v: i + 1 for i, v in enumerate(COLOR_ORDER)}
    )
    temp_df["clarity_ord"] = temp_df["clarity"].map(
        {v: i + 1 for i, v in enumerate(CLARITY_ORDER)}
    )

    feats = [
        "carat",
        "y",
        "x",
        "z",
        "color_ord",
        "clarity_ord",
        "table",
        "cut_ord",
        "depth",
    ]
    corr_table = pd.DataFrame(
        {
            "변수명": [
                "carat (무게)",
                "y (너비)",
                "x (길이)",
                "z (깊이)",
                "color (색상 등급)",
                "clarity (투명도 등급)",
                "table (상단 비율)",
                "cut (커팅 등급)",
                "depth (깊이 비율)",
            ],
            "피어슨 상관계수 (r)": [
                temp_df[f].corr(temp_df["price"], method="pearson") for f in feats
            ],
            "스피어만 상관계수 (ρ)": [
                temp_df[f].corr(temp_df["price"], method="spearman") for f in feats
            ],
        }
    )

    c_left, c_right = st.columns([1.1, 1])
    with c_left:
        st.dataframe(
            corr_table.style.format(
                {"피어슨 상관계수 (r)": "{:+.4f}", "스피어만 상관계수 (ρ)": "{:+.4f}"}
            ),
            use_container_width=True,
            hide_index=True,
        )
        st.info(
            "**심슨의 역설(교란 효과):** `color`, `clarity`, `cut`의 단독 상관계수가 음수로 나타나는 이유는 대형 다이아몬드(고가격) 표본에 하위 등급이 집중되어 있기 때문입니다. `carat`을 통제하면 모두 양(+)의 가격 기여도로 전환됩니다."
        )

    with c_right:
        st.markdown("**최종 모델링 설계 결정사항**")
        st.markdown(
            """
            1. **독립변수 4C 확정 (`carat`, `cut`, `color`, `clarity`):** `carat`과 상관계수가 0.95 이상으로 중복되는 물리적 치수(`x, y, z`)를 제거해 다중공선성을 차단했습니다.
            2. **범주형 3변수 원-핫 인코딩:** 보석학적으로 세 속성 모두 서열이 존재하지만, 등급 간 가격 상승 폭이 비등간적이므로 원-핫 인코딩(총 17개 더미 변수)을 적용했습니다.
            3. **양변 자연로그(Log-Log) 변환:** `carat`과 `price` 모두 로그 변환하여 음수 가격 예측 문제를 해결하고 지수적 가격 상승 곡선을 선형화했습니다.
            4. **데이터 분할 (8 : 2 층화 추출):** `log_price` 10분위 구간 기준 층화 분할로 훈련셋(43,017건)과 테스트셋(10,755건)을 구성했습니다.
            """
        )

# ==========================================
# TAB 3: 선형 회귀 모델 학습 결과
# ==========================================
with tab3:
    st.subheader("Log-Log 다중 선형 회귀 모델 성능 평가 (테스트셋 10,755건)")

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("테스트 R² (로그 스케일)", f"{metrics['log_r2']:.4f}")
    m2.metric("테스트 R² (달러 환산)", f"{metrics['dollar_r2']:.4f}")
    m3.metric("RMSE (오차 제곱근)", f"${metrics['dollar_rmse']:,.2f}")
    m4.metric("MAE (평균 절대 오차)", f"${metrics['dollar_mae']:,.2f}")
    m5.metric("MAPE (평균 오차율)", f"{metrics['dollar_mape']:.2f}%")

    g1, g2 = st.columns(2)
    with g1:
        sample_eval = eval_df.sample(n=min(2500, len(eval_df)), random_state=42)
        fig_scatter = px.scatter(
            sample_eval,
            x="Actual_Dollar",
            y="Predicted_Dollar",
            opacity=0.35,
            title="실제 가격 vs 모델 예측 가격 (달러 기준, 샘플 2,500건)",
            labels={"Actual_Dollar": "실제 가격 ($)", "Predicted_Dollar": "예측 가격 ($)"},
            color_discrete_sequence=["#1b9e77"],
        )
        fig_scatter.add_trace(
            go.Scatter(
                x=[0, 19000],
                y=[0, 19000],
                mode="lines",
                name="이상적 예측선 (y=x)",
                line=dict(color="red", dash="dash"),
            )
        )
        fig_scatter.update_layout(height=420)
        st.plotly_chart(fig_scatter, use_container_width=True)

    with g2:
        fig_resid = px.histogram(
            eval_df,
            x="Residual_Log",
            nbins=50,
            title="로그 스케일 잔차 분포: ln(실제가) - ln(예측가)",
            labels={"Residual_Log": "로그 잔차"},
            color_discrete_sequence=["#4e79a7"],
        )
        fig_resid.add_vline(x=0, line_dash="dash", line_color="red")
        fig_resid.update_layout(height=420)
        st.plotly_chart(fig_resid, use_container_width=True)

    st.markdown("**학습된 회귀계수 및 기준 등급(`Fair`, `J`, `I1`) 대비 가격 배수**")
    st.dataframe(
        coef_df.style.format(
            {"회귀계수 (β)": "{:+.4f}", "가격 배수 exp(β)": "{:.4f} 배"}
        ),
        use_container_width=True,
        hide_index=True,
    )

# ==========================================
# TAB 4: 실시간 가격 예측 시뮬레이터
# ==========================================
with tab4:
    st.subheader("다이아몬드 4C 스펙 기반 실시간 가격 예측")
    st.markdown("원하는 4C 등급과 무게를 선택하면 학습된 Log-Log 선형 회귀 모델이 예상 시장 가격을 산출합니다.")

    in1, in2, in3, in4 = st.columns(4)
    with in1:
        input_carat = st.slider(
            "무게 (Carat)", min_value=0.20, max_value=5.00, value=1.00, step=0.01
        )
    with in2:
        input_cut = st.selectbox("연마 등급 (Cut)", options=CUT_ORDER, index=4)
    with in3:
        input_color = st.selectbox("색상 등급 (Color)", options=COLOR_ORDER, index=3)
    with in4:
        input_clarity = st.selectbox(
            "투명도 등급 (Clarity)", options=CLARITY_ORDER, index=3
        )

    # 입력 피처 벡터 생성
    input_dict = {col: 0.0 for col in X_train.columns}
    input_dict["log_carat"] = np.log(input_carat)
    if f"cut_{input_cut}" in input_dict:
        input_dict[f"cut_{input_cut}"] = 1.0
    if f"color_{input_color}" in input_dict:
        input_dict[f"color_{input_color}"] = 1.0
    if f"clarity_{input_clarity}" in input_dict:
        input_dict[f"clarity_{input_clarity}"] = 1.0

    input_df = pd.DataFrame([input_dict])
    pred_log_val = model.predict(input_df)[0]
    pred_dollar_val = np.exp(pred_log_val) * smearing_factor

    # 신뢰구간(로그 RMSE ±1 표준오차 범위) 산출
    lower_bound = np.exp(pred_log_val - metrics["log_rmse"]) * smearing_factor
    upper_bound = np.exp(pred_log_val + metrics["log_rmse"]) * smearing_factor

    st.divider()
    res1, res2, res3 = st.columns(3)
    res1.metric("모델 예측 가격", f"${pred_dollar_val:,.2f}")
    res2.metric("캐럿당 단가 ($/ct)", f"${(pred_dollar_val / input_carat):,.2f}")
    res3.metric("예상 오차 범위 (±1σ)", f"${lower_bound:,.0f} ~ ${upper_bound:,.0f}")

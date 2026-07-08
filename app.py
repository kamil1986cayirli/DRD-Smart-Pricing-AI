import streamlit as st
import pandas as pd
from datetime import datetime
from pathlib import Path

st.set_page_config(
    page_title="DRD Smart Pricing AI",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown(
    """
    <style>
        .main-header {
            background: linear-gradient(135deg, #111827 0%, #1f2937 55%, #991b1b 100%);
            padding: 28px 32px;
            border-radius: 18px;
            margin-bottom: 24px;
            border: 1px solid rgba(255,255,255,0.08);
        }
        .main-header h1 {
            color: white;
            font-size: 42px;
            margin: 0;
            font-weight: 800;
            letter-spacing: -0.5px;
        }
        .main-header p {
            color: #d1d5db;
            font-size: 16px;
            margin-top: 8px;
            margin-bottom: 0;
        }
        .metric-card {
            background: linear-gradient(180deg, rgba(255,255,255,0.06), rgba(255,255,255,0.025));
            border: 1px solid rgba(255,255,255,0.08);
            border-radius: 16px;
            padding: 18px 20px;
            height: 130px;
        }
        .metric-label {
            color: #9ca3af;
            font-size: 13px;
            font-weight: 600;
            margin-bottom: 8px;
        }
        .metric-value {
            color: white;
            font-size: 30px;
            font-weight: 800;
        }
        .metric-sub {
            color: #9ca3af;
            font-size: 12px;
            margin-top: 6px;
        }
        .green-box {
            background: rgba(22, 163, 74, 0.16);
            border: 1px solid rgba(34, 197, 94, 0.30);
            border-radius: 14px;
            padding: 16px 18px;
            color: #86efac;
            font-weight: 600;
        }
        .yellow-box {
            background: rgba(234, 179, 8, 0.14);
            border: 1px solid rgba(234, 179, 8, 0.30);
            border-radius: 14px;
            padding: 16px 18px;
            color: #fde68a;
            font-weight: 600;
        }
        .red-box {
            background: rgba(220, 38, 38, 0.14);
            border: 1px solid rgba(248, 113, 113, 0.30);
            border-radius: 14px;
            padding: 16px 18px;
            color: #fecaca;
            font-weight: 600;
        }
    </style>
    """,
    unsafe_allow_html=True
)


def format_tl(value: float) -> str:
    return f"{value:,.0f} TL".replace(",", ".")


def metric_card(label, value, sub=""):
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-sub">{sub}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def status_box(status, text):
    css_class = {"success": "green-box", "warning": "yellow-box", "error": "red-box"}[status]
    st.markdown(f'<div class="{css_class}">{text}</div>', unsafe_allow_html=True)


def calculate_win_probability(selected_price, recommended_price, payment_risk, customer_type):
    price_position = selected_price / recommended_price

    if price_position <= 0.95:
        probability = 88
    elif price_position <= 1.00:
        probability = 78
    elif price_position <= 1.05:
        probability = 64
    elif price_position <= 1.10:
        probability = 48
    else:
        probability = 32

    if payment_risk == "Yüksek":
        probability -= 5
    elif payment_risk == "Düşük":
        probability += 3

    if customer_type == "Stratejik Müşteri":
        probability += 6
    elif customer_type == "Yeni Müşteri":
        probability -= 2

    return max(5, min(95, probability))


def calculate_risk_score(payment_risk, sector, user_profile):
    score = {"Düşük": 25, "Orta": 55, "Yüksek": 80}[payment_risk]

    if sector in ["İnşaat", "Lojistik"]:
        score += 8
    elif sector in ["Finans", "Kamu"]:
        score -= 5

    if user_profile in ["Saha", "VIP"]:
        score += 5

    return max(0, min(100, score))


def calculate_profit_score(margin):
    return max(0, min(100, int(margin * 3)))


def get_price_comment(selected_price, minimum_price, margin, win_probability):
    if selected_price < minimum_price:
        return "error", "Seçilen fiyat minimum kârlılık eşiğinin altında. Yönetici onayı gerektirir."
    if margin < 10:
        return "warning", "Marj düşük. Kazanma olasılığı iyi olsa bile kârlılık riski bulunuyor."
    if win_probability < 50:
        return "warning", "Fiyat rekabetçi olmayabilir. Kazanma olasılığı düşük görünüyor."
    return "success", "Fiyat, kârlılık ve kazanma olasılığı açısından dengeli görünüyor."


@st.cache_data
def load_vehicle_catalog():
    file_path = Path("data/vehicles.csv")
    if not file_path.exists():
        st.error("Araç kataloğu bulunamadı: data/vehicles.csv")
        st.stop()
    return pd.read_csv(file_path)


KM_FACTOR = {
    10000: 0.95,
    15000: 1.00,
    20000: 1.08,
    30000: 1.18,
    40000: 1.32,
    50000: 1.48
}

SECTOR_FACTOR = {
    "Finans": 1.05,
    "FMCG": 1.03,
    "Lojistik": 1.10,
    "Teknoloji": 1.02,
    "İnşaat": 1.12,
    "Kamu": 0.98,
    "Perakende": 1.04,
    "Sağlık": 1.03,
    "Enerji": 1.06
}

CUSTOMER_FACTOR = {
    "Yeni Müşteri": 1.04,
    "Mevcut Müşteri": 0.99,
    "Stratejik Müşteri": 0.96
}

PROFILE_FACTOR = {
    "Satış": 1.07,
    "Saha": 1.10,
    "Yönetici": 1.03,
    "Operasyon": 1.05,
    "VIP": 1.12,
    "Pool Car": 1.06
}

RISK_FACTOR = {
    "Düşük": 0.98,
    "Orta": 1.04,
    "Yüksek": 1.12
}

SEGMENT_FACTOR = {
    "B": 0.96,
    "C": 1.00,
    "D": 1.08,
    "SUV": 1.12,
    "Premium": 1.22
}


vehicles = load_vehicle_catalog()

st.markdown(
    """
    <div class="main-header">
        <h1>DRD Smart Pricing AI</h1>
        <p>Araç kataloğu destekli dinamik fiyatlama ve teklif simülasyonu</p>
    </div>
    """,
    unsafe_allow_html=True
)

st.sidebar.title("🚗 Fiyatlama Paneli")
st.sidebar.caption("Araç kataloğundan seçim yapın, varsayılan maliyetler otomatik gelsin.")

st.sidebar.subheader("Araç Kataloğu")
brand = st.sidebar.selectbox("Marka", sorted(vehicles["brand"].unique()))
model_options = sorted(vehicles.loc[vehicles["brand"] == brand, "model"].unique())
model = st.sidebar.selectbox("Model", model_options)

selected_vehicle = vehicles[(vehicles["brand"] == brand) & (vehicles["model"] == model)].iloc[0]

segment = selected_vehicle["segment"]
default_list_price = int(selected_vehicle["list_price"])
default_residual_rate = int(selected_vehicle["residual_rate"])
default_maintenance = int(selected_vehicle["maintenance_cost"])
default_insurance = int(selected_vehicle["insurance_cost"])
default_operational = int(selected_vehicle["operational_cost"])

st.sidebar.info(f"Segment: {segment}")

list_price = st.sidebar.number_input(
    "Araç Liste Fiyatı (TL)",
    min_value=500_000,
    max_value=15_000_000,
    value=default_list_price,
    step=50_000
)

residual_rate = st.sidebar.slider(
    "Sözleşme Sonu 2. El Değer Oranı (%)",
    min_value=30,
    max_value=80,
    value=default_residual_rate
)

st.sidebar.subheader("Kiralama Koşulları")
duration = st.sidebar.selectbox("Kiralama Süresi (Ay)", [12, 24, 36, 48, 60], index=2)
annual_km = st.sidebar.selectbox("Yıllık KM", [10000, 15000, 20000, 30000, 40000, 50000], index=2)

st.sidebar.subheader("Müşteri Profili")
sector = st.sidebar.selectbox("Firma Sektörü", list(SECTOR_FACTOR.keys()))
customer_type = st.sidebar.selectbox("Müşteri Tipi", list(CUSTOMER_FACTOR.keys()))
user_profile = st.sidebar.selectbox("Kullanıcı Profili", list(PROFILE_FACTOR.keys()))
payment_risk = st.sidebar.selectbox("Ödeme Riski", list(RISK_FACTOR.keys()), index=1)

st.sidebar.subheader("Maliyet Parametreleri")
maintenance_cost = st.sidebar.number_input("Aylık Bakım Maliyeti (TL)", 0, 100_000, default_maintenance, step=250)
insurance_cost = st.sidebar.number_input("Aylık Sigorta Maliyeti (TL)", 0, 100_000, default_insurance, step=250)
tax_cost = st.sidebar.number_input("Aylık Vergi / MTV Payı (TL)", 0, 100_000, 1_000, step=250)
operational_cost = st.sidebar.number_input("Aylık Operasyonel Maliyet (TL)", 0, 100_000, default_operational, step=250)

finance_rate = st.sidebar.slider("Aylık Finansman Maliyeti (%)", 1.0, 8.0, 3.2, step=0.1)
target_margin = st.sidebar.slider("Hedef Kâr Marjı (%)", 5, 35, 18)

residual_value = list_price * residual_rate / 100
depreciation_total = list_price - residual_value
monthly_depreciation = depreciation_total / duration
monthly_finance_cost = list_price * finance_rate / 100

base_monthly_cost = (
    monthly_depreciation
    + monthly_finance_cost
    + maintenance_cost
    + insurance_cost
    + tax_cost
    + operational_cost
)

adjusted_cost = (
    base_monthly_cost
    * KM_FACTOR[annual_km]
    * SECTOR_FACTOR[sector]
    * CUSTOMER_FACTOR[customer_type]
    * PROFILE_FACTOR[user_profile]
    * RISK_FACTOR[payment_risk]
    * SEGMENT_FACTOR[segment]
)

minimum_price = adjusted_cost * 1.08
recommended_price = adjusted_cost * (1 + target_margin / 100)
target_price = recommended_price
maximum_price = adjusted_cost * 1.30

selected_price = st.slider(
    "Satış Ekibinin Teklif Edeceği Aylık Fiyat",
    min_value=int(minimum_price * 0.90),
    max_value=int(maximum_price * 1.10),
    value=int(recommended_price),
    step=500
)

margin = ((selected_price - adjusted_cost) / selected_price) * 100
win_probability = calculate_win_probability(selected_price, recommended_price, payment_risk, customer_type)
risk_score = calculate_risk_score(payment_risk, sector, user_profile)
profit_score = calculate_profit_score(margin)
status, comment = get_price_comment(selected_price, minimum_price, margin, win_probability)

st.subheader("Teklif Özeti")

col1, col2, col3, col4 = st.columns(4)
with col1:
    metric_card("Önerilen Aylık Fiyat", format_tl(recommended_price), f"{brand} {model}")
with col2:
    metric_card("Seçilen Teklif", format_tl(selected_price), f"Tahmini marj %{margin:.1f}")
with col3:
    metric_card("Kazanma Olasılığı", f"%{win_probability}", "Fiyat rekabet seviyesi")
with col4:
    metric_card("Risk Skoru", f"{risk_score}/100", payment_risk + " ödeme riski")

status_box(status, comment)

st.divider()

st.subheader("1. Fiyat Bandı")
col5, col6, col7, col8 = st.columns(4)
col5.metric("Minimum Fiyat", format_tl(minimum_price))
col6.metric("Önerilen Fiyat", format_tl(recommended_price))
col7.metric("Hedef Fiyat", format_tl(target_price))
col8.metric("Maksimum Fiyat", format_tl(maximum_price))

st.divider()

st.subheader("2. Skorlar")
st.write("Kazanma Olasılığı")
st.progress(win_probability / 100)
st.write("Kârlılık Skoru")
st.progress(profit_score / 100)
st.write("Risk Skoru")
st.progress(risk_score / 100)

st.divider()

st.subheader("3. AI Açıklaması")
st.markdown(
    f"""
    Bu fiyat önerisi **{brand} {model}** aracı için araç kataloğundaki varsayılan
    maliyet bilgileri kullanılarak hesaplanmıştır.

    Araç segmenti **{segment}**, kiralama süresi **{duration} ay**, yıllık kilometre
    **{annual_km:,} km**, firma sektörü **{sector}**, müşteri tipi **{customer_type}**,
    kullanıcı profili **{user_profile}** ve ödeme riski **{payment_risk}** olarak dikkate alınmıştır.

    Önerilen aylık fiyat **{format_tl(recommended_price)}**, seçilen teklif fiyatı
    **{format_tl(selected_price)}**, tahmini marj ise **%{margin:.1f}** olarak hesaplanmıştır.
    """
)

st.divider()

left, right = st.columns(2)

with left:
    st.subheader("4. Maliyet Kırılımı")
    cost_data = pd.DataFrame({
        "Kalem": [
            "Aylık Amortisman",
            "Aylık Finansman",
            "Bakım",
            "Sigorta",
            "Vergi / MTV",
            "Operasyon",
            "Baz Aylık Maliyet",
            "Katsayılı Maliyet"
        ],
        "Tutar": [
            monthly_depreciation,
            monthly_finance_cost,
            maintenance_cost,
            insurance_cost,
            tax_cost,
            operational_cost,
            base_monthly_cost,
            adjusted_cost
        ]
    })
    cost_data["Tutar"] = cost_data["Tutar"].apply(format_tl)
    st.dataframe(cost_data, use_container_width=True, hide_index=True)

with right:
    st.subheader("5. Araç Kataloğu Bilgisi")
    vehicle_info = pd.DataFrame({
        "Alan": [
            "Marka",
            "Model",
            "Segment",
            "Liste Fiyatı",
            "2. El Değer Oranı",
            "Bakım Maliyeti",
            "Sigorta Maliyeti",
            "Operasyonel Maliyet"
        ],
        "Değer": [
            brand,
            model,
            segment,
            format_tl(list_price),
            f"%{residual_rate}",
            format_tl(maintenance_cost),
            format_tl(insurance_cost),
            format_tl(operational_cost)
        ]
    })
    st.dataframe(vehicle_info, use_container_width=True, hide_index=True)

st.divider()

with st.expander("Araç kataloğunu göster"):
    st.dataframe(vehicles, use_container_width=True, hide_index=True)

st.subheader("6. Teklif Kaydı")

summary = pd.DataFrame({
    "Parametre": [
        "Tarih",
        "Araç",
        "Segment",
        "Araç Liste Fiyatı",
        "Sözleşme Sonu 2. El Değeri",
        "Süre",
        "Yıllık KM",
        "Sektör",
        "Müşteri Tipi",
        "Kullanıcı Profili",
        "Ödeme Riski",
        "Baz Aylık Maliyet",
        "Katsayılar Sonrası Maliyet",
        "Minimum Fiyat",
        "Önerilen Fiyat",
        "Seçilen Fiyat",
        "Tahmini Marj",
        "Kazanma Olasılığı",
        "Risk Skoru",
        "Kârlılık Skoru"
    ],
    "Değer": [
        datetime.now().strftime("%Y-%m-%d %H:%M"),
        f"{brand} {model}",
        segment,
        format_tl(list_price),
        format_tl(residual_value),
        f"{duration} ay",
        f"{annual_km:,} km".replace(",", "."),
        sector,
        customer_type,
        user_profile,
        payment_risk,
        format_tl(base_monthly_cost),
        format_tl(adjusted_cost),
        format_tl(minimum_price),
        format_tl(recommended_price),
        format_tl(selected_price),
        f"%{margin:.1f}",
        f"%{win_probability}",
        f"{risk_score}/100",
        f"{profit_score}/100"
    ]
})

st.dataframe(summary, use_container_width=True, hide_index=True)

csv_output = summary.to_csv(index=False).encode("utf-8-sig")

st.download_button(
    label="Teklif Özetini CSV İndir",
    data=csv_output,
    file_name="drd_smart_pricing_teklif_ozeti.csv",
    mime="text/csv"
)

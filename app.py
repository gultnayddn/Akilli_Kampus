import streamlit as st
import pandas as pd
import importlib

# Python'un eski kodları hafızada tutmasını (cache) kesin olarak engelliyoruz:
import dijital_ikiz
importlib.reload(dijital_ikiz)
from dijital_ikiz import run_simulation_engine

st.set_page_config(page_title="Akıllı Kampüs Dijital İkiz Dashboard", layout="wide")

st.title("♻️ Akıllı Kampüs Dijital İkiz Kontrol Paneli")
st.markdown("Bilgisayar Mühendisliği Bölümü - Çok Disiplinli Takım Projesi")
st.write("---")

st.sidebar.header("🔧 Simülasyon Ayarları")
sim_duration_hours = st.sidebar.slider("Simülasyon Süresi (Saat)", min_value=1, max_value=24, value=8)
total_guests = st.sidebar.slider("Planlanan Toplam İnsan Girişi", min_value=10, max_value=500, value=200)

sim_duration_seconds = sim_duration_hours * 3600.0

if st.sidebar.button("🚀 Simülasyonu Başlat"):
    with st.spinner("Dijital İkiz çalışıyor... Kamera akışı yapay zeka tarafından analiz ediliyor..."):
        results = run_simulation_engine(duration=sim_duration_seconds, total_arrivals=total_guests)
        
    st.success("✅ Simülasyon Başarıyla Tamamlandı!")
    
    # 1. BÖLÜM: METRİKLER
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(label="🔋 Toplam Enerji Tüketimi", value=f"{results['TotalEnergy_Wh']:.2f} Wh")
    with col2:
        st.metric(label="🗑️ Toplam Atılan Atık", value=f"{results['TotalTrashDroppedDay']} Adet")
    with col3:
        st.metric(label="📏 Kutu Doluluk Yüksekliği", value=f"{results['CurrentBinHeightMeter']:.2f} m")
    with col4:
        st.metric(label="👥 Toplam Giriş Yapan", value=f"{results['ArrivalsSoFar']} Kişi")
        
    # Kutu Doluluk Çubuğu
    doluluk_yuzdesi = min((results['CurrentBinHeightMeter'] / 0.8) * 100, 100)
    st.write(f"**Kutu Hacimsel Doluluk Oranı: %{doluluk_yuzdesi:.1f}** (Maksimum Kapasite: 0.80 m)")
    st.progress(doluluk_yuzdesi / 100)
    
    st.write("---")
    
    # 2. BÖLÜM: CANLI AI KAMERA AKIŞI (HATA KORUMALI)
    st.subheader("📸 Dijital İkiz Kamera ve Algılama Alt Sistemi (Canlı Akış)")
    with st.container():
        st.info("Kutunun kapağı açıldığı an kameranın yakaladığı görseller ve yapay zeka kararları:")
        
        # .get() kullanarak KeyError riskini sıfıra indiriyoruz
        camera_logs = results.get('LiveCameraLog', [])
        
        if camera_logs:
            log_text = "\n".join(camera_logs)
        else:
            log_text = "Herhangi bir kamera logu üretilmedi veya algılanamadı."
            
        st.text_area(label="Kamera Sensör Logları", value=log_text, height=200, disabled=True)

    st.write("---")
    
    # 3. BÖLÜM: GRAFİKLER
    history_df = pd.DataFrame(results['History'])
    history_df['Saat'] = history_df['Zaman'] / 3600.0
    
    chart_col1, chart_col2 = st.columns(2)
    
    with chart_col1:
        st.subheader("📈 Zaman İçinde Enerji Tüketimi")
        st.line_chart(data=history_df, x='Saat', y='Enerji', use_container_width=True)
        st.subheader("💨 Karbondioksit (CO2) Değişimi")
        st.line_chart(data=history_df, x='Saat', y='CO2', use_container_width=True)

    with chart_col2:
        st.subheader("📊 Yapay Zekanın Fotoğraflardan Bulduğu Atık Dağılımı")
        stats_df = pd.DataFrame(list(results['WasteStats'].items()), columns=['Atık Türü', 'Adet'])
        st.bar_chart(data=stats_df, x='Atık Türü', y='Adet', use_container_width=True)
        st.subheader("👥 Odadaki Anlık İnsan Yoğunluğu")
        st.area_chart(data=history_df, x='Saat', y='InsanSayisi', use_container_width=True)

else:
    st.info("Simülasyonu başlatmak için sol taraftaki panelden 'Simülasyonu Başlat' butonuna tıklayabilirsin.")
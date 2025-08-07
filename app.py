import streamlit as st
import pandas as pd
import folium
from folium.plugins import MarkerCluster
from streamlit_folium import st_folium
from sklearn.ensemble import IsolationForest
from geopy.geocoders import Nominatim
import io

st.set_page_config(layout="wide")
st.title("📍 KPP AI Mapper")

# --- BAGIAN UNGGAH FILE CSV ---
st.sidebar.header("Unggah File CSV Anda")
uploaded_file = st.sidebar.file_uploader(
    "Pilih file CSV dengan data KPP",
    type="csv",
    help="File CSV harus memiliki kolom seperti Lintang, Bujur, Nama KPP, dan Provinsi."
)

if uploaded_file is not None:
    file_hash = hash(uploaded_file.getvalue())
    if 'uploaded_file_hash' not in st.session_state or st.session_state['uploaded_file_hash'] != file_hash:
        try:
            df_uploaded = pd.read_csv(io.StringIO(uploaded_file.getvalue().decode('utf-8')))
            st.session_state['master_df'] = df_uploaded.copy()
            st.session_state['uploaded_file_hash'] = file_hash
            st.session_state['geocoded_changes_made'] = False
            st.success("File CSV berhasil diunggah!")
        except Exception as e:
            st.error(f"❌ Error membaca file CSV. Pastikan format file benar. Detail: {e}")
            st.stop()
    
    df = st.session_state['master_df'].copy()
    st.write("Kolom asli dari file CSV Anda:", df.columns.tolist())

else:
    st.info("⬆️ Silakan unggah file CSV Anda di sidebar untuk memulai.")
    st.stop()

# --- END BAGIAN UNGGAH FILE CSV ---


# Ubah nama kolom ke format lowercase dan bersih
df.columns = [col.strip().replace(" ", "_").replace(".", "_").lower() for col in df.columns]

# Fungsi bantu untuk mendeteksi nama kolom dengan berbagai variasi
def cari_kolom(df_cols, kemungkinan_nama):
    for kolom in df_cols:
        if any(kata.lower() == kolom.lower() for kata in kemungkinan_nama):
            return kolom
        if any(kata.lower() in kolom.lower() for kata in kemungkinan_nama):
            return kolom
    return None

# Deteksi kolom penting
kolom_lat_raw = cari_kolom(df.columns, ['lat', 'latitude', 'lintang'])
kolom_lon_raw = cari_kolom(df.columns, ['lon', 'lng', 'longitude', 'bujur'])
kolom_nama_raw = cari_kolom(df.columns, ['nama', 'kpp', 'nama_kpp', 'kantor'])
kolom_prov_raw = cari_kolom(df.columns, ['provinsi', 'propinsi', 'wilayah'])
kolom_alamat_raw = cari_kolom(df.columns, ['alamat', 'address'])

# Rename agar seragam
kolom_mapping = {}
if kolom_lat_raw and kolom_lat_raw != 'Latitude': kolom_mapping[kolom_lat_raw] = 'Latitude'
if kolom_lon_raw and kolom_lon_raw != 'Longitude': kolom_mapping[kolom_lon_raw] = 'Longitude'
if kolom_nama_raw and kolom_nama_raw != 'Nama_KPP': kolom_mapping[kolom_nama_raw] = 'Nama_KPP'
if kolom_prov_raw and kolom_prov_raw != 'Provinsi': kolom_mapping[kolom_prov_raw] = 'Provinsi'
if kolom_alamat_raw and kolom_alamat_raw != 'Alamat' and kolom_alamat_raw != kolom_nama_raw:
    kolom_mapping[kolom_alamat_raw] = 'Alamat'

if kolom_mapping:
    df.rename(columns=kolom_mapping, inplace=True)

st.write("Kolom yang Dikenali dan Digunakan setelah standardisasi:", df.columns.tolist())

# Validasi kolom penting
wajib = ['Latitude', 'Longitude', 'Provinsi', 'Nama_KPP']
for kolom in wajib:
    if kolom not in df.columns:
        st.error(f"❌ Kolom '{kolom}' tidak ditemukan di file! Harap periksa CSV Anda. Kolom yang diharapkan: Latitude, Longitude, Provinsi, Nama_KPP (pastikan ejaan dan kapitalisasi).")
        st.stop()

# --- FILTER BERDASARKAN PROVINSI ---
if 'Provinsi' in df.columns:
    provinsi_list = sorted(df['Provinsi'].dropna().unique().tolist())
    provinsi_terpilih = st.sidebar.multiselect("📍 Filter Provinsi", provinsi_list, key='province_filter')
    if provinsi_terpilih:
        df = df[df['Provinsi'].isin(provinsi_terpilih)]
else:
    st.warning("Kolom 'Provinsi' tidak ditemukan, filter provinsi tidak tersedia.")

# --- df yang digunakan untuk semua tampilan dan analisis selanjutnya adalah df yang sudah terfilter ---
# Validasi koordinat (pada df yang sudah terfilter)
df['Latitude'] = pd.to_numeric(df['Latitude'], errors='coerce')
df['Longitude'] = pd.to_numeric(df['Longitude'], errors='coerce')
df_valid = df.dropna(subset=['Latitude', 'Longitude'])

# Deteksi anomali koordinat
if len(df_valid) > 5:
    try:
        model = IsolationForest(contamination=0.05, random_state=42)
        coords = df_valid[['Latitude', 'Longitude']]
        df_valid.loc[:, 'anomaly'] = model.fit_predict(coords)
    except ValueError as e:
        st.warning(f"Tidak cukup variasi data untuk deteksi anomali: {e}. Anomali tidak akan dihitung.")
        df_valid.loc[:, 'anomaly'] = 1
else:
    df_valid.loc[:, 'anomaly'] = 1

# Tampilkan peta
m = folium.Map(location=[-2.5, 117.5], zoom_start=5)
marker_cluster = MarkerCluster().add_to(m)

for i, row in df_valid.iterrows():
    warna = 'red' if row['anomaly'] == -1 else 'green'
    popup_content = f"<b>{row.get('Nama_KPP', 'Tidak Diketahui')}</b><br>" \
                    f"Provinsi: {row.get('Provinsi', 'Tidak Diketahui')}<br>" \
                    f"Lat: {row.get('Latitude', '')}, Lon: {row.get('Longitude', '')}"
    if 'Alamat' in row and pd.notna(row['Alamat']):
        popup_content += f"<br>Alamat: {row['Alamat']}"

    folium.Marker(
        location=[row['Latitude'], row['Longitude']],
        popup=popup_content,
        icon=folium.Icon(color=warna)
    ).add_to(marker_cluster)

st.subheader("🗺️ Peta Interaktif KPP")
st_folium(m, width=1000, height=600)

# --- MODUL KPP PER PROVINSI ---
st.subheader("📊 Statistik KPP per Provinsi")
if 'Provinsi' in df.columns:
    kpp_per_provinsi = df['Provinsi'].value_counts().reset_index()
    kpp_per_provinsi.columns = ['Provinsi', 'Jumlah KPP']
    kpp_per_provinsi = kpp_per_provinsi.sort_values(by='Jumlah KPP', ascending=False)

    total_kpp = kpp_per_provinsi['Jumlah KPP'].sum()
    st.markdown(f"**Total Keseluruhan KPP (sesuai filter): {total_kpp}**")

    st.dataframe(kpp_per_provinsi, use_container_width=True)

    st.write("Visualisasi:")
    import altair as alt
    chart_type = st.radio("Pilih jenis grafik:", ("Tabel", "Bar Chart"), horizontal=True, key='stats_chart_type')

    if chart_type == "Bar Chart":
        chart = alt.Chart(kpp_per_provinsi).mark_bar().encode(
            x=alt.X('Provinsi', sort='-y'),
            y='Jumlah KPP',
            tooltip=['Provinsi', 'Jumlah KPP']
        ).properties(
            title='Jumlah KPP per Provinsi'
        )
        st.altair_chart(chart, use_container_width=True)
else:
    st.info("Tidak dapat menampilkan statistik KPP per Provinsi karena kolom 'Provinsi' tidak terdeteksi.")

# --- MODUL BARU: DATA KPP MEMILIKI KOORDINAT ---
st.subheader("✅ Data KPP Memiliki Koordinat")
if not df_valid.empty:
    total_kpp_valid = len(df_valid) # Hitung total KPP memiliki koordinat
    st.markdown(f"**Total KPP Memiliki Koordinat (sesuai filter): {total_kpp_valid}**")
    st.dataframe(df_valid)
else:
    st.info("Tidak ada KPP yang memiliki koordinat valid dalam dataset atau setelah filter.")
# --- AKHIR MODUL BARU ---


# --- TABEL INTERAKTIF: INPUT & SIMPAN PER KPP ---
st.subheader("📌 Data KPP Tanpa Koordinat")

df_kosong = df[df['Latitude'].isna() | df['Longitude'].isna()]

if not df_kosong.empty:
    total_kpp_kosong = len(df_kosong)
    st.markdown(f"**Total KPP Tanpa Koordinat (sesuai filter): {total_kpp_kosong}**")

    st.markdown("Silakan isi koordinat secara manual untuk masing-masing KPP:")

    for idx, row in df_kosong.iterrows():
        with st.expander(f"{row['Nama_KPP']} - {row['Provinsi']}"):
            col1, col2 = st.columns(2)
            with col1:
              lat_val = st.number_input(
    f"Latitude", 
    min_value=-90.0, max_value=90.0, 
    value=0.0, step=0.0000000001, format="%.10f",
    key=f'lat_{idx}'
)
            with col2:
              lon_val = st.number_input(
    f"Longitude", 
    min_value=-180.0, max_value=180.0, 
    value=0.0, step=0.0000000001, format="%.10f",
    key=f'lon_{idx}'
)

            if st.button(f"💾 Simpan Koordinat", key=f'simpan_{idx}'):
                error_msg = ""
                if lat_val == 0.0 or lon_val == 0.0:
                    error_msg = "❌ Latitude dan Longitude tidak boleh 0."
                elif not (-11 <= lat_val <= 6):
                    error_msg = f"❌ Latitude {lat_val} di luar batas Indonesia (-11 s.d. 6)."
                elif not (94 <= lon_val <= 142):
                    error_msg = f"❌ Longitude {lon_val} di luar batas Indonesia (94 s.d. 142)."

                if error_msg:
                    st.warning(error_msg)
                else:
                    st.session_state['master_df'].at[idx, 'Latitude'] = lat_val
                    st.session_state['master_df'].at[idx, 'Longitude'] = lon_val
                    st.session_state['geocoded_changes_made'] = True
                    st.success("✅ Koordinat berhasil disimpan.")
                    st.rerun()
else:
    st.info("Semua KPP memiliki koordinat yang valid.")



# Geocoding otomatis
if not df_kosong.empty:
    if st.button("🌐 Isi Koordinat Otomatis (Geocoding)"):
        if 'Nama_KPP' not in df_kosong.columns or 'Provinsi' not in df_kosong.columns:
            st.error("Kolom 'Nama_KPP' atau 'Provinsi' tidak ditemukan di data tanpa koordinat untuk geocoding otomatis.")
        else:
            geolocator = Nominatim(user_agent="kpp_mapper")
            
            progress_text = "Operasi geocoding sedang berlangsung. Harap tunggu..."
            my_bar = st.progress(0, text=progress_text)
            
            rows_to_geocode_indices = df_kosong.index.tolist()
            total_rows_to_geocode = len(rows_to_geocode_indices)
            geocoded_count = 0
            
            for idx in rows_to_geocode_indices:
                row_from_master = st.session_state['master_df'].loc[idx]
                alamat_parts = [
                    row_from_master.get('Nama_KPP'),
                    row_from_master.get('Alamat') if 'Alamat' in row_from_master else None,
                    row_from_master.get('Provinsi')
                ]
                alamat = ", ".join(filter(None, alamat_parts))
                
                try:
                    lokasi = geolocator.geocode(alamat, timeout=10)
                    if lokasi:
                        st.session_state['master_df'].loc[idx, 'Latitude'] = lokasi.latitude
                        st.session_state['master_df'].loc[idx, 'Longitude'] = lokasi.longitude
                        st.session_state['geocoded_changes_made'] = True
                    else:
                        st.warning(f"Tidak dapat menemukan lokasi untuk: {alamat}")
                except Exception as e:
                    st.warning(f"Gagal geocoding untuk {alamat}. Error: {e}")
                
                geocoded_count += 1
                my_bar.progress(geocoded_count / total_rows_to_geocode, text=progress_text)
                
            my_bar.empty()
            st.success("✅ Selesai mencoba geocoding.")
            st.rerun()

else:
    st.info("Tidak ada KPP tanpa koordinat yang perlu di-geocode.")

# --- BAGIAN EKSPOR HASIL ---
st.subheader("⬇️ Ekspor Hasil")

df_to_export = st.session_state['master_df'].copy()

excel_buffer = io.BytesIO()
df_to_export.to_excel(excel_buffer, index=False)
excel_buffer.seek(0)

download_label = "📥 Unduh Data Analisis (Excel)"
if st.session_state.get('geocoded_changes_made', False):
    download_label += " (dengan Geocoding)"

st.download_button(
    label=download_label,
    data=excel_buffer,
    file_name="hasil_kpp_analisis.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)
st.info("File 'hasil_kpp_analisis.xlsx' akan diunduh ke perangkat Anda.")
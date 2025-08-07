import pandas as pd
import time
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut

# Load data
df = pd.read_csv("DAFTAR_KPP_KOORDINAT.csv")

# Inisialisasi Geolocator
geolocator = Nominatim(user_agent="kpp_bulk_geocoder")

# Fungsi caching hasil geocoding agar tidak duplikat request
cache = {}

def geocode_with_cache(nama, provinsi):
    key = f"{nama}, {provinsi}"
    if key in cache:
        return cache[key]

    try:
        lokasi = geolocator.geocode(key, timeout=10)
        if lokasi:
            cache[key] = (lokasi.latitude, lokasi.longitude)
            return lokasi.latitude, lokasi.longitude
    except GeocoderTimedOut:
        time.sleep(1)
        return geocode_with_cache(nama, provinsi)
    return None, None

# Proses hanya yang belum punya koordinat
for idx, row in df[df['Latitude'].isna() | df['Longitude'].isna()].iterrows():
    nama = row['Nama_KPP']
    prov = row['Provinsi']
    lat, lon = geocode_with_cache(nama, prov)
    if lat and lon:
        df.at[idx, 'Latitude'] = lat
        df.at[idx, 'Longitude'] = lon
        print(f"✓ {nama} → {lat}, {lon}")
    else:
        print(f"✗ {nama} gagal ditemukan")
    time.sleep(1)  # Hindari blokir server

# Simpan hasil
df.to_csv("HASIL_KPP_LENGKAP.csv", index=False)
print("✅ Selesai. Hasil disimpan ke HASIL_KPP_LENGKAP.csv")

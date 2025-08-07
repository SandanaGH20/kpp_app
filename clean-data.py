import pandas as pd

# Load file dengan header di baris ke-1 (index ke-1)
df_raw = pd.read_csv("DAFTAR_KPP_EXCEL.csv", header=1)

# Ambil hanya kolom yang kita butuhkan
df = df_raw[['Provinsi', 'Kabupaten', 'Kecamatan', 'Desa', 'Latitude', 'Longitude']].copy()

# Ubah nama kolom agar seragam
df.columns = ['Provinsi', 'Kabupaten', 'Kecamatan', 'Desa', 'Latitude', 'Longitude']

# Fungsi bantu untuk membersihkan angka salah format
def clean_coordinate(val):
    if pd.isna(val):
        return None
    val = str(val).replace(',', '.')
    parts = val.split('.')
    try:
        # Ambil hanya digit yang relevan
        angka = float(parts[0] + '.' + ''.join(parts[1:4]))
        return angka
    except:
        return None

df['Latitude'] = df['Latitude'].apply(clean_coordinate)
df['Longitude'] = df['Longitude'].apply(clean_coordinate)

# Gabungkan nama KPP sebagai "Kecamatan - Desa"
df['Nama_KPP'] = df['Desa'].astype(str)

# Urutkan ulang kolom
df = df[['Provinsi','Kabupaten','Kecamatan','Nama_KPP', 'Latitude', 'Longitude']]

# Simpan file bersih
df.to_csv("DAFTAR_KPP_BERSIH.csv", index=False)
print("✅ Data berhasil dibersihkan dan disimpan sebagai 'DAFTAR_KPP_BERSIH.csv'")

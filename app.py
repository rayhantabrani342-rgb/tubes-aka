"""Jalankan: streamlit run app.py"""
import statistics
import sys
import threading
import time

import altair as alt
import pandas as pd
import streamlit as st

from knapsack import knapsack_iteratif, knapsack_rekursif

SKOR = {"Grocery": 5, "Snacks": 4, "Pet Supplies": 4, "Electronics": 3, "Jewelry": 3,
        "Cosmetics": 2, "Skincare": 2, "Kitchen": 2, "Home": 2}   # lainnya = 1
ALGORITMA = {"Iteratif": knapsack_iteratif, "Rekursif": knapsack_rekursif}


@st.cache_data
def muat(sumber):
    df = pd.read_csv(sumber).sample(frac=1, random_state=42).reset_index(drop=True)
    df["Skor"] = df["Category"].str.strip().map(SKOR).fillna(1).astype(int)
    return df[["Order_ID", "Category", "Delivery_Time", "Skor"]]


def ukur(f, bobot, nilai, W, ulang):
    """Median waktu (ms) di thread berstack besar agar rekursi dalam tetap aman."""
    keluaran = {}

    def kerja():
        try:
            sys.setrecursionlimit(30000)
            waktu = []
            for _ in range(ulang):
                mulai = time.perf_counter()
                total, dipilih = f(bobot, nilai, W)
                waktu.append((time.perf_counter() - mulai) * 1000)
            keluaran["ok"] = (statistics.median(waktu), total, dipilih)
        except (RecursionError, MemoryError) as e:
            keluaran["error"] = e

    threading.stack_size(64 * 1024 * 1024)
    t = threading.Thread(target=kerja)
    t.start()
    t.join()
    threading.stack_size(0)
    if "error" in keluaran:
        raise keluaran["error"]
    return keluaran["ok"]


st.set_page_config(page_title="Pemilihan Pengiriman Kurir", page_icon="🛵", layout="wide")
st.markdown("""<style>
.block-container {padding-top: 3.5rem; max-width: 1100px;}
.kepala {background: #1f2a37; border-left: 8px solid #ff4b4b; border-radius: 12px;
         padding: 1.4rem 1.6rem; margin-bottom: 1.2rem;}
.kepala h1 {color: #fff; font-size: 1.9rem; margin: 0; padding: 0;}
.kepala p {color: #d5dbe3; margin: .4rem 0 0;}
</style>
<div class="kepala"><h1>🛵 Pemilihan pengiriman prioritas kurir</h1>
<p>Bandingkan algoritma iteratif dan rekursif untuk 0/1 Knapsack.</p></div>""",
            unsafe_allow_html=True)

with st.sidebar:
    st.header("Pengaturan")
    pilihan = st.multiselect("Algoritma", list(ALGORITMA), default=list(ALGORITMA))
    teks = st.text_input("Input size (pisahkan dengan koma)", "10, 50, 100, 500, 1000")
    W = st.slider("Waktu kerja kurir (menit)", 60, 600, 480, 10)
    ulang = st.slider("Pengulangan pengukuran", 1, 5, 3)
    jalankan = st.button("▶ Jalankan", type="primary", width="stretch")
    with st.expander("Ganti dataset (opsional)"):
        unggahan = st.file_uploader("File CSV", type="csv")


def hitung():
    try:
        df = muat(unggahan if unggahan else "amazon_delivery.csv")
    except (FileNotFoundError, KeyError, ValueError):
        st.error("Dataset tidak terbaca. Unggah amazon_delivery.csv di panel samping.")
        return None
    try:
        ukuran = sorted({int(x) for x in teks.split(",") if x.strip()})
    except ValueError:
        ukuran = []
    batas = min(10000, len(df))
    if not pilihan or not ukuran or ukuran[0] < 1 or ukuran[-1] > batas:
        st.error(f"Pilih minimal satu algoritma dan isi input size 1 sampai {batas}.")
        return None
    baris, progres = [], st.progress(0.0, "Menghitung...")
    for i, n in enumerate(ukuran, 1):
        data = df.head(n)
        bobot, nilai = data["Delivery_Time"].tolist(), data["Skor"].tolist()
        rec = {"n": n}
        for nama in pilihan:
            try:
                ms, total, dipilih = ukur(ALGORITMA[nama], bobot, nilai, W, ulang)
            except (RecursionError, MemoryError):
                st.error(f"{nama} gagal pada n = {n}. Perkecil input size.")
                return None
            rec[f"{nama} (ms)"] = ms
        rec["Total prioritas"] = total
        if len(pilihan) == 2:
            rec["Lebih cepat"] = min(pilihan, key=lambda a: rec[f"{a} (ms)"])
        baris.append(rec)
        progres.progress(i / len(ukuran), "Menghitung...")
    progres.empty()
    return {"tabel": pd.DataFrame(baris), "terpilih": data.iloc[dipilih],
            "pilihan": list(pilihan), "W": W, "n": ukuran[-1]}


# disimpan di session_state agar hasil tidak hilang saat tombol lain diklik
if jalankan:
    st.session_state["hasil"] = hitung()
h = st.session_state.get("hasil")
if not h:
    st.info("Atur pengaturan di panel samping, lalu klik Jalankan.")
    st.stop()

tabel, terpilih = h["tabel"], h["terpilih"]
akhir = tabel.iloc[-1]
st.subheader(f"Ringkasan untuk n = {h['n']}")
k = st.columns(3)
k[0].metric("Total prioritas", int(akhir["Total prioritas"]), border=True)
k[1].metric("Pesanan terpilih", len(terpilih), border=True)
k[2].metric("Waktu terpakai", f"{terpilih['Delivery_Time'].sum()} / {h['W']} menit", border=True)
k = st.columns(len(h["pilihan"]))
for kolom, nama in zip(k, h["pilihan"]):
    kolom.metric(f"Running time {nama.lower()}", f"{akhir[f'{nama} (ms)']:.2f} ms", border=True)

tab_grafik, tab_tabel, tab_pesanan = st.tabs(["📈 Grafik", "📋 Tabel", "📦 Pesanan terpilih"])
with tab_grafik:
    log = st.toggle("Skala logaritmik")
    panjang = tabel.melt("n", [f"{a} (ms)" for a in h["pilihan"]], "Algoritma", "Waktu")
    panjang["Algoritma"] = panjang["Algoritma"].str.replace(" (ms)", "", regex=False)
    grafik = alt.Chart(panjang).mark_line(point=True, strokeWidth=3).encode(
        x=alt.X("n:Q", title="Jumlah pesanan (n)"),
        y=alt.Y("Waktu:Q", title="Waktu (ms)", scale=alt.Scale(type="log" if log else "linear")),
        color=alt.Color("Algoritma:N", scale=alt.Scale(
            domain=["Iteratif", "Rekursif"], range=["#ff4b4b", "#3b82f6"])),
        tooltip=["Algoritma", "n", alt.Tooltip("Waktu:Q", format=".3f")],
    ).properties(height=380)
    st.altair_chart(grafik, width="stretch")
with tab_tabel:
    st.dataframe(tabel, hide_index=True, width="stretch", column_config={
        f"{a} (ms)": st.column_config.NumberColumn(format="%.3f") for a in h["pilihan"]})
    st.download_button("Unduh tabel (CSV)", tabel.to_csv(index=False), "running_time.csv")
with tab_pesanan:
    st.dataframe(terpilih, hide_index=True, width="stretch")
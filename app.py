import streamlit as st
import pandas as pd
from scraper import ambil_data_berita, SEKTOR_KEYWORDS, BATAS_HARI

st.set_page_config(page_title="Monitor Isu Kehutanan, Kelautan & Perikanan", page_icon="🌏", layout="wide")

# Cache data selama 3600 detik (1 jam) agar loading cepat dan hemat kuota RSS
@st.cache_data(ttl=3600, show_spinner="Sedang menarik berita terbaru lintas kanal...")
def muat_data_cached():
    return ambil_data_berita()

st.title("🌏 Dashboard Pemantauan Isu Kehutanan, Kelautan & Perikanan")
st.markdown(f"Menampilkan dan mengurutkan berita lintas kanal berdasarkan **Skor Popularitas** khusus untuk terbitan **maksimal {BATAS_HARI} hari terakhir**.")

with st.sidebar:
    st.header("Kontrol & Pengaturan")
    if st.button("🔄 Tarik Berita Terbaru Sekarang", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.divider()
    batas_tampil = st.slider("Jumlah Berita Maksimal per Tabel:", min_value=10, max_value=100, value=30, step=10)

df, waktu_update = muat_data_cached()
st.sidebar.caption(f"Terakhir diperbarui: **{waktu_update}**")
st.sidebar.info(f"**Filter Waktu Aktif:**\nOtomatis menyaring berita dalam kurun **{BATAS_HARI} hari (96 jam)** terakhir dan memperbarui data setiap 1 jam.")

if df.empty:
    st.warning("Tidak ada berita ditemukan atau sedang terjadi gangguan koneksi ke sumber RSS. Silakan klik tombol refresh di panel kiri.")
else:
    df['waktu_terbit_fmt'] = pd.to_datetime(df['waktu_terbit']).dt.strftime('%d %b %Y %H:%M')

    def render_sektor(nama_sektor):
        df_sektor = df[df['sektor'] == nama_sektor].copy()
        
        if df_sektor.empty:
            st.info(f"Belum ada berita untuk sektor {nama_sektor} dalam {BATAS_HARI} hari terakhir.")
            return

        opsi_subtopik = SEKTOR_KEYWORDS.get(nama_sektor, [])
        pilihan_sub = st.multiselect(
            f"Filter Sub-topik {nama_sektor}:",
            options=opsi_subtopik,
            default=[],
            key=f"filter_{nama_sektor}"
        )
        if pilihan_sub:
            df_sektor = df_sektor[df_sektor['kategori'].isin(pilihan_sub)]

        total = len(df_sektor)
        neg = len(df_sektor[df_sektor['sentimen'] == 'Negatif'])
        pos = len(df_sektor[df_sektor['sentimen'] == 'Positif'])
        net = len(df_sektor[df_sektor['sentimen'] == 'Netral'])

        c1, c2, c3, c4 = st.columns(4)
        c1.metric(f"Total Isu ({BATAS_HARI} Hari)", f"{total} Artikel")
        c2.metric("🔴 Sentimen Negatif", f"{neg} ({round(neg/total*100, 1)}%)" if total else "0")
        c3.metric("🟢 Sentimen Positif", f"{pos} ({round(pos/total*100, 1)}%)" if total else "0")
        c4.metric("⚪ Sentimen Netral", f"{net} ({round(net/total*100, 1)}%)" if total else "0")

        skor_maks = float(df_sektor["skor_popularitas"].max()) if not df_sektor.empty else 100.0

        def tampilkan_tabel_sektor(sub_df):
            if sub_df.empty:
                st.write("Tidak ada berita pada kategori sentimen ini.")
                return
            df_sorted = sub_df.sort_values(by="skor_popularitas", ascending=False).head(batas_tampil).copy()
            ikon_map = {"Positif": "🟢 Positif", "Negatif": "🔴 Negatif", "Netral": "⚪ Netral"}
            df_sorted['Sentimen'] = df_sorted['sentimen'].map(ikon_map)

            df_tampil = df_sorted.rename(columns={
                "skor_popularitas": "Skor Popularitas",
                "jumlah_liputan_serupa": "Media Meliput",
                "judul": "Judul Berita",
                "sumber": "Kanal / Media",
                "kategori": "Sub-Topik",
                "waktu_terbit_fmt": "Waktu Terbit",
                "link": "Tautan"
            })

            st.dataframe(
                df_tampil[["Skor Popularitas", "Sentimen", "Media Meliput", "Judul Berita", "Kanal / Media", "Sub-Topik", "Waktu Terbit", "Tautan"]],
                column_config={
                    "Tautan": st.column_config.LinkColumn("Buka Berita", display_text="Baca ↗"),
                    "Skor Popularitas": st.column_config.ProgressColumn(
                        "Skor Popularitas",
                        format="%.1f",
                        min_value=0,
                        max_value=skor_maks
                    )
                },
                hide_index=True,
                use_container_width=True
            )

        subtab_all, subtab_neg, subtab_pos, subtab_net = st.tabs([
            f"📋 Semua ({total})",
            f"🔴 Negatif ({neg})",
            f"🟢 Positif ({pos})",
            f"⚪ Netral ({net})"
        ])

        with subtab_all:
            tampilkan_tabel_sektor(df_sektor)
        with subtab_neg:
            tampilkan_tabel_sektor(df_sektor[df_sektor['sentimen'] == 'Negatif'])
        with subtab_pos:
            tampilkan_tabel_sektor(df_sektor[df_sektor['sentimen'] == 'Positif'])
        with subtab_net:
            tampilkan_tabel_sektor(df_sektor[df_sektor['sentimen'] == 'Netral'])

    jml_hutan = len(df[df['sektor'] == 'Kehutanan'])
    jml_laut = len(df[df['sektor'] == 'Kelautan'])
    jml_ikan = len(df[df['sektor'] == 'Perikanan'])

    tab_hutan, tab_laut, tab_ikan, tab_ringkasan = st.tabs([
        f"🌲 Kehutanan ({jml_hutan})",
        f"🌊 Kelautan ({jml_laut})",
        f"🐟 Perikanan ({jml_ikan})",
        "📊 Perbandingan 3 Sektor"
    ])

    with tab_hutan:
        render_sektor("Kehutanan")
    with tab_laut:
        render_sektor("Kelautan")
    with tab_ikan:
        render_sektor("Perikanan")
    with tab_ringkasan:
        st.subheader(f"Perbandingan Volume & Sentimen Antar Sektor ({BATAS_HARI} Hari Terakhir)")
        ringkasan_pivot = pd.crosstab(df['sektor'], df['sentimen'])
        st.bar_chart(ringkasan_pivot, color=["#ef4444", "#9ca3af", "#22c55e"])
        
        st.subheader("Top 15 Isu Terpopuler Gabungan (Semua Sektor)")
        top_gabungan = df.sort_values(by="skor_popularitas", ascending=False).head(15).copy()
        st.dataframe(
            top_gabungan[["sektor", "skor_popularitas", "sentimen", "judul", "sumber", "waktu_terbit_fmt", "link"]],
            column_config={"link": st.column_config.LinkColumn("Tautan", display_text="Baca ↗")},
            hide_index=True,
            use_container_width=True
        )
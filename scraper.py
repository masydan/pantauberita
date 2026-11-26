import feedparser
import pandas as pd
import urllib.parse
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
import re

BATAS_HARI = 4

SEKTOR_KEYWORDS = {
    "Kehutanan": [
        "kehutanan Indonesia",
        "deforestasi Indonesia",
        "kebakaran hutan karhutla",
        "perhutanan sosial hutan adat",
        "Kementerian Kehutanan",
        "konflik lahan hutan sawit"
    ],
    "Kelautan": [
        "kelautan Indonesia KKP",
        "pencemaran laut tumpahan minyak",
        "abrasi reklamasi pesisir pulau kecil",
        "konservasi terumbu karang mangrove",
        "ekonomi biru laut Indonesia",
        "penambangan pasir laut"
    ],
    "Perikanan": [
        "perikanan tangkap budidaya Indonesia",
        "illegal fishing pencurian ikan",
        "penangkapan ikan terukur",
        "kesejahteraan nelayan BBM solar",
        "ekspor perikanan udang tuna lobster",
        "tambak udang keramba jaring apung"
    ]
}

TIER_1_MEDIA = [
    "kompas", "tempo", "antara", "detik", "cnn indonesia", 
    "cnbc indonesia", "mongabay", "republika", "mediaindonesia", 
    "katadata", "bisnis", "liputan6", "kumparan"
]

KATA_POSITIF = {
    "reboisasi", "restorasi", "rehabilitasi", "konservasi", "lestari", 
    "menurun", "turun", "berhasil", "sukses", "penghargaan", "apresiasi", 
    "perlindungan", "lindung", "hijau", "penghijauan", "tanam", "menanam", 
    "pulih", "pemulihan", "sertifikasi", "svlk", "ekowisata", "sejahtera", 
    "hibah", "pendanaan", "inovasi", "terjaga", "selamatkan", "penyelamatan",
    "akui", "pengakuan", "hutan adat", "solusi", "sinergi", "kolaborasi",
    "panen", "melimpah", "ekspor", "surplus", "budidaya", "swasembada",
    "hilirisasi", "modernisasi", "kampung nelayan", "ekonomi biru", 
    "transmigrasi", "mangrove", "terumbu karang", "bersih", "subsidi",
    "bantuan", "asuransi nelayan", "meningkat ekspor", "tumbuh positif"
}

KATA_NEGATIF = {
    "kebakaran", "karhutla", "terbakar", "bakar", "pembakaran", "asap", 
    "deforestasi", "ilegal", "pembalakan", "perambahan", "rambah", "rusak", 
    "kerusakan", "hancur", "konflik", "sengketa", "gusur", "penggusuran", 
    "kriminalisasi", "tangkap", "tersangka", "korupsi", "suap", "banjir", 
    "longsor", "bencana", "kritis", "ancam", "ancaman", "terancam", "punah", 
    "perburuan", "mati", "tewas", "gundul", "penggundulan", "meningkat", 
    "melonjak", "protes", "demo", "tolak", "menolak", "langgar", "pelanggaran",
    "sanksi", "denda", "pidana", "gugat", "gugatan", "cemar", "pencemaran",
    "illegal fishing", "pencurian ikan", "bom ikan", "pukat harimau", "trawl",
    "tumpahan minyak", "limbah", "abrasi", "tenggelam", "rob", "reklamasi",
    "pasir laut", "pagar laut", "penyelundupan", "benih lobster", "benur",
    "paceklik", "kelangkaan solar", "rugi", "kerugian", "penangkapan kapal",
    "kapal asing", "overfishing", "pemutihan karang", "bleaching", "sita"
}

def bersihkan_teks(teks):
    teks = teks.lower()
    teks = re.sub(r'[^a-z0-9\s]', '', teks)
    stopwords = {'di', 'ke', 'dari', 'dan', 'yang', 'untuk', 'pada', 'dengan', 'ini', 'itu', 'dalam', 'akan', 'indonesia'}
    kata = [k for k in teks.split() if k not in stopwords and len(k) > 3]
    return set(kata)

def deteksi_sentimen(judul):
    teks = judul.lower()
    teks_bersih = re.sub(r'[^a-z0-9\s]', ' ', teks)
    kata_list = teks_bersih.split()
    
    skor_pos = sum(1 for kata in kata_list if kata in KATA_POSITIF)
    skor_neg = sum(1 for kata in kata_list if kata in KATA_NEGATIF)
            
    frasa_positif = ["hutan adat", "perhutanan sosial", "deforestasi turun", "karhutla turun", "ekspor naik", "panen raya", "kampung nelayan"]
    frasa_negatif = ["illegal fishing", "pencurian ikan", "tumpahan minyak", "pasir laut", "pagar laut", "bom ikan", "pukat harimau", "deforestasi naik", "alih fungsi"]
    
    for fp in frasa_positif:
        if fp in teks:
            skor_pos += 2
    for fn in frasa_negatif:
        if fn in teks:
            skor_neg += 2

    if skor_neg > skor_pos:
        return "Negatif"
    elif skor_pos > skor_neg:
        return "Positif"
    return "Netral"

def ambil_data_berita():
    semua_artikel = []
    # Gunakan UTC+7 (WIB) agar konsisten dengan waktu Indonesia saat dijalankan di server cloud
    sekarang_wib = datetime.utcnow() + timedelta(hours=7)
    batas_waktu = sekarang_wib - timedelta(days=BATAS_HARI)

    for sektor, daftar_kw in SEKTOR_KEYWORDS.items():
        for kw in daftar_kw:
            query = urllib.parse.quote(f"{kw} when:{BATAS_HARI}d")
            url = f"https://news.google.com/rss/search?q={query}&hl=id&gl=ID&ceid=ID:id"
            feed = feedparser.parse(url)
            
            for entry in feed.entries:
                parts = entry.title.rsplit(" - ", 1)
                judul = parts[0]
                sumber = parts[1] if len(parts) > 1 else "Media Online"
                
                try:
                    dt_parsed = parsedate_to_datetime(entry.published)
                    waktu_terbit = (dt_parsed.utctimetuple())
                    waktu_terbit = datetime(*waktu_terbit[:6]) + timedelta(hours=7)
                except Exception:
                    waktu_terbit = sekarang_wib

                if waktu_terbit < batas_waktu:
                    continue

                semua_artikel.append({
                    "judul": judul,
                    "sumber": sumber,
                    "link": entry.link,
                    "sektor": sektor,
                    "kategori": kw,
                    "waktu_terbit": waktu_terbit,
                    "kata_kunci_judul": bersihkan_teks(judul),
                    "sentimen": deteksi_sentimen(judul)
                })

    unik_artikel = list({a['link']: a for a in semua_artikel}.values())
    hasil_akhir = []

    for art in unik_artikel:
        liputan_serupa = 1
        for pembanding in unik_artikel:
            if art['link'] != pembanding['link'] and art['sektor'] == pembanding['sektor']:
                irisan = art['kata_kunci_judul'].intersection(pembanding['kata_kunci_judul'])
                if len(irisan) >= 3:
                    liputan_serupa += 1

        bobot_media = 1.5 if any(m in art['sumber'].lower() for m in TIER_1_MEDIA) else 1.0
        selisih_jam = max((sekarang_wib - art['waktu_terbit']).total_seconds() / 3600.0, 1.0)
        skor = ((liputan_serupa * 15) * bobot_media) / (selisih_jam ** 0.35)

        hasil_akhir.append({
            "judul": art['judul'],
            "sumber": art['sumber'],
            "sektor": art['sektor'],
            "kategori": art['kategori'],
            "waktu_terbit": art['waktu_terbit'],
            "jumlah_liputan_serupa": liputan_serupa,
            "skor_popularitas": round(skor, 2),
            "sentimen": art['sentimen'],
            "link": art['link']
        })

    return pd.DataFrame(hasil_akhir), sekarang_wib.strftime('%d %b %Y %H:%M WIB')
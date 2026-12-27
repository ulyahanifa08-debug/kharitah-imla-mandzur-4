import json
import os
import pandas as pd
import requests
import streamlit as st
from google import genai
from google.genai import types

# ==========================================
# KONFIGURASI HALAMAN & GAYA (PASTEL MINT)
# ==========================================
st.set_page_config(
    page_title="خريطة الإملاء — الوصل والفصل (الاختباري)",
    page_icon="📝",
    layout="centered",
)

st.markdown(
    """
    <style>
    .stApp { background-color: #f6faf8; }
    .hero-card {
        background: #ffffff;
        border: 1.5px solid #cde7dc;
        border-radius: 14px;
        padding: 18px 22px;
        margin-bottom: 14px;
    }
    .rtl-box {
        direction: rtl;
        text-align: right;
        font-size: 1.25rem;
        line-height: 2.0;
        background-color: #ffffff;
        border: 1.5px solid #b8e0d2;
        border-radius: 12px;
        padding: 16px 20px;
        margin: 10px 0 14px 0;
        color: #1c3831;
    }
    .stTextArea textarea, .stTextInput input {
        direction: rtl;
        text-align: right;
        font-size: 1.15rem !important;
    }
    .hint-bar {
        background-color: #e8f5ef;
        border-left: 4px solid #3d8b74;
        padding: 10px 14px;
        border-radius: 6px;
        font-size: 0.94rem;
        color: #1c3831;
        margin-bottom: 12px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ==========================================
# BANK SOAL IKHTIBARI (BAB 4 - الوصل والفصل)
# ==========================================
SOAL_IKHTIBARI = {
    "المستوى ١ — المبتدئ (١٠ درجات)": {
        "kode": "lvl1",
        "bobot": 10,
        "soal_teks": (
            "حدد حكم الرسم (وصل / فصل) ثم اكتب الشكل الصحيح في إجابتك:\n"
            "1. عَنْ + مَا الاستفهامية (تَسْأَلُ؟)\n"
            "2. مِنْ + مَا الموصولة / الزائدة\n"
            "3. أَنْ الناصبة + لَا النافية (تُهْمِلَ)\n"
            "4. إِنْ الشرطية + لَا (تَحْضُرْ)\n"
            "5. حِينَ + إِذْ المنونة\n"
            "6. أَنْ المفسرة / المخففة + لَا (وفق ضابط الباب)\n"
            "7. ثُلْثُ + مِائَةٍ (كسر مضاف)\n"
            "8. أَرْبَعُ + مِائَةٍ (آحاد مع مائة)\n"
            "9. حَبَّ + ذَا\n"
            "10. فِي + مَنْ"
        ),
        "kunci": (
            "1. عَمَّ (وصل) · 2. مِمَّا (وصل) · 3. أَلَّا (وصل) · 4. إِلَّا (وصل) · 5. حِينَئِذٍ (وصل) · "
            "6. أَنْ لَا (فصل) · 7. ثُلْثُ مِائَةٍ (فصل) · 8. أَرْبَعِمِائَةٍ (وصل) · 9. حَبَّذَا (وصل) · 10. فِيمَنْ (وصل)"
        ),
        "catatan_penilaian": "Nilai ketepatan حكم الوصل/الفصل dan bentuk penulisan yang benar (10 butir × 1 poin).",
    },
    "المستوى ٢ — المتوسط (٢٠ درجة)": {
        "kode": "lvl2",
        "bobot": 20,
        "soal_teks": (
            "أ. اختر الرسم الإملائي الصحيح (٥ درجات):\n"
            "1. (عَمَّ / عَمَّا) تَسْأَلُ يَا أَخِي؟\n"
            "2. يَنْبَغِي (أَلَّا / إِلَّا) تُهْمِلَ مُرَاجَعَةَ الْقَوَاعِدِ.\n"
            "3. (إِلَّا / أَلَّا) تَحْضُرِ الْجَلْسَةَ فَلَنْ تَسْتَفِيدَ.\n"
            "4. اجْتَمَعَ الْقَوْمُ (حِينَئِذٍ / حِينَ إِذْ) بَدَأَ اللِّقَاءُ.\n"
            "5. قَرَأْتُ (ثُلْثَ مِائَةٍ / ثُلْثُمِائَةٍ) صَفْحَةٍ.\n\n"
            "ب. صوّب الخطأ الإملائي في الوصل والفصل إن وُجد (٥ درجات):\n"
            "1. عن ما تبحث اليوم؟\n"
            "2. يجب أن لا تكسل عن الدرس.\n"
            "3. حبّ ذا الالتزام بالموعد.\n"
            "4. أربع مائة طالب حاضرون.\n"
            "5. في من ترغب؟\n\n"
            "ج. أعد كتابة الجمل التالية مع تصحيح الوصل والفصل إن وُجد (١٠ درجات):\n"
            "1. عَمَّ تَسْأَلُ يَا أَخِي، وَعَمَّا قَرِيبٍ تَظْهَرُ النَّتَائِجُ؟\n"
            "2. يَنْبَغِي أَلَّا تُهْمِلَ مُرَاجَعَةَ الْقَوَاعِدِ قَبْلَ الِاخْتِبَارِ.\n"
            "3. أَشَرْتُ عَلَيْهِ أَنْ لَا يَتَأَخَّرَ، وَقُلْتُ: حَبَّذَا الِالْتِزَامُ بِالْمَوْعِدِ.\n"
            "4. إِلَّا تَحْضُرِ الْجَلْسَةَ الْعِلْمِيَّةَ فَلَنْ تَسْتَفِيدَ مِنَ النِّقَاشِ."
        ),
        "kunci": (
            "أ: 1. عَمَّ · 2. أَلَّا · 3. إِلَّا · 4. حِينَئِذٍ · 5. ثُلْثَ مِائَةٍ\n"
            "ب: 1. عَمَّ · 2. أَلَّا (أو أن لا وفق ضابط النص) · 3. حَبَّذَا · 4. أَرْبَعِمِائَةٍ · 5. فِيمَنْ\n"
            "ج: التزام الرسم الصحيح في عَمَّ، عَمَّا، أَلَّا، أَنْ لَا، حَبَّذَا، إِلَّا."
        ),
        "catatan_penilaian": "Bagian أ (5), Bagian ب (5), Bagian ج (10). Total 20.",
    },
    "المستوى ٣ — المتقدم (٢٠ درجة)": {
        "kode": "lvl3",
        "bobot": 20,
        "soal_teks": (
            "راجع الفقرة التالية واكتبها كاملة مع التحقق من صحة الوصل والفصل:\n"
            "«فِي الْكِتَابَةِ الْيَوْمِيَّةِ، لَا يَكْفِي أَنْ يَعْرِفَ الْكَاتِبُ مَعْنَى الْجُمْلَةِ فَحَسْبُ، "
            "بَلْ يَحْتَاجُ إِلَى ضَبْطِ رَسْمِهَا حَتَّى لَا يَلْتَبِسَ الْمَعْنَى عَلَى الْقَارِئِ. "
            "فَإِذَا سَأَلْتَ زَمِيلَكَ: عَمَّ تَبْحَثُ؟ فَذَلِكَ يَخْتَلِفُ عَنْ قَوْلِكَ: سَأُخْبِرُكَ عَمَّا دَارَ فِي الِاجْتِمَاعِ. "
            "وَكَذَلِكَ فِي التَّوْجِيهِ؛ إِذْ يَنْبَغِي أَلَّا نَتَهَاوَنَ فِي مُرَاجَعَةِ النُّصُوصِ قَبْلَ نَشْرِهَا، "
            "وَأَنْ نُنَبِّهَ الْمُتَعَلِّمَ أَنْ لَا يَغْفُلَ عَنْ أَصْلِ الْكَلِمَةِ، وَحَبَّذَا لَوِ الْتَزَمَ الْجَمِيعُ بِالْوُضُوحِ. "
            "وَإِلَّا تَرَاجَعَ مُسْتَوَى الدِّقَّةِ فِي الْمُرَاسَلَاتِ، فَحِينَئِذٍ يَقْرَأُ النَّاسُ ثُلْثَ مِائَةٍ صَفْحَةٍ أَوْ أَكْثَرَ "
            "دُونَ أَنْ يَطْمَئِنُّوا إِلَى سَلَامَةِ الصِّيَاغَةِ.»"
        ),
        "kunci": (
            "فِي الْكِتَابَةِ الْيَوْمِيَّةِ، لَا يَكْفِي أَنْ يَعْرِفَ الْكَاتِبُ مَعْنَى الْجُمْلَةِ فَحَسْبُ، "
            "بَلْ يَحْتَاجُ إِلَى ضَبْطِ رَسْمِهَا حَتَّى لَا يَلْتَبِسَ الْمَعْنَى عَلَى الْقَارِئِ. "
            "فَإِذَا سَأَلْتَ زَمِيلَكَ: عَمَّ تَبْحَثُ؟ فَذَلِكَ يَخْتَلِفُ عَنْ قَوْلِكَ: سَأُخْبِرُكَ عَمَّا دَارَ فِي الِاجْتِمَاعِ. "
            "وَكَذَلِكَ فِي التَّوْجِيهِ؛ إِذْ يَنْبَغِي أَلَّا نَتَهَاوَنَ فِي مُرَاجَعَةِ النُّصُوصِ قَبْلَ نَشْرِهَا، "
            "وَأَنْ نُنَبِّهَ الْمُتَعَلِّمَ أَنْ لَا يَغْفُلَ عَنْ أَصْلِ الْكَلِمَةِ، وَحَبَّذَا لَوِ الْتَزَمَ الْجَمِيعُ بِالْوُضُوحِ. "
            "وَإِلَّا تَرَاجَعَ مُسْتَوَى الدِّقَّةِ فِي الْمُرَاسَلَاتِ، فَحِينَئِذٍ يَقْرَأُ النَّاسُ ثُلْثَ مِائَةٍ صَفْحَةٍ أَوْ أَكْثَرَ "
            "دُونَ أَنْ يَطْمَئِنُّوا إِلَى سَلَامَةِ الصِّيَاغَةِ."
        ),
        "catatan_penilaian": (
            "Fokus ketepatan الوصل والفصل pada: عَمَّ، عَمَّا، أَلَّا، أَنْ لَا، حَبَّذَا، إِلَّا، فَحِينَئِذٍ، ثُلْثَ مِائَةٍ."
        ),
    },
}


# ==========================================
# FUNGSI BANTUAN
# ==========================================
def get_secret(key: str, default: str = "") -> str:
    try:
        val = st.secrets[key]
        return "" if val is None else str(val)
    except Exception:
        return os.environ.get(key, default)


def nilai_ikhtibari(mustawa: str, soal: dict, jawaban: str) -> dict:
    api_key = get_secret("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY belum diatur di Secrets.")

    client = genai.Client(api_key=api_key)
    bobot = soal["bobot"]
    prompt = f"""
Nilai jawaban ujian *Imla' Ikhtibari* mahasiswa pada BAB 4: الوصل والفصل ({mustawa}).
Skala nilai: 0 sampai {bobot}.
Catatan khusus: {soal["catatan_penilaian"]}

KUNCI / TEKS ACUAN:
{soal["kunci"]}

JAWABAN MAHASISWA:
{jawaban}

Balas HANYA JSON valid:
{{
  "nilai_mentah": 0,
  "persen": 0,
  "ringkasan": "ringkasan singkat bahasa Indonesia",
  "koreksi": [
    {{"ditulis": "...", "seharusnya": "...", "alasan": "..."}}
  ]
}}
"""
    res = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2),
    )
    return json.loads(res.text)


def simpan_gsheet(payload: dict) -> tuple[bool, str]:
    url = get_secret("GSHEET_WEBHOOK_URL")
    token = get_secret("GSHEET_TOKEN")
    if not url:
        return False, "GSHEET_WEBHOOK_URL belum diatur."
    try:
        r = requests.post(url, json={**payload, "token": token}, timeout=15)
        return (True, "Tersimpan ke Google Sheets.") if r.status_code == 200 else (False, f"HTTP {r.status_code}")
    except Exception as e:
        return False, f"Error: {e}"


def muat_gsheet() -> tuple[bool, pd.DataFrame | str]:
    url = get_secret("GSHEET_WEBHOOK_URL")
    token = get_secret("GSHEET_TOKEN")
    if not url:
        return False, "GSHEET_WEBHOOK_URL belum diatur."
    try:
        r = requests.get(url, params={"token": token}, timeout=15)
        if r.status_code != 200:
            return False, f"HTTP {r.status_code}"
        data = r.json()
        if not data.get("ok"):
            return False, data.get("error", "Respons tidak valid.")
        rows = data.get("rows", [])
        return True, pd.DataFrame(rows) if rows else pd.DataFrame()
    except Exception as e:
        return False, f"Error: {e}"


# ==========================================
# ANTARMUKA UTAMA
# ==========================================
st.markdown(
    """
    <div class="hero-card">
      <div style="font-size:1.75rem;font-weight:700;color:#18332c;direction:rtl;text-align:right;">خَرِيطَةُ الْإِمْلَاءِ</div>
      <div style="font-size:1.05rem;color:#3d6b5e;margin-top:4px;">الباب الرابع: الوصل والفصل — الإملاء الاختباري (Total ٥٠ درجة)</div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_ujian, tab_admin = st.tabs(["📝 Ujian Ikhtibari", "🔐 Admin"])

with tab_ujian:
    st.markdown(
        '<div class="hint-bar"><strong>Petunjuk:</strong> Matikan <em>autocorrect</em>. Tidak perlu mengisi nama atau NIM.</div>',
        unsafe_allow_html=True,
    )

    mustawa = st.selectbox("Pilih Mustawa:", list(SOAL_IKHTIBARI.keys()))
    soal = SOAL_IKHTIBARI[mustawa]

    st.markdown(f'<div class="rtl-box" style="white-space:pre-line;">{soal["soal_teks"]}</div>', unsafe_allow_html=True)

    with st.form("form_ikhtibari_bab4"):
        jawaban = st.text_area("اكتب إجابتك هنا / Jawaban Ujian:", height=200, placeholder="اكتب هنا...")
        kirim = st.form_submit_button("✅ Kirim & Nilai Ujian", type="primary", use_container_width=True)

    if kirim:
        if not jawaban.strip():
            st.warning("Jawaban tidak boleh kosong.")
        else:
            with st.spinner("Menilai ujian..."):
                try:
                    hasil = nilai_ikhtibari(mustawa, soal, jawaban.strip())
                    bobot = soal["bobot"]
                    mentah = float(hasil.get("nilai_mentah", 0))
                    persen = float(hasil.get("persen", (mentah / bobot) * 100 if bobot else 0))

                    st.success(f"Nilai: **{mentah:.1f} / {bobot}** (**{persen:.1f}%**)")
                    st.write(hasil.get("ringkasan", ""))

                    for item in hasil.get("koreksi", []):
                        st.markdown(
                            f"- `{item.get('ditulis', '-')}` → **`{item.get('seharusnya', '-')}`** — _{item.get('alasan', '')}_"
                        )

                    with st.expander("📖 Kunci Jawaban"):
                        st.markdown(f'<div class="rtl-box" style="white-space:pre-line;">{soal["kunci"]}</div>', unsafe_allow_html=True)

                    ok, msg = simpan_gsheet(
                        {
                            "jenis": "Imla Ikhtibari - Bab 4 (Al-Washl wa al-Fashl)",
                            "mustawa": mustawa,
                            "skor": round(persen, 1),
                            "jawaban": jawaban.strip(),
                            "ringkasan": f"{mentah:.1f}/{bobot} | {hasil.get('ringkasan', '')}",
                        }
                    )
                    st.caption(f"{'📁' if ok else 'ℹ️'} {msg}")
                except Exception as e:
                    st.error(f"Gagal menilai: {e}")

with tab_admin:
    st.markdown("### Rekap Nilai Ikhtibari (Bab 4)")
    expected_pass = get_secret("ADMIN_PASSWORD", get_secret("GSHEET_TOKEN", "kharitah-imla-ikhtibari-4"))
    pwd = st.text_input("Password Admin:", type="password")

    if pwd == expected_pass:
        if st.button("🔄 Refresh Data"):
            st.session_state.pop("df_ikhtibari_bab4", None)

        if "df_ikhtibari_bab4" not in st.session_state:
            ok, res = muat_gsheet()
            st.session_state.df_ikhtibari_bab4 = res if ok else st.error(res)

        df = st.session_state.get("df_ikhtibari_bab4")
        if isinstance(df, pd.DataFrame) and not df.empty:
            view = df.copy()
            view["Skor"] = pd.to_numeric(view["Skor"], errors="coerce").fillna(0)
            benar_pct = view["Skor"].mean()
            salah_pct = max(0.0, 100.0 - benar_pct)

            k1, k2, k3 = st.columns(3)
            k1.metric("Total Masuk", len(view))
            k2.metric("Rata-rata Benar", f"{benar_pct:.1f}%")
            k3.metric("Rata-rata Salah", f"{salah_pct:.1f}%")

            st.dataframe(view, use_container_width=True)
            st.download_button(
                "📥 Download CSV",
                data=view.to_csv(index=False).encode("utf-8-sig"),
                file_name="kharitah-imla-ikhtibari-4.csv",
                mime="text/csv",
                use_container_width=True,
            )
        elif isinstance(df, pd.DataFrame):
            st.info("Belum ada data masuk.")
    elif pwd:
        st.error("Password salah.")

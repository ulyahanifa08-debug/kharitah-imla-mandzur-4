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
    "المستوى ٢ — المتوسط (٥ درجات)": {
        "kode": "lvl2",
        "bobot": 5,
        "soal_teks": (
            "أ. اختر الرسم الإملائي الصحيح (٥ درجات):\n"
            "1. (عَمَّ / عَمَّا) تَسْأَلُ يَا أَخِي؟\n"
            "2. يَنْبَغِي (أَلَّا / إِلَّا) تُهْمِلَ مُرَاجَعَةَ الْقَوَاعِدِ.\n"
            "3. (إِلَّا / أَلَّا) تَحْضُرِ الْجَلْسَةَ فَلَنْ تَسْتَفِيدَ.\n"
            "4. اجْتَمَعَ الْقَوْمُ (حِينَئِذٍ / حِينَ إِذْ) بَدَأَ اللِّقَاءُ.\n"
            "5. قَرَأْتُ (ثُلْثَ مِائَةٍ / ثُلْثُمِائَةٍ) صَفْحَةٍ."
        ),
        "kunci": (
            "أ: 1. عَمَّ · 2. أَلَّا · 3. إِلَّا · 4. حِينَئِذٍ · 5. ثُلْثَ مِائَةٍ"
        ),
        "catatan_penilaian": "Bagian أ (5 butir × 1 poin). Total 5.",
    },
    "المستوى ٣ — المتقدم (٢٠ درجة)": {
        "kode": "lvl3",
        "bobot": 20,
        "soal_teks": (
            "راجع الفقرة التالية واكتبها كاملة مع التحقق من صحة الوصل والفصل:\n"
            "«فِي الْكِتَابَةِ الْيَوْمِيَّةِ، لَا يَكْفِي أَنْ يَعْرِفَ الْكَاتِبُ مَعْنَى الْجُمْل

import os
import streamlit as st
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
import PyPDF2

load_dotenv()
st.set_page_config(page_title="AI Not Özetleyici", page_icon="📝")
st.title("📝 AI Not Özetleyici")

ozet_tipi = st.sidebar.radio("Özet Tipi:", ["Kısa Özet", "Maddeli", "Detaylı"])
input_mode = st.sidebar.selectbox("Girdi:", ["Metin Yapıştır", "PDF Yükle"])

text_input = ""
uploaded_pdf = None

if input_mode == "Metin Yapıştır":
    text_input = st.text_area("Metni buraya girin:", height=220)
else:
    uploaded_pdf = st.file_uploader("PDF yükle:", type=["pdf"])

def get_api_key():
    try:
        api_key = st.secrets.get("OPENAI_API_KEY", None)
        if api_key:
            return api_key
    except Exception:
        pass
    return os.getenv("OPENAI_API_KEY")

def build_prompt(stil):
    if stil == "Kısa Özet":
        return "Aşağıdaki metni Türkçe tek paragrafta kısa özetle:\n\n{text}"
    elif stil == "Maddeli":
        return "Aşağıdaki metni Türkçe madde madde özetle:\n\n{text}"
    return "Aşağıdaki metni Türkçe detaylı özetle (ana fikir + önemli detaylar + sonuç):\n\n{text}"

def summarize(metin, stil):
    api_key = get_api_key()
    if not api_key:
        return "HATA: OPENAI_API_KEY bulunamadı."
    llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0.5, api_key=api_key)
    prompt = PromptTemplate.from_template(build_prompt(stil))
    chain = prompt | llm | StrOutputParser()
    return chain.invoke({"text": metin})

def friendly_error(e):
    msg = str(e)
    if "insufficient_quota" in msg:
        return "API kredisi bitti veya limit aşıldı."
    if "rate limit" in msg.lower():
        return "Çok hızlı istek atıldı, biraz bekle."
    if "invalid_api_key" in msg.lower():
        return "API key geçersiz."
    return f"Hata: {msg}"

def extract_text_from_pdf(file, start_1based, end_1based):
    reader = PyPDF2.PdfReader(file)
    total = len(reader.pages)
    start = max(1, min(start_1based, total)) - 1
    end = max(1, min(end_1based, total)) - 1
    if start > end:
        start, end = end, start
    texts = []
    for i in range(start, end + 1):
        text = reader.pages[i].extract_text() or ""
        if text.strip():
            texts.append(f"[Sayfa {i+1}]\n{text}")
    return "\n\n".join(texts).strip(), total, (start + 1, end + 1)

pdf_mode = None
page_start = page_end = None
total_pages = None

if input_mode == "PDF Yükle" and uploaded_pdf:
    reader_tmp = PyPDF2.PdfReader(uploaded_pdf)
    total_pages = len(reader_tmp.pages)
    st.info(f"PDF yüklendi. Toplam sayfa: {total_pages}")
    pdf_mode = st.radio("PDF Özetleme Modu:", ["Hepsini özetle", "Sayfa aralığı seç"], horizontal=True)
    if pdf_mode == "Sayfa aralığı seç":
        c1, c2 = st.columns(2)
        with c1:
            page_start = st.number_input("Başlangıç", 1, total_pages, 1, 1)
        with c2:
            page_end = st.number_input("Bitiş", 1, total_pages, min(5, total_pages), 1)
    uploaded_pdf.seek(0)

if st.button("Özetle 🚀"):
    try:
        if input_mode == "PDF Yükle":
            if not uploaded_pdf or not pdf_mode:
                st.warning("PDF ve özetleme modu seç.")
                st.stop()
            if pdf_mode == "Hepsini özetle":
                s, e = 1, total_pages
            else:
                s, e = int(page_start), int(page_end)
            extracted, total, (s2, e2) = extract_text_from_pdf(uploaded_pdf, s, e)
            if not extracted:
                st.error("Metin çıkarılamadı.")
                st.stop()
            st.caption(f"Özetlenecek sayfalar: {s2}–{e2} / Toplam: {total}")
            st.write(summarize(extracted, ozet_tipi))
        else:
            if not text_input.strip():
                st.warning("Metin gir.")
                st.stop()
            st.write(summarize(text_input, ozet_tipi))
    except Exception as e:
        st.error(friendly_error(e))

import streamlit as st
import os
import pandas as pd
import json
import re
from dotenv import load_dotenv
from google import genai
from google.genai import types

# 1. SETUP & CONFIGURATION
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

st.set_page_config(page_title="EcoWear Analyzer", page_icon="🌿", layout="centered")

if not api_key:
    st.error("🚨 API Key not found! Please ensure your .env file contains GEMINI_API_KEY.")
    st.stop()

client = genai.Client(api_key=api_key)

# 2. CORE LOGIC FUNCTIONS
def analyze_clothing_url(url: str):
    # We removed response_mime_type and response_schema to allow Google Search
    prompt = f"""
    You are an expert fashion sustainability analyst. 
    Product URL: {url}
    
    Task:
    1. Determine if this is clothing. Start your response with "IS_CLOTHING: TRUE" or "IS_CLOTHING: FALSE".
    2. Use Google Search to find material specs, reviews, and brand info.
    3. Analyze the product and provide a report in the following format exactly:
    
    PRODUCT_NAME: [Name]
    MATERIALS: [Details]
    BIODEGRADABILITY: [Details]
    RECYCLABILITY: [Details]
    DYES_CHEMICALS: [Details]
    WATER_USAGE: [Details]
    ENERGY_EFFICIENCY: [Details]
    CERTIFICATIONS: [Details]
    FABRIC_DURABILITY: [Details]
    GSM: [Details]
    REVIEWS: [Details]
    ORIGIN: [Details]
    PACKAGING: [Details]
    ADDITIONAL_INFO: [Details]
    SCORE: [Number 0-100]
    REASONING: [Details]
    """
    
    response = client.models.generate_content(
        model='gemma-4-26b-a4b-it', 
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[{"google_search": {}}], 
            temperature=0.1,
        ),
    )
    return response.text

def parse_response(text):
    """Parses the plain text response into a dictionary for UI and CSV."""
    data = {}
    lines = text.split('\n')
    for line in lines:
        if ':' in line:
            key, value = line.split(':', 1)
            data[key.strip()] = value.strip()
    return data

def save_to_csv(data, url, filename="sustainability_records.csv"):
    data["url"] = url
    df = pd.DataFrame([data])
    if os.path.isfile(filename):
        df.to_csv(filename, mode='a', header=False, index=False)
    else:
        df.to_csv(filename, mode='w', header=True, index=False)

def get_color(score_str) -> str:
    try:
        score = int(re.search(r'\d+', score_str).group())
        if score >= 75: return "#28a745"
        if score >= 45: return "#FFB347"
    except:
        pass
    return "#dc3545"

# 3. USER INTERFACE
st.title("🌿 EcoWear Sustainability Analyzer")
st.markdown("Analyze the environmental impact of your clothing purchases instantly.")

url_input = st.text_input("Paste clothing product link here:", placeholder="https://www.example.com/item/123")

if st.button("Analyze Now", type="primary"):
    if not url_input.strip():
        st.warning("Please enter a URL.")
    else:
        with st.spinner("🔍 Gemini is searching the web and analyzing reviews..."):
            try:
                raw_text = analyze_clothing_url(url_input)
                report = parse_response(raw_text)
                
                if "FALSE" in report.get("IS_CLOTHING", "TRUE").upper():
                    st.error("❌ The provided link does not appear to be a clothing product.")
                else:
                    save_to_csv(report, url_input)
                    
                    # Score Display
                    score_val = report.get("SCORE", "0")
                    color = get_color(score_val)
                    st.markdown(f"""
                        <div style="text-align: center; padding: 25px; border-radius: 15px; background-color: #ffffff; border: 3px solid {color}; margin-bottom: 25px;">
                            <h1 style="margin:0; color: {color}; font-size: 60px;">{score_val}</h1>
                            <p style="margin:0; font-size: 20px; color: #555;">Sustainability Score</p>
                            <p style="margin-top: 10px; font-style: italic; color: #777;">{report.get("REASONING", "")}</p>
                        </div>
                    """, unsafe_allow_html=True)

                    # Report Details
                    col1, col2 = st.columns(2)
                    with col1:
                        st.subheader("🧵 Materials")
                        st.write(f"**Composition:** {report.get('MATERIALS', 'N/A')}")
                        st.write(f"**Biodegradability:** {report.get('BIODEGRADABILITY', 'N/A')}")
                        st.write(f"**Recyclability:** {report.get('RECYCLABILITY', 'N/A')}")
                        st.subheader("🏭 Manufacturing")
                        st.write(f"**Chemicals:** {report.get('DYES_CHEMICALS', 'N/A')}")
                        st.write(f"**Water:** {report.get('WATER_USAGE', 'N/A')}")
                        st.write(f"**Certs:** {report.get('CERTIFICATIONS', 'N/A')}")

                    with col2:
                        st.subheader("🛡️ Durability")
                        st.write(f"**Fabric Quality:** {report.get('FABRIC_DURABILITY', 'N/A')}")
                        st.write(f"**GSM:** {report.get('GSM', 'N/A')}")
                        st.write(f"**Reviews:** {report.get('REVIEWS', 'N/A')}")
                        st.subheader("📦 Logistics")
                        st.write(f"**Origin:** {report.get('ORIGIN', 'N/A')}")
                        st.write(f"**Packaging:** {report.get('PACKAGING', 'N/A')}")
                    
                    st.divider()
                    st.subheader("📢 Additional Brand Claims")
                    st.info(report.get("ADDITIONAL_INFO", "No additional info found."))
                    st.toast("Record saved to CSV!")

            except Exception as e:
                st.error(f"Analysis failed: {e}")
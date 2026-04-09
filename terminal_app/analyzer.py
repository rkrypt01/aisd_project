import os
import sys
import csv
import json
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("🚨 API Key not found!")
    sys.exit(1)

client = genai.Client(api_key=api_key)

# 1. ENHANCED SCHEMA
class SustainabilityData(BaseModel):
    primary_material: str = Field(description="Dominant material. Look at product specs or 'Materials' section.")
    recycled_percentage: float = Field(description="Percentage of recycled content. If 'recycled' is mentioned without a number, estimate based on brand standards or typical industry specs.")
    dye_type: str = Field(description="Natural, Low-impact, Synthetic, etc. Infer from certifications like Bluesign or brand claims.")
    chemical_finish: bool = Field(description="True if it mentions DWR, easy-care, wrinkle-free, or anti-microbial treatments.")
    manufacturing_country: str = Field(description="Country of origin. If not on page, search '[Brand Name] manufacturing locations'.")
    shipping_distance_km: float = Field(description="Estimate distance from manufacturing country to USA (default destination).")
    has_oeko_tex: bool = Field(description="True if OEKO-TEX, GOTS, or Bluesign is mentioned in description or brand sustainability page.")
    is_fair_trade: bool = Field(description="True if Fair Trade Certified or brand-wide Fair Trade membership is found.")
    is_b_corp: bool = Field(description="True if the brand is a certified B-Corporation.")
    analysis_summary: str = Field(description="A brief summary of findings from reviews and search results that justify the data above.")

# 2. IMPROVED LOGIC
def analyze_clothing_url(url: str) -> SustainabilityData:
    # We use a more descriptive prompt to encourage deep-diving
    prompt = f"""
    You are a world-class Sustainability Auditor. 
    Target Product: {url}

    INSTRUCTIONS:
    1. Search the specific product page for material composition and certifications.
    2. Search for the BRAND's general sustainability reports and manufacturing transparency.
    3. Look at USER REVIEWS to see if customers mention quality, "plastic-y" feel, or chemical smells.
    4. If a value isn't explicitly stated (like shipping distance), calculate an estimate based on the manufacturing country.
    5. Be a detective: If the brand is 'Patagonia', you know they are a B-Corp even if this specific page doesn't say it.
    
    If it is NOT a clothing item, still fill the fields as best as possible based on the product type.
    """
    
    response = client.models.generate_content(
        model='gemma-4-26b-a4b-it', # Or 'gemini-1.5-pro' for even deeper reasoning
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[{"google_search": {}}], 
            response_mime_type="application/json",
            response_schema=SustainabilityData,
            temperature=0.2, # Slightly higher for better inference
        ),
    )
    
    return SustainabilityData.model_validate_json(response.text)

def save_to_csv(data: SustainabilityData, url: str, filename="sustainability_records.csv"):
    file_exists = os.path.isfile(filename)
    with open(filename, mode='a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow([
                "product_link", "primary_material", "recycled_percentage", 
                "dye_type", "chemical_finish", "manufacturing_country", 
                "shipping_distance_km", "has_oeko_tex", "is_fair_trade", "is_b_corp"
            ])
        
        writer.writerow([
            url, data.primary_material, data.recycled_percentage,
            data.dye_type, data.chemical_finish, data.manufacturing_country,
            data.shipping_distance_km, data.has_oeko_tex, data.is_fair_trade, data.is_b_corp
        ])

# 3. LOOP
if __name__ == "__main__":
    print("🌿 EcoWear Sustainability Deep-Analyzer")
    print("Commands: [url] to analyze, [q] to quit\n")
    
    while True:
        try:
            url_input = input("🔗 Paste Link: ").strip()
            if url_input.lower() in ['q', 'quit']: break
            if not url_input: continue
                
            print(f"🕵️  Deep-searching for {url_input}...")
            
            report = analyze_clothing_url(url_input)
            save_to_csv(report, url_input)
            
            print(f"\n✅ DATA FOUND:")
            print(f"🧵 Material: {report.primary_material} ({report.recycled_percentage}% Recycled)")
            print(f"🏭 Origin: {report.manufacturing_country}")
            print(f"📜 Certs: OEKO-TEX: {report.has_oeko_tex} | Fair Trade: {report.is_fair_trade} | B-Corp: {report.is_b_corp}")
            print(f"📝 Summary: {report.analysis_summary}")
            print("\n" + "-"*50 + "\n")
            
        except KeyboardInterrupt:
            print("\nStopped.")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}\n")
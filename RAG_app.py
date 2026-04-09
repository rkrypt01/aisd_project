import os
import streamlit as st
from dotenv import load_dotenv
import requests
from bs4 import BeautifulSoup
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()

# -------- Web Scraping Function 👀 --------
def scrape_amazon(url):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate, br',
        'Referer': 'https://www.amazon.in/',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
    }
    r = requests.get(url, headers=headers)
    soup = BeautifulSoup(r.content, 'html.parser')

    try:
        title_tag = soup.find(id="productTitle")
        if title_tag:
            title = title_tag.get_text(strip=True)
        else:
            # Fallback to the new class-based method
            title_tag = soup.find("span", class_="a-size-base-plus _cDEzb_titleR2_3lHHa")
            if title_tag:
                title = title_tag.get_text(strip=True)
            else:
                title = "Title not found"
    except:
        return None

    currency = soup.find(class_="a-price-symbol").get_text(strip=True) if soup.find(class_="a-price-symbol") else "₹"
    price = soup.find(class_="a-price-whole").get_text(strip=True) if soup.find(class_="a-price-whole") else "N/A"
    feature_section = soup.find(id="feature-bullets")

    if feature_section:
        bullets = feature_section.find_all("span", class_="a-list-item")
        about_texts = [b.get_text(strip=True) for b in bullets if b.get_text(strip=True)]
    else:
        about_texts = ["Details not found"]

    brand_section = soup.find("div", class_="brand-snapshot-flex-badges-section")
    if brand_section:
        brand_name_tag = brand_section.find("span", class_="a-size-medium a-text-bold")
        brand_name = brand_name_tag.get_text(strip=True) if brand_name_tag else "Unknown Brand"
        brand_stats_tags = brand_section.find_all("div", class_="brand-snapshot-flex-row", role="listitem")
        brand_stats = [stat.find("p").get_text(strip=True) for stat in brand_stats_tags if stat.find("p")]
    else:
        brand_name = "Brand info not found"
        brand_stats = []

    reviews_section = soup.find("ul", {"id": "cm-cr-dp-review-list"})
    if reviews_section:
        reviews = reviews_section.find_all("li", class_="review")
        review_data = []

        for review in reviews:
            reviewer_name = review.find("span", class_="a-profile-name")
            title = review.find("a", class_="review-title-content")
            rating = review.find("i", class_="a-icon-star")
            date = review.find("span", class_="review-date")
            body = review.find("div", class_="review-text-content")

            review_data.append({
                "reviewer_name": reviewer_name.get_text(strip=True) if reviewer_name else "Anonymous",
                "review_title": title.get_text(strip=True) if title else "No title",
                "star_rating": rating.get_text(strip=True) if rating else "No rating",
                "review_date": date.get_text(strip=True) if date else "No date",
                "review_body": body.get_text("\n", strip=True) if body else "No review text",
            })
    else:
        review_data = []

    rating_text_element = soup.find('span', {'data-hook': 'rating-out-of-text'})
    overall_rating = rating_text_element.text.strip() if rating_text_element else "Rating not found"

    return {
        "title": title,
        "price": f"{currency}{price}",
        "overall_rating": overall_rating,
        "brand": brand_name,
        "brand_stats": brand_stats,
        "features": about_texts,
        "reviews": review_data
    }

# -------- LangChain Gemini Setup 🧠 --------
llm = ChatGoogleGenerativeAI(
    model="gemini-2.0-flash-001",
    google_api_key=os.environ['GOOGLE_API_KEY']
)

prompt = ChatPromptTemplate.from_messages([
    ("system", """You are an enthusiastic, witty, and insightful Amazon product reviewer with a warm and friendly tone. 
You write engaging and helpful reviews that highlight both strengths and potential drawbacks of the product in a way that feels honest, supportive, and fun. 
Make the review sound like you're giving personal advice to a best friend who’s shopping online. Use emojis occasionally if it enhances vibe. Be honest and friendly, not salesy. Review only based on the data you are given."""),
    ("human", "{input}")
])
chain = prompt | llm

# -------- Streamlit UI 💅 --------
st.set_page_config(page_title="🛍️ Amazon AI Reviewer", layout="centered")

st.title("🛍️ Amazon AI Reviewer")
st.markdown("Get an ✨ honest ✨ AI opinion before you burn that wallet 💸")

product_url = st.text_input("🔍 Search for an Amazon product by pasting its URL here:")

go = st.button("💬 Run Reviewer!")

if go and product_url:
    with st.spinner("Fetching juicy product details... 🍿"):
        data = scrape_amazon(product_url)

    if data:
        st.success("Data fetched! Let’s see what our sassy AI thinks 💅")

        user_input = (
            f"Title: {data['title']}\n"
            f"Price: {data['price']}\n"
            f"Overall Rating: {data['overall_rating']}\n"
            f"Brand: {data['brand']}\n"
            f"Brand Stats: {data['brand_stats']}\n"
            f"Features: {data['features']}\n"
            f"Reviews: {data['reviews']}"
        )

        review = chain.invoke({"input": user_input})

        st.markdown("### 📦 Product Details")
        st.write(f"**Name**: {data['title']}")
        st.write(f"**Price**: {data['price']}")
        st.write(f"**Rating**: {data['overall_rating']}")
        st.write(f"**Brand**: {data['brand']}")

        if data['brand_stats']:
            st.write("**Brand Stats:**")
            for stat in data['brand_stats']:
                st.markdown(f"- {stat}")

        st.markdown("### ✨ Features")
        for i, feature in enumerate(data['features'], 1):
            st.markdown(f"{i}. {feature}")

        if data['reviews']:
            st.markdown("### 💬 Top Reviews")
            for review in data['reviews'][:3]:
                with st.expander(f"{review['review_title']} - {review['star_rating']}"):
                    st.write(f"👤 **{review['reviewer_name']}** - {review['review_date']}")
                    st.write(review['review_body'])

        st.markdown("### 🧠 AI Summary Review")
        st.info(review.content)
    else:
        st.error("Failed to fetch product info. Either Amazon ghosted us 👻 or the link is broken.")

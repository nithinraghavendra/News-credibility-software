import re
import pickle
import requests
import streamlit as st

# Load model
model = pickle.load(open("model.pkl", "rb"))
vectorizer = pickle.load(open("vectorizer.pkl", "rb"))

API_KEY = st.secrets["NEWSAPI_KEY"]


@st.cache_data(ttl=600)  # reuse the result for 10 minutes instead of calling the API on every click
def fetch_articles():
    response = requests.get(
        "https://newsapi.org/v2/top-headlines",
        params={"country": "us", "apiKey": API_KEY},
        timeout=10,
    )
    data = response.json()
    if "articles" not in data:
        raise ValueError("NewsAPI did not return articles")
    return data["articles"]


st.title("📰 Live News Analyzer")

try:
    articles = fetch_articles()
except (requests.RequestException, ValueError):
    articles = None

if articles:

    for i, article in enumerate(articles[:15]):

        title = article.get("title") or ""
        description = article.get("description") or ""
        full_content = article.get("content") or ""

        # NewsAPI cuts content off with a marker like "[+1234 chars]"; remove it
        full_content = re.sub(r"\[\+\d+ chars\]", "", full_content)

        content = title + " " + description + " " + full_content

        source = (article.get("source") or {}).get("name") or "Unknown"
        image = article.get("urlToImage")

        st.markdown("---")

        if image:
            st.image(image, use_container_width=True)

        st.subheader(title)

        st.caption(f"Source: {source}")

        if st.button(f"Analyze: {title[:20]}", key=f"analyze_{i}"):

            vec = vectorizer.transform([content])

            confidence = model.predict_proba(vec)

            fake_prob = confidence[0][1]
            real_prob = confidence[0][0]

            if real_prob > fake_prob:
                st.success("✅ REAL NEWS")
            else:
                st.error("❌ FAKE NEWS")

            st.write(f"Confidence: {max(confidence[0]) * 100:.2f}%")

            st.progress(int(max(confidence[0]) * 100))

else:
    st.error("Failed to fetch news. Check your API key or try again in a few minutes.")
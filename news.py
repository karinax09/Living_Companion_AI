
import os
import requests
from dotenv import load_dotenv

load_dotenv()

GNEWS_API_KEY = os.getenv("GNEWS_API_KEY")


def get_news(query="Алматы OR Казахстан"):
    if not GNEWS_API_KEY:
        print("Не найден GNEWS_API_KEY в .env")
        return []

    url = "https://gnews.io/api/v4/search"

    params = {
        "q": query,
        "lang": "ru",
        "max": 10,
        "sortby": "publishedAt"
    }

    headers = {
        "X-Api-Key": GNEWS_API_KEY
    }

    try:
        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=10
        )

        response.raise_for_status()

        data = response.json()

        articles = []

        for article in data.get("articles", []):
            articles.append({
                "title": article.get("title"),
                "description": article.get("description"),
                "url": article.get("url"),
                "source_name": article.get("source", {}).get("name"),
                "published_at": article.get("publishedAt")
            })

        return articles

    except requests.RequestException as error:
        print("Ошибка получения новостей:", error)
        return []


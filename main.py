import csv
import json
import time
from datetime import datetime, timezone
from typing import Any

import requests


# ============================================
# CONFIG
# ============================================

SUBREDDITS = [
    "walmart",
    "TalesFromRetail",
]

SEARCH_TERMS = [
    "self checkout",
    "self-checkout",
    "checkout lane",
    "self scan",
    "cashierless",
    "SCO",
]

BASE_URL = "https://www.reddit.com"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0 Safari/537.36"
    )
}


# ============================================
# HELPERS
# ============================================

def utc_to_readable(timestamp: float | None) -> str:
    if not timestamp:
        return ""

    return datetime.fromtimestamp(
        timestamp,
        tz=timezone.utc
    ).strftime("%Y-%m-%d %H:%M:%S UTC")


def matches_keywords(text: str) -> bool:

    text = text.lower()

    keywords = [
        "self checkout",
        "self-checkout",
        "checkout lane",
        "self scan",
        "cashierless",
        "sco",
    ]

    return any(keyword in text for keyword in keywords)


# ============================================
# GET COMMENTS
# ============================================

def get_comments(
    session: requests.Session,
    permalink: str,
    limit: int = 20
) -> list[dict]:

    comments_url = f"{BASE_URL}{permalink}.json"

    response = session.get(
        comments_url,
        headers=HEADERS,
        timeout=15
    )

    response.raise_for_status()

    payload = response.json()

    comments = []

    try:

        comment_nodes = payload[1]["data"]["children"]

        for node in comment_nodes[:limit]:

            if node["kind"] != "t1":
                continue

            data = node["data"]

            comments.append({
                "author": data.get("author"),
                "body": data.get("body", ""),
                "score": data.get("score", 0),
                "created_utc": data.get("created_utc"),
                "created_readable": utc_to_readable(
                    data.get("created_utc")
                ),
            })

    except Exception:
        pass

    return comments


# ============================================
# SEARCH SUBREDDIT
# ============================================

def search_subreddit(
    session: requests.Session,
    subreddit: str,
    term: str
) -> list[dict[str, Any]]:

    search_url = f"{BASE_URL}/r/{subreddit}/search.json"

    params = {
        "q": term,
        "restrict_sr": 1,
        "sort": "new",
        "limit": 25,
        "t": "all"
    }

    response = session.get(
        search_url,
        headers=HEADERS,
        params=params,
        timeout=15
    )

    response.raise_for_status()

    payload = response.json()

    posts = []

    children = payload.get("data", {}).get("children", [])

    for child in children:

        data = child.get("data", {})

        title = data.get("title", "")
        selftext = data.get("selftext", "")

        combined_text = f"{title} {selftext}"

        if not matches_keywords(combined_text):
            continue

        permalink = data.get("permalink", "")

        comments = get_comments(
            session=session,
            permalink=permalink
        )

        post = {
            "subreddit": subreddit,
            "search_term": term,
            "title": title,
            "author": data.get("author"),
            "score": data.get("score"),
            "num_comments": data.get("num_comments"),
            "created_utc": data.get("created_utc"),
            "created_readable": utc_to_readable(
                data.get("created_utc")
            ),
            "url": f"{BASE_URL}{permalink}",
            "selftext": selftext,
            "comments": comments
        }

        posts.append(post)

    return posts


# ============================================
# MAIN SCRAPER
# ============================================

def scrape_reddit() -> list[dict]:

    session = requests.Session()

    all_posts = []
    seen_urls = set()

    for subreddit in SUBREDDITS:

        print(f"\nSearching subreddit: {subreddit}")

        for term in SEARCH_TERMS:

            print(f"  Searching for: {term}")

            try:

                posts = search_subreddit(
                    session,
                    subreddit,
                    term
                )

                for post in posts:

                    if post["url"] in seen_urls:
                        continue

                    seen_urls.add(post["url"])

                    all_posts.append(post)

                time.sleep(1)

            except Exception as e:

                print(f"ERROR searching {subreddit}: {e}")

    return all_posts


# ============================================
# SAVE JSON
# ============================================

def save_json(
    data,
    filename="reddit_self_checkout_data.json"
):

    with open(
        filename,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            data,
            file,
            indent=2,
            ensure_ascii=False
        )

    print(f"\nJSON saved: {filename}")


# ============================================
# SAVE CSV
# ============================================

def save_csv(
    data,
    filename="reddit_self_checkout_data.csv"
):

    with open(
        filename,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "Subreddit",
            "Title",
            "Author",
            "Post_Time",
            "Score",
            "Comments_Count",
            "URL"
        ])

        for post in data:

            writer.writerow([
                post["subreddit"],
                post["title"],
                post["author"],
                post["created_readable"],
                post["score"],
                post["num_comments"],
                post["url"]
            ])

    print(f"CSV saved: {filename}")


# ============================================
# PRINT RESULTS
# ============================================

def print_results(data):

    print("\n========== RESULTS ==========")

    for post in data:

        print("\n--------------------------------")
        print(f"SUBREDDIT: r/{post['subreddit']}")
        print(f"TITLE: {post['title']}")
        print(f"AUTHOR: {post['author']}")
        print(f"POSTED: {post['created_readable']}")
        print(f"SCORE: {post['score']}")
        print(f"COMMENTS: {post['num_comments']}")
        print(f"URL: {post['url']}")

        print("\nTOP COMMENTS:")

        for comment in post["comments"][:5]:

            print("\n  ----------------")
            print(f"  USER: {comment['author']}")
            print(f"  TIME: {comment['created_readable']}")
            print(f"  SCORE: {comment['score']}")
            print(f"  COMMENT: {comment['body'][:250]}")


# ============================================
# MAIN
# ============================================

def main():

    data = scrape_reddit()

    if not data:
        print("\nNo data returned.")
        return

    print_results(data)

    save_json(data)

    save_csv(data)

    print(f"\nTOTAL POSTS FOUND: {len(data)}")


if __name__ == "__main__":
    main()
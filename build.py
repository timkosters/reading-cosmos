#!/usr/bin/env python3
"""
Reading Cosmos — Build script
Fetches your Readwise library, computes semantic connections, and generates
an interactive 3D graph visualization.

Usage:
    python3 build.py --token YOUR_READWISE_TOKEN
    python3 build.py --token YOUR_READWISE_TOKEN --output my-cosmos.html
    python3 build.py --token YOUR_READWISE_TOKEN --exclude "word1,word2"
"""

import argparse
import json
import math
import os
import re
import sys
import time
import urllib.request
import urllib.error
from collections import Counter, defaultdict

READWISE_API = "https://readwise.io/api/v2"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def fetch_readwise(endpoint, token, params=None):
    """Fetch from Readwise API with retry logic."""
    url = f"{READWISE_API}/{endpoint}/"
    if params:
        query = "&".join(f"{k}={v}" for k, v in params.items())
        url += f"?{query}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = 30 * (attempt + 1)
                print(f"  Rate limited, waiting {wait}s...")
                time.sleep(wait)
            else:
                raise
        except Exception as e:
            if attempt < 2:
                time.sleep(5)
            else:
                raise
    return None


def fetch_all_books(token):
    """Fetch all books/sources from Readwise."""
    books = []
    page = 1
    while True:
        print(f"  Fetching books page {page}...")
        data = fetch_readwise("books", token, {"page": page, "page_size": 100})
        if not data or not data.get("results"):
            break
        books.extend(data["results"])
        if not data.get("next"):
            break
        page += 1
        time.sleep(1)
    return books


def fetch_all_highlights(token):
    """Fetch all highlights from Readwise."""
    highlights = []
    page = 1
    while True:
        print(f"  Fetching highlights page {page}...")
        data = fetch_readwise("highlights", token, {"page": page, "page_size": 100})
        if not data or not data.get("results"):
            break
        highlights.extend(data["results"])
        if not data.get("next"):
            break
        page += 1
        time.sleep(1)
    return highlights


def build_tfidf(documents):
    """Simple TF-IDF implementation."""
    stopwords = {
        "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
        "of", "with", "by", "from", "is", "it", "this", "that", "are", "was",
        "be", "have", "has", "had", "not", "no", "do", "does", "did", "will",
        "would", "could", "should", "can", "may", "might", "shall", "must",
        "its", "as", "if", "each", "how", "which", "their", "there", "then",
        "than", "these", "those", "other", "into", "over", "such", "what",
        "when", "where", "who", "whom", "why", "about", "up", "out", "so",
        "he", "she", "they", "we", "you", "i", "me", "my", "your", "our",
        "his", "her", "them", "us", "been", "being", "just", "also", "very",
        "all", "any", "both", "some", "more", "most", "only", "own", "same",
        "few", "many", "much", "one", "two", "new", "old", "first", "last",
        "long", "great", "little", "just", "like", "make", "made", "after",
        "before", "between", "through", "during", "without", "again", "even",
    }

    def tokenize(text):
        words = re.findall(r"[a-z]+", text.lower())
        return [w for w in words if len(w) > 2 and w not in stopwords]

    doc_tokens = [tokenize(doc) for doc in documents]
    df = Counter()
    for tokens in doc_tokens:
        for t in set(tokens):
            df[t] += 1

    n = len(documents)
    vectors = []
    for tokens in doc_tokens:
        tf = Counter(tokens)
        vec = {}
        for t, count in tf.items():
            if df[t] < 2:
                continue
            idf = math.log(n / df[t])
            vec[t] = (1 + math.log(count)) * idf
        vectors.append(vec)
    return vectors


def cosine_sim(a, b):
    """Cosine similarity between two sparse vectors."""
    common = set(a.keys()) & set(b.keys())
    if not common:
        return 0.0
    dot = sum(a[k] * b[k] for k in common)
    norm_a = math.sqrt(sum(v * v for v in a.values()))
    norm_b = math.sqrt(sum(v * v for v in b.values()))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def should_exclude(title, exclude_words):
    """Check if a title should be excluded."""
    if not exclude_words:
        return False
    lower = title.lower()
    return any(word.lower() in lower for word in exclude_words)


def main():
    parser = argparse.ArgumentParser(description="Build Reading Cosmos visualization")
    parser.add_argument("--token", required=True, help="Readwise API access token")
    parser.add_argument("--output", default="reading-cosmos.html", help="Output HTML file")
    parser.add_argument("--exclude", default="", help="Comma-separated words to exclude titles containing them")
    parser.add_argument("--threshold", type=float, default=0.15, help="Semantic similarity threshold (0-1)")
    parser.add_argument("--max-connections", type=int, default=3, help="Max semantic connections per node")
    args = parser.parse_args()

    exclude_words = [w.strip() for w in args.exclude.split(",") if w.strip()]

    # Fetch data
    print("Fetching your Readwise library...")
    books = fetch_all_books(args.token)
    print(f"  Found {len(books)} sources")

    highlights = fetch_all_highlights(args.token)
    print(f"  Found {len(highlights)} highlights")

    # Build highlight counts per book
    hl_by_book = defaultdict(int)
    for h in highlights:
        hl_by_book[h["book_id"]] += 1

    # Build nodes from books
    print("Building graph...")
    nodes = []
    for book in books:
        title = book.get("title", "Unknown")

        # Skip excluded titles
        if should_exclude(title, exclude_words):
            print(f"  Excluding: {title}")
            continue

        # Skip tutorial/system content
        if title.lower().startswith("how to use readwise"):
            continue

        hl_count = hl_by_book.get(book["id"], 0)
        if hl_count == 0:
            continue

        # Determine category
        cat = book.get("category", "articles")
        if cat not in ("articles", "books", "tweets"):
            cat = "articles"

        # Get dates from highlights
        book_highlights = [h for h in highlights if h["book_id"] == book["id"]]
        dates = [h.get("highlighted_at") or h.get("created_at") for h in book_highlights]
        dates = [d for d in dates if d]

        if not dates:
            continue

        # Build text corpus for this book (title + highlight texts)
        texts = [title] + [h.get("text", "") for h in book_highlights]
        corpus_text = " ".join(texts)

        nodes.append({
            "id": book["id"],
            "title": title,
            "author": book.get("author", "Unknown"),
            "category": cat,
            "num_highlights": hl_count,
            "first_highlight": min(dates),
            "last_highlight": max(dates),
            "tags": list(set(
                tag["name"] for h in book_highlights
                for tag in h.get("tags", [])
            )),
            "source_url": book.get("source_url"),
            "cover_url": book.get("cover_image_url"),
            "_corpus": corpus_text,
        })

    print(f"  {len(nodes)} nodes after filtering")

    # Build edges
    edges = []

    # 1. Author edges
    by_author = defaultdict(list)
    for n in nodes:
        author = n["author"]
        if author and author != "Unknown":
            by_author[author].append(n["id"])
    for author, ids in by_author.items():
        if len(ids) > 1 and len(ids) <= 10:
            for i in range(len(ids)):
                for j in range(i + 1, len(ids)):
                    edges.append({"source": ids[i], "target": ids[j], "type": "author"})

    # 2. Tag edges
    by_tag = defaultdict(list)
    for n in nodes:
        for tag in n.get("tags", []):
            by_tag[tag].append(n["id"])
    for tag, ids in by_tag.items():
        if len(ids) > 1 and len(ids) <= 10:
            for i in range(len(ids)):
                for j in range(i + 1, len(ids)):
                    edges.append({"source": ids[i], "target": ids[j], "type": "tag"})

    # 3. Semantic edges via TF-IDF
    print("  Computing semantic connections...")
    documents = [n["_corpus"] for n in nodes]
    vectors = build_tfidf(documents)

    for i in range(len(nodes)):
        sims = []
        for j in range(len(nodes)):
            if i == j:
                continue
            sim = cosine_sim(vectors[i], vectors[j])
            if sim >= args.threshold:
                sims.append((j, sim))
        sims.sort(key=lambda x: -x[1])
        for j, sim in sims[: args.max_connections]:
            # Avoid duplicate edges
            a, b = min(nodes[i]["id"], nodes[j]["id"]), max(nodes[i]["id"], nodes[j]["id"])
            edges.append({
                "source": a,
                "target": b,
                "type": "semantic",
                "weight": round(sim, 3),
            })

    # Deduplicate edges
    seen = set()
    deduped = []
    for e in edges:
        key = (min(e["source"], e["target"]), max(e["source"], e["target"]), e["type"])
        if key not in seen:
            seen.add(key)
            deduped.append(e)
    edges = deduped

    print(f"  {len(edges)} edges ({sum(1 for e in edges if e['type']=='semantic')} semantic, "
          f"{sum(1 for e in edges if e['type']=='author')} author, "
          f"{sum(1 for e in edges if e['type']=='tag')} tag)")

    # Clean nodes (remove internal fields)
    for n in nodes:
        del n["_corpus"]

    graph_data = {"nodes": nodes, "edges": edges}

    # Build HTML
    print("Generating visualization...")
    template_path = os.path.join(SCRIPT_DIR, "template.html")
    with open(template_path, "r") as f:
        template = f.read()

    html = template.replace("__GRAPH_DATA__", json.dumps(graph_data))

    with open(args.output, "w") as f:
        f.write(html)

    print(f"\nDone! Open {args.output} in your browser.")
    print(f"  {len(nodes)} sources, {len(edges)} connections, "
          f"{sum(n['num_highlights'] for n in nodes)} highlights")


if __name__ == "__main__":
    main()

# Reading Cosmos

An interactive 3D graph visualization of your [Readwise](https://readwise.io) library. See 8+ years of reading come alive — books, articles, and tweets connected by meaning, author, and shared tags.

**[Live demo](https://readwise-cosmos.vercel.app)** (Timour's library)

https://github.com/user-attachments/assets/placeholder

## Features

- **3D force-directed graph** — drag to rotate, scroll to zoom, click nodes to explore
- **Semantic connections** — TF-IDF finds links between things you read years apart
- **Timeline playback** — watch your reading history unfold chronologically with Play/Pause
- **Live feed panel** — items stream in during playback like a livestream chat
- **Flash labels** — titles briefly appear near new nodes as they enter
- **Hover isolation** — hover a node to fade everything else and highlight connections
- **Light/Dark mode** — warm parchment default, toggle in top left
- **Flowing particles** — animated dots along semantic connections
- **Single HTML file** — no server, no build step, just open in a browser

## Quick Start

### With Claude Code (recommended)

Just tell your agent:

> Build me a Reading Cosmos visualization using the repo at github.com/timkosters/reading-cosmos. My Readwise access token is [TOKEN].

Your agent will clone the repo, run the build script, and open the result.

### Manual

```bash
git clone https://github.com/timkosters/reading-cosmos.git
cd reading-cosmos
python3 build.py --token YOUR_READWISE_TOKEN
open reading-cosmos.html
```

### Get your Readwise token

Go to [readwise.io/access_token](https://readwise.io/access_token) to get your API access token.

## Options

```
python3 build.py --token TOKEN              # Basic build
python3 build.py --token TOKEN --output my-graph.html  # Custom output path
python3 build.py --token TOKEN --exclude "word1,word2"  # Exclude titles containing these words
python3 build.py --token TOKEN --threshold 0.2          # Higher similarity threshold (fewer connections)
python3 build.py --token TOKEN --max-connections 5      # More connections per node
```

## Deploy to Vercel (optional)

```bash
# Install Vercel CLI if needed: npm i -g vercel
mkdir -p /tmp/cosmos-deploy
cp reading-cosmos.html /tmp/cosmos-deploy/index.html
cd /tmp/cosmos-deploy && vercel --yes --prod
```

## How It Works

1. **Fetches** all your books/sources and highlights from the Readwise API
2. **Builds nodes** from each source (sized by highlight count)
3. **Computes edges** three ways:
   - **Semantic** — TF-IDF cosine similarity between highlight text across sources
   - **Author** — same author wrote multiple things you highlighted
   - **Tag** — you tagged multiple sources with the same tag
4. **Generates** a self-contained HTML file with an embedded 3D force graph

## Credits

Built by [Timour Kosters](https://x.com/timourxyz) with Claude Code. Inspired by the [Readwise CLI](https://x.com/readwise/status/2034302848805241282) and [Tristan Homsi's highlight-graph skill](https://github.com/readwiseio/readwise-skills/tree/master/skills/highlight-graph).

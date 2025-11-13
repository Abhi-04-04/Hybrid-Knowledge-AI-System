 **Vietnam Hybrid AI Travel Assistant**

 **A smart travel recommendation system** that combines knowledge graphs, semantic search, and AI-powered chat to help travelers discover the best destinations in Vietnam.

---

# What This Project Does

This system is designed to answer questions like:
- *"What are the best places to visit near Hanoi?"*
- *"Tell me about beach destinations in Central Vietnam"*
- *"Which cultural sites should I explore in the South?"*

Instead of just keyword matching, it understands context, relationships between locations, and provides intelligent, personalized recommendations backed by both semantic understanding and geographical connections.

---

##  Key Features

### 1. **Smart Data Storage**
- **Neo4j Graph Database**: Stores travel locations and their relationships (e.g., "Hanoi connects to Ha Long Bay", "Da Nang is near Hoi An")
- **Pinecone Vector Database**: Enables fast semantic search by understanding the *meaning* of your queries

### 2. **Intelligent Chat Interface**
- Combines the best of both worlds: semantic similarity (Pinecone) + relationship context (Neo4j)
- Uses OpenAI to generate natural, helpful responses
- Automatically falls back to local embeddings if API quotas are reached

### 3. **Beautiful Network Visualization**
- Generates interactive HTML graphs showing how destinations connect
- Regional clustering (Northern, Central, Southern Vietnam)
- Hover over locations to see detailed information
- Larger nodes = more popular/connected destinations

---

## 📁 Project Structure

```
project/
├── config.py                      # Configuration loader (.env support)
├── load_to_neo4j.py              # Loads travel data into Neo4j
├── pinecone_upload.py            # Creates and uploads embeddings
├── hybrid_chat.py                # Main AI chat interface
├── visualize_graph.py            # Network visualization generator
├── main.py                       # Orchestration menu (run everything)
├── vietnam_travel_dataset.json   # Travel data (locations & connections)
├── .env                          # Your API keys (you create this)
└── requirements.txt              # Python dependencies
```

---

##  Setup Instructions

### Step 1: Install Python Dependencies

```bash
# Create virtual environment
python -m venv venv

# Activate it
source venv/bin/activate          # macOS/Linux
venv\Scripts\activate             # Windows

# Install packages
pip install neo4j pinecone openai python-dotenv pyvis sentence-transformers
```

### Step 2: Set Up Services

**Option A: Neo4j Desktop** (Easiest)
1. Download from [neo4j.com](https://neo4j.com/download/)
2. Create a new database
3. Start it (note the URI and password)

**Pinecone Setup:**
1. Sign up at [pinecone.io](https://www.pinecone.io/)
2. Create a free index named `vietnam-travel`
3. Set dimension to **3072** (for OpenAI embeddings) or **384** (for local embeddings)

### Step 3: Configure Environment

Create a `.env` file in your project root:

```env
# OpenAI
OPENAI_API_KEY=sk-your-openai-key-here

# Pinecone
PINECONE_API_KEY=your-pinecone-api-key
PINECONE_INDEX_NAME=Your pinecode Index name .(trip-bot in our project)

# Neo4j
NEO4J_URI= Our Connection URI from the the desktop app (neo4j://127.0.0.1:7687 is the URI in this project)
NEO4J_USER=neo4j
NEO4J_PASSWORD=yourpassword

# Optional: Customize models
BATCH_SIZE=100
EMBEDDING_MODEL=text-embedding-3-large
CHAT_MODEL=gpt-4o-mini
```

---

##  How to Run

### Easy Way: Interactive Menu

```bash
python main.py
```

You'll see a menu like this:

```
🌏 Hybrid AI Travel Assistant - Main Menu

Choose an option:
  [1] Full Setup (Load → Upload → Visualize → Demo)
  [2] Load Neo4j Only
  [3] Upload Pinecone Only
  [4] Generate Visualization Only
  [5] Run Demo Queries
  [6] Interactive Chat Mode
  [7] Check System Status
  [0] Exit
```

**Recommended first-time flow:**
1. Choose **[7]** to check everything is working
2. Choose **[1]** for full automated setup
3. Choose **[6]** to start chatting!

### Manual Way: Step by Step

```bash
# 1. Load data into Neo4j
python load_to_neo4j.py vietnam_travel_dataset.json

# 2. Upload embeddings to Pinecone
python pinecone_upload.py vietnam_travel_dataset.json

# 3. Generate visualization
python visualize_graph.py

# 4. Start chatting
python hybrid_chat.py --interactive
```

---

#### Example Interaction

```
You: best time to visit vietnam

============================================================
🔍 Query: best time to visit vietnam
============================================================

📊 Step 1: Generating query embedding...
⚠ OpenAI quota exceeded, switching to local embeddings...
✓ Local embedder initialized (fallback mode)
🔄 Using local embeddings...
✓ Embedding generated (dim: 384)

🔎 Step 2: Searching Pinecone for relevant locations...
⚠ No results from Pinecone

🧩 Step 3: Enriching context with Neo4j relationships...
✓ Context assembled

💬 Step 4: Generating intelligent answer...

============================================================
✅ ANSWER:

The best time to visit Vietnam largely depends on the regions you plan to explore, as the country has diverse climates.

1. **North Vietnam (Hanoi, Halong Bay, Sapa)**: The optimal time is from September to November and March to May. During these months, the weather is mild and dry, perfect for trekking in Sapa or cruising in Halong Bay.

2. **Central Vietnam (Hue, Da Nang, Hoi An)**: Visit from February to April when the weather is warm and dry, ideal for enjoying the beaches and exploring the ancient towns. Avoid the rainy season from September to November.

3. **South Vietnam (Ho Chi Minh City, Mekong Delta, Phu Quoc)**: The dry season, from December to April, is best for exploring the vibrant city and the lush Mekong Delta. The rainy season (May to November) brings brief showers but can still be enjoyable.

Consider the Tet Festival (Lunar New Year, usually in January or February), which is a vibrant cultural experience, but also a time when many places may close or be crowded.

Overall, planning your trip around these months will allow you to experience Vietnam at its best!

##### Visualization

The system generates an interactive HTML graph (`neo4j_travel_viz.html`) that you can open in any browser.

**Features:**
- **Regional Clustering**: Northern, Central, and Southern Vietnam locations group together naturally
- **Smart Sizing**: Bigger nodes = more connections (travel hubs)
- **Interactive**: Hover for details, drag to rearrange, zoom to explore
- **Color-Coded**: Blue shades represent different regions

---

##  Technical Architecture

### Data Flow

```
User Query
    ↓
1. Embed Query (OpenAI or local model)
    ↓
2. Semantic Search (Pinecone) → Top 5 similar locations
    ↓
3. Graph Enrichment (Neo4j) → Related destinations & connections
    ↓
4. Context Assembly → Combine semantic + graph data
    ↓
5. AI Generation (OpenAI) → Natural language answer
    ↓
User Answer
```

### Why Hybrid?

**Semantic Search (Pinecone):** Fast, finds conceptually similar places even if exact words don't match

**Graph Relationships (Neo4j):** Adds geographical context and connections that pure semantic search might miss

**Combined:** Best of both worlds = smarter, more contextual answers

---

##  Troubleshooting

### Common Issues

**1. "Neo4j connection refused"**
- Make sure Neo4j is running (check Docker or Neo4j Desktop)
- Verify `NEO4J_URI` and credentials in `.env`

**2. "OpenAI quota exceeded"**
- System automatically switches to local embeddings (sentence-transformers)
- Or add payment method to OpenAI account

**3. "Pinecone not found"**
- Check `PINECONE_API_KEY` and `PINECONE_INDEX_NAME` in `.env`
- Verify index exists in Pinecone dashboard

**4. "Graph looks messy"**
- Try refreshing the HTML page
- The physics simulation takes a few seconds to settle
- Drag nodes manually to adjust layout

---

##  System Requirements

- **Python**: 3.8 or higher
- **RAM**: 4GB minimum (8GB recommended)
- **Disk Space**: ~500MB for dependencies
- **Internet**: Required for API calls (OpenAI, Pinecone)
- **Neo4j**: Local instance or Docker container

---

##  What You'll Learn

By running this project, you'll understand:
- How hybrid RAG (Retrieval-Augmented Generation) systems work
- Graph databases vs. vector databases
- Semantic search and embeddings
- Real-world AI system architecture
- Production-ready error handling and fallbacks

---

##  Why This Project Stands Out

✅ **Production-Ready**: Proper error handling, fallbacks, and config management  
✅ **Modular Design**: Each component works independently  
✅ **User-Friendly**: Interactive menu, clear documentation, beautiful visualizations  
✅ **Smart Architecture**: Hybrid approach combines best of graphs and vectors  
✅ **Extensible**: Easy to add new data sources or features  

---
---

##  Contributing

This is a demonstration project for a technical assessment. Future enhancements could include:
- Multi-language support
- User preference learning
- Real-time data updates
- Mobile-friendly visualization
- Advanced filtering options

---

## 📄 License

This project is submitted as part of a technical assessment.


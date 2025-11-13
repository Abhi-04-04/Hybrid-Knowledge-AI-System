import json
import time
from pinecone import Pinecone, ServerlessSpec
from openai import OpenAI
from config import PINECONE_API_KEY, PINECONE_INDEX_NAME, OPENAI_API_KEY

# Initialize Pinecone and OpenAI clients
pc = Pinecone(api_key=PINECONE_API_KEY)
openai_client = OpenAI(api_key=OPENAI_API_KEY)

BATCH_SIZE = 100
EMBEDDING_DIMENSION = 3072  # for text-embedding-3-large

def ensure_index_exists():
    """
    Create index if it doesn't exist
    """
    existing_indexes = [index.name for index in pc.list_indexes()]
    
    if PINECONE_INDEX_NAME not in existing_indexes:
        print(f"Creating index '{PINECONE_INDEX_NAME}'...")
        pc.create_index(
            name=PINECONE_INDEX_NAME,
            dimension=EMBEDDING_DIMENSION,
            metric='cosine',
            spec=ServerlessSpec(
                cloud='aws',
                region='us-east-1'
            )
        )
        # Wait for index to be ready
        while not pc.describe_index(PINECONE_INDEX_NAME).status['ready']:
            time.sleep(1)
        print(f"✓ Index '{PINECONE_INDEX_NAME}' created successfully!")
    else:
        print(f"✓ Index '{PINECONE_INDEX_NAME}' already exists.")

def embed_texts(texts):
    """
    Given a list of texts, returns their OpenAI embeddings.
    """
    response = openai_client.embeddings.create(
        model="text-embedding-3-large",
        input=texts
    )
    embeddings = [record.embedding for record in response.data]
    return embeddings

def batch_upsert(index, vectors):
    """
    Upsert a batch of vectors to Pinecone
    """
    for attempt in range(3):
        try:
            index.upsert(vectors=vectors)
            return True
        except Exception as e:
            print(f"Upsert attempt {attempt+1} failed: {e}")
            time.sleep(2 ** attempt)
    return False

def prepare_vectors(locations):
    """
    Prepare Pinecone vectors with required metadata from location nodes.
    Each vector ID is a sanitized location ID.
    """
    vectors = []
    texts = []
    
    for loc in locations:
        # Use semantic_text if available, otherwise description
        text = loc.get("semantic_text") or loc.get("description") or loc.get("name")
        texts.append(text)
    
    # Get embeddings for all texts at once
    embeddings = embed_texts(texts)

    for i, loc in enumerate(locations):
        vector_id = loc.get("id", loc["name"].replace(" ", "_").lower())
        vector = {
            "id": vector_id,
            "values": embeddings[i],
            "metadata": {
                "name": loc.get("name"),
                "type": loc.get("type", ""),
                "region": loc.get("region", ""),
                "description": loc.get("description", ""),
                "tags": ", ".join(loc.get("tags", [])),
                "best_time_to_visit": loc.get("best_time_to_visit", "")
            }
        }
        vectors.append(vector)
    return vectors

def upload_embeddings(dataset_path='vietnam_travel_dataset.json'):
    """
    Load dataset and upload embeddings to Pinecone
    """
    with open(dataset_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Handle both list and dict structures
    if isinstance(data, list):
        locations = data
    elif isinstance(data, dict):
        locations = data.get('locations', [])
    else:
        raise ValueError("Unexpected JSON structure in dataset")
    
    print(f"Preparing to upload {len(locations)} vectors to Pinecone...")
    
    # Ensure index exists
    ensure_index_exists()
    
    # Get index reference
    index = pc.Index(PINECONE_INDEX_NAME)
    
    # Upload in batches
    for i in range(0, len(locations), BATCH_SIZE):
        batch = locations[i:i+BATCH_SIZE]
        vectors = prepare_vectors(batch)
        success = batch_upsert(index, vectors)
        if success:
            print(f"✓ Upserted batch {i//BATCH_SIZE + 1} with {len(batch)} vectors.")
        else:
            print(f"✗ Failed to upsert batch {i//BATCH_SIZE + 1}.")
    
    # Check final stats
    stats = index.describe_index_stats()
    print(f"\n✓ Upload complete! Total vectors in index: {stats.total_vector_count}")

if __name__ == "__main__":
    import sys
    file_path = sys.argv[1] if len(sys.argv) > 1 else 'vietnam_travel_dataset.json'
    upload_embeddings(file_path)

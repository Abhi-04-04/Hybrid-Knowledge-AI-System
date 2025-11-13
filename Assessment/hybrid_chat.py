# hybrid_chat.py - Hybrid RAG System with Pinecone + Neo4j + OpenAI

from openai import OpenAI
from pinecone import Pinecone
from neo4j import GraphDatabase
from config import (
    PINECONE_API_KEY, PINECONE_INDEX_NAME,
    OPENAI_API_KEY, NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD,
    CHAT_MODEL
)
import sys

# Initialize clients
try:
    pc = Pinecone(api_key=PINECONE_API_KEY)
    pinecone_index = pc.Index(PINECONE_INDEX_NAME)
    print("✓ Pinecone connected")
except Exception as e:
    print(f"✗ Pinecone connection failed: {e}")
    pinecone_index = None

try:
    openai_client = OpenAI(api_key=OPENAI_API_KEY)
    print("✓ OpenAI connected")
except Exception as e:
    print(f"✗ OpenAI connection failed: {e}")
    openai_client = None

# Fallback embedder for when OpenAI quota is exceeded
USE_LOCAL_EMBEDDINGS = False
local_embedder = None

def init_local_embedder():
    """Initialize local sentence transformer as fallback"""
    global local_embedder, USE_LOCAL_EMBEDDINGS
    try:
        from sentence_transformers import SentenceTransformer
        local_embedder = SentenceTransformer("all-MiniLM-L6-v2")
        USE_LOCAL_EMBEDDINGS = True
        print("✓ Local embedder initialized (fallback mode)")
    except Exception as e:
        print(f"✗ Could not initialize local embedder: {e}")
        print("  Install with: pip install sentence-transformers")

class HybridChat:
    def __init__(self):
        self.neo4j_driver = GraphDatabase.driver(
            NEO4J_URI, 
            auth=(NEO4J_USER, NEO4J_PASSWORD)
        )
        print("✓ Neo4j connected")

    def close(self):
        self.neo4j_driver.close()

    def embed_query(self, query):
        """
        Generate embedding for user query with fallback support
        """
        # Try OpenAI first
        if openai_client and not USE_LOCAL_EMBEDDINGS:
            try:
                response = openai_client.embeddings.create(
                    model="text-embedding-3-large",
                    input=[query]
                )
                return response.data[0].embedding
            except Exception as e:
                if "quota" in str(e).lower() or "rate_limit" in str(e).lower():
                    print("⚠ OpenAI quota exceeded, switching to local embeddings...")
                    init_local_embedder()
                else:
                    raise e
        
        # Use local embedder as fallback
        if USE_LOCAL_EMBEDDINGS and local_embedder:
            print("🔄 Using local embeddings...")
            embedding = local_embedder.encode([query])[0]
            return embedding.tolist()
        
        raise Exception("No embedding method available")

    def query_pinecone(self, embedding, top_k=5):
        """
        Query Pinecone for semantically similar locations
        """
        if not pinecone_index:
            print("⚠ Pinecone not available, skipping vector search")
            return []
        
        try:
            results = pinecone_index.query(
                vector=embedding,
                top_k=top_k,
                include_metadata=True
            )
            return results.matches
        except Exception as e:
            print(f"⚠ Pinecone query failed: {e}")
            return []

    def query_neo4j_context(self, location_names, max_relations=5):
        """
        Enrich context by fetching related locations from Neo4j graph
        """
        if not location_names:
            return []
        
        with self.neo4j_driver.session() as session:
            context = []
            for name in location_names:
                try:
                    result = session.execute_read(
                        self._fetch_related_locations,
                        name,
                        max_relations
                    )
                    context.extend(result)
                except Exception as e:
                    print(f"⚠ Neo4j query failed for {name}: {e}")
            return context

    @staticmethod
    def _fetch_related_locations(tx, location_name, max_relations):
        """
        Cypher query to fetch related locations
        """
        query = """
        MATCH (l:Location {name: $name})-[r:RELATED]->(related:Location)
        RETURN related.name AS neighbor, 
               related.description AS description,
               related.region AS region,
               r.type AS relation_type
        LIMIT $max_relations
        """
        result = tx.run(query, name=location_name, max_relations=max_relations)
        relations = []
        for record in result:
            relations.append({
                'neighbor': record['neighbor'],
                'description': record['description'],
                'region': record['region'],
                'relation_type': record['relation_type']
            })
        return relations

    def generate_context_block(self, pinecone_matches):
        """
        Combine Pinecone results with Neo4j graph context
        """
        if not pinecone_matches:
            return "No relevant travel information found."
        
        context_parts = []
        location_names = []
        
        # Add Pinecone semantic matches
        context_parts.append("=== RELEVANT LOCATIONS ===\n")
        for i, match in enumerate(pinecone_matches, 1):
            metadata = match.metadata
            name = metadata.get('name', 'Unknown')
            location_names.append(name)
            
            desc = metadata.get('description', '')
            region = metadata.get('region', '')
            loc_type = metadata.get('type', '')
            score = match.score
            
            context_parts.append(
                f"{i}. {name} ({region})\n"
                f"   Type: {loc_type}\n"
                f"   Relevance: {score:.2f}\n"
                f"   {desc[:200]}...\n"
            )
        
        # Add Neo4j relationship context
        neo4j_context = self.query_neo4j_context(location_names[:3])
        
        if neo4j_context:
            context_parts.append("\n=== RELATED DESTINATIONS ===\n")
            for rel in neo4j_context:
                context_parts.append(
                    f"• {rel['neighbor']} ({rel['region']}) - {rel['relation_type']}\n"
                    f"  {rel['description'][:150]}...\n"
                )
        
        return "\n".join(context_parts)

    def ask_chat(self, query, context):
        """
        Generate intelligent answer using OpenAI chat with enriched context
        """
        if not openai_client:
            return "⚠ OpenAI not available. Please check your API key and quota."
        
        system_prompt = """You are an expert travel assistant for Vietnam. 
        Using the provided context about locations and their relationships, 
        give helpful, accurate, and engaging travel recommendations.
        
        Focus on:
        - Practical travel advice
        - Cultural highlights
        - Best times to visit
        - Connections between destinations
        
        Keep responses concise but informative."""
        
        user_prompt = f"""Context about Vietnam travel destinations:

{context}

User Question: {query}

Provide a helpful and engaging answer based on the context above."""

        try:
            response = openai_client.chat.completions.create(
                model=CHAT_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
                max_tokens=500
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"⚠ Error generating response: {e}"

    def hybrid_query(self, query):
        """
        Main hybrid RAG pipeline:
        1. Embed query
        2. Retrieve from Pinecone (semantic search)
        3. Enrich with Neo4j (graph relationships)
        4. Generate answer with OpenAI
        """
        print(f"\n{'='*60}")
        print(f"🔍 Query: {query}")
        print(f"{'='*60}\n")
        
        # Step 1: Generate embedding
        print("📊 Step 1: Generating query embedding...")
        try:
            embedding = self.embed_query(query)
            print(f"✓ Embedding generated (dim: {len(embedding)})")
        except Exception as e:
            return f"⚠ Failed to generate embedding: {e}"
        
        # Step 2: Semantic search in Pinecone
        print("\n🔎 Step 2: Searching Pinecone for relevant locations...")
        pinecone_results = self.query_pinecone(embedding)
        if pinecone_results:
            print(f"✓ Found {len(pinecone_results)} relevant locations")
        else:
            print("⚠ No results from Pinecone")
        
        # Step 3: Build enriched context
        print("\n🧩 Step 3: Enriching context with Neo4j relationships...")
        context_block = self.generate_context_block(pinecone_results)
        print("✓ Context assembled")
        
        # Step 4: Generate answer
        print("\n💬 Step 4: Generating intelligent answer...\n")
        answer = self.ask_chat(query, context_block)
        
        print(f"{'='*60}")
        print(f"✅ ANSWER:\n")
        print(answer)
        print(f"\n{'='*60}\n")
        
        return answer

def interactive_mode():
    """
    Interactive chat mode for testing
    """
    print("\n" + "="*60)
    print("🌏 Vietnam Travel Hybrid AI Assistant")
    print("="*60)
    print("Type 'exit' or 'quit' to end the session\n")
    
    hc = HybridChat()
    try:
        while True:
            query = input("You: ").strip()
            if query.lower() in ['exit', 'quit', 'q']:
                print("\n👋 Goodbye! Safe travels!")
                break
            if not query:
                continue
            hc.hybrid_query(query)
    finally:
        hc.close()

def main():
    """
    Demo mode with sample queries
    """
    hc = HybridChat()
    try:
        sample_queries = [
            "What are the best destinations near Hanoi?",
            "Tell me about beach destinations in Central Vietnam",
            "Which places should I visit in Southern Vietnam?"
        ]
        
        for query in sample_queries:
            hc.hybrid_query(query)
            
    finally:
        hc.close()

if __name__ == "__main__":
    # Check if interactive mode requested
    if len(sys.argv) > 1 and sys.argv[1] in ['-i', '--interactive']:
        interactive_mode()
    else:
        main()

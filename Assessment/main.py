# main.py - Complete Hybrid AI Travel Assistant Orchestration

import sys
import os
from pathlib import Path

def print_header(title):
    """Print formatted section headers"""
    print("\n" + "="*70)
    print(f"  {title}")
    print("="*70 + "\n")

def print_step(step_num, description):
    """Print step information"""
    print(f"\n{'─'*70}")
    print(f"Step {step_num}: {description}")
    print(f"{'─'*70}\n")

def check_prerequisites():
    """Check if all required files and services are available"""
    print_step(0, "Checking Prerequisites")
    
    issues = []
    
    # Check dataset file
    if not Path("vietnam_travel_dataset.json").exists():
        issues.append("❌ vietnam_travel_dataset.json not found")
    else:
        print("✓ Dataset file found")
    
    # Check .env file
    if not Path(".env").exists():
        issues.append("❌ .env file not found (API keys needed)")
    else:
        print("✓ .env file found")
    
    # Check required modules
    try:
        from load_to_neo4j import load_graph
        print("✓ load_to_neo4j module available")
    except ImportError as e:
        issues.append(f"❌ load_to_neo4j import failed: {e}")
    
    try:
        from pinecone_upload import upload_embeddings
        print("✓ pinecone_upload module available")
    except ImportError as e:
        issues.append(f"❌ pinecone_upload import failed: {e}")
    
    try:
        from visualize_graph import GraphVisualizer
        print("✓ visualize_graph module available")
    except ImportError as e:
        issues.append(f"❌ visualize_graph import failed: {e}")
    
    try:
        from hybrid_chat import HybridChat
        print("✓ hybrid_chat module available")
    except ImportError as e:
        issues.append(f"❌ hybrid_chat import failed: {e}")
    
    if issues:
        print("\n⚠️  Issues found:")
        for issue in issues:
            print(f"  {issue}")
        return False
    
    print("\n✅ All prerequisites satisfied!")
    return True

def load_neo4j_data(dataset_path="vietnam_travel_dataset.json"):
    """Load data into Neo4j"""
    print_step(1, "Loading Data into Neo4j")
    
    try:
        from load_to_neo4j import load_graph
        load_graph(dataset_path)
        print("\n✅ Neo4j data loading completed!")
        return True
    except Exception as e:
        print(f"\n❌ Neo4j loading failed: {e}")
        print("\n💡 Troubleshooting:")
        print("  - Make sure Neo4j is running (Docker or Desktop)")
        print("  - Check NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD in .env")
        return False

def upload_to_pinecone(dataset_path="vietnam_travel_dataset.json"):
    """Upload embeddings to Pinecone"""
    print_step(2, "Uploading Embeddings to Pinecone")
    
    try:
        from pinecone_upload import upload_embeddings
        upload_embeddings(dataset_path)
        print("\n✅ Pinecone upload completed!")
        return True
    except Exception as e:
        print(f"\n❌ Pinecone upload failed: {e}")
        print("\n💡 Troubleshooting:")
        print("  - Check PINECONE_API_KEY and PINECONE_INDEX_NAME in .env")
        print("  - Verify OpenAI API key and quota (OPENAI_API_KEY)")
        print("  - Consider using local embeddings fallback")
        return False

def visualize_network():
    """Generate graph visualization"""
    print_step(3, "Generating Network Visualization")
    
    try:
        from visualize_graph import GraphVisualizer
        visualizer = GraphVisualizer()
        try:
            visualizer.visualize()
            print("\n✅ Visualization completed!")
            return True
        finally:
            visualizer.close()
    except Exception as e:
        print(f"\n❌ Visualization failed: {e}")
        print("\n💡 This step is optional - system can work without it")
        return False

def run_demo_queries():
    """Run sample queries to test the system"""
    print_step(4, "Testing Hybrid Chat System")
    
    try:
        from hybrid_chat import HybridChat
        
        sample_queries = [
            "What are the best destinations near Hanoi?",
            "Tell me about beach destinations in Vietnam",
            "Which places should I visit for cultural experiences?"
        ]
        
        hc = HybridChat()
        try:
            for i, query in enumerate(sample_queries, 1):
                print(f"\n{'─'*70}")
                print(f"Demo Query {i}/{len(sample_queries)}")
                print(f"{'─'*70}")
                hc.hybrid_query(query)
                
                if i < len(sample_queries):
                    input("\n Press Enter to continue to next query...")
            
            print("\n✅ Demo queries completed!")
            return True
        finally:
            hc.close()
            
    except Exception as e:
        print(f"\n❌ Hybrid chat failed: {e}")
        print("\n💡 Troubleshooting:")
        print("  - Ensure both Neo4j and Pinecone are working")
        print("  - Check OpenAI API key and quota")
        return False

def interactive_chat():
    """Start interactive chat mode"""
    print_step(5, "Interactive Chat Mode")
    
    try:
        from hybrid_chat import interactive_mode
        interactive_mode()
    except Exception as e:
        print(f"\n❌ Interactive mode failed: {e}")
        return False

def print_menu():
    """Display main menu"""
    print("\n" + "="*70)
    print("  🌏 Hybrid AI Travel Assistant - Main Menu")
    print("="*70)
    print("\nChoose an option:")
    print("  [1] Full Setup (Load → Upload → Visualize → Demo)")
    print("  [2] Load Neo4j Only")
    print("  [3] Upload Pinecone Only")
    print("  [4] Generate Visualization Only")
    print("  [5] Run Demo Queries")
    print("  [6] Interactive Chat Mode")
    print("  [7] Check System Status")
    print("  [0] Exit")
    print("\n" + "="*70)

def full_setup():
    """Run complete setup pipeline"""
    print_header("🚀 Full System Setup")
    
    dataset = "vietnam_travel_dataset.json"
    
    # Step 1: Load Neo4j
    neo4j_ok = load_neo4j_data(dataset)
    if not neo4j_ok:
        print("\n⚠️  Neo4j loading failed. Continue anyway? (y/n): ", end="")
        if input().lower() != 'y':
            return
    
    # Step 2: Upload Pinecone
    pinecone_ok = upload_to_pinecone(dataset)
    if not pinecone_ok:
        print("\n⚠️  Pinecone upload failed. Continue anyway? (y/n): ", end="")
        if input().lower() != 'y':
            return
    
    # Step 3: Visualize
    visualize_network()
    
    # Step 4: Demo
    print("\n" + "="*70)
    print("Setup complete! Run demo queries? (y/n): ", end="")
    if input().lower() == 'y':
        run_demo_queries()
    
    print("\n" + "="*70)
    print("✅ Full setup completed!")
    print("="*70)

def main():
    """Main orchestration function"""
    os.system('cls' if os.name == 'nt' else 'clear')
    
    print_header("🌏 Vietnam Travel Hybrid AI Assistant")
    print("Welcome! This system combines Neo4j, Pinecone, and OpenAI")
    print("to create an intelligent travel recommendation assistant.\n")
    
    # Check prerequisites first
    if not check_prerequisites():
        print("\n⚠️  Please fix the issues above before continuing.")
        sys.exit(1)
    
    # Interactive menu loop
    while True:
        print_menu()
        choice = input("Enter your choice: ").strip()
        
        if choice == '1':
            full_setup()
        elif choice == '2':
            load_neo4j_data()
        elif choice == '3':
            upload_to_pinecone()
        elif choice == '4':
            visualize_network()
        elif choice == '5':
            run_demo_queries()
        elif choice == '6':
            interactive_chat()
        elif choice == '7':
            check_prerequisites()
        elif choice == '0':
            print("\n👋 Goodbye! Safe travels!")
            break
        else:
            print("❌ Invalid choice. Please try again.")
        
        if choice in ['1', '2', '3', '4', '5', '6', '7']:
            input("\nPress Enter to return to menu...")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Interrupted by user. Goodbye!")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

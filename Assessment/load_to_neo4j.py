import json
from neo4j import GraphDatabase
from config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD

class Neo4jLoader:
    def __init__(self, uri=NEO4J_URI, user=NEO4J_USER, password=NEO4J_PASSWORD):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self.driver.close()

    def load_data(self, dataset_path):
        with open(dataset_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Check if data is a list (array of locations) or dict with 'locations' key
        if isinstance(data, list):
            locations = data
        elif isinstance(data, dict):
            locations = data.get('locations', [])
        else:
            raise ValueError("Unexpected JSON structure in dataset")

        with self.driver.session() as session:
            # Create location nodes
            for loc in locations:
                session.execute_write(self._create_location_node, loc)
            print(f"✓ Loaded {len(locations)} location nodes.")

            # Create relationships from connections
            for loc in locations:
                connections = loc.get('connections', [])
                for conn in connections:
                    session.execute_write(
                        self._create_relationship, 
                        loc.get('name'), 
                        conn.get('target'), 
                        conn.get('relation', 'CONNECTED_TO')
                    )
            print(f"✓ Loaded relationships for {len(locations)} locations.")

    @staticmethod
    def _create_location_node(tx, location):
        query = """
        MERGE (l:Location {id: $id})
        SET l.name = $name,
            l.type = $type,
            l.description = $description,
            l.region = $region,
            l.best_time_to_visit = $best_time,
            l.tags = $tags,
            l.semantic_text = $semantic_text
        """
        tx.run(query,
               id=location.get('id'),
               name=location.get('name'),
               type=location.get('type', ''),
               description=location.get('description', ''),
               region=location.get('region', ''),
               best_time=location.get('best_time_to_visit', ''),
               tags=location.get('tags', []),
               semantic_text=location.get('semantic_text', ''))

    @staticmethod
    def _create_relationship(tx, from_name, to_target_id, relation_type):
        # Match by ID (target uses id field from connections)
        query = """
        MATCH (a:Location {name: $from_name})
        MATCH (b:Location {id: $to_id})
        MERGE (a)-[r:RELATED {type: $relation_type}]->(b)
        """
        tx.run(query,
               from_name=from_name,
               to_id=to_target_id,
               relation_type=relation_type)

def load_graph(dataset_path='vietnam_travel_dataset.json'):
    loader = Neo4jLoader()
    try:
        loader.load_data(dataset_path)
        print("✓ Neo4j loading completed successfully!")
    except Exception as e:
        print(f"✗ Error loading to Neo4j: {e}")
        import traceback
        traceback.print_exc()
    finally:
        loader.close()

if __name__ == "__main__":
    import sys
    dataset_file = sys.argv[1] if len(sys.argv) > 1 else 'vietnam_travel_dataset.json'
    load_graph(dataset_file)

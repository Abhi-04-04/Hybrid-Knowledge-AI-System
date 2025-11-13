# visualize_graph.py - Enhanced Regional Clustered Visualization

from neo4j import GraphDatabase
from pyvis.network import Network
from collections import Counter, defaultdict
from config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD

NEO_BATCH = 500

class GraphVisualizer:
    def __init__(self, uri=NEO4J_URI, user=NEO4J_USER, password=NEO4J_PASSWORD):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self):
        self.driver.close()

    @staticmethod
    def fetch_subgraph(tx, limit=500):
        """Fetch Location nodes and their RELATED relationships"""
        q = (
            "MATCH (a:Location)-[r:RELATED]->(b:Location) "
            "RETURN a.id AS a_id, a.name AS a_name, a.region AS a_region, "
            "a.type AS a_type, a.description AS a_desc, "
            "b.id AS b_id, b.name AS b_name, b.region AS b_region, "
            "b.type AS b_type, b.description AS b_desc, "
            "r.type AS rel_type "
            "LIMIT $limit"
        )
        return list(tx.run(q, limit=limit))

    def build_pyvis(self, rows, output_html="neo4j_travel_viz.html"):
        """Build clustered regional visualization matching the target style"""
        
        # Initialize network with hierarchical layout
        net = Network(
            height="900px", 
            width="100%", 
            directed=True,
            bgcolor="#f8f9fa",
            font_color="#2c3e50"
        )
        
        # Advanced physics configuration for regional clustering
        net.set_options("""
        {
          "physics": {
            "enabled": true,
            "solver": "forceAtlas2Based",
            "forceAtlas2Based": {
              "gravitationalConstant": -50,
              "centralGravity": 0.01,
              "springLength": 200,
              "springConstant": 0.08,
              "damping": 0.4,
              "avoidOverlap": 0.5
            },
            "maxVelocity": 50,
            "minVelocity": 0.1,
            "stabilization": {
              "enabled": true,
              "iterations": 1000,
              "updateInterval": 25
            }
          },
          "nodes": {
            "font": {
              "size": 14,
              "face": "Arial",
              "color": "#2c3e50"
            },
            "borderWidth": 2,
            "borderWidthSelected": 3,
            "shadow": {
              "enabled": true,
              "color": "rgba(0,0,0,0.1)",
              "size": 10,
              "x": 2,
              "y": 2
            }
          },
          "edges": {
            "color": {
              "color": "#d0d3d4",
              "highlight": "#3498db"
            },
            "width": 1.5,
            "smooth": {
              "enabled": true,
              "type": "continuous",
              "roundness": 0.5
            },
            "arrows": {
              "to": {
                "enabled": true,
                "scaleFactor": 0.5
              }
            }
          },
          "interaction": {
            "hover": true,
            "tooltipDelay": 200,
            "zoomView": true,
            "dragView": true
          }
        }
        """)
        
        # Count connections and group by region
        node_counter = Counter()
        region_groups = defaultdict(set)
        node_data = {}
        
        for rec in rows:
            node_counter[rec["a_id"]] += 1
            node_counter[rec["b_id"]] += 1
            region_groups[rec["a_region"]].add(rec["a_id"])
            region_groups[rec["b_region"]].add(rec["b_id"])
            
            # Store node data
            if rec["a_id"] not in node_data:
                node_data[rec["a_id"]] = {
                    'name': rec["a_name"],
                    'region': rec["a_region"],
                    'type': rec["a_type"],
                    'desc': rec["a_desc"]
                }
            if rec["b_id"] not in node_data:
                node_data[rec["b_id"]] = {
                    'name': rec["b_name"],
                    'region': rec["b_region"],
                    'type': rec["b_type"],
                    'desc': rec["b_desc"]
                }
        
        # Enhanced color scheme matching the target
        region_colors = {
            "Northern Vietnam": "#5DADE2",   # Light blue
            "North Vietnam": "#5DADE2",
            "North": "#5DADE2",
            "Central Vietnam": "#85C1E9",    # Medium blue
            "Central": "#85C1E9",
            "Southern Vietnam": "#AED6F1",   # Pale blue
            "South Vietnam": "#AED6F1",
            "South": "#AED6F1",
            "Unknown": "#BDC3C7"             # Gray
        }
        
        def get_region_color(region):
            """Match region to color"""
            if not region:
                return region_colors["Unknown"]
            for key in region_colors:
                if key.lower() in region.lower():
                    return region_colors[key]
            return region_colors["Unknown"]
        
        # Position hints for regional clustering (optional initial placement)
        region_positions = {
            "Northern Vietnam": (-400, -200),
            "North Vietnam": (-400, -200),
            "North": (-400, -200),
            "Central Vietnam": (0, 0),
            "Central": (0, 0),
            "Southern Vietnam": (400, 200),
            "South Vietnam": (400, 200),
            "South": (400, 200),
        }
        
        # Add nodes with clustering hints
        added_nodes = set()
        
        for node_id, data in node_data.items():
            if node_id in added_nodes:
                continue
                
            name = data['name'] or node_id
            region = data['region'] or "Unknown"
            node_type = data['type'] or "Location"
            desc = data['desc'] or "No description available"
            
            # Size based on connections (hub detection)
            connections = node_counter[node_id]
            size = 25 + (connections * 2)
            
            # Initial position hint for clustering
            x, y = region_positions.get(region, (0, 0))
            
            # Add node with regional styling
            net.add_node(
                node_id,
                label=name,
                title=f"""<div style='font-family: Arial; padding: 10px;'>
                    <b style='font-size: 16px;'>{name}</b><br/>
                    <span style='color: #7f8c8d;'>Type: {node_type}</span><br/>
                    <span style='color: #7f8c8d;'>Region: {region}</span><br/>
                    <span style='color: #7f8c8d;'>Connections: {connections}</span><br/><br/>
                    <p style='font-size: 12px; max-width: 300px;'>{desc[:200]}...</p>
                </div>""",
                color=get_region_color(region),
                size=size,
                x=x + (hash(node_id) % 100),  # Add some randomness within region
                y=y + (hash(node_id) % 100),
                shape="dot",
                physics=True
            )
            added_nodes.add(node_id)
        
        # Add edges
        for rec in rows:
            rel_type = rec["rel_type"] or "RELATED"
            net.add_edge(
                rec["a_id"],
                rec["b_id"],
                title=f"<b>{rel_type}</b>",
                label="",  # Hide labels for cleaner look
                color="#d0d3d4",
                width=1.5
            )
        
        # Generate visualization
        net.show(output_html)
        
        # Print summary
        print(f"\n{'='*70}")
        print(f"✅ Clustered Regional Visualization Created!")
        print(f"{'='*70}")
        print(f"📊 Statistics:")
        print(f"  • Total Nodes: {len(added_nodes)}")
        print(f"  • Total Relationships: {len(rows)}")
        print(f"  • Regional Clusters: {len(region_groups)}")
        print(f"\n🎨 Regional Distribution:")
        for region, nodes in sorted(region_groups.items(), key=lambda x: len(x[1]), reverse=True):
            print(f"  • {region}: {len(nodes)} locations")
        print(f"\n💡 Tips:")
        print(f"  • Drag nodes to adjust cluster positions")
        print(f"  • Hover over nodes for detailed information")
        print(f"  • Zoom and pan to explore different regions")
        print(f"  • Larger nodes = more connections (travel hubs)")
        print(f"{'='*70}\n")

    def visualize(self, limit=NEO_BATCH, output_html="neo4j_travel_viz.html"):
        """Main visualization function"""
        try:
            print("🔍 Fetching data from Neo4j...")
            with self.driver.session() as session:
                rows = session.execute_read(self.fetch_subgraph, limit=limit)
                
                if not rows:
                    print("⚠ No relationships found in Neo4j.")
                    print("Make sure you've loaded data using: python load_to_neo4j.py")
                    return
                
                print(f"✓ Fetched {len(rows)} relationships")
                print("🎨 Building regional clusters...\n")
                self.build_pyvis(rows, output_html)
                
        except Exception as e:
            print(f"✗ Error: {e}")
            import traceback
            traceback.print_exc()

def main():
    print("\n" + "="*70)
    print("🗺️  Vietnam Travel Network - Regional Clustered Visualization")
    print("="*70 + "\n")
    
    visualizer = GraphVisualizer()
    try:
        visualizer.visualize(limit=NEO_BATCH)
    finally:
        visualizer.close()

if __name__ == "__main__":
    main()

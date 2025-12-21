
import os
import pandas as pd
import osmnx as ox
import networkx as nx
import numpy as np
import folium
import matplotlib.cm as cm
import matplotlib.colors as colors
import matplotlib

def generate_safety_map():
    print("Loading data...")
    train_csv = '/Users/alaqmar/Documents/Roadworks/dataset/obj_train_data_dataset.csv'
    test_csv = '/Users/alaqmar/Documents/Roadworks/dataset/obj_test_data_dataset.csv'
    
    # Read data
    try:
        train_df = pd.read_csv(train_csv)
        test_df = pd.read_csv(test_csv)
    except Exception as e:
        print(f"Error reading CSV files: {e}")
        return

    # Normalization: 1 / (1 + danger)
    # 0 Danger -> 1.0 Safe
    def calculate_safety(danger):
        try:
            d = float(danger)
            return 1.0 / (1.0 + d)
        except:
            return 0.5 

    train_df['safety_score'] = train_df['danger_score'].apply(calculate_safety)
    
    all_points = pd.concat([train_df[['latitude', 'longitude']], test_df[['latitude', 'longitude']]])
    all_points = all_points.dropna()
    
    if len(all_points) == 0:
        return

    # --- GRAPH CONSTRUCTION ---
    
    # Strategy: Graph from point with tight radius
    center_lat = all_points['latitude'].mean()
    center_lon = all_points['longitude'].mean()
    
    min_lat, max_lat = all_points['latitude'].min(), all_points['latitude'].max()
    min_lon, max_lon = all_points['longitude'].min(), all_points['longitude'].max()
    
    # Calculate radius needed to cover the bounding box of data
    d_lat = (max_lat - min_lat) / 2 * 111000
    d_lon = (max_lon - min_lon) / 2 * 111000 * np.cos(np.deg2rad(center_lat))
    radius = max(d_lat, d_lon) * 1.2 # 20% buffer
    if radius < 500: radius = 500
    
    print(f"Downloading graph from point ({center_lat:.4f}, {center_lon:.4f}) radius={radius:.0f}m")
    try:
        # network_type='drive_service' includes service roads
        G = ox.graph_from_point((center_lat, center_lon), dist=radius, network_type='drive_service')
    except Exception as e:
        print(f"Error downloading graph: {e}")
        return

    print(f"Graph loaded. Nodes: {len(G.nodes)}, Edges: {len(G.edges)}")
    
    # Mapping Train Data (with scores) to edges
    print("Mapping images to road segments...")
    train_df = train_df.dropna(subset=['latitude', 'longitude', 'safety_score'])
    
    nearest_edges = ox.nearest_edges(G, train_df['longitude'], train_df['latitude'])
    
    train_df['nearest_u'] = [e[0] for e in nearest_edges]
    train_df['nearest_v'] = [e[1] for e in nearest_edges]
    train_df['nearest_key'] = [e[2] for e in nearest_edges]

    # Calculate IS_SAFE per image using the classification field
    train_df['is_image_safe'] = train_df['road_condition_classification'] == 'safe'
    
    # Calculate edge scores
    # Aggregation:
    # - safety_score: mean
    # - is_image_safe: min (True if ALL are True, False if ANY is False)
    # - image_file: list of filenames
    edge_scores = train_df.groupby(['nearest_u', 'nearest_v', 'nearest_key']).agg({
        'safety_score': 'mean', 
        'safety_score': ['mean', 'count'],
        'is_image_safe': 'min',
        'image_file': list
    }).reset_index()
    
    # Flatten MultiIndex columns
    edge_scores.columns = ['nearest_u', 'nearest_v', 'nearest_key', 'safety_score', 'image_count', 'is_safe_agg', 'image_files']
    
    print("Integrating scores...")
    
    # Initialize all edges with Default:
    # - Safety Score = 1.0 (Safe)
    # - IS_SAFE = True (Default for unknown/connector edges)
    nx.set_edge_attributes(G, 1.0, 'safety_score') 
    nx.set_edge_attributes(G, 0, 'image_count')
    nx.set_edge_attributes(G, False, 'has_images')
    nx.set_edge_attributes(G, True, 'is_safe')
    nx.set_edge_attributes(G, [], 'image_files')

    # Identify Terminal Nodes & Edges
    terminal_nodes = set()
    mapped_edges_keys = set()
    
    # Update with observed data
    count_updated = 0
    for _, row in edge_scores.iterrows():
        u, v, k = row['nearest_u'], row['nearest_v'], row['nearest_key']
        if G.has_edge(u, v, k):
            G[u][v][k]['safety_score'] = float(row['safety_score'])
            G[u][v][k]['image_count'] = int(row['image_count'])
            G[u][v][k]['has_images'] = True
            G[u][v][k]['is_safe'] = bool(row['is_safe_agg']) # True only if ALL images were safe
            G[u][v][k]['image_files'] = row['image_files']
            count_updated += 1
            terminal_nodes.add(u)
            terminal_nodes.add(v)
            mapped_edges_keys.add((u, v, k))
            
    print(f"Updated {count_updated} edges with image data. Finding minimal connection set...")

    if not terminal_nodes:
        print("No terminal nodes found (no images mapped). Keeping empty graph.")
        G.remove_edges_from(list(G.edges()))
    else:
        # Minimal Connectivity Strategy: Rooted Paths
        # Pick a root (arbitrary terminal, e.g., first one)
        root = list(terminal_nodes)[0]
        print(f"Selected Connectivity Root Node: {root}")
        
        edges_to_keep = set(mapped_edges_keys)
        
        # 1. Paths FROM Root TO all other terminals
        try:
            paths_from_root = nx.shortest_path(G, source=root, weight='length')
        except Exception as e:
            print(f"Path calc error: {e}")
            paths_from_root = {}

        for term in terminal_nodes:
            if term in paths_from_root:
                path = paths_from_root[term]
                # Add edges in this path
                for i in range(len(path) - 1):
                    u_p, v_p = path[i], path[i+1]
                    # Find key with min length (best edge)
                    if G.has_edge(u_p, v_p):
                        k_p = min(G[u_p][v_p], key=lambda x: G[u_p][v_p][x].get('length', 9999))
                        edges_to_keep.add((u_p, v_p, k_p))
        
        # 2. Paths FROM all other terminals TO Root
        # Efficiently done by reversing graph
        G_rev = G.reverse() 
        try:
            paths_to_root = nx.shortest_path(G_rev, source=root, weight='length')
        except Exception as e:
            print(f"Rev Path calc error: {e}")
            paths_to_root = {}
            
        for term in terminal_nodes:
            if term in paths_to_root:
                rev_path = paths_to_root[term]
                # Traverse rev_path: u->v in rev means v->u in G
                for i in range(len(rev_path) - 1):
                    u_rev, v_rev = rev_path[i], rev_path[i+1]
                    real_u, real_v = v_rev, u_rev
                    
                    if G.has_edge(real_u, real_v):
                        k_p = min(G[real_u][real_v], key=lambda x: G[real_u][real_v][x].get('length', 9999))
                        edges_to_keep.add((real_u, real_v, k_p))

        # Prune G to only these edges
        all_edges = list(G.edges(keys=True))
        to_remove = [e for e in all_edges if e not in edges_to_keep]
        
        print(f"Removing {len(to_remove)} edges that aren't needed for minimal connectivity...")
        G.remove_edges_from(to_remove)
        
        # Clean nodes
        G.remove_nodes_from(list(nx.isolates(G)))
        
    print(f"Minimal Graph. Nodes: {len(G.nodes)}, Edges: {len(G.edges)}")
    
    # --- OUTPUT TXT: Graph Data ---
    # --- OUTPUT TXT: Graph Data ---
    # Ensure output is in component2/output
    base_dir = os.path.dirname(os.path.abspath(__file__))
    output_dir = os.path.join(base_dir, 'output')
    
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    txt_output = os.path.join(output_dir, 'graph_data.txt')
    with open(txt_output, 'w') as f:
        f.write("NODE1\tNODE2\tSAFETY_SCORE\tIS_SAFE\tDISTANCE\n")
        cnt = 0
        for u, v, k, d in G.edges(keys=True, data=True):
            score = d.get('safety_score', 1.0)
            is_safe = d.get('is_safe', True)
            dist_val = d.get('length', 0)
            f.write(f"{u}\t{v}\t{score:.4f}\t{is_safe}\t{dist_val:.2f}\n")
            cnt += 1
    print(f"Graph data saved to {txt_output} ({cnt} edges)")

    # --- OUTPUT TXT: Edge Images Map ---
    img_output = os.path.join(output_dir, 'edge_images.txt')
    with open(img_output, 'w') as f:
        f.write("NODE1\tNODE2\tIMAGE_FILES\n")
        cnt_img = 0
        for u, v, k, d in G.edges(keys=True, data=True):
            images = d.get('image_files', [])
            if images and isinstance(images, list) and len(images) > 0:
                img_str = ",".join(str(x) for x in images)
                f.write(f"{u}\t{v}\t{img_str}\n")
                cnt_img += 1
    print(f"Edge-Image map saved to {img_output} ({cnt_img} edges with images)")

    # --- VISUALIZATION ---
    print("Generating interactive map...")

    try:
        cmap = matplotlib.colormaps['RdYlGn']
    except:
        cmap = cm.get_cmap('RdYlGn')
        
    norm = colors.Normalize(vmin=0, vmax=1)

    def get_color(score):
        rgba = cmap(norm(score))
        return colors.to_hex(rgba)

    m = folium.Map(location=[center_lat, center_lon], zoom_start=14, tiles='cartodbpositron')

    # Add edges to map
    for u, v, k, d in G.edges(keys=True, data=True):
        if 'geometry' in d:
            coords = [(lat, lon) for lon, lat in d['geometry'].coords]
        else:
            y1, x1 = G.nodes[u]['y'], G.nodes[u]['x']
            y2, x2 = G.nodes[v]['y'], G.nodes[v]['x']
            coords = [(y1, x1), (y2, x2)]
        
        score = float(d.get('safety_score', 0))
        color = get_color(score)
        
        folium.PolyLine(
            locations=coords,
            color=color,
            weight=4,
            opacity=0.8,
            popup=f"Safety: {score:.2f} (Length: {d.get('length',0):.0f}m)",
            tooltip=f"Safety: {score:.2f}"
        ).add_to(m)
    
    # output_map = 'graph_safety_map.html'
    output_map = os.path.join(output_dir, 'safety_map.html') # Unified name
    m.save(output_map)
    print(f"Interactive graph map saved to {output_map}")

if __name__ == "__main__":
    generate_safety_map()

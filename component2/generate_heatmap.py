
import pandas as pd
import folium
from folium.plugins import HeatMap
import matplotlib.cm as cm
import matplotlib.colors as colors

def generate_coverage_map():
    # File paths
    train_csv = '/Users/alaqmar/Documents/Roadworks/dataset/obj_train_data_dataset.csv'
    test_csv = '/Users/alaqmar/Documents/Roadworks/dataset/obj_test_data_dataset.csv'
    
    # Read data
    try:
        train_df = pd.read_csv(train_csv)
        test_df = pd.read_csv(test_csv)
    except Exception as e:
        print(f"Error reading CSV files: {e}")
        return

    # Normalization
    def calculate_safety(danger):
        try:
            d = float(danger)
            return 1.0 / (1.0 + d)
        except:
            return 0.5 

    train_df = train_df.dropna(subset=['latitude', 'longitude'])
    train_df['safety_score'] = train_df['danger_score'].apply(calculate_safety)
    
    test_df = test_df.dropna(subset=['latitude', 'longitude'])
    if 'danger_score' in test_df.columns:
        test_df['safety_score'] = test_df['danger_score'].apply(calculate_safety)
    else:
        test_df['safety_score'] = 0.5 

    # Combine
    all_df = pd.concat([train_df[['latitude', 'longitude', 'safety_score']], 
                        test_df[['latitude', 'longitude', 'safety_score']]])
    
    if len(all_df) == 0:
        print("No valid data.")
        return

    # Center map
    center_lat = all_df['latitude'].mean()
    center_lon = all_df['longitude'].mean()
    m = folium.Map(location=[center_lat, center_lon], zoom_start=14, tiles='cartodbpositron')

    # HeatMap Layer
    # Weight = 1.0 implies presence. 
    HeatMap(all_df[['latitude', 'longitude']].values.tolist(), name='Coverage Density', radius=10, show=True).add_to(m)

    # Colored Markers Layer
    fg_scores = folium.FeatureGroup(name='Safety Scores (Green=Safe, Red=Danger)')
    
    cmap = cm.get_cmap('RdYlGn') 
    
    for idx, row in all_df.iterrows():
        score = row['safety_score']
        color = colors.to_hex(cmap(score))
        
        folium.CircleMarker(
            location=[row['latitude'], row['longitude']],
            radius=4,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.7,
            popup=f"Safety Score: {score:.3f}",
            weight=1
        ).add_to(fg_scores)
    
    fg_scores.add_to(m)
    folium.LayerControl().add_to(m)

    output_file = 'output/coverage_map.html'
    m.save(output_file)
    print(f"Coverage Heatmap saved to {output_file}")

if __name__ == "__main__":
    generate_coverage_map()

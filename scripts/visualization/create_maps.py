"""
Map Generation Utilities
Create interactive and static maps for stages and sections
"""

import folium
from folium import plugins
import gpxpy
import gpxpy.gpx
from pathlib import Path
import json


class MapGenerator:
    """Generate interactive maps from GPX data"""
    
    def __init__(self):
        self.maps_dir = Path('assets/maps')
        self.maps_dir.mkdir(parents=True, exist_ok=True)
        self.gpx_dir = Path('assets/gpx')
    
    def parse_gpx(self, gpx_file):
        """
        Parse GPX file and extract coordinates
        
        Returns:
            dict with 'coordinates', 'bounds', 'stats'
        """
        with open(gpx_file, 'r') as f:
            gpx = gpxpy.parse(f)
        
        # Extract coordinates
        coordinates = []
        elevations = []
        
        for track in gpx.tracks:
            for segment in track.segments:
                for point in segment.points:
                    coordinates.append([point.latitude, point.longitude])
                    if point.elevation:
                        elevations.append(point.elevation)
        
        if not coordinates:
            raise ValueError("No coordinates found in GPX file")
        
        # Calculate bounds
        lats = [c[0] for c in coordinates]
        lons = [c[1] for c in coordinates]
        
        bounds = {
            'min_lat': min(lats),
            'max_lat': max(lats),
            'min_lon': min(lons),
            'max_lon': max(lons),
            'center': [(min(lats) + max(lats)) / 2, (min(lons) + max(lons)) / 2]
        }
        
        # Calculate stats
        stats = {
            'points': len(coordinates),
            'elevation_gain': None,
            'elevation_loss': None
        }
        
        if elevations:
            # Calculate elevation gain/loss
            gain = 0
            loss = 0
            for i in range(1, len(elevations)):
                diff = elevations[i] - elevations[i-1]
                if diff > 0:
                    gain += diff
                else:
                    loss += abs(diff)
            
            stats['elevation_gain'] = gain
            stats['elevation_loss'] = loss
            stats['min_elevation'] = min(elevations)
            stats['max_elevation'] = max(elevations)
        
        return {
            'coordinates': coordinates,
            'bounds': bounds,
            'stats': stats,
            'elevations': elevations
        }
    
    def create_stage_map(self, stage_num, gpx_file, output_file=None):
        """
        Create an interactive map for a stage
        
        Args:
            stage_num: Stage number
            gpx_file: Path to GPX file
            output_file: Optional output filename
        
        Returns:
            Path to generated HTML file
        """
        # Parse GPX
        gpx_data = self.parse_gpx(gpx_file)
        
        # Create map centered on route
        m = folium.Map(
            location=gpx_data['bounds']['center'],
            zoom_start=10,
            tiles='OpenStreetMap'
        )
        
        # Add additional tile layers
        folium.TileLayer('Stamen Terrain', name='Terrain').add_to(m)
        folium.TileLayer('CartoDB Positron', name='Light').add_to(m)
        
        # Add the route
        folium.PolyLine(
            gpx_data['coordinates'],
            color='#E63946',
            weight=4,
            opacity=0.8,
            popup=f'Stage {stage_num}'
        ).add_to(m)
        
        # Add start marker
        start = gpx_data['coordinates'][0]
        folium.Marker(
            start,
            popup='Start',
            icon=folium.Icon(color='green', icon='play', prefix='fa'),
            tooltip='Start'
        ).add_to(m)
        
        # Add end marker
        end = gpx_data['coordinates'][-1]
        folium.Marker(
            end,
            popup='Finish',
            icon=folium.Icon(color='red', icon='flag-checkered', prefix='fa'),
            tooltip='Finish'
        ).add_to(m)
        
        # Add layer control
        folium.LayerControl().add_to(m)
        
        # Add fullscreen button
        plugins.Fullscreen(
            position='topleft',
            title='Fullscreen',
            title_cancel='Exit fullscreen',
            force_separate_button=True
        ).add_to(m)
        
        # Add measure control
        plugins.MeasureControl(
            position='bottomleft',
            primary_length_unit='kilometers',
            secondary_length_unit='miles',
            primary_area_unit='sqkilometers',
            secondary_area_unit='sqmiles'
        ).add_to(m)
        
        # Fit bounds to route
        m.fit_bounds([
            [gpx_data['bounds']['min_lat'], gpx_data['bounds']['min_lon']],
            [gpx_data['bounds']['max_lat'], gpx_data['bounds']['max_lon']]
        ])
        
        # Save map
        if output_file is None:
            output_file = self.maps_dir / f"stage-{stage_num:03d}.html"
        
        m.save(str(output_file))
        print(f"Map saved: {output_file}")
        
        return output_file
    
    def create_overview_map(self, gpx_files, stage_nums=None):
        """
        Create an overview map showing multiple stages
        
        Args:
            gpx_files: List of GPX file paths
            stage_nums: Optional list of stage numbers (for labeling)
        """
        if not gpx_files:
            print("No GPX files provided")
            return None
        
        # Parse all GPX files
        all_coordinates = []
        routes = []
        
        for i, gpx_file in enumerate(gpx_files):
            try:
                gpx_data = self.parse_gpx(gpx_file)
                routes.append({
                    'coordinates': gpx_data['coordinates'],
                    'stage_num': stage_nums[i] if stage_nums else i + 1
                })
                all_coordinates.extend(gpx_data['coordinates'])
            except Exception as e:
                print(f"Error parsing {gpx_file}: {e}")
        
        if not all_coordinates:
            print("No valid coordinates found")
            return None
        
        # Calculate overall bounds
        lats = [c[0] for c in all_coordinates]
        lons = [c[1] for c in all_coordinates]
        center = [(min(lats) + max(lats)) / 2, (min(lons) + max(lons)) / 2]
        
        # Create map
        m = folium.Map(
            location=center,
            zoom_start=5,
            tiles='OpenStreetMap'
        )
        
        # Add tile layers
        folium.TileLayer('Stamen Terrain', name='Terrain').add_to(m)
        folium.TileLayer('CartoDB Positron', name='Light').add_to(m)
        
        # Color scheme for routes
        colors = ['#E63946', '#F1FAEE', '#A8DADC', '#457B9D', '#1D3557']
        
        # Add each route
        for i, route in enumerate(routes):
            color = colors[i % len(colors)]
            stage_num = route['stage_num']
            
            folium.PolyLine(
                route['coordinates'],
                color=color,
                weight=3,
                opacity=0.7,
                popup=f'Stage {stage_num}',
                tooltip=f'Stage {stage_num}'
            ).add_to(m)
        
        # Add layer control
        folium.LayerControl().add_to(m)
        
        # Add fullscreen
        plugins.Fullscreen().add_to(m)
        
        # Fit bounds
        m.fit_bounds([
            [min(lats), min(lons)],
            [max(lats), max(lons)]
        ])
        
        # Save map
        output_file = self.maps_dir / 'overview-map.html'
        m.save(str(output_file))
        print(f"Overview map saved: {output_file}")
        
        return output_file
    
    def create_section_map(self, section_name, gpx_files, stage_nums):
        """Create a map for a geographic section (e.g., Yukon, Baja California)"""
        output_file = self.maps_dir / f"section-{section_name.lower().replace(' ', '-')}.html"
        return self.create_overview_map(gpx_files, stage_nums)


def main():
    """Command-line interface for map generation"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Generate maps from GPX files')
    parser.add_argument('--stage', type=int, help='Generate map for specific stage')
    parser.add_argument('--gpx', help='Path to GPX file')
    parser.add_argument('--overview', action='store_true', help='Generate overview map')
    parser.add_argument('--section', help='Generate section map')
    
    args = parser.parse_args()
    
    gen = MapGenerator()
    
    if args.stage and args.gpx:
        gen.create_stage_map(args.stage, args.gpx)
    elif args.overview:
        # Find all GPX files
        gpx_files = sorted(gen.gpx_dir.glob('*.gpx'))
        gen.create_overview_map(gpx_files)
    else:
        print("Please specify --stage and --gpx, or --overview")


if __name__ == '__main__':
    main()

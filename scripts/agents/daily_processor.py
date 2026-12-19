"""
Daily Processor Agent
Automates the daily workflow of processing ride data, generating pages, and updating the book

This agent is designed to be run with Claude Code for autonomous daily processing.
"""

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
import json

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from scripts.processing.strava_sync import StravaSync
from scripts.processing.generate_stage import StageGenerator
from scripts.visualization.create_maps import MapGenerator


class DailyProcessor:
    """
    Agent that processes daily ride data and updates the book
    
    Workflow:
    1. Sync latest Strava activity
    2. Determine which stage was completed
    3. Generate/update stage page with Strava data
    4. Create route map
    5. Process photos (if any)
    6. Update summary statistics
    7. Rebuild affected book sections
    """
    
    def __init__(self, date=None):
        """
        Initialize the processor
        
        Args:
            date: Optional date string (YYYY-MM-DD). If None, uses today.
        """
        self.date = date or datetime.now().strftime('%Y-%m-%d')
        self.date_obj = datetime.fromisoformat(self.date).date()
        
        self.strava = StravaSync()
        self.stage_gen = StageGenerator()
        self.map_gen = MapGenerator()
        
        # Paths
        self.project_root = Path(__file__).parent.parent.parent
        self.data_dir = self.project_root / 'data'
        self.content_dir = self.project_root / 'content'
        
        # State tracking
        self.results = {
            'date': self.date,
            'stage_processed': None,
            'strava_synced': False,
            'page_generated': False,
            'map_created': False,
            'photos_processed': False,
            'errors': []
        }
    
    def run(self):
        """Execute the complete daily processing workflow"""
        print(f"\n{'='*60}")
        print(f"Daily Processing Agent - {self.date}")
        print(f"{'='*60}\n")
        
        try:
            # Step 1: Sync Strava
            print("Step 1: Syncing Strava activity...")
            activity = self._sync_strava()
            
            if not activity:
                print("❌ No Strava activity found for this date")
                return self.results
            
            self.results['strava_synced'] = True
            print(f"✓ Synced activity: {activity.name}")
            
            # Step 2: Determine stage number
            print("\nStep 2: Determining stage number...")
            stage_num = self._determine_stage()
            
            if not stage_num:
                print("❌ Could not determine stage number")
                return self.results
            
            self.results['stage_processed'] = stage_num
            print(f"✓ Processing Stage {stage_num}")
            
            # Step 3: Download GPX
            print("\nStep 3: Downloading GPX file...")
            gpx_file = self._download_gpx(activity.id)
            print(f"✓ GPX saved: {gpx_file}")
            
            # Step 4: Create map
            print("\nStep 4: Creating route map...")
            map_file = self._create_map(stage_num, gpx_file)
            
            if map_file:
                self.results['map_created'] = True
                print(f"✓ Map created: {map_file}")
            
            # Step 5: Generate/update stage page
            print("\nStep 5: Generating stage page...")
            page_file = self._generate_stage_page(stage_num, activity)
            
            if page_file:
                self.results['page_generated'] = True
                print(f"✓ Page generated: {page_file}")
            
            # Step 6: Process photos
            print("\nStep 6: Processing photos...")
            photos = self._process_photos(stage_num)
            self.results['photos_processed'] = len(photos) > 0
            print(f"✓ Processed {len(photos)} photos")
            
            # Step 7: Update statistics
            print("\nStep 7: Updating summary statistics...")
            self._update_statistics(stage_num, activity)
            print("✓ Statistics updated")
            
            # Summary
            print(f"\n{'='*60}")
            print("Processing Complete! ✓")
            print(f"{'='*60}")
            print(f"Stage: {stage_num}")
            print(f"Route: {activity.name}")
            print(f"Distance: {activity.distance/1000:.1f} km")
            print(f"Elevation: {activity.total_elevation_gain:.0f} m")
            print(f"\nFiles generated:")
            print(f"  - Stage page: content/stages/stage-{stage_num:03d}.md")
            print(f"  - Map: assets/maps/stage-{stage_num:03d}.html")
            print(f"  - GPX: {gpx_file}")
            print(f"\nNext steps:")
            print(f"  1. Add narrative to stage page")
            print(f"  2. Review and edit as needed")
            print(f"  3. Commit and push to GitHub")
            print(f"  4. jupyter-book build content/")
            
        except Exception as e:
            error_msg = f"Error in daily processing: {str(e)}"
            print(f"\n❌ {error_msg}")
            self.results['errors'].append(error_msg)
            import traceback
            traceback.print_exc()
        
        return self.results
    
    def _sync_strava(self):
        """Sync Strava activity for the date"""
        try:
            activity = self.strava.get_activity_by_date(self.date)
            if activity:
                self.strava.save_activity_raw(activity)
            return activity
        except Exception as e:
            self.results['errors'].append(f"Strava sync error: {str(e)}")
            return None
    
    def _determine_stage(self):
        """Determine which stage corresponds to this date"""
        itinerary = self.stage_gen.itinerary
        
        if itinerary is None:
            return None
        
        # Convert date column to datetime
        itinerary['Date'] = pd.to_datetime(itinerary['Date'], format='%d-%b', errors='coerce')
        
        # Add year (2025)
        itinerary['Date'] = itinerary['Date'].apply(
            lambda x: x.replace(year=2025) if pd.notna(x) else x
        )
        
        # Find matching stage
        matches = itinerary[itinerary['Date'] == pd.Timestamp(self.date_obj)]
        
        if matches.empty:
            # Try to find by manual search
            print(f"No exact match for {self.date}, checking itinerary...")
            print("Recent stages:")
            print(itinerary[['Day', 'Date', 'Stage', 'Depart', 'Arrive']].tail(10))
            
            # Ask for manual input
            stage_num = input("\nEnter stage number for this ride: ")
            try:
                return int(stage_num)
            except ValueError:
                return None
        
        return matches.iloc[0]['Stage']
    
    def _download_gpx(self, activity_id):
        """Download GPX file"""
        try:
            return self.strava.download_gpx(activity_id)
        except Exception as e:
            self.results['errors'].append(f"GPX download error: {str(e)}")
            return None
    
    def _create_map(self, stage_num, gpx_file):
        """Create interactive map from GPX"""
        try:
            return self.map_gen.create_stage_map(stage_num, gpx_file)
        except Exception as e:
            self.results['errors'].append(f"Map creation error: {str(e)}")
            return None
    
    def _generate_stage_page(self, stage_num, activity):
        """Generate or update the stage page"""
        try:
            # Convert activity to dict for template
            strava_data = activity.to_dict()
            return self.stage_gen.generate_stage_page(stage_num, strava_data=strava_data)
        except Exception as e:
            self.results['errors'].append(f"Page generation error: {str(e)}")
            return None
    
    def _process_photos(self, stage_num):
        """Process photos for the stage"""
        # Look for photos in a specific directory (to be implemented)
        photo_dir = self.project_root / 'data' / 'raw' / 'photos' / self.date
        
        if not photo_dir.exists():
            return []
        
        photos = list(photo_dir.glob('*.jpg')) + list(photo_dir.glob('*.jpeg'))
        
        # TODO: Implement photo processing
        # - Resize/optimize
        # - Extract EXIF
        # - Copy to assets directory
        # - Generate thumbnails
        
        return photos
    
    def _update_statistics(self, stage_num, activity):
        """Update cumulative statistics"""
        stats_file = self.data_dir / 'processed' / 'summary' / 'statistics.json'
        stats_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Load existing stats
        if stats_file.exists():
            with open(stats_file, 'r') as f:
                stats = json.load(f)
        else:
            stats = {
                'total_distance': 0,
                'total_elevation': 0,
                'total_time': 0,
                'stages_completed': 0,
                'stages': {}
            }
        
        # Update stats
        stats['stages'][str(stage_num)] = {
            'date': self.date,
            'distance': float(activity.distance) / 1000,
            'elevation': float(activity.total_elevation_gain),
            'time': float(activity.moving_time),
            'name': activity.name
        }
        
        stats['total_distance'] += float(activity.distance) / 1000
        stats['total_elevation'] += float(activity.total_elevation_gain)
        stats['total_time'] += float(activity.moving_time)
        stats['stages_completed'] = len(stats['stages'])
        stats['last_updated'] = datetime.now().isoformat()
        
        # Save stats
        with open(stats_file, 'w') as f:
            json.dump(stats, f, indent=2)
        
        return stats


def main():
    """Run the daily processor"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Process daily ride data automatically',
        epilog='Designed for use with Claude Code for autonomous operation'
    )
    parser.add_argument(
        '--date',
        help='Date to process (YYYY-MM-DD). Default: today',
        default=None
    )
    parser.add_argument(
        '--interactive',
        action='store_true',
        help='Interactive mode (ask for confirmations)'
    )
    
    args = parser.parse_args()
    
    processor = DailyProcessor(date=args.date)
    results = processor.run()
    
    # Exit with appropriate code
    if results['errors']:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == '__main__':
    main()

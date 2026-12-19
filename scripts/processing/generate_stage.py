"""
Stage Page Generator
Creates markdown pages for individual stages with data from Strava and itinerary
"""

import json
import os
from datetime import datetime
from pathlib import Path
import pandas as pd
from jinja2 import Template


class StageGenerator:
    """Generate stage pages for Jupyter Book"""
    
    def __init__(self):
        self.itinerary_path = Path('data/raw/NAE_2025_Full_Itinerary.txt')
        self.stages_dir = Path('content/stages')
        self.stages_dir.mkdir(parents=True, exist_ok=True)
        
        # Load itinerary data
        self.itinerary = self._load_itinerary()
    
    def _load_itinerary(self):
        """Load itinerary from CSV/TXT file"""
        if self.itinerary_path.exists():
            df = pd.read_csv(self.itinerary_path)
            return df
        return None
    
    def get_stage_info(self, stage_num):
        """Get itinerary information for a specific stage"""
        if self.itinerary is None:
            return None
        
        stage_row = self.itinerary[self.itinerary['Stage'] == stage_num]
        if stage_row.empty:
            return None
        
        return stage_row.iloc[0].to_dict()
    
    def load_strava_data(self, date):
        """Load Strava data for a specific date"""
        strava_dir = Path('data/raw/strava')
        
        # Look for JSON files matching the date
        pattern = f"{date}_*.json"
        files = list(strava_dir.glob(pattern))
        
        if not files:
            return None
        
        # Load the first matching file
        with open(files[0], 'r') as f:
            return json.load(f)
    
    def generate_stage_page(self, stage_num, strava_data=None, photos=None):
        """
        Generate a markdown page for a stage
        
        Args:
            stage_num: Stage number (1-128)
            strava_data: Optional Strava activity data
            photos: Optional list of photo filenames
        """
        stage_info = self.get_stage_info(stage_num)
        
        if stage_info is None:
            print(f"Warning: No itinerary data found for stage {stage_num}")
            return None
        
        # Create the markdown content
        template = self._get_template()
        content = template.render(
            stage_num=stage_num,
            stage_info=stage_info,
            strava_data=strava_data,
            photos=photos or []
        )
        
        # Save the file
        filename = self.stages_dir / f"stage-{stage_num:03d}.md"
        with open(filename, 'w') as f:
            f.write(content)
        
        print(f"Generated: {filename}")
        return filename
    
    def _get_template(self):
        """Get Jinja2 template for stage pages"""
        template_str = """# Stage {{ stage_num }}: {{ stage_info.Depart }} to {{ stage_info.Arrive }}

**Date:** {{ stage_info.Date }}  
**Distance:** {{ stage_info['Distance (km)'] }} km  
**Elevation Gain:** {{ stage_info['Up (m)'] }} m  
**Elevation Loss:** {{ stage_info['Down (m)'] }} m  
**Unpaved:** {{ stage_info.Unpaved }}

## Route Overview

{{ stage_info.Depart }} → {{ stage_info.Arrive }}

{% if strava_data %}
## Ride Statistics

**Actual Distance:** {{ "%.2f"|format(strava_data.distance / 1000) }} km  
**Moving Time:** {{ format_duration(strava_data.moving_time) }}  
**Elapsed Time:** {{ format_duration(strava_data.elapsed_time) }}  
**Average Speed:** {{ "%.1f"|format(strava_data.average_speed * 3.6) }} km/h  
**Max Speed:** {{ "%.1f"|format(strava_data.max_speed * 3.6) }} km/h  
**Total Elevation Gain:** {{ strava_data.total_elevation_gain|int }} m

{% if strava_data.average_heartrate %}
**Average Heart Rate:** {{ strava_data.average_heartrate|int }} bpm  
**Max Heart Rate:** {{ strava_data.max_heartrate|int }} bpm
{% endif %}

{% if strava_data.average_watts %}
**Average Power:** {{ strava_data.average_watts|int }} W  
**Weighted Average Power:** {{ strava_data.weighted_average_watts|int }} W
{% endif %}

{% if strava_data.kilojoules %}
**Energy:** {{ strava_data.kilojoules|int }} kJ
{% endif %}
{% endif %}

## Map

```{figure} ../../assets/maps/stage-{{ "%03d"|format(stage_num) }}.html
:name: stage-{{ stage_num }}-map
:width: 100%

Interactive route map for Stage {{ stage_num }}
```

## Narrative

*[Your ride narrative goes here]*

{% if photos %}
## Photos

{% for photo in photos %}
```{figure} ../../assets/images/stage-{{ "%03d"|format(stage_num) }}/{{ photo }}
:name: stage-{{ stage_num }}-photo-{{ loop.index }}
:width: 80%
:align: center

{{ photo.replace('_', ' ').replace('.jpg', '').replace('.jpeg', '').title() }}
```

{% endfor %}
{% endif %}

## Notes

*[Add your notes, observations, and memories here]*

---

```{admonition} Navigation
:class: tip

← [Previous Stage](stage-{{ "%03d"|format(stage_num - 1) }})  
→ [Next Stage](stage-{{ "%03d"|format(stage_num + 1) }})
```
"""
        
        def format_duration(seconds):
            """Format seconds into HH:MM:SS"""
            hours = int(seconds // 3600)
            minutes = int((seconds % 3600) // 60)
            secs = int(seconds % 60)
            return f"{hours}:{minutes:02d}:{secs:02d}"
        
        template = Template(template_str)
        template.globals['format_duration'] = format_duration
        return template
    
    def generate_all_stages(self, start=1, end=128):
        """Generate pages for a range of stages"""
        for stage_num in range(start, end + 1):
            try:
                self.generate_stage_page(stage_num)
            except Exception as e:
                print(f"Error generating stage {stage_num}: {e}")
    
    def update_stage_with_strava(self, stage_num, date):
        """Update an existing stage page with Strava data"""
        strava_data = self.load_strava_data(date)
        
        if strava_data is None:
            print(f"No Strava data found for {date}")
            return None
        
        return self.generate_stage_page(stage_num, strava_data=strava_data)


def main():
    """Command-line interface for stage generation"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Generate stage pages')
    parser.add_argument('--stage', type=int, help='Generate specific stage number')
    parser.add_argument('--all', action='store_true', help='Generate all stages')
    parser.add_argument('--range', nargs=2, type=int, help='Generate range of stages (start end)')
    parser.add_argument('--date', help='Date for Strava data (YYYY-MM-DD)')
    
    args = parser.parse_args()
    
    generator = StageGenerator()
    
    if args.all:
        generator.generate_all_stages()
    elif args.range:
        generator.generate_all_stages(start=args.range[0], end=args.range[1])
    elif args.stage:
        if args.date:
            generator.update_stage_with_strava(args.stage, args.date)
        else:
            generator.generate_stage_page(args.stage)
    else:
        print("Please specify --stage, --all, or --range")


if __name__ == '__main__':
    main()

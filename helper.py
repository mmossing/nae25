#!/usr/bin/env python3
"""
NAE25 Helper Script
Common tasks and utilities for the project
"""

import sys
import subprocess
from pathlib import Path
from datetime import datetime


def print_menu():
    """Display main menu"""
    print("\n" + "="*60)
    print("  NAE25 Project Helper")
    print("="*60)
    print("\nCommon Tasks:")
    print("  1. Process today's ride")
    print("  2. Process specific date")
    print("  3. Sync recent Strava activities")
    print("  4. Generate all stage placeholders")
    print("  5. Build book")
    print("  6. Build and serve book locally")
    print("  7. Create overview map")
    print("  8. Update statistics")
    print("  9. Git status")
    print("  0. Exit")
    print()


def run_command(cmd, description):
    """Run a command and handle errors"""
    print(f"\n{description}...")
    print(f"Running: {' '.join(cmd)}\n")
    
    try:
        subprocess.run(cmd, check=True)
        print(f"\n✓ {description} complete!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"\n❌ {description} failed!")
        print(f"Error: {e}")
        return False


def process_today():
    """Process today's ride"""
    run_command(
        ['python', 'scripts/agents/daily_processor.py'],
        "Processing today's ride"
    )


def process_date():
    """Process specific date"""
    date = input("Enter date (YYYY-MM-DD): ").strip()
    if not date:
        print("Cancelled")
        return
    
    run_command(
        ['python', 'scripts/agents/daily_processor.py', '--date', date],
        f"Processing ride for {date}"
    )


def sync_strava():
    """Sync recent Strava activities"""
    days = input("Number of days to sync (default: 7): ").strip()
    days = days if days else '7'
    
    run_command(
        ['python', 'scripts/processing/strava_sync.py', '--days', days, '--gpx'],
        f"Syncing last {days} days from Strava"
    )


def generate_all_stages():
    """Generate placeholder stage files"""
    confirm = input("Generate all 128 stage files? This will overwrite existing files. (y/n): ")
    if confirm.lower() != 'y':
        print("Cancelled")
        return
    
    run_command(
        ['python', 'scripts/processing/generate_stage.py', '--all'],
        "Generating all stage files"
    )


def build_book():
    """Build the Jupyter Book"""
    clean = input("Clean previous build first? (y/n): ")
    
    if clean.lower() == 'y':
        run_command(['jupyter-book', 'clean', 'content/'], "Cleaning previous build")
    
    run_command(['jupyter-book', 'build', 'content/'], "Building book")


def build_and_serve():
    """Build and serve the book locally"""
    build_book()
    
    print("\nStarting local server...")
    print("Book will be available at: http://localhost:8000")
    print("Press Ctrl+C to stop the server\n")
    
    try:
        subprocess.run(
            ['python', '-m', 'http.server', '8000'],
            cwd='content/_build/html',
            check=True
        )
    except KeyboardInterrupt:
        print("\n\nServer stopped")


def create_overview_map():
    """Create overview map from all GPX files"""
    run_command(
        ['python', 'scripts/visualization/create_maps.py', '--overview'],
        "Creating overview map"
    )


def update_stats():
    """Update statistics"""
    print("\nStatistics are automatically updated by the daily processor.")
    print("View stats at: data/processed/summary/statistics.json")
    
    stats_file = Path('data/processed/summary/statistics.json')
    if stats_file.exists():
        import json
        with open(stats_file) as f:
            stats = json.load(f)
        
        print(f"\nCurrent Statistics:")
        print(f"  Stages Completed: {stats['stages_completed']}")
        print(f"  Total Distance: {stats['total_distance']:.1f} km")
        print(f"  Total Elevation: {stats['total_elevation']:.0f} m")
        print(f"  Total Time: {stats['total_time']/3600:.1f} hours")
        print(f"  Last Updated: {stats.get('last_updated', 'Unknown')}")
    else:
        print("No statistics file found yet.")


def git_status():
    """Show git status and offer to commit"""
    subprocess.run(['git', 'status'])
    
    print("\nQuick commit options:")
    print("  1. Stage all and commit")
    print("  2. View diff")
    print("  3. Just push (if already committed)")
    print("  4. Back to main menu")
    
    choice = input("\nChoice: ").strip()
    
    if choice == '1':
        message = input("Commit message: ").strip()
        if message:
            subprocess.run(['git', 'add', '.'])
            subprocess.run(['git', 'commit', '-m', message])
            
            push = input("Push to remote? (y/n): ")
            if push.lower() == 'y':
                subprocess.run(['git', 'push'])
    
    elif choice == '2':
        subprocess.run(['git', 'diff'])
    
    elif choice == '3':
        subprocess.run(['git', 'push'])


def main():
    """Main menu loop"""
    # Change to project directory
    project_root = Path(__file__).parent
    
    while True:
        print_menu()
        choice = input("Choose an option: ").strip()
        
        if choice == '1':
            process_today()
        elif choice == '2':
            process_date()
        elif choice == '3':
            sync_strava()
        elif choice == '4':
            generate_all_stages()
        elif choice == '5':
            build_book()
        elif choice == '6':
            build_and_serve()
        elif choice == '7':
            create_overview_map()
        elif choice == '8':
            update_stats()
        elif choice == '9':
            git_status()
        elif choice == '0':
            print("\nGoodbye! 🚴")
            break
        else:
            print("\nInvalid choice. Please try again.")
        
        if choice != '0':
            input("\nPress Enter to continue...")


if __name__ == '__main__':
    main()

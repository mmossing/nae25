#!/usr/bin/env python3
"""
Project Setup and Initialization Script
Run this after cloning the repository to set up the local environment
"""

import os
import sys
from pathlib import Path
import subprocess


def print_header(text):
    """Print a formatted header"""
    print(f"\n{'='*60}")
    print(f"  {text}")
    print(f"{'='*60}\n")


def check_python_version():
    """Ensure Python 3.8 or higher"""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        sys.exit(1)
    print(f"✓ Python {sys.version_info.major}.{sys.version_info.minor} detected")


def create_directories():
    """Create necessary directories"""
    print("Creating directory structure...")
    
    directories = [
        'data/raw/strava',
        'data/raw/photos',
        'data/raw/routes',
        'data/processed/daily',
        'data/processed/weekly',
        'data/processed/summary',
        'content/sections',
        'content/stages',
        'content/maps',
        'content/analysis',
        'content/media',
        'assets/images',
        'assets/gpx',
        'assets/maps',
        'assets/exports',
        'notebooks',
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        # Create .gitkeep to preserve empty directories
        gitkeep = Path(directory) / '.gitkeep'
        gitkeep.touch()
    
    print(f"✓ Created {len(directories)} directories")


def create_virtual_environment():
    """Create Python virtual environment"""
    print("Creating virtual environment...")
    
    if Path('venv').exists():
        print("✓ Virtual environment already exists")
        return
    
    try:
        subprocess.run([sys.executable, '-m', 'venv', 'venv'], check=True)
        print("✓ Virtual environment created")
        print("\n  Activate it with:")
        if sys.platform == 'win32':
            print("    venv\\Scripts\\activate")
        else:
            print("    source venv/bin/activate")
    except subprocess.CalledProcessError:
        print("❌ Failed to create virtual environment")


def check_env_file():
    """Check for .env file"""
    print("Checking environment configuration...")
    
    if Path('.env').exists():
        print("✓ .env file exists")
    else:
        print("⚠ No .env file found")
        print("  Copy .env.example to .env and add your credentials")
        print("  cp .env.example .env")


def install_dependencies():
    """Install Python dependencies"""
    print("Checking dependencies...")
    
    response = input("Install dependencies now? (y/n): ").lower()
    if response != 'y':
        print("Skipping dependency installation")
        print("Install later with: pip install -r requirements.txt")
        return
    
    try:
        print("Installing dependencies (this may take a few minutes)...")
        subprocess.run(
            [sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'],
            check=True
        )
        print("✓ Dependencies installed")
    except subprocess.CalledProcessError:
        print("❌ Failed to install dependencies")
        print("  Try manually: pip install -r requirements.txt")


def initialize_git():
    """Initialize git repository if needed"""
    print("Checking git repository...")
    
    if Path('.git').exists():
        print("✓ Git repository exists")
        return
    
    response = input("Initialize git repository? (y/n): ").lower()
    if response != 'y':
        print("Skipping git initialization")
        return
    
    try:
        subprocess.run(['git', 'init'], check=True)
        subprocess.run(['git', 'add', '.'], check=True)
        subprocess.run(
            ['git', 'commit', '-m', 'Initial commit: NAE25 project setup'],
            check=True
        )
        print("✓ Git repository initialized")
        print("\n  Set up GitHub remote with:")
        print("    git remote add origin https://github.com/username/nae25.git")
        print("    git push -u origin main")
    except subprocess.CalledProcessError:
        print("⚠ Git initialization failed (git may not be installed)")


def generate_placeholder_stages():
    """Generate placeholder markdown files for all stages"""
    print("Generating placeholder stage files...")
    
    response = input("Generate all 128 stage placeholder files? (y/n): ").lower()
    if response != 'y':
        print("Skipping stage generation")
        return
    
    try:
        subprocess.run(
            [sys.executable, 'scripts/processing/generate_stage.py', '--all'],
            check=True
        )
        print("✓ Generated 128 stage files")
    except subprocess.CalledProcessError:
        print("❌ Failed to generate stages")


def print_next_steps():
    """Print next steps for the user"""
    print_header("Setup Complete! 🚴")
    
    print("Next steps:\n")
    print("1. Activate virtual environment:")
    if sys.platform == 'win32':
        print("   venv\\Scripts\\activate")
    else:
        print("   source venv/bin/activate")
    
    print("\n2. Configure Strava API:")
    print("   - Edit .env file with your Strava credentials")
    print("   - Get credentials from: https://www.strava.com/settings/api")
    
    print("\n3. Test Strava connection:")
    print("   python scripts/processing/strava_sync.py --days 7")
    
    print("\n4. Process today's ride (if applicable):")
    print("   python scripts/agents/daily_processor.py")
    
    print("\n5. Build the book:")
    print("   jupyter-book clean content/")
    print("   jupyter-book build content/")
    
    print("\n6. View locally:")
    print("   cd content/_build/html && python -m http.server")
    print("   Open: http://localhost:8000")
    
    print("\n7. Set up GitHub Pages:")
    print("   - Create GitHub repository")
    print("   - Push code")
    print("   - Enable GitHub Pages in repository settings")
    
    print("\nFor help, see README.md or visit the documentation")
    print()


def main():
    """Run the setup process"""
    print_header("NAE25 Project Setup")
    
    # Change to project directory
    project_root = Path(__file__).parent
    os.chdir(project_root)
    
    # Run setup steps
    check_python_version()
    create_directories()
    create_virtual_environment()
    check_env_file()
    
    # Optional steps
    install_dependencies()
    initialize_git()
    generate_placeholder_stages()
    
    # Finish
    print_next_steps()


if __name__ == '__main__':
    main()

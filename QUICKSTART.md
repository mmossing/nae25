# Quick Start Guide - NAE25 with Claude Code

## Initial Setup (One Time)

1. **Clone or download the project**
   ```bash
   cd ~/projects
   # (You already have the nae25 directory)
   ```

2. **Run setup script**
   ```bash
   cd nae25
   python setup.py
   ```
   
   This will:
   - Create all necessary directories
   - Set up virtual environment
   - Install dependencies (if you choose)
   - Initialize git repository (if you choose)

3. **Configure Strava API**
   
   Get your Strava credentials:
   - Go to https://www.strava.com/settings/api
   - Create an app if you haven't already
   - Note your Client ID and Client Secret
   - Get your refresh token (you may need to go through OAuth flow once)
   
   Edit `.env`:
   ```bash
   cp .env.example .env
   nano .env  # or your preferred editor
   ```
   
   Add your credentials:
   ```
   STRAVA_CLIENT_ID=your_actual_id
   STRAVA_CLIENT_SECRET=your_actual_secret
   STRAVA_REFRESH_TOKEN=your_actual_token
   ```

4. **Activate virtual environment**
   ```bash
   source venv/bin/activate  # On macOS/Linux
   # or
   venv\Scripts\activate  # On Windows
   ```

## Daily Workflow with Claude Code

### Option 1: Fully Automated (Recommended)

Run the daily processor agent:

```bash
python scripts/agents/daily_processor.py
```

This single command will:
1. ✓ Fetch today's Strava activity
2. ✓ Determine which stage it corresponds to
3. ✓ Download GPX file
4. ✓ Generate interactive map
5. ✓ Create/update stage markdown page
6. ✓ Update cumulative statistics
7. ✓ Tell you what to do next

### Option 2: Process Specific Date

```bash
python scripts/agents/daily_processor.py --date 2025-10-29
```

### Option 3: Manual Step-by-Step

If you prefer more control or the agent fails:

```bash
# 1. Sync Strava data
python scripts/processing/strava_sync.py --date 2025-10-29 --gpx

# 2. Generate stage page (you'll need to know the stage number)
python scripts/processing/generate_stage.py --stage 86 --date 2025-10-29

# 3. Create map
python scripts/visualization/create_maps.py --stage 86 --gpx assets/gpx/2025-10-29_*.gpx
```

## Adding Narrative and Photos

After the automated processing:

1. **Edit the stage page** to add your narrative:
   ```bash
   nano content/stages/stage-086.md  # or your preferred editor
   ```
   
   Find the `## Narrative` section and add your story.

2. **Add photos**:
   ```bash
   # Create directory for stage photos
   mkdir -p assets/images/stage-086
   
   # Copy photos there
   cp ~/path/to/photos/*.jpg assets/images/stage-086/
   
   # The stage page template already has a photos section
   ```

3. **Regenerate the page** if you want photos auto-listed:
   ```bash
   python scripts/processing/generate_stage.py --stage 86 --date 2025-10-29
   ```

## Building and Viewing the Book

### Build locally

```bash
# Clean previous build
jupyter-book clean content/

# Build the book
jupyter-book build content/

# Serve locally
cd content/_build/html
python -m http.server 8000
```

Then open: http://localhost:8000

### Deploy to GitHub

```bash
# Commit your changes
git add .
git commit -m "Add Stage 86: Ajijic to Ocotlán"

# Push to GitHub
git push origin main
```

GitHub Actions will automatically build and deploy to GitHub Pages!

## Using Claude Code for Automation

Claude Code can help you automate even more:

### Example: Create a weekly summary agent

Ask Claude Code:
> "Create a script that generates a weekly summary page with:
> - Map showing all stages from the week
> - Total distance, elevation, and time
> - Photo gallery of best shots
> - Brief narrative for each day"

### Example: Photo processing automation

Ask Claude Code:
> "Create a script that:
> 1. Finds all new photos in a directory
> 2. Extracts EXIF data (date, location, camera settings)
> 3. Resizes for web (1200px wide max)
> 4. Organizes by date into stage folders
> 5. Generates thumbnail gallery"

### Example: Data analysis notebook

Ask Claude Code:
> "Create a Jupyter notebook that analyzes my riding patterns:
> - Average speed by terrain type
> - Elevation gain vs distance correlation
> - Rest day frequency analysis
> - Best performing days"

## Troubleshooting

### Strava authentication fails
```bash
# Test authentication
python -c "from scripts.processing.strava_sync import StravaSync; s = StravaSync(); s.authenticate(); print('Success!')"
```

### Can't determine stage number
The daily processor will prompt you to enter it manually if it can't auto-detect.

### Missing dependencies
```bash
pip install -r requirements.txt
```

### Book won't build
```bash
# Check for syntax errors in markdown files
jupyter-book build content/ --verbose
```

## Tips for Success

1. **Run daily processor each evening** after uploading to Strava
2. **Add narratives within a day or two** while memories are fresh
3. **Commit frequently** - at least once per stage
4. **Use descriptive commit messages**: "Add Stage 86: Ajijic to Ocotlán with narrative and photos"
5. **Review the built book** before pushing to GitHub
6. **Keep .env file secure** - never commit it to git (it's in .gitignore)

## Getting Help

- Check the main README.md for more details
- Review the SAE24 project for examples
- Ask Claude Code for help with specific tasks
- Review Jupyter Book docs: https://jupyterbook.org

Happy riding! 🚴

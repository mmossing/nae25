# %% [markdown]
# # Strava retrieve GPX, plot elevation vs distance, iterate by block 
# 
# This notebook fetches and saves GPX files from Strava activities using the Strava API.
# New dot_env info from chat GPT
# 
# Extract elevation and distance from .gpx files (json)
# 
# Plot elevation(m) vs distance (km)
# 
# Read CSV of block summaries, Plot elevation vs cumulative distance for each block

# %%
# auth.py new Authorization module using .env variables

import os
import requests
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Read credentials from environment
CLIENT_ID = os.getenv("STRAVA_CLIENT_ID")
CLIENT_SECRET = os.getenv("STRAVA_CLIENT_SECRET")
REFRESH_TOKEN = os.getenv("STRAVA_REFRESH_TOKEN")

# Validate that all required credentials are set
for var_name, var_value in {
    "STRAVA_CLIENT_ID": CLIENT_ID,
    "STRAVA_CLIENT_SECRET": CLIENT_SECRET,
    "STRAVA_REFRESH_TOKEN": REFRESH_TOKEN,
}.items():
    if not var_value:
        raise EnvironmentError(f"Missing required environment variable: {var_name}")

def get_access_token() -> str:
    """
    Retrieves a new access token using the refresh token flow.
    
    Returns:
        str: The access token from Strava API.
    
    Raises:
        RuntimeError: If the token request fails.
    """
    url = "https://www.strava.com/oauth/token"
    params = {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "refresh_token": REFRESH_TOKEN,
        "grant_type": "refresh_token"
    }

    response = requests.post(url, data=params)
    
    if not response.ok:
        raise RuntimeError(f"Failed to retrieve access token: {response.status_code} {response.text}")

    access_token = response.json().get("access_token")
    if not access_token:
        raise RuntimeError("Access token not found in response")

    return access_token

# %%
# from auth import get_access_token

access_token = get_access_token()
print(f"Got access token: {access_token[:6]}...")  # (mask for security)

# %%
# This works great! 25-02-23
import requests
import os
from dotenv import load_dotenv

load_dotenv()  # defaults to .env in current directory

# Access variables
client_id = os.getenv("STRAVA_CLIENT_ID")
client_secret = os.getenv("STRAVA_CLIENT_SECRET")
refresh_token = os.getenv("STRAVA_REFRESH_TOKEN")

# # Strava API Credentials (replace with your values)
# CLIENT_ID = 'id'
# CLIENT_SECRET = 'my secret'
# REFRESH_TOKEN = "refresh token here"

# Function to get a new access token
def get_access_token():
    url = "https://www.strava.com/oauth/token"
    params = {
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "refresh_token": REFRESH_TOKEN,
        "grant_type": "refresh_token"
    }
 
    response = requests.post(url, data=params)
    return response.json().get("access_token")

# Get fresh access token
ACCESS_TOKEN = get_access_token()
print(f"✅ New access token retrieved: {ACCESS_TOKEN}")

# %% [markdown]
# # Get GPX files from ChatGPT Sun 25-02-23 10h57
# ✅ New access token retrieved: 
# ```
# !ls *.csv # we're in the right directory
#     exp_data2.csv        exped_blocks.csv
#     exp_data2_sorted.csv exped_summary.csv
# ```

# %%
print(ACCESS_TOKEN)

!ls *.csv

# %%
# works for first 100 gpx files only, modify and rerun for last 30
import pandas as pd
import os

# Load CSV containing activity IDs
df = pd.read_csv("exped_blocks.csv")

# Make sure there's an 'id' column with Strava Activity IDs
if "id" not in df.columns:
    raise ValueError("CSV must contain a column named 'id' with Strava Activity IDs")

# Directory to save GPX files
os.makedirs("GPX_files", exist_ok=True)

# Function to download GPX from Strava
def download_gpx(activity_id, access_token):
    url = f"https://www.strava.com/api/v3/activities/{activity_id}/streams"
    headers = {"Authorization": f"Bearer {access_token}"}
    params = {"keys": "latlng,altitude", "key_by_type": "true"}

    response = requests.get(url, headers=headers, params=params)
    
    if response.status_code == 200:
        gpx_data = response.json()
        
        # Save GPX-like data to a file (basic format, can be converted to GPX)
        gpx_filename = f"GPX_files/activity_{activity_id}.json"
        with open(gpx_filename, "w") as file:
            file.write(str(gpx_data))
        
        print(f"✅ GPX data saved: {gpx_filename}")
    else:
        print(f"❌ Failed to download GPX for Activity {activity_id}")

# # Loop through activities and download GPX data
# for activity_id in df["id"]:
#     download_gpx(activity_id, ACCESS_TOKEN)

print("✅ Attempted download of the last 30 activities.")

# Filter the last 30 activity IDs, skipping the first 100
remaining_activities = df["id"][100:130]

# Loop through the last 30 activities and download GPX data
for activity_id in remaining_activities:
    download_gpx(activity_id, ACCESS_TOKEN)



# %% [markdown]
# worked for the first 100 copied to 
# 
# ✅ GPX data saved: GPX_files/activity_12823205533.json
# ✅ GPX data saved: GPX_files/activity_12830440787.json
# ❌ Failed to download GPX for Activity 12843703628
# ❌ Failed to download GPX for Activity 12846200363
# ... 30 fails in total
# ❌ Failed to download GPX for Activity 13101426869
# ❌ Failed to download GPX for Activity 13110374992
# ```
# # Filter the last 30 activity IDs, skipping the first 100
# remaining_activities = df["id"][100:130]
# 
# # Loop through the last 30 activities and download GPX data
# for activity_id in remaining_activities:
#     download_gpx(activity_id, ACCESS_TOKEN)
# 
# print("✅ Attempted download of the last 30 activities.")
# ```
# ✅ Attempted download of the last 30 activities.
# ✅ GPX data saved: GPX_files/activity_12843703628.json
# ✅ GPX data saved: GPX_files/activity_12846200363.json
# ... last 30
# ✅ GPX data saved: GPX_files/activity_13101426869.json
# ✅ GPX data saved: GPX_files/activity_13110374992.json
# 

# %%
# # Step 1: Compute Distance (km) Using Haversine Formula
# # unnecessary as json file has distance
# import numpy as np

# def calculate_distance(latlng_data):
#     """Computes cumulative distance in km from lat/lon pairs using the Haversine formula."""
#     if len(latlng_data) < 2:
#         return np.array([0])  # No movement if only one point

#     latlng_data = np.array(latlng_data)  # Convert to NumPy array
#     latitudes, longitudes = latlng_data[:, 0], latlng_data[:, 1]

#     # Approximate Earth radius in km
#     R = 6371  

#     # Convert degrees to radians
#     lat1, lat2 = np.radians(latitudes[:-1]), np.radians(latitudes[1:])
#     lon1, lon2 = np.radians(longitudes[:-1]), np.radians(longitudes[1:])

#     # Haversine formula to compute distances between points
#     dlat = lat2 - lat1
#     dlon = lon2 - lon1
#     a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2.0) ** 2
#     c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))

#     distances = R * c  # Distance in km
#     cumulative_distances = np.insert(np.cumsum(distances), 0, 0)  # Start from 0 km

#     return cumulative_distances

# %% [markdown]
# # json Chokes on single quotes
# # ❌ JSONDecodeError: Could not parse GPX_files/activity_13185040780.json
# ```
# GPX_files/activity_13185040780.json starts with:
# 
# {'latlng': {'data': [[7.164925, -75.440396], [7.164925, -75.440396], [7.164926, -75.440393], [7.165074, -75.440133], [7.165061, -75.440132], [7.165059, 
# ...
# ], 'series_type': 'distance', 'original_size': 23089, 'resolution': 'high'}, 'distance': {'data': [0.0, 0.0, 0.3, 33.4, 34.9,
# ...
# ], 'series_type': 'distance', 'original_size': 23089, 'resolution': 'high'}, 'altitude': {'data': [1069.6, 1069.6, 1069.5, 1067.0, 1067.2, 1067.2, 1068.4,
# 
# ends with:
# 2367.7, 2367.7, 2367.7], 'series_type': 'distance', 'original_size': 23089, 'resolution': 'high'}}
# ```

# %%
gpx_filename = "GPX_files/activity_13185040780.json"

# Open the file and print first 500 characters
with open(gpx_filename, "r") as file:
    raw_data = file.read()

print(raw_data[:500])  # Print the first few lines of the file

# %% [markdown]
# # Extract elevation and distance from GPX file

# %%
# Updated Extraction Script (No Need to Modify the JSON File)
import ast
import numpy as np
import matplotlib.pyplot as plt

def extract_elevation_distance(activity_id):
    """Extracts elevation (m) and cumulative distance (km) from Strava GPX JSON with single quotes."""
    gpx_filename = f"GPX_files/activity_{activity_id}.json"

    try:
        with open(gpx_filename, "r") as file:
            raw_data = file.read()

        # Use `ast.literal_eval` to handle single-quoted JSON-like data
        data = ast.literal_eval(raw_data)

        # Ensure required keys exist
        if "altitude" in data and "distance" in data:
            elevation = np.array(data["altitude"]["data"])  # Elevation in meters
            distances = np.array(data["distance"]["data"]) / 1000  # Convert to km

            return distances, elevation

        else:
            print(f"❌ Missing 'altitude' or 'distance' in {gpx_filename}")
            return None, None

    except (SyntaxError, ValueError) as e:
        print(f"❌ SyntaxError or ValueError: {e}")
        return None, None

# Example: Extract elevation and distance
sample_activity_id = "13185040780"  # Replace with actual Activity ID
distances_km, elevation_profile = extract_elevation_distance(sample_activity_id)

if distances_km is not None and elevation_profile is not None:
    print(f"📊 Elevation profile: {elevation_profile[:10]}... (truncated)")
    print(f"📏 Distance profile: {distances_km[:10]} km... (truncated)")

# %% [markdown]
# # Plot Elevatoin profile 

# %%
# test with a single example last ride 
# elevation_profile, distances_km defined in the block above
plt.figure(figsize=(10, 5))
plt.plot(distances_km, elevation_profile, color="blue", label=f'Activity {activity_id}')

plt.title("Elevation Profile")
plt.xlabel("Distance (km)")
plt.ylabel("Elevation (m)")
plt.grid(True)
plt.legend()
plt.show()
# looks perfect!

# %%
def plot_elevation(activity_id):
    """Plots elevation (m) vs. distance (km) for a given activity."""
    distances_km, elevation_profile = extract_elevation_distance(activity_id)

    if distances_km is None or elevation_profile is None:
        print(f"❌ No data for Activity {activity_id}")
        return

    plt.figure(figsize=(10, 5))
    plt.plot(distances_km, elevation_profile, color="blue", label=f'Activity {activity_id}')

    plt.title("Elevation Profile")
    plt.xlabel("Distance (km)")
    plt.ylabel("Elevation (m)")
    plt.grid(True)
    plt.legend()
    plt.show()

# Example: Plot elevation for an activity
plot_elevation("13185040780")  # Replace with actual Activity ID

# %%
# import pandas as pd
# import numpy as np
# import matplotlib.pyplot as plt
# import ast
# import itertools  # <-- Missing import added

# # Already done above # -----------------------------
# # # STEP 1: Read CSV and Extract Block Information
# # # -----------------------------
# # df = pd.read_csv('exped_blocks.csv')

# # # Convert 'start_date_local' to datetime and extract the date part
# # df['start_date_local'] = pd.to_datetime(df['start_date_local'])
# # df['date'] = df['start_date_local'].dt.date

# -----------------------------
# # STEP 2: Generate Elevation vs. Distance Plots by Block
# # -----------------------------

# # Define a cycle of colors for consistency with mapping
# color_cycle = itertools.cycle(['red', 'blue', 'green', 'purple', 'orange', 'darkred'])

# # Group rides by Block
# blocks = df.groupby('Block')

# for block, group in blocks:
#     color = next(color_cycle)  # Assign a color to this block

#     plt.figure(figsize=(12, 6))

#     for _, row in group.iterrows():
#         activity_id = row["id"]
#         gpx_filename = f"GPX_files/activity_{activity_id}.json"

#         try:
#             # Read the GPX JSON file
#             with open(gpx_filename, "r") as file:
#                 data = ast.literal_eval(file.read())  # Parse JSON-like data

#             if "altitude" in data and "distance" in data:
#                 elevation = np.array(data["altitude"]["data"])  # Elevation in meters
#                 distances = np.array(data["distance"]["data"]) / 1000  # Convert to km

#                 # Plot elevation profile with the assigned block color
#                 plt.plot(distances, elevation, color=color, alpha=0.7, label=f'Activity {activity_id}')

#         except (FileNotFoundError, SyntaxError, ValueError) as e:
#             print(f"❌ Skipping Activity {activity_id} due to error: {e}")

#     # Format the elevation plot
#     plt.title(f"Elevation Profile - Block {block}")
#     plt.xlabel("Distance (km)")
#     plt.ylabel("Elevation (m)")
#     plt.legend(fontsize="small")
#     plt.grid(True)

#     # Save elevation plot
#     elevation_filename = f"block_{block}_elevation.png"
#     plt.savefig(elevation_filename, dpi=300, bbox_inches='tight')
#     plt.close()

#     print(f"✅ Elevation profile for Block {block} saved as {elevation_filename}")

# %%
# # -----------------------------
# # STEP 2: Generate Elevation vs. Distance Plots with Cumulative Distance
# # -----------------------------

# # Reset color cycle to ensure consistent coloring across plots
# color_cycle = itertools.cycle(['red', 'blue', 'green', 'purple', 'orange', 'darkred'])

# # Group rides by Block
# blocks = df.groupby('Block')

# for block, group in blocks:
#     color = next(color_cycle)  # Assign a color to this block

#     plt.figure(figsize=(12, 6))

#     cumulative_distance = 0  # Track cumulative distance for correct positioning

#     for _, row in group.iterrows():
#         # activity_id = row["id"]
#         gpx_filename = f"GPX_files/activity_{activity_id}.json"

#         try:
#             # Read the GPX JSON file
#             with open(gpx_filename, "r") as file:
#                 data = ast.literal_eval(file.read())  # Parse JSON-like data

#             if "altitude" in data and "distance" in data:
#                 elevation = np.array(data["altitude"]["data"])  # Elevation in meters
#                 distances = np.array(data["distance"]["data"]) / 1000  # Convert to km

#                 # Adjust distances to be cumulative
#                 distances += cumulative_distance
#                 cumulative_distance = distances[-1]  # Update cumulative distance

#                 # Plot elevation profile with the assigned block color
#                 plt.plot(distances, elevation, color=color, alpha=0.7, label=f'Activity {activity_id}')

#         except (FileNotFoundError, SyntaxError, ValueError) as e:
#             print(f"❌ Skipping Activity {activity_id} due to error: {e}")

#     # Format the elevation plot
#     plt.title(f"Elevation Profile - Block {block}")
#     plt.xlabel("Cumulative Distance (km)")
#     plt.ylabel("Elevation (m)")
#     plt.legend(fontsize="small")
#     plt.grid(True)

#     # Save elevation plot
#     elevation_filename = f"block_{block}_elevation_cumulative.png"
#     plt.savefig(elevation_filename, dpi=300, bbox_inches='tight')
#     plt.close()

#     print(f"✅ Cumulative Elevation profile for Block {block} saved as {elevation_filename}")

# %% [markdown]
# # STEP 1: Read CSV and Extract First Block Only
# # STEP 2: Generate Elevation vs. Distance Plot for First Block

# %%
# -----------------------------
# STEP 1: Read CSV and Extract First Block Only
# -----------------------------
df = pd.read_csv('exped_blocks.csv')

# Convert 'start_date_local' to datetime and extract the date part
df['start_date_local'] = pd.to_datetime(df['start_date_local'])
df['date'] = df['start_date_local'].dt.date

# Extract only the first block for practice
first_block = df[df["Block"] == df["Block"].min()]

# -----------------------------
# STEP 2: Generate Elevation vs. Distance Plot for First Block
# -----------------------------

plt.figure(figsize=(12, 6))
color_list = ['red', 'blue', 'green', 'purple', 'orange', 'darkred']  # Unique colors for each ride

# -----------------------------
# STEP 3: Generate Elevation vs. Distance Plot for whole Block
# -----------------------------


cumulative_distance = 0  # Track cumulative distance

for idx, row in enumerate(first_block.itertuples()):
    activity_id = row.id
    gpx_filename = f"GPX_files/activity_{activity_id}.json"
    color = color_list[idx % len(color_list)]  # Assign a different color to each ride

    try:
        # Read the GPX JSON file
        with open(gpx_filename, "r") as file:
            data = ast.literal_eval(file.read())  # Parse JSON-like data

        if "altitude" in data and "distance" in data:
            elevation = np.array(data["altitude"]["data"])  # Elevation in meters
            distances = np.array(data["distance"]["data"]) / 1000  # Convert to km

            # Adjust distances to be cumulative
            distances += cumulative_distance
            cumulative_distance = distances[-1]  # Update cumulative distance

            # Plot each ride with a different color
            plt.plot(distances, elevation, color=color, alpha=0.7, label=f'Ride {idx + 1} (ID {activity_id})')

    except (FileNotFoundError, SyntaxError, ValueError) as e:
        print(f"❌ Skipping Activity {activity_id} due to error: {e}")

# Format the elevation plot
plt.title("Elevation Profile - First Block (Practice)")
plt.xlabel("Cumulative Distance (km)")
plt.ylabel("Elevation (m)")
plt.legend(fontsize="small")
plt.grid(True)

# Save and display the plot
elevation_filename = "block_1_elevation_practice.png"
plt.savefig(elevation_filename, dpi=300, bbox_inches='tight')
plt.show()

print(f"✅ Practice Elevation profile for Block 1 saved as {elevation_filename}")

# %%
# -----------------------------
# STEP 1: Read CSV and Extract First Block Only
# -----------------------------
df = pd.read_csv('exped_blocks.csv')

# Convert 'start_date_local' to datetime and extract the date part
df['start_date_local'] = pd.to_datetime(df['start_date_local'])
df['date'] = df['start_date_local'].dt.date

# Extract only the first block for practice
first_block = df[df["Block"] == df["Block"].min()]

# -----------------------------
# STEP 2: Generate Elevation vs. Distance Plot for First Block
# -----------------------------

plt.figure(figsize=(12, 6))
color_list = ['red', 'blue', 'green', 'purple', 'orange', 'darkred']  # Unique colors for each ride

cumulative_distance = 0  # Track cumulative distance

for idx, row in enumerate(first_block.itertuples()):
    activity_id = row.id
    ride_name = row.name  # Get ride name from dataframe
    gpx_filename = f"GPX_files/activity_{activity_id}.json"
    color = color_list[idx % len(color_list)]  # Assign a different color to each ride

    try:
        # Read the GPX JSON file
        with open(gpx_filename, "r") as file:
            data = ast.literal_eval(file.read())  # Parse JSON-like data

        if "altitude" in data and "distance" in data:
            elevation = np.array(data["altitude"]["data"])  # Elevation in meters
            distances = np.array(data["distance"]["data"]) / 1000  # Convert to km

            # Adjust distances to be cumulative
            distances += cumulative_distance
            cumulative_distance = distances[-1]  # Update cumulative distance

            # Plot each ride with a different color
            plt.plot(distances, elevation, color=color, alpha=0.7, label=f'{ride_name}')

    except (FileNotFoundError, SyntaxError, ValueError) as e:
        print(f"❌ Skipping Activity {activity_id} due to error: {e}")

# Format the elevation plot with larger labels and title
plt.title(f"Elevation Profile - Block 1", fontsize=16)
plt.xlabel("Cumulative Distance (km)", fontsize=14)
plt.ylabel("Elevation (m)", fontsize=14)
plt.legend(fontsize="large", loc="upper right")
plt.grid(True)

# Save and display the plot
elevation_filename = "block_1_elev_practice.png"
plt.savefig(elevation_filename, dpi=300, bbox_inches='tight')
plt.show()

print(f"✅ Practice Elevation profile for Block 1 saved as {elevation_filename}")

# %%
# -----------------------------
# STEP 1: Read CSV and Extract First Block Only
# -----------------------------
df = pd.read_csv('exped_blocks.csv')

# Convert 'start_date_local' to datetime and extract the date part
df['start_date_local'] = pd.to_datetime(df['start_date_local'])
df['date'] = df['start_date_local'].dt.date

# Extract only the first block for practice
first_block = df[df["Block"] == df["Block"].min()]

# -----------------------------
# STEP 2: Generate Elevation vs. Distance Plot for First Block
# -----------------------------

plt.figure(figsize=(12, 6))
color_list = ['red', 'blue', 'green', 'purple', 'orange', 'darkred']  # Unique colors for each ride

cumulative_distance = 0  # Track cumulative distance

for idx, row in enumerate(first_block.itertuples()):
    activity_id = row.id
    ride_name = row.name  # Get ride name from dataframe
    gpx_filename = f"GPX_files/activity_{activity_id}.json"
    color = color_list[idx % len(color_list)]  # Assign a different color to each ride

    try:
        # Read the GPX JSON file
        with open(gpx_filename, "r") as file:
            data = ast.literal_eval(file.read())  # Parse JSON-like data

        if "altitude" in data and "distance" in data:
            elevation = np.array(data["altitude"]["data"])  # Elevation in meters
            distances = np.array(data["distance"]["data"]) / 1000  # Convert to km

            # Adjust distances to be cumulative
            distances += cumulative_distance
            cumulative_distance = distances[-1]  # Update cumulative distance

            # Plot each ride with a different color
            plt.plot(distances, elevation, color=color, alpha=0.7, label=f'{ride_name}')

    except (FileNotFoundError, SyntaxError, ValueError) as e:
        print(f"❌ Skipping Activity {activity_id} due to error: {e}")

# Format the elevation plot with larger labels and title
plt.title(f"Elevation Profile - Block 1", fontsize=16)
plt.xlabel("Cumulative Distance (km)", fontsize=14)
plt.ylabel("Elevation (m)", fontsize=14)
plt.legend(fontsize="large", loc="upper right")
plt.grid(True)

# Save and display the plot
elevation_filename = "block_1_elevation_practice.png"
plt.savefig(elevation_filename, dpi=300, bbox_inches='tight')
plt.show()

print(f"✅ Practice Elevation profile for Block 1 saved as {elevation_filename}")

# %%
# # getting closer, colors correct but legends overlap. lines too skinny, 1000m min 
# # -----------------------------
# # STEP 1: Read CSV and Extract Block Information
# # -----------------------------
# df = pd.read_csv('exped_blocks.csv')

# # Convert 'start_date_local' to datetime and extract the date part
# df['start_date_local'] = pd.to_datetime(df['start_date_local'])
# df['date'] = df['start_date_local'].dt.date

# # -----------------------------
# # STEP 2: Generate Elevation vs. Distance Plots for All Blocks
# # -----------------------------

# # Define a cycle of colors for consistency across blocks
# color_list = ['red', 'blue', 'green', 'purple', 'orange', 'darkred']

# # Group rides by Block
# blocks = df.groupby('Block')

# for block, group in blocks:
#     plt.figure(figsize=(12, 6))

#     cumulative_distance = 0  # Track cumulative distance

#     for idx, row in enumerate(group.itertuples()):
#         activity_id = row.id
#         ride_name = row.name  # Get ride name from dataframe
#         gpx_filename = f"GPX_files/activity_{activity_id}.json"
#         color = color_list[idx % len(color_list)]  # Assign a different color to each ride

#         try:
#             # Read the GPX JSON file
#             with open(gpx_filename, "r") as file:
#                 data = ast.literal_eval(file.read())  # Parse JSON-like data

#             if "altitude" in data and "distance" in data:
#                 elevation = np.array(data["altitude"]["data"])  # Elevation in meters
#                 distances = np.array(data["distance"]["data"]) / 1000  # Convert to km

#                 # Adjust distances to be cumulative
#                 distances += cumulative_distance
#                 cumulative_distance = distances[-1]  # Update cumulative distance

#                 # Plot each ride with a different color
#                 plt.plot(distances, elevation, color=color, alpha=0.7, label=f'{ride_name}')

#         except (FileNotFoundError, SyntaxError, ValueError) as e:
#             print(f"❌ Skipping Activity {activity_id} due to error: {e}")

#     # Format the elevation plot with larger labels and title
#     plt.title(f"Elevation Profile - Block {block}", fontsize=16)
#     plt.xlabel("Cumulative Distance (km)", fontsize=14)
#     plt.ylabel("Elevation (m)", fontsize=14)
#     plt.legend(fontsize="large", loc="upper right")
#     plt.grid(True)

#     # Save and display the plot
#     elevation_filename = f"block_{block}_elevation.png"
#     plt.savefig(elevation_filename, dpi=300, bbox_inches='tight')
#     plt.close()

#     print(f"✅ Elevation profile for Block {block} saved as {elevation_filename}")

# %% [markdown]
# #  Generate Elevation vs. Distance Plots for All Blocks
# ## Save as PMG files

# %%
# legends best. lines fatter, 1000m min

# -----------------------------
# STEP 1: Read CSV and Extract Block Information
# -----------------------------
df = pd.read_csv('exped_blocks.csv')

# Convert 'start_date_local' to datetime and extract the date part
df['start_date_local'] = pd.to_datetime(df['start_date_local'])
df['date'] = df['start_date_local'].dt.date

# -----------------------------
# STEP 2: Generate Elevation vs. Distance Plots for All Blocks
# -----------------------------

# Define a cycle of colors for consistency across blocks
color_list = ['red', 'blue', 'green', 'purple', 'orange', 'darkred']

# Group rides by Block
blocks = df.groupby('Block')

for block, group in blocks:
    plt.figure(figsize=(12, 6))

    cumulative_distance = 0  # Track cumulative distance
    all_elevations = []  # Store all elevations to determine y-axis limits

    for idx, row in enumerate(group.itertuples()):
        activity_id = row.id
        ride_name = row.name  # Get ride name from dataframe
        gpx_filename = f"GPX_files/activity_{activity_id}.json"
        color = color_list[idx % len(color_list)]  # Assign a different color to each ride

        try:
            # Read the GPX JSON file
            with open(gpx_filename, "r") as file:
                data = ast.literal_eval(file.read())  # Parse JSON-like data

            if "altitude" in data and "distance" in data:
                elevation = np.array(data["altitude"]["data"])  # Elevation in meters
                distances = np.array(data["distance"]["data"]) / 1000  # Convert to km

                # Adjust distances to be cumulative
                distances += cumulative_distance
                cumulative_distance = distances[-1]  # Update cumulative distance

                # Store elevation data for setting y-axis limits
                all_elevations.extend(elevation)

                # Plot each ride with a thicker line
                plt.plot(distances, elevation, color=color, alpha=0.7, linewidth=3, label=f'{ride_name}')

        except (FileNotFoundError, SyntaxError, ValueError) as e:
            print(f"❌ Skipping Activity {activity_id} due to error: {e}")

    # Set elevation y-axis limit if max elevation is below 1000m
    if all_elevations and max(all_elevations) < 1000:
        plt.ylim(0, 1000)

    # Format the elevation plot with larger labels and title
    plt.title(f"Elevation Profile - Block {block}", fontsize=16)
    plt.xlabel("Cumulative Distance (km)", fontsize=14)
    plt.ylabel("Elevation (m)", fontsize=14)

    # Automatically place the legend in the best location
    plt.legend(fontsize="large", loc="best")
    plt.grid(True)

    # Save and close the plot
    elevation_filename = f"block_{block}_elevation.png"
    plt.savefig(elevation_filename, dpi=300, bbox_inches='tight')
    plt.close()

    print(f"✅ Elevation profile for Block {block} saved as {elevation_filename}")

# %%




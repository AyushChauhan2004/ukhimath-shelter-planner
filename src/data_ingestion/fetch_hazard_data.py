"""
Fetches and filters landslide records for Uttarakhand from the NASA Global Landslide Catalog.
"""

import os
import urllib.request
import pandas as pd

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data", "raw", "hazard")
NASA_CATALOG_RAW_URL = "https://raw.githubusercontent.com/AntoineSueur/Geoplot-landslides/master/Global_Landslide_Catalog_Export.csv"

UTTARAKHAND_BBOX = {
    "lat_min": 28.7,
    "lat_max": 31.5,
    "lon_min": 77.5,
    "lon_max": 81.1
}

def download_and_filter_landslides():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    raw_csv_path = os.path.join(OUTPUT_DIR, "nasa_global_landslides_raw.csv")
    filtered_csv_path = os.path.join(OUTPUT_DIR, "uttarakhand_landslides.csv")

    print("Downloading NASA Global Landslide Catalog from verified source...")
    headers = {"User-Agent": "DisasterRelocationPlanner/1.0"}
    req = urllib.request.Request(NASA_CATALOG_RAW_URL, headers=headers)

    try:
        with urllib.request.urlopen(req, timeout=45) as resp, open(raw_csv_path, "wb") as f:
            f.write(resp.read())
        print(f"Downloaded raw catalog to {raw_csv_path}")

        df = pd.read_csv(raw_csv_path, low_memory=False)
        print(f"Total global landslide records loaded: {len(df)}")

        lat_col = [c for c in df.columns if "latitude" in c.lower()][0]
        lon_col = [c for c in df.columns if "longitude" in c.lower()][0]

        df[lat_col] = pd.to_numeric(df[lat_col], errors='coerce')
        df[lon_col] = pd.to_numeric(df[lon_col], errors='coerce')

        df_uttarakhand = df[
            (df[lat_col] >= UTTARAKHAND_BBOX["lat_min"]) &
            (df[lat_col] <= UTTARAKHAND_BBOX["lat_max"]) &
            (df[lon_col] >= UTTARAKHAND_BBOX["lon_min"]) &
            (df[lon_col] <= UTTARAKHAND_BBOX["lon_max"])
        ].copy()

        df_uttarakhand.to_csv(filtered_csv_path, index=False)
        print(f"\nSuccessfully extracted {len(df_uttarakhand)} historical landslide events inside Uttarakhand!")
        print(f"Saved to: {filtered_csv_path}")

        if "trigger" in df_uttarakhand.columns:
            print("\nTrigger Distribution in Uttarakhand:")
            print(df_uttarakhand["trigger"].value_counts().to_string())

        return df_uttarakhand

    except Exception as e:
        print(f"Download or processing error: {e}")
        return None

if __name__ == "__main__":
    download_and_filter_landslides()

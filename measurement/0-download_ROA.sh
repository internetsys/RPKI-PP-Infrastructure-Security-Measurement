#!/bin/bash

# ==============================================
# Script: RPKI ROA Downloader and Extractor
# Description:
#   This script automatically downloads and extracts
#   daily RPKI validated ROA (Route Origin Authorization)
#   CSV files from the RIPE FTP archive for multiple RIRs.
#
# Requirements:
#   - GNU date
#   - wget
#   - xz
# ==============================================

# Base URL of the RIPE RPKI data archive
BASE_URL="https://ftp.ripe.net/rpki"

# List of Regional Internet Registries (RIRs)
RIRS=("afrinic" "apnic" "arin" "ripencc" "lacnic")

# Directories for downloaded and extracted files
DOWNLOAD_DIR="../downloaded_files"
EXTRACT_DIR="../validated_ROA"

# Define start and end dates (inclusive)
START_DATE="2025-08-01"
END_DATE="2025-08-01"

# Generate date sequence using GNU date
current_date="$START_DATE"
while [ "$(date -d "$current_date" +%Y-%m-%d)" != "$(date -d "$END_DATE + 1 day" +%Y-%m-%d)" ]; do

    # Format date as yyyy/mm/dd for URL
    DATE=$(date -d "$current_date" +%Y/%m/%d)
    # Format date as yyyymmdd for local directory naming
    DATE_DIR=$(date -d "$current_date" +%Y%m%d)

    # Create subdirectories for this date
    DOWNLOAD_DATE_DIR="$DOWNLOAD_DIR/$DATE_DIR"
    EXTRACT_DATE_DIR="$EXTRACT_DIR/$DATE_DIR"
    mkdir -p "$DOWNLOAD_DATE_DIR"
    mkdir -p "$EXTRACT_DATE_DIR"

    # Download and extract roas.csv.xz for each RIR
    for RIR in "${RIRS[@]}"; do
        URL="$BASE_URL/$RIR.tal/$DATE/roas.csv.xz"
        TARGET_FILE="$DOWNLOAD_DATE_DIR/$RIR-roas.csv.xz"

        echo "Starting download for $RIR on $DATE: $URL"
        wget -O "$TARGET_FILE" "$URL"

        # Check if the download succeeded
        if [ $? -eq 0 ]; then
            echo "Download succeeded for $RIR, extracting..."
            xz -dc "$TARGET_FILE" > "$EXTRACT_DATE_DIR/$RIR-roas.csv"
            echo "Extraction completed for $RIR. Files saved to $EXTRACT_DATE_DIR"
        else
            echo "Download failed for $RIR on $DATE. Please check the network connection."
        fi
    done

    # Move to the next day
    current_date=$(date -I -d "$current_date + 1 day")
done

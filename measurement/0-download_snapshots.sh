#!/bin/bash

# ==============================================
# Script: RPKI Repository Snapshot Downloader and Extractor
# Description:
#   This script automatically downloads and extracts
#   daily RPKI repository snapshots (repo.tar.xz)
#   from the RIPE FTP archive for multiple RIRs over
#   a specified date range.
#
# Requirements:
#   - GNU date
#   - wget
#   - tar (with xz support)
# ==============================================

# Base URL of the RIPE RPKI data archive
BASE_URL="https://ftp.ripe.net/rpki"

# List of Regional Internet Registries (RIRs)
RIRS=("afrinic" "apnic" "arin" "ripencc" "lacnic")

# Directories for downloaded and extracted files
DOWNLOAD_DIR="../downloaded_files"
EXTRACT_DIR="../extracted_snapshots"

# Define start and end dates (inclusive)
START_DATE="2025-08-01"
END_DATE="2025-08-01"

# Generate date sequence using GNU date
current_date="$START_DATE"
while [ "$(date -d "$current_date" +%Y-%m-%d)" != "$(date -d "$END_DATE + 1 day" +%Y-%m-%d)" ]; do

    # Format date as yyyy/mm/dd for URL path
    DATE=$(date -d "$current_date" +%Y/%m/%d)
    # Format date as yyyymmdd for local folder naming
    DATE_DIR=$(date -d "$current_date" +%Y%m%d)

    # Create subdirectories for this date
    DOWNLOAD_DATE_DIR="$DOWNLOAD_DIR/$DATE_DIR"
    EXTRACT_DATE_DIR="$EXTRACT_DIR/$DATE_DIR"
    mkdir -p "$DOWNLOAD_DATE_DIR"
    mkdir -p "$EXTRACT_DATE_DIR"

    # Iterate through all RIRs to download and extract repo.tar.xz
    for RIR in "${RIRS[@]}"; do
        URL="$BASE_URL/$RIR.tal/$DATE/repo.tar.xz"
        TARGET_FILE="$DOWNLOAD_DATE_DIR/$RIR-repo.tar.xz"
        RIR_EXTRACT_DIR="$EXTRACT_DATE_DIR/$RIR"

        echo "Starting download for $RIR on $DATE: $URL"
        wget -O "$TARGET_FILE" "$URL"

        # Verify that the download was successful
        if [ $? -eq 0 ]; then
            echo "Download succeeded for $RIR, extracting..."

            # Create extraction directory for this RIR
            mkdir -p "$RIR_EXTRACT_DIR"

            # Extract the tar.xz file into the corresponding directory
            tar -xf "$TARGET_FILE" -C "$RIR_EXTRACT_DIR"

            echo "Extraction completed for $RIR. Files saved to $RIR_EXTRACT_DIR"
        else
            echo "Download failed for $RIR on $DATE. Please check your network connection."
        fi
    done

    # Move to the next day
    current_date=$(date -I -d "$current_date + 1 day")
done

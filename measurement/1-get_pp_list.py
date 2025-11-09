import os
import re
import json

if __name__ == '__main__':
    # Input date in YYYYMMDD format
    date_str = "20250801"
    rir_list = ["afrinic", "apnic", "arin", "lacnic", "ripencc"]
    pp_set = set()

    # Validate and split date_str into year/month/day
    if len(date_str) != 8 or not date_str.isdigit():
        raise ValueError("date_str must be in 'YYYYMMDD' format, e.g. '20250801'")

    year = date_str[:4]
    month = date_str[4:6]
    day = date_str[6:8]
    date_path = f"{year}/{month}/{day}"

    for rir in rir_list:
        # Build validated and unvalidated paths dynamically
        rir_dir_list = [
            f"../extracted_snapshots/{date_str}/{rir}/{rir}.tal/{date_path}/out/rta/validated/",
            f"../extracted_snapshots/{date_str}/{rir}/{rir}.tal/{date_path}/out/rta/unvalidated/"
        ]

        for rir_dir in rir_dir_list:
            if not os.path.isdir(rir_dir):
                # Skip missing directories
                continue

            for pp_name in os.listdir(rir_dir):
                pp_path = os.path.join(rir_dir, pp_name)
                if not os.path.isdir(pp_path):
                    continue
                pp_set.add(pp_name)

    # Normalize PP names
    cleaned_pps = []
    for pp in pp_set:
        # Remove port numbers like ":3030"
        pp = re.sub(r':\d+$', '', pp)
        # Remove numeric suffixes like "-1", "-7", "-12"
        pp = re.sub(r'-\d+$', '', pp)
        cleaned_pps.append(pp)

    # Deduplicate and sort
    pp_list = sorted(set(cleaned_pps))
    print(f"Found {len(pp_list)} unique PPs")
    # Ensure the output directory exists
    result_dir = "../result"
    os.makedirs(result_dir, exist_ok=True)

    # Save as JSON
    output_path = os.path.join(result_dir, f"pp_list_{date_str}.json")
    with open(output_path, 'w') as f:
        json.dump(pp_list, f, indent=2)
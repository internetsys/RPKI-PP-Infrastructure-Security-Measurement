# RPKI Publication Point (PP) Infrastructure Security Measurement

This repository contains scripts for measuring and analyzing the security of the infrastructure involved in accessing RPKI Publication Points (PPs), including their authoritative DNS servers and PP servers.

The analysis focuses on DNSSEC deployment and ROA registration.

---

## Dependencies

### Python Packages

Install all required Python packages via:
```bash
pip install -r requirements.txt
```

### System Tools

The scripts also require the following command-line tools:

| Tool       | Purpose                                  | Installation                                                 |
| ---------- | ---------------------------------------- | ------------------------------------------------------------ |
| **dig**    | DNS queries and zone traversal           | Debian/Ubuntu: `sudo apt install dnsutils` Fedora/RHEL: `sudo dnf install bind-utils` |
| **dnsviz** | DNSSEC validation and dependency probing | https://github.com/dnsviz/dnsviz/                            |

## Project Structure

The project is organized into three main folders: `analysis`, `measurement`, and `result`.
 Each folder contains scripts and data corresponding to different stages of the RPKI PP measurement and analysis workflow.

```text
├── analysis
│   ├── 1-dnssec_deployment.py        # Analyze DNSSEC deployment along PP resolution paths
│   ├── 2-roa_coverage.py             # Analyze ROA coverage for PP and authoritative NS prefixes
│   ├── 3-affected_ROA_coverage.py    # Analyze ROA coverage for affected PPs
│   └── 4-manifest_validity.py        # Analyze validity of manifests in each PP
│
├── measurement
│   ├── 0-download_ROA.sh             # Download validated ROA snapshots
│   ├── 0-download_snapshots.sh       # Download RPKI repository snapshots
│   ├── 1-get_pp_list.py              # Generate the list of Publication Points (PPs) to measure
│   ├── 2-measurement.py              # Perform DNS measurements for PPs
│   ├── 3-resolve_worldwide.py        # Resolve PP names from multiple global vantage points
│   └── 4-CDN_httpheader.py           # Detect CDN providers serving PPs using HTTP headers
│
└── result
    ├── anonymized_pp_features.json       # Anonymized per-PP feature vectors for analysis
    └── disclosure_summary.md             # Summary of disclosure process and operator responses
```

Scripts should generally be executed following the order indicated by their file prefixes.  
For example, in the `measurement` folder, run:

1. `0-download_ROA.sh`  
2. `0-download_snapshots.sh`  
3. `1-get_pp_list.py`  
4. `2-measurement.py`  
5. `3-resolve_worldwide.py`  
6. `4-CDN_httpheader.py`
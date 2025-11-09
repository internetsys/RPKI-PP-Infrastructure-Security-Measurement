# Anonymized PP Feature Vectors

The `anonymized_pp_features.json` file contains anonymized feature vectors for each measured RPKI Publication Point (PP).  
Each entry represents a single PP, with statistics about its resolution path, security properties, and associated infrastructure.

## JSON Structure

Each PP is represented as a JSON object with the following fields:

```json
{
  "pp1.example.net": {
    "path_length": 4,
    "dnssec_breakpoint": 2,
    "num_nameservers": [13, 4, 2, 5],
    "roa_protected_nameservers": [8, 4, 2, 5],
    "cdn_flag": true
  }
}
```

### Field Definitions

- **`ppX.example.net`**: Anonymized PP identifier (`pp1`, `pp2`, etc.).
- **`path_length`**: Integer representing the number of DNS resolution levels from the root to the PP.
- **`dnssec_breakpoint`**: The lowest level in the resolution path where DNSSEC protection is missing. A value of `0` indicates that the entire resolution path, starting from the root, is fully protected by DNSSEC.
- **`num_nameservers`**: List of integers, each representing the number of authoritative nameservers at the corresponding level in the resolution path.
- **`roa_protected_nameservers`**: List of integers, each representing the number of nameservers at that level whose IP prefixes are covered by valid ROAs.
- **`cdn_flag`**: Boolean flag indicating whether the PP is hosted by a Content Delivery Network (CDN).

### Notes

- The lists `num_nameservers` and `roa_protected_nameservers` are aligned by resolution level; the first element corresponds to the root level, the second to the TLD, and so on, down to the PP itself.
- All PP names have been anonymized to protect operator privacy.
- This dataset is intended for analysis of RPKI PP security, including DNSSEC deployment and ROA coverage, without revealing sensitive operator information.
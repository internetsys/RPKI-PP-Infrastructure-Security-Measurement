import json

if __name__ == '__main__':
    with open(f'../result/dnssec_measurement.json', 'r', encoding='utf-8') as f:
        total_dns_node = json.load(f)
    print(len(total_dns_node))

    date_str = "20250801"
    with open(f'../result/pp_list_{date_str}.json', 'r') as f:
        pp_url_list = json.load(f)
    print(len(pp_url_list))

    unprotected_pps = {}
    for domain, info in total_dns_node.items():
        for zone, details in info.get("zone_details", {}).items():
            if not details.get("dnssec_protected", False):
                unprotected_pps.setdefault(domain, []).append(zone)
    print(unprotected_pps)
    print(len(unprotected_pps))
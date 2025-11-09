import subprocess
import json
import os
import dns.resolver

def get_pp_addresses(pp_name):
    resolver = dns.resolver.Resolver()
    resolver.nameservers = ['8.8.8.8']
    addresses = []

    try:
        answers = resolver.resolve(pp_name, 'A')
        addresses.extend([r.address for r in answers])
    except Exception:
        pass

    try:
        answers = resolver.resolve(pp_name, 'AAAA')
        addresses.extend([r.address for r in answers])
    except Exception:
        pass

    return list(set(addresses))  # 去重

def run_command(cmd):
    try:
        subprocess.run(cmd, shell=True, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return True
    except subprocess.CalledProcessError as e:
        print(f"命令执行失败: {cmd}")
        print(e.stderr.decode())
        return False

def analyze_grok_json(grok_file, pp_name):
    with open(grok_file, "r") as f:
        data = json.load(f)

    zone_details = {}

    for zone_name, zone_data in data.items():
        ns_dict = {}

        servers = zone_data.get("zone", {}).get("servers", {})
        for ns_name, ns_info in servers.items():
            if "auth" in ns_info:
                ns_dict[ns_name] = ns_info["auth"]
            else:
                ns_dict[ns_name] = []

        if not ns_dict:
            continue

        dnssec_protected = False
        delegation = zone_data.get("delegation", {})
        if "ds" in delegation or delegation.get("status") == "SECURE":
            dnssec_protected = True
        elif "insecurity_proof" in delegation:
            dnssec_protected = False
        else:
            if "dnskey" in zone_data and zone_data["dnskey"]:
                dnssec_protected = True
        zone_details[zone_name] = {
            "ns": ns_dict,
            "dnssec_protected": dnssec_protected
        }

    pp_addresses = get_pp_addresses(pp_name)
    return {
        "pp_addresses": pp_addresses,
        "zone_details": zone_details
    }

def analyze_pp(pp_name):
    safe_name = pp_name.replace(".", "_")
    probe_file = f"../result/dnsviz/{safe_name}.probe.json"
    grok_file = f"../result/dnsviz/{safe_name}.grok.json"

    # Step 1: dnsviz probe
    cmd_probe = f"dnsviz probe -A -a . -o {probe_file} {pp_name}"
    print(f"[+] Running: {cmd_probe}")
    if not run_command(cmd_probe):
        return None

    # Step 2: dnsviz grok
    cmd_grok = f"dnsviz grok -r {probe_file} -o {grok_file}"
    print(f"[+] Running: {cmd_grok}")
    if not run_command(cmd_grok):
        return None

    return analyze_grok_json(grok_file, pp_name)

def main():
    # Ensure the output directory exists
    result_dir = "../result/dnsviz/"
    os.makedirs(result_dir, exist_ok=True)

    date_str = "20250801"
    with open(f'../result/pp_list_{date_str}.json', 'r') as f:
        pp_url_list = json.load(f)
    print(len(pp_url_list))

    results = {}
    for pp_name in pp_url_list:
        print(f"\n=== Analyzing {pp_name} ===")
        zone_info = analyze_pp(pp_name)
        if zone_info:
            results[pp_name] = zone_info

    with open(f'../result/dnssec_measurement.json', 'w') as f:
        json.dump(results, f, indent=2)

if __name__ == "__main__":
    main()

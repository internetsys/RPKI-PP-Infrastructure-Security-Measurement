import os
import gzip
import requests
import pytricia
import json
from urllib import parse

def download_and_extract_pfx2as(date_str, output_dir="../data"):
    """
    Download and extract both IPv4 and IPv6 CAIDA RouteViews prefix-to-AS files
    for the given date string (YYYYMMDD), and return two PyTricia trees.
    """
    def _download_extract(url, local_gz_path, ptree):
        local_txt_path = local_gz_path[:-3]
        if not os.path.exists(local_gz_path):
            print(f"⬇️ Downloading {os.path.basename(local_gz_path)} ...")
            response = requests.get(url, stream=True)
            if response.status_code != 200:
                raise Exception(f"Failed to download {url} (HTTP {response.status_code})")
            with open(local_gz_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            print("✅ Download completed.")
        else:
            print("✅ File already downloaded.")

        print("🗜️ Extracting file ...")
        with gzip.open(local_gz_path, 'rb') as f_in:
            with open(local_txt_path, 'wb') as f_out:
                f_out.write(f_in.read())
        print(f"✅ Extracted to {local_txt_path}")

        with open(local_txt_path, 'r', encoding='utf-8') as f:
            lines = [line.strip() for line in f if line.strip()]

        for line in lines[1:]:
            parts = line.split()
            if len(parts) != 3:
                continue
            prefix = f"{parts[0]}/{parts[1]}"
            asn = parts[2]
            try:
                ipaddress.ip_network(prefix)
                ptree[prefix] = asn
            except ValueError:
                continue
        print(f"📄 Loaded {len(ptree)} prefixes from {os.path.basename(local_txt_path)}")
        return ptree

    year = date_str[:4]
    month = date_str[4:6]

    os.makedirs(output_dir, exist_ok=True)

    # IPv4
    ipv4_filename = f"routeviews-rv2-{date_str}-1200.pfx2as.gz"
    ipv4_url = f"https://publicdata.caida.org/datasets/routing/routeviews-prefix2as/{year}/{month}/{ipv4_filename}"
    ipv4_path = os.path.join(output_dir, ipv4_filename)
    tree_v4 = pytricia.PyTricia()
    tree_v4 = _download_extract(ipv4_url, ipv4_path, tree_v4)

    # IPv6
    ipv6_filename = f"routeviews-rv6-{date_str}-1200.pfx2as.gz"
    ipv6_url = f"https://publicdata.caida.org/datasets/routing/routeviews6-prefix2as/{year}/{month}/{ipv6_filename}"
    ipv6_path = os.path.join(output_dir, ipv6_filename)
    tree_v6 = pytricia.PyTricia(128)
    tree_v6 = _download_extract(ipv6_url, ipv6_path, tree_v6)

    return tree_v4, tree_v6

def map_pp_ips_to_prefix(total_dns_node, tree_v4, tree_v6):
    """
    Map each PP's IP addresses to their corresponding prefixes using
    IPv4 and IPv6 PyTricia trees.
    Returns a dict: {pp: {ip: prefix}}
    """
    pp_prefixes = {}

    for pp, pp_info in total_dns_node.items():
        pp_prefixes[pp] = {}
        for ip in pp_info.get("pp_addresses", []):
            try:
                ip_obj = ipaddress.ip_address(ip)
                if ip_obj.version == 4:
                    prefix = tree_v4.get_key(ip)
                else:
                    prefix = tree_v6.get_key(ip)
                pp_prefixes[pp][ip] = prefix
            except ValueError:
                pp_prefixes[pp][ip] = None
    return pp_prefixes


def map_ns_ips_to_prefix(total_dns_node, tree_v4, tree_v6):
    """
    Map each zone's nameserver IP addresses to their corresponding prefixes.
    Returns a dict: {pp: {zone: {ns: {ip: prefix}}}}
    """
    ns_prefixes = {}

    for pp, pp_info in total_dns_node.items():
        ns_prefixes[pp] = {}
        zones = pp_info.get("zone_details", {})
        for zone, zone_info in zones.items():
            ns_prefixes[pp][zone] = {}
            for ns, ips in zone_info.get("ns", {}).items():
                ns_prefixes[pp][zone][ns] = {}
                for ip in ips:
                    try:
                        ip_obj = ipaddress.ip_address(ip)
                        if ip_obj.version == 4:
                            prefix = tree_v4.get_key(ip)
                        else:
                            prefix = tree_v6.get_key(ip)
                        ns_prefixes[pp][zone][ns][ip] = prefix
                    except ValueError:
                        ns_prefixes[pp][zone][ns][ip] = None
    return ns_prefixes

def extract_vrps_information(directory):
    prefix_info_dict_v4 = {}
    prefix_info_dict_v6 = {}

    for root, dirs, files in os.walk(directory):
        for file in files:
            file_path = os.path.join(root, file)
            with open(file_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
                for line in lines[1:]:
                    tmp_list = line.strip().split(",")
                    url = tmp_list[0]
                    asn = tmp_list[1].strip("AS")
                    prefix = tmp_list[2]
                    max_length = tmp_list[3]
                    host_name = parse.urlparse(url).hostname

                    try:
                        ip_net = ipaddress.ip_network(prefix)
                        if ip_net.version == 4:
                            if prefix not in prefix_info_dict_v4:
                                prefix_info_dict_v4[prefix] = []
                            if max_length not in prefix_info_dict_v4[prefix]:
                                prefix_info_dict_v4[prefix].append(max_length)
                        else:
                            if prefix not in prefix_info_dict_v6:
                                prefix_info_dict_v6[prefix] = []
                            if max_length not in prefix_info_dict_v6[prefix]:
                                prefix_info_dict_v6[prefix].append(max_length)
                    except ValueError:
                        continue

    roa_v4_tree = pytricia.PyTricia()
    roa_v6_tree = pytricia.PyTricia(128)

    for prefix, info in prefix_info_dict_v4.items():
        roa_v4_tree[prefix] = info

    for prefix, info in prefix_info_dict_v6.items():
        roa_v6_tree[prefix] = info
    print(len(roa_v4_tree), len(roa_v6_tree))
    return roa_v4_tree, roa_v6_tree


def get_all_parents(pyt, prefix_str):
    """
    Return all parent prefixes in the PyTricia tree that contain the given prefix.
    If the prefix is not in the tree, temporarily insert it to allow traversal.
    """
    parents = []
    temp_inserted = False

    try:
        # 如果该前缀不存在于树中，临时插入一个占位
        if prefix_str not in pyt:
            pyt.insert(prefix_str, None)
            temp_inserted = True

        current_prefix = prefix_str
        while True:
            parent = pyt.parent(current_prefix)
            if parent is None:
                break
            parents.append(parent)
            current_prefix = parent
    except Exception as e:
        print(f"[get_all_parents] Error for {prefix_str}: {e}")
    finally:
        # 删除临时插入的前缀
        if temp_inserted:
            del pyt[prefix_str]
    return parents


def check_pp_roa(pp_data, roa_v4_tree, roa_v6_tree):
    """
    Check whether each prefix in pp_data is covered by a valid ROA.
    pp_data: dict { ip_str: prefix_str }
    roa_v4_tree / roa_v6_tree: dict { prefix: [max_length1, max_length2, ...] }
    """
    pp_results = {}

    for ip_str, prefix_str in pp_data.items():
        try:
            prefix_obj = ipaddress.ip_network(prefix_str)
        except ValueError:
            continue  # skip invalid prefix

        roa_tree = roa_v4_tree if prefix_obj.version == 4 else roa_v6_tree
        results = []
        found = False

        # Step 1: 直接匹配该前缀
        if prefix_str in roa_tree:
            for roa_entry in roa_tree[prefix_str]:
                results.append({
                    'protected': True,
                    'roa_prefix': prefix_str,
                    'max_length': roa_entry
                })
            found = True

        if not found:
            parents = get_all_parents(roa_tree, prefix_str)
            for parent in parents:
                for parent_max_len in roa_tree[parent]:
                    parent_network = ipaddress.ip_network(parent)
                    if prefix_obj.subnet_of(parent_network) and prefix_obj.prefixlen <= parent_max_len:
                        results.append({
                            'protected': True,
                            'roa_prefix': parent,
                            'max_length': parent_max_len
                        })
                        found = True
                        break
                if found:
                    break

        if not results:
            results.append({'protected': False})
        pp_results[prefix_str] = results
    return pp_results

import ipaddress

def check_nameserver_roa(ns_prefixes, roa_v4_tree, roa_v6_tree):
    """
    Check ROA protection for nameserver IPs.
    Input:
        ns_prefixes: {zone: {ns: {ip: prefix}}}
    Output:
        {zone: {ns: {ip: [ {'protected': bool, 'roa_prefix': str, 'max_length': int}, ... ]}}}
    """
    zone_results = {}

    for zone, ns_map in ns_prefixes.items():
        zone_results[zone] = {}

        for ns, ip_map in ns_map.items():
            zone_results[zone][ns] = {}

            for ip_str, prefix_str in ip_map.items():
                results = []
                if prefix_str is None:
                    zone_results[zone][ns][ip_str] = [{'protected': False}]
                    continue

                ip_net = ipaddress.ip_network(prefix_str, strict=False)
                roa_tree = roa_v4_tree if ip_net.version == 4 else roa_v6_tree
                found = False

                # 精确匹配
                if prefix_str in roa_tree:
                    for max_len in roa_tree[prefix_str]:
                        results.append({
                            'protected': True,
                            'roa_prefix': prefix_str,
                            'max_length': max_len
                        })
                    found = True

                # 父前缀匹配
                if not found:
                    parents = get_all_parents(roa_tree, prefix_str)
                    for parent in parents:
                        for parent_max_len in roa_tree[parent]:
                            parent_net = ipaddress.ip_network(parent)
                            if ip_net.subnet_of(parent_net) and ip_net.prefixlen <= parent_max_len:
                                results.append({
                                    'protected': True,
                                    'roa_prefix': parent,
                                    'max_length': parent_max_len
                                })
                                found = True
                                break
                        if found:
                            break

                if not results:
                    results.append({'protected': False})

                zone_results[zone][ns][ip_str] = results

    return zone_results


if __name__ == "__main__":

    date_str = "20251106"
    tree_v4, tree_v6 = download_and_extract_pfx2as(date_str)

    # Load your DNSSEC measurement results
    with open('../result/dnssec_measurement.json', 'r', encoding='utf-8') as f:
        total_dns_node = json.load(f)
    print(f"Total DNS nodes: {len(total_dns_node)}")
    pp_prefixes = map_pp_ips_to_prefix(total_dns_node, tree_v4, tree_v6)
    ns_prefixes = map_ns_ips_to_prefix(total_dns_node, tree_v4, tree_v6)

    vrps_directory = f"../validated_ROA/{date_str}/"
    roa_v4_tree, roa_v6_tree = extract_vrps_information(vrps_directory)

    pp_results = {}
    nameserver_results = {}
    for pp in total_dns_node:
        print(f"Checking PP {pp}...")
        # Check PP IP protection
        pp_protection = check_pp_roa(pp_prefixes[pp], roa_v4_tree, roa_v6_tree)
        pp_results[pp] = pp_protection
        nameserver_protection = check_nameserver_roa(ns_prefixes[pp], roa_v4_tree, roa_v6_tree)
        nameserver_results[pp] = nameserver_protection

    with open(f"../result/pp_roa_coverage.json", 'w') as f:
        json.dump(pp_results, f, indent=2)
    with open(f"../result/nameserver_roa_coverage.json", 'w') as f:
        json.dump(nameserver_results, f, indent=2)
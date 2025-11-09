import os
import dns.resolver
import re
import requests
import json
from datetime import date
import time
from collections import defaultdict

def get_nameserver_dict():
    # Ensure the output directory exists
    result_dir = "../result/dns_resolver/"
    os.makedirs(result_dir, exist_ok=True)
    # Step 1: Fetch HTML from the main page
    BASE_URL = "https://public-dns.info/"
    print(f"Fetching HTML from {BASE_URL} ...")
    try:
        html = requests.get(BASE_URL, timeout=10).text
    except Exception as e:
        print(f"[x] Failed to fetch main page: {e}")
        exit(1)

    # Step 2: Extract country codes and names
    # Example: <a href="/nameserver/cn.html">China</a>
    pattern = r'href="/nameserver/([a-z]{2,3})\.html">(.+?)</a>'
    matches = re.findall(pattern, html)
    country_code_name_pairs = [(code, name) for code, name in matches]
    print(f"Extracted {len(country_code_name_pairs)} country/region entries")

    # Step 3: Fetch each country's DNS JSON data
    country_ns_dict = defaultdict(list)

    for code, name in country_code_name_pairs:
        url = f"{BASE_URL}nameserver/{code}.json"
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                # Extract IP addresses if present
                country_ns_dict[name] = [entry["ip"] for entry in data if "ip" in entry]
                print(f"[✓] {name}: {len(country_ns_dict[name])} nameservers")
            else:
                print(f"[!] Failed: {name} ({url}) - HTTP {response.status_code}")
        except Exception as e:
            print(f"[x] Error downloading {url}: {e}")
        time.sleep(0.5)  # Sleep to avoid rate limiting

    # Step 4: Save results to a JSON file
    output_path = "../result/dns_resolver/dns_nameservers_by_country.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(country_ns_dict, f, indent=2, ensure_ascii=False)

    print(f"✅ Done! Results saved to {output_path}")

def extract_valid_nameserver():
    # 加载已有的 JSON 文件
    with open("../result/dns_resolver/dns_nameservers_by_country.json", "r") as f:
        country_ns_dict = json.load(f)

    # 存储每个国家可用的一个 resolver
    working_resolvers = {}

    # 对每个国家遍历其 nameserver IP 列表
    for country, ip_list in country_ns_dict.items():
        print(f"Testing {country}...")
        for ip in ip_list:
            try:
                resolver = dns.resolver.Resolver()
                resolver.nameservers = [ip]
                resolver.timeout = 2
                resolver.lifetime = 4
                answer = resolver.resolve("rpki.roa.net", "A")
                if answer:
                    print(f"  ✓ Found working resolver for {country}: {ip}")
                    if country not in working_resolvers:
                        working_resolvers[country] = []
                    working_resolvers[country].append(ip)
                    if len(working_resolvers[country]) > 11:
                        break
            except Exception as e:
                continue  # 尝试下一个 IP
        if country not in working_resolvers:
            print(f"  ✗ No working resolver found for {country}")

    # 保存结果
    with open("../result/dns_resolver/working_dns_resolvers.json", "w") as f:
        json.dump(working_resolvers, f, indent=2)

def measurement_worldwide():
    today = date.today()
    md_str = today.strftime("%y%m%d")
    with open(f'../result/pp_list_{md_str}.json', 'r', encoding='utf-8') as f:
        PP_url = json.load(f)
    with open('../result/dns_resolver/working_dns_resolvers.json', 'r', encoding='utf-8') as f:
        working_dns_resolvers = json.load(f)
    print(f"Working resolvers: {len(working_dns_resolvers)}")

    PP_ip_dict = {}
    for pp in PP_url:
        PP_ip_dict[pp] = {}
    print("pp numbers:" + str(len(PP_ip_dict)))
    for ns in PP_ip_dict:
        print(f"Querying nameserver: {ns}")
        for country in working_dns_resolvers:
            country_results = {}
            # print(f"  Testing resolvers in {country}...")
            count = 0

            for resolver_ip in working_dns_resolvers[country]:
                try:
                    resolver = dns.resolver.Resolver()
                    resolver.nameservers = [resolver_ip]
                    resolver.timeout = 2
                    resolver.lifetime = 4
                    answers = resolver.resolve(ns, 'A')
                    resolved_ips = [rdata.address for rdata in answers]
                    country_results[resolver_ip] = resolved_ips
                    count += 1
                    if count >= 3:
                        break

                except Exception as e:
                    country_results[resolver_ip] = None
            PP_ip_dict[ns][country] = country_results


    with open(f'../result/dns_resolver/pp_resolver_{md_str}.json', 'w', encoding='utf-8') as f:
        json.dump(PP_ip_dict, f, indent=2)


if __name__ == '__main__':
    get_nameserver_dict()
    extract_valid_nameserver()
    measurement_worldwide()
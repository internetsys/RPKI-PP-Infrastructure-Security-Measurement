import os
from urllib import parse
import ipaddress
from collections import defaultdict
from urllib.request import urlretrieve

rir_urls = {
        'apnic': 'https://ftp.apnic.net/stats/apnic/delegated-apnic-extended-latest',
        'arin': 'https://ftp.arin.net/pub/stats/arin/delegated-arin-extended-latest',
        'ripe': 'https://ftp.ripe.net/pub/stats/ripencc/delegated-ripencc-extended-latest',
        'lacnic': 'https://ftp.lacnic.net/pub/stats/lacnic/delegated-lacnic-extended-latest',
        'afrinic': 'https://ftp.afrinic.net/pub/stats/afrinic/delegated-afrinic-extended-latest',
    }

def download_delegated():
    # 文件下载目标文件夹
    os.makedirs('../data/delegated', exist_ok=True)
    # 下载所有文件
    for rir, url in rir_urls.items():
        local_path = f'../data/delegated/{rir}.txt'
        print(f"Downloading {rir}...")
        urlretrieve(url, local_path)

def count_delegated_ip():
    ipv4_set = set()
    ipv6_set = set()
    for rir in rir_urls.keys():
        with open(f'../data/delegated/{rir}.txt', 'r') as f:
            for line in f:
                if line.startswith('#'):
                    continue
                parts = line.strip().split('|')
                if len(parts) < 7:
                    continue
                registry, cc, ip_type, start, value, date, status = parts[:7]
                if status not in ('allocated', 'assigned'):
                    continue
                try:
                    if ip_type == 'ipv4':
                        count = int(value)
                        start_ip = ipaddress.IPv4Address(start)
                        end_ip = ipaddress.IPv4Address(int(start_ip) + count - 1)
                        nets = ipaddress.summarize_address_range(start_ip, end_ip)
                        ipv4_set.update(nets)
                    elif ip_type == 'ipv6':
                        prefix_len = int(value)
                        net = ipaddress.IPv6Network(f"{start}/{prefix_len}", strict=False)
                        ipv6_set.add(net)
                except Exception as e:
                    print(f"Error parsing line: {line.strip()}")
                    print(e)
                    continue
    # 合并重复/重叠地址段
    ipv4_collapsed = list(ipaddress.collapse_addresses(ipv4_set))
    ipv6_collapsed = list(ipaddress.collapse_addresses(ipv6_set))
    # 统计地址数量
    total_ipv4 = sum(net.num_addresses for net in ipv4_collapsed)
    total_ipv6 = sum(net.num_addresses for net in ipv6_collapsed)
    return total_ipv4, total_ipv6

def extract_vrps_information(directory):
    TOTAL_IPV4_SPACE, TOTAL_IPV6_SPACE = count_delegated_ip()
    # 每个PP的前缀列表
    pp_ipv4_prefixes = defaultdict(list)
    pp_ipv6_prefixes = defaultdict(list)
    # 每个PP合并后占用的IP数量
    pp_ipv4_address_space = {}
    pp_ipv6_address_space = {}
    for root, dirs, files in os.walk(directory):
        for file in files:
            file_path = os.path.join(root, file)
            with open(file_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
                for line in lines[1:]:
                    tmp_list = line.strip().split(",")
                    if len(tmp_list) < 3:
                        continue
                    url = tmp_list[0]
                    prefix = tmp_list[2]
                    host_name = parse.urlparse(url).hostname
                    net = ipaddress.ip_network(prefix, strict=False)
                    if isinstance(net, ipaddress.IPv4Network):
                        pp_ipv4_prefixes[host_name].append(net)
                    if isinstance(net, ipaddress.IPv6Network):
                        pp_ipv6_prefixes[host_name].append(net)
    for pp, nets in pp_ipv4_prefixes.items():
        # 合并重叠/包含的网络
        collapsed = ipaddress.collapse_addresses(nets)
        total_ipv4_ips = sum(net.num_addresses for net in collapsed)
        pp_ipv4_address_space[pp] = {
            "total_ips": total_ipv4_ips,
            "total_percentage": total_ipv4_ips / TOTAL_IPV4_SPACE
        }

    for pp, nets in pp_ipv6_prefixes.items():
        collapsed = ipaddress.collapse_addresses(nets)
        total_ipv6_ips = sum(net.num_addresses for net in collapsed)
        pp_ipv6_address_space[pp] = {
            "total_ips": total_ipv6_ips,
            "total_percentage": total_ipv6_ips / TOTAL_IPV6_SPACE
        }
    # 统计所有PP加起来占用的IP空间（合并所有前缀再collapse）
    all_ipv4_prefixes = []
    for nets in pp_ipv4_prefixes.values():
        all_ipv4_prefixes.extend(nets)

    all_ipv6_prefixes = []
    for nets in pp_ipv6_prefixes.values():
        all_ipv6_prefixes.extend(nets)

    collapsed_all_ipv4 = list(ipaddress.collapse_addresses(all_ipv4_prefixes))
    total_all_ipv4_ips = sum(net.num_addresses for net in collapsed_all_ipv4)
    overall_ipv4_percentage = total_all_ipv4_ips / TOTAL_IPV4_SPACE
    for pp in pp_ipv4_address_space:
        pp_ipv4_address_space[pp]["roa_percentage"] = pp_ipv4_address_space[pp]["total_ips"] / total_all_ipv4_ips

    collapsed_all_ipv6 = list(ipaddress.collapse_addresses(all_ipv6_prefixes))
    total_all_ipv6_ips = sum(net.num_addresses for net in collapsed_all_ipv6)
    overall_ipv6_percentage = total_all_ipv6_ips / TOTAL_IPV6_SPACE
    for pp in pp_ipv6_address_space:
        pp_ipv6_address_space[pp]["roa_percentage"] = pp_ipv6_address_space[pp]["total_ips"] / total_all_ipv6_ips

    print("ipv4 roa coverage: " + str(overall_ipv4_percentage))
    print("ipv4 ip address: " + str(total_all_ipv4_ips))
    print("ipv6 roa coverage: " + str(overall_ipv6_percentage))
    print("ipv6 ip address: " + str(total_all_ipv6_ips))
    return pp_ipv4_address_space, pp_ipv6_address_space, pp_ipv4_prefixes, pp_ipv6_prefixes, total_all_ipv4_ips,total_all_ipv6_ips

def rrdp_to_rsync_transfer(target_list):
    rsync_to_rrdp_map = {"rpki-repository.haruue.net": "rpki-publication.haruue.net","cloudie-repo.rpki.app": "cloudie.rpki.app","rpki.ripe.net": "rrdp.ripe.net","rpki.sub.apnic.net": "rrdp.sub.apnic.net","rpki.apnic.net": "rrdp.apnic.net","rpki.afrinic.net": "rrdp.afrinic.net","r.magellan.ipxo.com": "magellan.ipxo.com","repository.lacnic.net": "rrdp.lacnic.net","rpki-rps.arin.net": "rrdp-rps.arin.net","rsync.krill.nlnetlabs.nl": "rrdp.krill.nlnetlabs.nl","rpki-repo.as207960.net": "rpki.as207960.net","rpki-rsync.us-east-2.amazonaws.com": "rpki-rrdp.us-east-2.amazonaws.com","rpki.arin.net": "rrdp.arin.net","rsync.paas.rpki.ripe.net": "rrdp.paas.rpki.ripe.net","rsync.rp.ki": "rrdp.rp.ki","rpkica.twnic.tw": "rrdp.twnic.tw","rpki-rsync.mnihyc.com": "rpki-rrdp.mnihyc.com",}
    result_list = []
    for pp_name in target_list:
        flag = True
        for iter_pp in rsync_to_rrdp_map:
            if pp_name == rsync_to_rrdp_map[iter_pp]:
                result_list.append(iter_pp)
                flag = False
        if flag:
            result_list.append(pp_name)
    return result_list

def calculate_target_list(target_list, pp_ipv4_prefixes, pp_ipv6_prefixes, total_all_ipv4_ips,total_all_ipv6_ips):
    targeted_ipv4_prefix = []
    targeted_ipv6_prefix = []
    for pp_name in pp_ipv4_prefixes:
        if pp_name in target_list:
            targeted_ipv4_prefix.extend(pp_ipv4_prefixes[pp_name])
    collapsed_target_ipv4 = list(ipaddress.collapse_addresses(targeted_ipv4_prefix))
    total_target_ipv4_ips = sum(net.num_addresses for net in collapsed_target_ipv4)
    target_ipv4_percentage = total_target_ipv4_ips / total_all_ipv4_ips
    for pp_name in pp_ipv6_prefixes:
        if pp_name in target_list:
            targeted_ipv6_prefix.extend(pp_ipv6_prefixes[pp_name])
    collapsed_target_ipv6 = list(ipaddress.collapse_addresses(targeted_ipv6_prefix))
    total_target_ipv6_ips = sum(net.num_addresses for net in collapsed_target_ipv6)
    target_ipv6_percentage = total_target_ipv6_ips / total_all_ipv6_ips
    return target_ipv4_percentage, target_ipv6_percentage

dns_resolution_subprefix_vurnerable_pps = []
download_subprefix_vurnerable_pps = [   ]

if __name__ == '__main__':
    download_delegated()
    date_str = "20251106"
    vrps_directory = f"../validated_ROA/{date_str}"
    pp_ipv4_address_space, pp_ipv6_address_space, pp_ipv4_prefixes, pp_ipv6_prefixes, total_all_ipv4_ips,total_all_ipv6_ips = extract_vrps_information(vrps_directory)
    print(pp_ipv4_address_space)
    print(pp_ipv6_address_space)
    dns_vurnerable_pps = rrdp_to_rsync_transfer(dns_resolution_subprefix_vurnerable_pps)
    download_vurnerable_pps = rrdp_to_rsync_transfer(download_subprefix_vurnerable_pps)
    dns_ipv4_perc, dns_ipv6_perc = calculate_target_list(
        dns_vurnerable_pps, pp_ipv4_prefixes, pp_ipv6_prefixes,
        total_all_ipv4_ips, total_all_ipv6_ips
    )
    print(f"DNS-resolution vulnerable PPs cover: IPv4 {dns_ipv4_perc:.4%}, IPv6 {dns_ipv6_perc:.4%}")

    dl_ipv4_perc, dl_ipv6_perc = calculate_target_list(
        download_vurnerable_pps, pp_ipv4_prefixes, pp_ipv6_prefixes,
        total_all_ipv4_ips, total_all_ipv6_ips
    )
    print(f"Download vulnerable PPs cover: IPv4 {dl_ipv4_perc:.4%}, IPv6 {dl_ipv6_perc:.4%}")










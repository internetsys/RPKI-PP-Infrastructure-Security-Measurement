from ipwhois import IPWhois
import json
import time
import os
import requests

def get_pp_info():
    # Predefined mapping of Publication Points (PPs) and their IP addresses
    data = {
        'rpki.roa.net': ['62.133.35.21'],
        'rpki01.hel-fi.rpki.win': ['37.27.51.34'],
        'repo-rpki.idnic.net': ['116.193.188.25'],
        'rpki-pp.com': ['155.138.227.159'],
        'magellan.ipxo.com': [
            '104.26.14.136', '104.26.15.136', '172.67.73.125',
            '188.114.98.0', '188.114.98.226', '188.114.98.228',
            '188.114.99.0', '188.114.99.226', '188.114.99.228'
        ],
        'rpki.zappiehost.com': ['95.211.63.25'],
        'ca.rg.net': ['198.180.152.6'],
        'repo.kagl.me': ['104.37.40.237'],
        'rpki.multacom.com': ['64.69.32.130'],
        'krill.accuristechnologies.ca': ['96.126.104.114'],
        'rpki-repo.registro.br': ['200.160.2.50'],
        'rrdp.arin.net': ['199.212.0.149', '199.5.26.149', '199.71.0.149'],
        'krill.stonham.uk': ['104.21.65.104', '172.67.162.83'],
        'rpki.xindi.eu': ['91.207.120.40'],
        'rrdp-rps.arin.net': ['199.212.0.148', '199.5.26.148', '199.71.0.148'],
        'rrdp.apnic.net': ['104.18.235.68', '104.18.236.68'],
        'ca.nat.moe': ['208.167.242.134'],
        'rpki-01.pdxnet.uk': ['168.119.49.138'],
        'rpki.folf.systems': ['45.79.192.20'],
        'rrdp.ripe.net': ['104.18.3.210', '104.18.2.210'],
        'rpki.admin.freerangecloud.com': ['23.154.81.122'],
        'chloe.sobornost.net': ['46.23.94.25'],
        'rpki.cernet.edu.cn': ['1.51.6.3'],
        'rpki-rrdp.us-east-2.amazonaws.com': [
            '13.33.183.90', '13.33.183.118', '13.33.183.11', '13.33.183.97'
        ],
        '0.sb': ['185.255.55.88'],
        'rpki.nellicus.net': ['23.131.172.35'],
        'rpki.sailx.co': ['208.82.103.214'],
        'rrdp.sub.apnic.net': ['104.18.236.68', '104.18.235.68'],
        'rpki.tools.westconnect.ca': ['23.129.32.54'],
        'sakuya.nat.moe': ['141.193.21.22'],
        'rpki-repository.nic.ad.jp': ['192.41.192.150', '192.41.192.154'],
        'rpki.luys.cloud': [
            '45.154.214.128', '8.210.250.129', '45.145.75.91',
            '45.151.132.252', '47.242.218.87', '45.151.132.140',
            '150.129.41.52', '45.151.132.196', '8.210.32.31'
        ],
        'rrdp.krill.nlnetlabs.nl': ['128.140.98.85'],
        'krill.rg.net': ['198.180.152.62'],
        'rpki.cnnic.cn': ['218.241.105.61', '42.83.145.17'],
        'krill.uta.ng': ['103.151.111.105'],
        'krill.syd-au.infininet.com.au': ['103.248.50.29'],
        'rpki.apernet.io': ['141.164.40.93'],
        'krill.ca-bc-01.ssmidge.xyz': ['23.156.104.131'],
        'rpki.leitecastro.com': ['23.147.168.5'],
        'rpki.rand.apnic.net': ['203.133.248.19'],
        'krill.stonham.info': ['192.168.3.109'],
        'rpki.zsq.im': ['47.76.170.24'],
        'rrdp.afrinic.net': ['172.67.204.196', '104.21.34.118'],
        'rpki-rrdp.warpnet.xyz': ['51.79.145.241'],
        'cloudie.rpki.app': ['185.121.168.41'],
        'rpki.athene-center.net': ['45.155.128.16'],
        'rov-measurements.nlnetlabs.net': ['64.225.72.59'],
        'rpki-rrdp.mnihyc.com': ['104.21.23.24', '172.67.208.113'],
        'rrdp.rp.ki': ['44.222.21.1'],
        'rpki.owl.net': ['5.161.48.81'],
        'rrdp.lacnic.net': ['172.233.169.23', '172.233.4.134'],
        'rpki.cc': ['45.79.147.88'],
        'rpki.komorebi.network': ['164.132.160.209'],
        'rpki-publication.haruue.net': [
            '104.21.112.1', '104.21.16.1', '104.21.32.1', '104.21.33.146',
            '104.21.48.1', '104.21.64.1', '104.21.80.1', '104.21.96.1', '172.67.146.105'
        ],
        'rpki.sunoaki.net': ['51.254.198.236'],
        'rpki.pudu.be': ['64.187.208.51'],
        'rpki.qs.nu': ['95.216.140.6'],
        'rrdp.paas.rpki.ripe.net': ['104.18.31.95', '104.18.30.95'],
        'rrdp.twnic.tw': ['103.235.88.190'],
        'rrdp.rpki.tianhai.link': ['43.128.240.33'],
        'pub.krill.ausra.cloud': ['69.197.130.134'],
        'rpki.sn-p.io': ['146.112.61.106', '49.13.123.253'],
        'rpki.as207960.net': ['45.129.95.254']
    }

    # Result dictionary for ASN and organization info
    pp_as_info = {}

    def query_asn(ip):
        """Perform RDAP lookup for a given IP to get ASN and organization."""
        try:
            obj = IPWhois(ip)
            res = obj.lookup_rdap(depth=1)
            asn = res.get('asn')
            org = res.get('asn_description')
            return asn, org
        except Exception as e:
            print(f"[!] Error querying IP {ip}: {e}")
            return None, None

    # Query ASN info for all IPs of each PP
    for pp, ip_list in data.items():
        pp_as_info[pp] = {}
        for ip in ip_list:
            print(f"[+] Looking up ASN for {ip} ...")
            asn, org = query_asn(ip)
            pp_as_info[pp][ip] = {'asn': asn, 'org': org}
            time.sleep(1.5)  # Delay to avoid RDAP rate limits

    # Save lookup results
    result_dir = "../result/CDN/"
    os.makedirs(result_dir, exist_ok=True)
    with open('../result/CDN/pp_as_info.json', 'w', encoding='utf-8') as f:
        json.dump(pp_as_info, f, indent=2, ensure_ascii=False)

    print("\n✅ All RDAP lookups completed. Results saved to pp_as_info.json.")


# Common CDN provider name keywords
CDN_KEYWORDS = [
    'Cloudflare', 'Akamai', 'Fastly', 'Amazon', 'Google', 'CDNetworks',
    'EdgeCast', 'StackPath', 'Alibaba', 'G-Core', 'Bunny', 'Verizon'
]

def is_cdn(org_name):
    """Check if an organization name matches any known CDN keyword."""
    if not isinstance(org_name, str):
        return False
    return any(cdn.lower() in org_name.lower() for cdn in CDN_KEYWORDS)


def find_cdn_pps(json_file_path):
    """Identify which PPs are hosted on CDN networks based on ASN/Org info."""
    with open(json_file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    cdn_pps = {}

    for pp, ip_info in data.items():
        for ip, meta in ip_info.items():
            org = meta.get("org", "")
            if is_cdn(org):
                cdn_pps[pp] = {
                    "ip": ip,
                    "asn": meta.get("asn"),
                    "org": org
                }

    return cdn_pps


# CDN fingerprint hints in HTTP headers
CDN_HINTS = {
    "Cloudflare": ["server: cloudflare", "cf-ray", "cf-cache-status"],
    "Amazon": ["x-amz-cf-id", "via: cloudfront", "server: AmazonS3"],
    "Akamai": ["server: AkamaiGHost", "via: akamai"],
    "Fastly": ["via: Fastly", "x-served-by", "x-cache"],
    "Alibaba": ["x-aliyun-id", "x-edge-location"],
}

def detect_cdn_from_headers(headers):
    """Inspect HTTP headers to infer CDN provider."""
    header_lines = [f"{k.lower()}: {v.lower()}" for k, v in headers.items()]
    for cdn, markers in CDN_HINTS.items():
        for marker in markers:
            if any(marker in line for line in header_lines):
                return cdn
    return "Unknown"

def check_https_header(domain, path="/repo/notification.xml"):
    """Send a HEAD request and attempt to detect CDN provider from headers."""
    url = f"https://{domain}{path}"
    try:
        response = requests.head(url, timeout=5, allow_redirects=True)
        cdn = detect_cdn_from_headers(response.headers)
        return cdn, response.status_code
    except Exception as e:
        return f"Error: {str(e)}", None


# Example usage
if __name__ == "__main__":
    get_pp_info()
    cdn_results = find_cdn_pps("../result/CDN/pp_as_info.json")
    print("PPs hosted on CDN providers:")
    for pp, info in cdn_results.items():
        print(f"{pp}: {info}")
    for pp in cdn_results:
        cdn, status = check_https_header(pp)
        print(f"{pp:35} -> CDN: {cdn}, HTTP status: {status}")

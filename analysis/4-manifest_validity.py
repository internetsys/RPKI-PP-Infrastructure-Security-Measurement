import re
import os
import json
import statistics
from datetime import datetime
from asn1crypto import cms

def parse_mft_validity_regex(path):
    """解析单个 MFT 文件，返回有效期小时数"""
    with open(path, "rb") as f:
        der_data = f.read()

    content_info = cms.ContentInfo.load(der_data)
    signed_data = content_info['content']
    encap_bytes = signed_data['encap_content_info']['content'].native  # bytes

    times = re.findall(rb'(\d{14}Z)', encap_bytes)
    if len(times) < 2:
        raise ValueError(f"Cannot find thisUpdate / nextUpdate in manifest: {path}")

    this_update = datetime.strptime(times[0].decode(), "%Y%m%d%H%M%SZ")
    next_update = datetime.strptime(times[1].decode(), "%Y%m%d%H%M%SZ")
    validity_hours = (next_update - this_update).total_seconds() / 3600

    return validity_hours

def find_mft_files(directory):
    """递归查找目录下所有 .mft 文件"""
    mft_files = []
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.endswith('.mft'):
                mft_files.append(os.path.join(root, file))
    return mft_files

def extract_mft_validity_by_pp():
    """返回 PP -> MFT 相对路径 -> 有效期小时数字典"""
    rir_list = ["afrinic", "apnic", "arin", "lacnic", "ripencc"]
    pp_dict = {}
    date_str = "20250801"
    year = date_str[:4]
    month = date_str[4:6]
    day = date_str[6:8]
    date_path = f"{year}/{month}/{day}"

    for rir in rir_list:
        rir_dir_list = [f"../extracted_snapshots/{rir}/{rir}.tal/{date_path}/out/rta/validated/",f"../extracted_snapshots/{rir}/{rir}.tal/{date_path}/out/rta/unvalidated/"]
        for rir_dir in rir_dir_list:
            for pp_name in os.listdir(rir_dir):
                pp_path = os.path.join(rir_dir, pp_name)
                if not os.path.isdir(pp_path):
                    continue

                pp_name = re.sub(r':\d+$', '', pp_name)
                pp_name = re.sub(r'-\d+$', '', pp_name)
                if pp_name not in pp_dict:
                    pp_dict[pp_name] = {}

                mft_files = find_mft_files(pp_path)
                for mft_file in mft_files:
                    try:
                        validity_hours = parse_mft_validity_regex(mft_file)
                        # 以 PP 目录为基准，生成相对路径
                        mft_key = os.path.relpath(mft_file, pp_path).replace("\\", "/")
                        pp_dict[pp_name][mft_key] = validity_hours
                    except Exception as e:
                        print(f"Error parsing {mft_file}: {e}")
    return pp_dict

def save_mft_validity_file():
    # 调用
    validity_dict = extract_mft_validity_by_pp()
    # 保存为 JSON 文件
    output_file = "../result/mft_validity.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(validity_dict, f, indent=2)
    print(f"save succeed: {output_file}")

import matplotlib.pyplot as plt

def print_mft_median():
    # 读取存储的 mft_validity.json
    with open("../result/mft_validity.json", "r", encoding="utf-8") as f:
        validity_dict = json.load(f)

    print(f"Total PPs: {len(validity_dict)}")

    pp_median_validity = {}
    for pp_name, mft_dict in validity_dict.items():
        validities = list(mft_dict.values())
        if not validities:
            continue
        median_val = statistics.median(validities)
        pp_median_validity[pp_name] = [median_val, len(validities)]

    # 定义 RIR 名称关键字
    rir_keywords = ["rrdp.afrinic.net", "rrdp.apnic.net", "rrdp.arin.net", "rrdp.lacnic.net", "rrdp.ripe.net"]

    # 分类数据
    rir_x, rir_y = [], []
    non_rir_x, non_rir_y = [], []

    for pp_name, (median_val, count) in pp_median_validity.items():
        if any(k in pp_name.lower() for k in rir_keywords):
            rir_x.append(count)
            rir_y.append(median_val)
        else:
            non_rir_x.append(count)
            non_rir_y.append(median_val)

        # 设置字体和样式
    plt.rcParams.update({
        "font.size": 18,
        "axes.labelsize": 18,
        "axes.titlesize": 18,
        "legend.fontsize": 18,
        "xtick.labelsize": 18,
        "ytick.labelsize": 18
    })

    # 绘制散点图
    plt.figure(figsize=(8, 5))
    plt.scatter(non_rir_x, non_rir_y, color='blue', s=80, label='non-RIR PPs', alpha=0.8, edgecolors='k')
    plt.scatter(rir_x, rir_y, color='red', s=80, label='RIR PPs', alpha=0.8, edgecolors='k')

    plt.xlabel("# Manifests in PP")
    plt.ylabel("Median Manifest Validity (hours)")
    plt.legend(frameon=True, loc='best')
    plt.grid(True, linestyle='--', linewidth=0.7)
    plt.tight_layout()
    plt.show()


def print_mft_counts():
    with open("../result/mft_validity.json", "r", encoding="utf-8") as f:
        validity_dict = json.load(f)
    print(f"Total PPs: {len(validity_dict)}")

    # 保留每个 PP 所有 manifest 的有效期
    pp_validities = {}
    for pp_name, mft_dict in validity_dict.items():
        validities = list(mft_dict.values())
        if not validities:
            continue
        pp_validities[pp_name] = validities

    print(f"Collected validity data for {len(pp_validities)} PPs.")
    return pp_validities


def caculate_median_validity(target_list, pp_validities):
    all_validities = []
    for pp in target_list:
        if pp in pp_validities:
            all_validities.extend(pp_validities[pp])

    if not all_validities:
        print("No matching manifests found for the target PPs.")
        return None

    median_val = statistics.median(all_validities)
    print(f"Target PPs: {len([pp for pp in target_list if pp in pp_validities])}")
    print(f"Total manifests considered: {len(all_validities)}")
    print(f"Overall median validity: {median_val:.2f}")
    return median_val


if __name__ == '__main__':
    save_mft_validity_file()
    print_mft_median()
    pp_median_validity = print_mft_counts()



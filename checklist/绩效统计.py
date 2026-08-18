# -*- coding: utf-8 -*-
import datetime
import os
import re
import subprocess

import openpyxl
import pandas as pd
import requests
import yaml
from pygerrit2 import GerritRestAPI, HTTPBasicAuth
import time

# 配置你的Gerrit服务器信息
GERRIT_URL = 'http://10.99.72.149:8080'
# GERRIT_USER = 'liuxinyu'
# GERRIT_PASSWORD = 'XVardDDzMF9xyfc03cxV7JxbiUkeoJ1C8I6bnFGNyg'
GERRIT_USER = 'admin'
GERRIT_PASSWORD = 'IYvGlhEbmzZzEjngHNqzRzyDlLChX18f+vKiKMhk/Q'

# 本地存储库的目录
LOCAL_REPO_DIR = 'D:\\Gerrit-precheck\\Pre-archiving-cmwtest'
# LOCAL_REPO_DIR = 'D:\\Gerrit-脚本\\test\\Pre-archiving-cmwtest'
try:
    auth = HTTPBasicAuth(GERRIT_USER, GERRIT_PASSWORD)
    rest = GerritRestAPI(GERRIT_URL, auth=auth)
except:
    print("登录失败，请检查gerrit 账号及httpassword密码是否一致！！！")
    exit(1)


def fetch_merge_changes():
    project_lists = rest.get(
        "/changes/?q=status:%s+project:%s+branch:master" % ("merge", "Pre-archiving-cmwtest"))
    if project_lists:
        return project_lists
    else:
        print('Failed to fetch changes:')
        return []


def fetch_all_changes():
    changes = []
    more_changes = True
    start = 0
    limit = 500  # 每次请求获取的记录数量

    while more_changes:
        # 构建查询参数
        # query = f"status:merged"
        start_date = "2026-4-29"
        end_date = "2026-5-15"
        query = f"status:merged mergedafter:{start_date} mergedbefore:{end_date}"
        params = {
            "q": query,
            "start": start,
            "n": limit
        }

        # 使用 rest 对象进行 GET 请求
        try:
            response = rest.get("/changes/", params=params)
            if response:
                changes = changes + response
                start += limit
            else:
                more_changes = False
        except:
            more_changes = False
    return changes


def write_to_excel(comments):
    # 创建一个新的工作簿
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Review Comments"

    # 写入表头
    headers = ["特性小组", "作者", "提交评审信息", "评审记录", "修改文件数", "详细文件列表"]
    sheet.append(headers)

    # 遍历评论数据并写入到 Excel
    for row in comments:
        try:
            sheet.append(row)
        except:
            print(row)
            row = [re.sub(r'[^\x20-\x7E]', '', item) for item in row]
            sheet.append(row)

    # 保存到 Excel 文件
    output_file = "review_comments.xlsx"
    if os.path.exists(output_file):
        os.remove(output_file)
    workbook.save(output_file)
    print(f"Comments exported to {output_file}")


def ret_user_module(user):
    module_file = open("user_list.yml", 'rb')
    module_data = module_file.read()
    module_file.close()
    data = yaml.safe_load(module_data)
    if data["module"].get(user.strip()) is not None:
        return data["module"].get(user.strip())
    else:
        return None


def merge_changes(changes, out_excel):
    excel_result = []
    result_command = []
    result_gerrit = []
    result_command_dir = {}
    result_gerrit_dir = {}
    # 初始化小组列表
    group_list = ["IP/VPN", "LAN", "ROUTE", "SUPPORT", "WAN", "系统", "自动化", "未查到对应特性小组",'SEC',"wlan",'开发']
    # 初始化计数器字典
    group_count = {group: 0 for group in group_list}
    # 初始化计数器字典
    group_count_file = {group: 0 for group in group_list}
    for i in range(len(changes)):
        # users_set_comments = set()
        users_set_comments = []
        users_set_comments_message = []
        users_set = set()
        change_command = rest.get("/changes/%s/comments" % changes[i]['change_id'])
        change_detail = rest.get("/changes/%s/detail" % changes[i]['change_id'])
        change_number = change_detail['_number']
        try:
            change_version = rest.get(
                "/changes/?q=%s&o=CURRENT_REVISION&o=CURRENT_COMMIT&o=CURRENT_FILES&o=DOWNLOAD_COMMANDS" % change_number)[
                -1]
        except:
            print("此评审信息获取异常", change_command)
            continue
        revision_id = change_version['current_revision']
        file_json = rest.get("/changes/%s/revisions/%s/files" % (changes[i]['change_id'], revision_id))
        file_list = list(file_json.keys())
        create_user = rest.get("/accounts/%s" % changes[i]['owner']['_account_id'])['username']
        user_module = ret_user_module(create_user)
        if not user_module:
            user_module = "未查到对应特性小组"
        group_count[user_module] += 1
        group_count_file[user_module] += len(file_list) - 1
        create_message = changes[i]['subject']
        if create_user in result_gerrit_dir.keys():
            result_gerrit_dir[create_user] = result_gerrit_dir[create_user] + file_list
        else:
            file_list.insert(0, user_module)
            result_gerrit_dir[create_user] = file_list
        for u in change_detail['labels']['Verified']['all']:
            users_set.add(u['username'])
        if change_command:
            formatted_comment = ''
            for file_path, comments in change_command.items():
                for comment in comments:
                    author_name = comment['author']['username']
                    if author_name != create_user:
                        # users_set_comments.append(author_name)
                        try:
                            line_number = comment['line']
                        except:
                            line_number = ''
                        message = comment['message']
                        if message.strip() != 'ok' and message.strip() != 'OK' and message.strip() != 'Done' and message not in users_set_comments_message:
                            users_set_comments_message.append(message)
                            users_set_comments.append(author_name)
                        formatted_comment = formatted_comment + f"评审人: {author_name}\n文件：{file_path}\n行数: {line_number}\n评审信息: {message}\n"
            excel_result.append([user_module, create_user, create_message, formatted_comment, str(len(file_list) - 1), '\n'.join(file_list)])

        else:
            excel_result.append([user_module, create_user, create_message, '无人评审，快速合入', str(len(file_list) - 1), '\n'.join(file_list)])
        if users_set_comments:
            for index, user_c in enumerate(users_set_comments):
                try:
                    users_set.remove(user_c)
                except:
                    print('没找到此人评价:', user_c, '评审id为：', change_number)
                if user_c in result_command_dir.keys():
                    result_command_dir[user_c]['有效评审'] = result_command_dir[user_c]['有效评审'] + 1
                    result_command_dir[user_c]['评价内容'].append(users_set_comments_message[index])
                else:
                    result_command_dir[user_c] = {'有效评审': 1,
                                                  '无效评审': 0,
                                                  '评价内容': [users_set_comments_message[index]]}
            for user in users_set:
                if user in result_command_dir.keys():
                    result_command_dir[user]['无效评审'] = result_command_dir[user]['无效评审'] + 1
                    result_command_dir[user]['评价内容'].append('')
                else:
                    result_command_dir[user] = {'有效评审': 0,
                                                '无效评审': 1,
                                                '评价内容': []}
        else:
            if users_set:
                for user in users_set:
                    if user in result_command_dir.keys():
                        result_command_dir[user]['无效评审'] = result_command_dir[user]['无效评审'] + 1
                        result_command_dir[user]['评价内容'].append('')
                    else:
                        result_command_dir[user] = {'有效评审': 0,
                                                    '无效评审': 1,
                                                    '评价内容': []}
    for gerrit in result_gerrit_dir:
        for z in result_gerrit_dir[gerrit][1:]:
            base_info = {
                '特性团队': result_gerrit_dir[gerrit][0],
                '姓名': gerrit,
                '涉及到的列表': z,
            }
            result_gerrit.append(base_info)
    for gerrit in result_command_dir:
        base_info = {
            '姓名': gerrit,
            '有评价评审数': result_command_dir[gerrit]['有效评审'],
            '无评价评审数': result_command_dir[gerrit]['无效评审'],
            '有评价的具体内容': '\n'.join(
    [x for x in result_command_dir[gerrit].get('评价内容', []) if x]
),
        }
        result_command.append(base_info)
    df = pd.DataFrame(result_gerrit)
    df_1 = pd.DataFrame(result_command)
    with pd.ExcelWriter(out_excel, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='提交评审文件记录', index=False)
        df_1.to_excel(writer, sheet_name='提交评审评价记录', index=False)
    print(f'分析完成，结果已保存到: {out_excel}')
    print("小组统计:")
    for group, count in group_count.items():
        print(f"{group}: {count}")
    for group, count in group_count_file.items():
        print(f"{group}: {count}")
    return excel_result


def job():
    print("Fetching open changes from Gerrit...")
    # changes = fetch_merge_changes()
    out_excel = '一季度绩效统计.xlsx'
    changes = fetch_all_changes()
    if changes:
        excel_result = merge_changes(changes, out_excel)
        write_to_excel(excel_result)
    print("Done.")


job()
if hasattr(rest, "session"):
    rest.session.close()
    print("关闭session")

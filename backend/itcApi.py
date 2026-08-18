# -*- coding:UTF-8 -*-
'''
Created on 2020-02-02
python3.6
@author: c19677
'''
from urllib import request, parse
#import pandas as pd
import binascii
import zipfile
import xml.dom.minidom
import os
import time
import re
import json
import datetime
import pandas as pd
import os
import re
import sys
import subprocess
import openpyxl
import requests
import json
import pandas as pd
import xml.etree.ElementTree as ET
from datetime import timedelta
import threading
import random
import subprocess
ITC_Carbon_Server = "10.154.243.45"
class itcTaskOperation:
    def __init__(self):
        #获取任务信息列表
        self.get_task_url = "http://Rdtest.h3c.com/api/consumer/sec/RdTestiTCTaskManageService_no/tasks"
        #获取任务脚本列表
        self.get_taskId_url = "http://Rdtest.h3c.com/api/consumer/sec/RdTestiTCTaskManageService_no/task/scripts"
        #获取任务信息
        self.get_task_byid_url = 'http://Rdtest.h3c.com/api/consumer/sec/RdTestiTCTaskManageService_no/task/info'
        self.ngScript_xml = 'D:\\\\ComwareCiScript1126\\NGScript.xlsx'
        self.task_xml = 'D:\\\\ComwareCiScript1126\\task.xlsx'
        self.headers = {
            'Accept': 'application/json, text/plain, */*',
            'Accept-Encoding': 'gzip, deflate',
            'Accept-Language': 'zh-CN,zh;q=0.9',
            'Connection': 'keep-alive',
            'Content-Length': '0',
            'Content-Type':'application/json'
        }

    def get_custom_task(self, taskName, pageSize = 2):
        queryData = {
            'pageNum': 0,
            'pageSize': pageSize,
            'taskNameList':[taskName],
            'sortBy': "taskId",
            'sortOrder': -1
        }
        response = requests.post(self.get_task_url, data=json.dumps(queryData), headers=self.headers,verify=False)
        try:
            # connect server
            result = response.json()["result"]
        except json.decoder.JSONDecodeError:
            print('Error:',response)
            result = []
        return result
    def get_task_byid(self, taskId):
        url = self.get_task_byid_url + f"?taskId={taskId}"
        # print("get_taskId_url:",url)
        response = requests.get(url, headers=self.headers, verify=False)
        try:
            # connect server
            # print(response.json())
            result = response.json()['basicInfo']
        except json.decoder.JSONDecodeError:
            print('Error:',response)
            result = []
        return result

    def get_task_scripts(self, taskId):
        """获取任务脚本列表（分页拉取，每页50000条）

        ITC API 不传 pageSize 时后端默认 10000，脚本数 > 10000 会丢失数据。
        此处分页循环拉取，每页 50000 条，直到取完 total 或返回空页。
        """
        PAGE_SIZE = 50000
        MAX_PAGES = 200  # 安全阀：最多200页（1000万条），防止无限循环

        def _fetch_page(page_num):
            """拉取单页并解析result为list，失败返回None"""
            params = {'taskId': taskId, 'pageNum': page_num, 'pageSize': PAGE_SIZE}
            try:
                resp = requests.get(url, params=params, headers=self.headers, verify=False, timeout=180)
                data = resp.json()
            except json.decoder.JSONDecodeError:
                print(f'ITC API JSON解析失败 taskId={taskId} pageNum={page_num}: {resp.text[:200]}')
                return None, 0
            except Exception as e:
                print(f'ITC API请求失败 taskId={taskId} pageNum={page_num}: {e}')
                return None, 0

            if 'result' not in data:
                message = data.get('message', '')
                print(f'ITC API无result taskId={taskId} pageNum={page_num}: keys={list(data.keys())}, message={message}')
                return None, 0

            result = data['result']
            total = data.get('total', 0) or 0
            if isinstance(result, list):
                return result, total
            elif isinstance(result, dict) and 'list' in result:
                return result['list'], total
            else:
                print(f'ITC API result格式异常 taskId={taskId} pageNum={page_num}: {type(result)}')
                return None, total

        url = self.get_taskId_url
        all_scripts = []
        total_reported = 0

        for page_num in range(MAX_PAGES):
            page_result, total_reported = _fetch_page(page_num)
            if page_result is None:
                # 首页失败：返回空；中途失败：返回已获取的（不丢已拉数据）
                if page_num == 0:
                    return []
                print(f'ITC API 第{page_num}页拉取失败，返回已获取 {len(all_scripts)}/{total_reported} 条')
                return all_scripts

            all_scripts.extend(page_result)

            # 结束条件：当前页为空 / 当前页 < pageSize（最后一页）/ 累计 >= total
            if len(page_result) == 0:
                break
            if len(page_result) < PAGE_SIZE:
                break
            if total_reported and len(all_scripts) >= total_reported:
                break

        return all_scripts

    # #获取
    # def
    def get_script_result(self, taskName, pageSize = 1):
        datalist = []
        datalist_script = []
        tasklist = self.get_custom_task(taskName ,pageSize = pageSize)
        print(tasklist)
        for task in tasklist:
            #if task['status'] == '执行完毕':
            if True:
                scriptlist = self.get_task_scripts(task['id'])
                for script in scriptlist:
                    if '千行百业场景化验证' in script['featureName']:
                        continue
                    if (script['resultTypeName'] == "NG" or script['resultTypeName'] == "ERROR") and script['scriptName'] not in datalist_script:
                        datalist_script.append(script['scriptName'])
                        data = {"featureName": script['featureName'], "scriptName": script['scriptName'], "ngReason": "脚本未运行通过;请检查", "taskId": task['id']}
                        datalist.append(data)
                    '''
                    elif script['resultTypeName'] == "OK" and script['unclearConfig'] == 1 and script['scriptName'] not in datalist_script:
                        datalist_script.append(script['scriptName'])
                        data = {"featureName": script['featureName'], "scriptName": script['scriptName'], "ngReason": "脚本运行通过;但是存在未清除告警", "taskId": task['id']}
                        datalist.append(data)
                    elif script['resultTypeName'] == "OK" and int(script['totalRunTime']) > 600 and script['scriptName'] not in datalist_script:
                        datalist_script.append(script['scriptName'])
                        data = {"featureName": script['featureName'], "scriptName": script['scriptName'], "ngReason": "脚本运行通过;但是运行时间超过10分钟", "taskId": task['id']}
                        datalist.append(data)
                    '''
        return datalist

    # ==================== 任务启动相关 ====================
    # 任务启动API配置
    ITC_SCHEDULER_SERVER = "http://rdtest.h3c.com"
    START_TASK_URL = "/kong/RdTestiTCSchedulerService/api/schedule/task/start"
    
    def start_task_old(self, taskid):
        """原有的启动任务方法（通过submit方式）"""
        for i in range(30):
            res = self.submit(ITC_Carbon_Server, "iTCTaskService", "startTask", taskid)
            print('----------------------------', res)
            if res.startswith("OK,1"):
                print("任务{}启动成功".format(taskid))
                return True
            elif res.startswith("OK,ServiceBusy"):
                print("任务启动繁忙，重试")
                time.sleep(10)
            else:
                return None
        return False

    def start_task(self, taskid, userid=None):
        """启动任务（通过Kong API）

        Args:
            taskid: 任务ID
            userid: 域账号（可选，默认使用配置账号）

        Returns:
            bool: True表示启动成功，False表示失败，None表示异常

        API文档:
            请求方式: POST
            请求URL: {address_prefix}/kong/RdTestiTCSchedulerService/api/schedule/task/start?taskId={taskId}
            请求头: x-Authenticated-Userid: 域账号
        """
        import time

        # 默认域账号
        if not userid:
            userid = "l18630"  # 默认使用当前用户

        # 构建请求URL
        url = f"{self.ITC_SCHEDULER_SERVER}{self.START_TASK_URL}?taskId={taskid}"

        # 构建请求头
        headers = {
            'Content-Type': 'application/json',
            'x-Authenticated-Userid': userid
        }

        # 重试机制（最多30次）
        for i in range(30):
            try:
                print('--------------------------', url, headers)
                response = requests.post(url, headers=headers, verify=False)
                print(f'[{i + 1}/30] 启动任务 {taskid} 响应: {response.status_code}')

                if response.status_code == 200:
                    try:
                        result = response.json()
                        print('--------------------------', result)
                        print('--------------------------', response)

                        # 处理不同类型的返回值
                        if isinstance(result, dict):
                            # 字典类型返回值
                            if result.get('success') or result.get('code') == 200 or result.get('status') == 'success':
                                print(f"任务 {taskid} 启动成功")
                                return True
                            elif result.get('message') and 'busy' in str(result.get('message')).lower():
                                print("任务启动繁忙，重试")
                                time.sleep(10)
                                continue
                            else:
                                print(f"任务启动失败: {result}")
                                return False
                        elif isinstance(result, str):
                            # 字符串类型返回值
                            if 'success' in result.lower() or 'ok' in result.lower() or result == '':
                                print(f"任务 {taskid} 启动成功（字符串响应）")
                                return True
                            elif 'busy' in result.lower():
                                print("任务启动繁忙，重试")
                                time.sleep(10)
                                continue
                            else:
                                print(f"任务启动响应: {result}")
                                # 空响应或OK响应也认为成功
                                return True
                        else:
                            # 其他类型（如int、list等）
                            print(f"任务 {taskid} 启动成功（其他类型响应: {type(result)}）")
                            return True
                    except json.decoder.JSONDecodeError:
                        # 返回非JSON，但HTTP状态码200，也认为是成功
                        response_text = response.text
                        print(f"响应内容: {response_text}")
                        if 'success' in response_text.lower() or 'ok' in response_text.lower() or not response_text:
                            print(f"任务 {taskid} 启动成功（HTTP 200）")
                            return True
                        else:
                            print(f"任务启动失败，响应内容: {response_text}")
                            return False

                elif response.status_code == 503:
                    # 服务繁忙
                    print("任务启动繁忙（503），重试")
                    time.sleep(10)
                    continue

                elif response.status_code == 401:
                    print("认证失败，请检查域账号")
                    return None

                else:
                    print(f"任务启动失败，HTTP状态码: {response.status_code}")
                    return False

            except requests.exceptions.Timeout:
                print("请求超时，重试")
                time.sleep(5)
                continue
            except requests.exceptions.RequestException as e:
                print(f"请求异常: {e}")
                time.sleep(5)
                continue

        print("达到最大重试次数，任务启动失败")
        return False


if __name__ == '__main__':
    test = itcTaskOperation()
    #test.del_ng_script('遍历任务_comware_B75_Custom_')
    #dataList = test.get_script_result('遍历_TB脚本优化V9_Simware9_V9_', pageSize = 100)
    #print(dataList)
    taskList = test.get_custom_task('遍历_TB脚本优化V9_Simware9_V9_', pageSize = 100)
    print(taskList)
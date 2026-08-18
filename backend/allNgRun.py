# -*- coding:UTF-8 -*-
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
import argparse

ITC_Carbon_Server = "10.154.243.45"
#ITC_Carbon_Server = "10.114.205.123"

import subprocess

def list_svn_files(svn_url):
    py_dir_list = []
    tcl_dir_list = []
    topo_dir_list = []
    svn_path = r"D:\RDTestClientData\Common\tools\apache_svn\bin\svn.exe"
    try:
        # 使用 svn list 命令列出文件
        result = subprocess.run([svn_path, 'list', '-R', svn_url], capture_output=True, text=True, check=True)
        # 将输出结果分行处理
        file_list = result.stdout.splitlines()
        for file_path in file_list:
            if file_path.endswith('.topox'):
                file_path = re.search(r'(.*/).*topox', file_path).group(1)[:-1]
                py_file_path = '(' + re.sub(r'/(?!.*\/)', ')', file_path)
                if py_file_path not in py_dir_list:
                    py_dir_list.append(py_file_path)
            elif file_path.endswith('topo') and file_path.count('/') >= 2:
                file_path = re.search(r'(.*/).*topo', file_path).group(1)[:-1]
                tcl_file_path = '(' + re.sub(r'/(?!.*\/)', ')', file_path)
                if tcl_file_path not in tcl_dir_list:
                    tcl_dir_list.append(tcl_file_path)
            topo_dir_list = py_dir_list + tcl_dir_list
        return topo_dir_list
    except subprocess.CalledProcessError as e:
        print(f"Error: {e}")

def custom_svn_files(svn_url):
    custom_dir_list = []
    #判断启动时间，18点之前启动，取当天0点至当前时间的修改；18点之后启动，取12点至当前时间的修改。
    current_time = datetime.datetime.now()
    svn_path = r"D:\RDTestClientData\Common\tools\apache_svn\bin\svn.exe"
    flag_time0 = int(current_time.strftime("%Y%m%d%H%M"))
    flag_time1 = int(current_time.strftime("%Y%m%d1800"))
    if flag_time0 < flag_time1:
        begin_time =current_time.strftime("%Y-%m-%dT00:00")
    else:
        begin_time = current_time.strftime("%Y-%m-%dT12:00")

    date = f"-r{{{begin_time}}}:HEAD"
    try:
        result = subprocess.run(
            [svn_path, 'log', svn_url, '-v', '--xml', date],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding='utf-8'
        )
        if result.returncode == 0:
            for line in result.stdout.splitlines():
                try:
                    if '</path>' in line and ('.topo' in line or '.topox' in line):
                        topo_file_path = re.search(r'.*DistributeSimware/(.*/).*[.topo|.topox]</path>', line).group(1)[:-1]
                        topo_file_path = '(' + re.sub(r'/(?!.*\/)', ')', topo_file_path)
                        if topo_file_path not in custom_dir_list:
                            print(topo_file_path)
                            custom_dir_list.append(topo_file_path)
                except AttributeError as e:
                    print(f'存在未匹配报错，请查看详细svn log:{e}')
                    continue
        return custom_dir_list
    except subprocess.CalledProcessError as e:
        print(f"Error: {e}")

class CarbonHandle(object):

    def __init__(self):
        self.serverPort = '8250'
        self.cmdMaxWaitTime = 1800000
        self.cmdPerWaitTime = 3000

    def submit(self, ip, id, cmd, *args):
        '''
        you can use this keyword to connect designated URL and execute
        cmd. when you input parameter ,you must use expression of TCL 
        language as parameter. 
        '''

        # the URL of server
        url = "http://{serverIp}:{serverPort}/carbon-server/driver/" \
            .format(serverIp=ip, serverPort=self.serverPort)
        print('url:', url)

        # the data that submit to server
        queryData = {
            'serviceId': id,
            'cmd': cmd
        }
        n = 1
        print("args:", args)
        for arg in args:
            queryData[n] = arg
            n = n + 1
        # use 'utf-8' coding
        queryData = parse.urlencode(queryData).encode(encoding='utf-8')
        print('queryData:', queryData)

        # set headers
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 6.1; Trident/7.0; rv:11.0) like Gecko',
            'Connection': 'keep-alive',
            'Content-Type': 'application/x-www-form-urlencoded',
            'Accept-Charset': 'utf-8'
        }

        # structure HTTP request
        req = request.Request(url=url, data=queryData, headers=headers)

        tryId = 0
        if tryId < 3:
            try:
                # connect server
                res = request.urlopen(req, timeout=self.cmdMaxWaitTime)
                res = res.read().decode()
                return res

            except TimeoutError:
                print('timeout, please retry!')
                tryId += 1
                self.submit(ip, id, cmd, *args)
        else:
            print('connection failed,please checking!')
            return '_CARBONHANDLE_ERROR_'

    def start_task_old(self, taskid):
        for i in range(30):
            res = self.submit(ITC_Carbon_Server, "iTCTaskService", "startTask", taskid)
            print('----------------------------',res)
            if res.startswith("OK,1"):
                print("任务{}启动成功".format(taskid))
                return True
            elif res.startswith("OK,ServiceBusy"):
                print("任务启动繁忙，重试")
                time.sleep(10)
            else:
                return None
        return False
        # 任务启动API配置
    ITC_SCHEDULER_SERVER = "http://rdtest.h3c.com"
    START_TASK_URL = "/kong/RdTestiTCSchedulerService/api/schedule/task/start"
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
                print('--------------------------', url , headers)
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

    def create_task(self):
        id = 'iTCTaskService'
        cmd = 'createTask'
        xml_path = "./taskInfo.xml"
        if os.path.exists(xml_path):
            zip_file(xml_path)
            taskXmlInfo = "./taskInfo.zip"
            xmlInfo = get_file_hex_str(taskXmlInfo)
            for i in range(30):
                res = self.submit(ITC_Carbon_Server, id, cmd, xmlInfo)
                print(res)
                if res.startswith("OK,1"):
                    # 返回任务Id
                    taskid = int(res.split(" ")[1])
                    print("任务创建成功，任务ID为: " + str(taskid))
                    return taskid
                elif res.startswith("OK,ServiceBusy"):
                    print("任务创建繁忙，重试")
                    time.sleep(10)
                else:
                    return None
            return None
        else:
            print("not exist file " + xml_path)
            return None

    def get_task_status(self, taskid):
        '''
        获取任务执行的状态
        :param taskid:
        :return:
        '''
        query = "select task_status FROM `task_tasklist` where id={}".format(taskid)
        for i in range(30):
            res = self.submit(ITC_Carbon_Server, "iTCTaskService", "doQuery", query)
            print(res)
            result = 0
            if res.startswith("OK,1"):
                # 就绪
                if "26" in res:
                    result = 1
                return result
            print("查询结果异常,重试")
            time.sleep(10)
        return 0

    def get_lab_id(self, labname):
        '''
        根据LAB名称获取labid
        :param labname:
        :return:
        '''
        query = "select id FROM `dev_testbed` where name='{}'".format(labname)
        for i in range(30):
            res = self.submit(ITC_Carbon_Server, "iTCTaskService", "doQuery", query)
            print(res)
            if res.startswith("OK,1"):
                res_json = json.loads(res.split("OK,1 ")[1])
                try:
                    labid = res_json["rows"][0][0]
                    return labid
                except:
                    print("无法找到lab的id")
                    return None
            print("查询结果异常,重试")
            time.sleep(10)
        print("lab id 查询错误，无法查找到{}的labid".format(labname))
        return None

    def get_rack_id(self, lab_id, rackname):
        '''

        :param lab_id:
        :param rackname:
        :return:
        '''
        query = "select id FROM `dev_rack` where labid={} and name='{}'".format(lab_id, rackname)
        for i in range(30):
            res = self.submit(ITC_Carbon_Server, "iTCTaskService", "doQuery", query)
            print(res)
            if res.startswith("OK,1"):
                res_json = json.loads(res.split("OK,1 ")[1])
                try:
                    rackid = res_json["rows"][0][0]
                    return rackid
                except:
                    print("{}不在lab里面".format(rackname))
                    return None
            print("查询结果异常,重试")
            time.sleep(10)
        print("rack id查询错误，无法查找到{}的rackid".format(rackname))
        return None
        pass

    def wait_until_task_is_ready(self, taskid):
        '''
        等待任务变成就绪状态,最多等待500s
        :return:
        '''
        while True:
            for i in range(360):
                res = self.get_task_status(taskid)
                if res == 1:
                    print(str(taskid) + "任务处于就绪状态")
                    return True
                else:
                    time.sleep(10)
                    print("等待10s查询任务是否是就绪状态")
            print("等待了500s，任务不是就绪状态，无法启动")
            return False

    def get_userid_by_username(self, username):
        query = 'select uid FROM `usr_user` where username="{}"'.format(username)
        for i in range(30):
            res = self.submit(ITC_Carbon_Server, "iTCTaskService", "doQuery", query)
            print(res)
            if res.startswith("OK,1"):
                uid = re.search("(\d+)", res.split("{")[1]).group()
                return uid
            print("查询结果异常,重试")
            time.sleep(10)
        print("无法创建任务，用户名不存在: " + username)
        return None

    def get_svnlist(self):
        query = 'select id,path FROM `common_svnserver`'
        for i in range(30):
            res = self.submit(ITC_Carbon_Server, "iTCTaskService", "doQuery", query)
            print(res)
            if res.startswith("OK,1"):
                svn_map = res.split('"rows" :')[1].rstrip("}")
                svn_map = json.loads(svn_map)
                print(svn_map)
                return svn_map
            print("查询结果异常,重试")
            time.sleep(10)
        print("查询svn列表失败")
        return None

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
        queryData = {
            'pageNum': 0 ,
            'pageSize': 100
            }
        url = self.get_taskId_url + f"?taskId={taskId}"
        # print("get_taskId_url:",url)
        response = requests.get(url,data = queryData, headers=self.headers, verify=False)
        try:
            # connect server
            result = response.json()["result"]
        except json.decoder.JSONDecodeError:
            print('Error:',response)
            result = []
        return result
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

def match_svn_id_and_root_path(svn_path, svn_map):
    '''
    XML的DUT部分内容需要
    根据excel表的svn路径获取到svn_id和根路径
    for example: svn_map:[['1', 'http://h3cbj01-svn.h3c.com/TestbladeV5/TestbladeV2.1/']]
    svn_path："http://h3cbj01-svn.h3c.com/TestbladeV5/TestbladeV2.1/基线/20.01 Basic Function"
    return : {'id': '1', 'root_path': '基线/20.01 Basic Function'}
    :param svn_path:
    :param svn_map:
    :return:
    '''
    # 数据库里的路径都是/结尾的
    if not svn_path.endswith("/"):
        svn_path = svn_path + "/"
    match_list = []
    if svn_map is None:
        return None
    for item in svn_map:
        path = item[1]
        if svn_path.startswith(path):
            match_list.append(item)
    if len(match_list) == 0:
        return None
    elif len(match_list) > 1:
        svn_match = match_list[0]
        n = len(match_list[0][1])
        # 找到最长匹配的项目
        for item in match_list[1:]:
            if len(item[1]) > n:
                svn_match = item
                n = len(item[1])
        id = svn_match[0]
        root_path = svn_path.split(svn_match[1])[1]
        root_path = root_path.rstrip("/")
        return {"svn_id": id, "root_path": root_path}
    else:
        svn_match = match_list[0]
        id = svn_match[0]
        root_path = svn_path.lstrip(svn_match[1])
        root_path = root_path.rstrip("/")
        return {"svn_id": id, "root_path": root_path}

def get_svn_and_scriptmodule_from_excel(info):
    '''
    从开发模块和测试特性映射表.xlsx里获取到svn信息和脚本模块信息
    :return:｛
                    "svn_id":"1",
                    "root_path":"基线/20.01 Basic Function',
                    "script_module_list":['80.1.11.2_IPv6-ACL', '80.1.11.05_S-ACL-LinkLayer', '80.1.11.1_ACL', '80.1.11.09_ACL-User']
              ｝
    '''

    df = pd.read_excel(info["excel_path"], sheet_name="模块列表")
    # 过滤模块
    module_list = info["module"].split(",")
    df_filter = df[df["模块"].isin(module_list)]
    # print(df_filter)
    # 获取脚本列表
    if info["script_type"] == "ACT":
        col_name = "ACT脚本"
        root_path_col = "ACT脚本归档路径"
    if info["script_type"] == "TB":
        col_name = "TB脚本"
        root_path_col = "TB脚本归档路径"
    if info["script_type"] == "Netconf":
        col_name = "Netconf脚本"
        root_path_col = "Netconf脚本归档路径"
    if info["script_type"] == "Custom":
        col_name = "自定义脚本"
        root_path_col = "自定义脚本归档路径"

    script_module_list_to_run = df_filter[col_name].tolist()
    print(script_module_list_to_run)
    module_list = []
    for item in script_module_list_to_run:
        if isinstance(item, str):
            item = item.replace("\xa0", "")
            module_in_cell = item.split("\n")
            # 去掉前后的空格
            module_without_space = map(lambda x: x.strip(), module_in_cell)
            module_list.extend(module_without_space)
    # 去重
    module_list = list(set(module_list))
    new_module_list = []
    for item in module_list:
        if len(item.strip()) > 0:
            new_module_list.append(item)
    print("需要跑的脚本模块列表为：")
    print(new_module_list)
    # 获取脚步svn_id和svn根路径
    df = pd.read_excel(info["excel_path"], sheet_name="脚本归档路径对应关系")
    df_filter = df[(df["版本"] == info["version"]) & (df["产品信息"] == info["product_info"])]
    svn_path_list = df_filter[root_path_col].tolist()
    if len(svn_path_list) == 0:
        print("从excel文件中没有过滤到产品信息为{},版本为{}的行".format(info["product_info"], info["version"]))
        return None
    else:
        #svn_path = svn_path_list[0]
        #http://h3cbj01-svn.h3c.com/TestbladeV5/TestbladeV2.1/
        svn_path = 'http://10.153.3.214/comware-test-script/50.多环境移植/预归档库/B75/DistributeSimware/'
        handle = CarbonHandle()
        svn_id_map = handle.get_svnlist()
        res = match_svn_id_and_root_path(svn_path, svn_id_map)  # {'id': '1', 'root_path': '基线/20.01 Basic Function'}
        if res is None:
            print("无法从数据库中查询到svn路径{}对应的id信息".format(svn_path))
            return None
        else:
            res["script_module_list"] = new_module_list
            print(res)
            return res

def get_file_hex_str(file_name):
    # 读取文件
    f_id = open(file_name, 'rb')
    content = f_id.read()
    print(content)
    file_str = binascii.b2a_hex(content)
    # 关闭
    f_id.close()
    return file_str

def zip_file(xml_path):
    with zipfile.ZipFile('taskInfo.zip', 'w', zipfile.ZIP_DEFLATED) as myzip:
        myzip.write(xml_path)

def create_child_node(dom, node_name, node_value, type="text"):
    node = dom.createElement(node_name)
    if type == "text":
        value_node = dom.createTextNode(node_value)
    if type == "data":
        value_node = dom.createCDATASection(node_value)
    node.appendChild(value_node)
    return node

def convert_info_to_xml(info, scriptDict):
    '''
    生成basicInfo.xml文件
    :param info:
    return:
    '''
    handle = CarbonHandle()
    handle.get_userid_by_username(info["username"])
    dom = xml.dom.minidom.Document()
    # step1： TaskInfo
    taskInfo = dom.createElement("TaskInfo")
    taskInfo.appendChild(create_child_node(dom, "ID", "0"))
    dom.appendChild(taskInfo)
    basic_node = dom.createElement("BASIC")
    basic_node.appendChild(create_child_node(dom, "NAME", info["name"], "data"))
    basic_node.appendChild(create_child_node(dom, "DESP", "Comware CI自动化任务", "data"))
    basic_node.appendChild(create_child_node(dom, "IsModelTask", "false"))
    basic_node.appendChild(create_child_node(dom, "Priority", "4"))  #
    basic_node.appendChild(create_child_node(dom, "ProductLibId", "14"))  # 使用默认值
    basic_node.appendChild(create_child_node(dom, "Type", "10"))
    basic_node.appendChild(create_child_node(dom, "CallSrc", "web"))
    basic_node.appendChild(create_child_node(dom, "Schedule_start_time", "0"))
    basic_node.appendChild(create_child_node(dom, "MaxDutNumber", "100"))
    basic_node.appendChild(create_child_node(dom, "MaxRerunTime", "0"))
    basic_node.appendChild(create_child_node(dom, "RerunPolicy", "000"))
    basic_node.appendChild(create_child_node(dom, "SendMail", "1"))
    basic_node.appendChild(create_child_node(dom, "Creator", info["uid"]))
    '''
    basic_node.appendChild(create_child_node(dom, "ExtraConfig",
                                             "{&quot;AtfChkClearCfg&quot;:&quot;1&quot;,&quot;AtfChkCore&quot;:&quot;1&quot;,&quot;AtfChkKernel&quot;:&quot;1&quot;,&quot;AtfChkStable&quot;:&quot;0&quot;,&quot;AtfIssuMode&quot;:&quot;1&quot;,&quot;ScriptMaxRunTime&quot;:&quot;&quot;,&quot;AtfSendType&quot;:&quot;VtpCloud&quot;}",
                                             "data"))
    '''
    basic_node.appendChild(create_child_node(dom, "ExtraConfig",
                                             "{&quot;AtfChkClearCfg&quot;:&quot;1&quot;,&quot;AtfChkCore&quot;:&quot;1&quot;,&quot;AtfChkKernel&quot;:&quot;1&quot;,&quot;AtfChkStable&quot;:&quot;0&quot;,&quot;AtfIssuMode&quot;:&quot;1&quot;,&quot;ScriptMaxRunTime&quot;:&quot;60&quot;,&quot;AtfSendType&quot;:&quot;VtpCloud&quot;}",
                                             "data"))
    basic_node.appendChild(create_child_node(dom, "MailList", info["email"], "data"))
    # print(basic_node.toxml("GB2312"))
    taskInfo.appendChild(basic_node)
    env_node = dom.createElement("ENV")
    taskInfo.appendChild(env_node)
    # todo:创建lab和rack信息
    for item in info["rack_list"]:
        labid = item["lab"]
        rackid_list = item["rack"]
        lab_node = dom.createElement("LAB")
        lab_node.setAttribute("id", str(labid))
        lab_node.setAttribute("useAll", "false")
        for rackid in rackid_list:
            lab_node.appendChild(create_child_node(dom, "RACK", str(rackid)))
        env_node.appendChild(lab_node)

    nganalyze_node = dom.createElement("NgAnalyze")
    taskInfo.appendChild(nganalyze_node)
    nganalyze_node.appendChild(create_child_node(dom, "EnableNgAnalyze", "false", "data"))
    nganalyze_node.appendChild(create_child_node(dom, "Policy", "0", "data"))
    nganalyze_node.appendChild(create_child_node(dom, "TrustTask", "0", "data"))
    rt_node = dom.createElement("RT")
    taskInfo.appendChild(rt_node)
    dut_list_node = dom.createElement("DUT_LIST")
    # todo DUT列表创建
    for item in info["dut_list"]:
        # 创建DUT节点
        dut_node = dom.createElement("DUT")
        dut_node.appendChild(create_child_node(dom, "IsDut", str(item["is_dut"])))
        dut_node.appendChild(create_child_node(dom, "Type", item["type"]))
        dut_node.appendChild(create_child_node(dom, "Version", item["version"]))
        if True:
            dut_node.appendChild(create_child_node(dom, "IsNeedUpdate", str(item["need_update"])))
        else:
            print('no need upgrade')
            dut_node.appendChild(create_child_node(dom, "IsNeedUpdate", 'false'))
        dut_node.appendChild(create_child_node(dom, "VersionPath", item["version_path"]))
        if item["is_dut"] == "true":
            scriptLib_node = dom.createElement("ScriptLib")
            scriptLib_node.setAttribute("id", item["svn_id"])
            text_node = dom.createCDATASection(item["svn_root_path"])
            scriptLib_node.appendChild(text_node)
            dut_node.appendChild(scriptLib_node)
        dut_list_node.appendChild(dut_node)
    testcase_list_node = dom.createElement("TESTCASE")
    testcase_list_node.appendChild(create_child_node(dom, "Priority", "0"))
    testcase_list_node.appendChild(create_child_node(dom, "Filter", "111111111"))
    testcase_list_node.appendChild(create_child_node(dom, "CONTAINTAG", "", "data"))
    testcase_list_node.appendChild(create_child_node(dom, "EXCEPTTAG", "", "data"))
    feature_list = dom.createElement("FEATURE_LIST")
    # todo: 脚本模块内容填充
    for script_module in info["script_list"]:
        feature_node = dom.createElement("FEATURE")
        feature_node.appendChild(create_child_node(dom, "PATH", script_module, "data"))
        feature_node.appendChild(create_child_node(dom, "WORKER", info["username"], "data"))
        feature_node.appendChild(create_child_node(dom, "RUN_ALL_SCRIPT", "false"))
        print()
        for each in scriptDict[script_module]:
             feature_node.appendChild(create_child_node(dom, "SCRIPT", each))
        feature_list.appendChild(feature_node)
    testcase_list_node.appendChild(feature_list)
    rt_node.appendChild(dut_list_node)
    rt_node.appendChild(testcase_list_node)
    with open('taskInfoNotFormat.xml', 'w') as f:
        # 缩进 - 换行 - 编码
        dom.writexml(f, indent='', addindent='\t', newl="\n", encoding='GB2312')
    # taskInfoNotFormat格式化转taskInfo.xml
    xml_format('taskInfoNotFormat.xml')
    print("生成taskInfo.xml文件成功")

# 格式整理
def xml_format(xml_path):
    with open(xml_path) as f_in:
        lines = f_in.readlines()
        length = len(lines)
        for i in range(0, length):
            line = lines[i]
            if line.startswith("<![CDATA"):
                lines[i - 1] = lines[i - 1].rstrip("\n")
                split_list = line.split("</")
                new_line = split_list[0].split("]]>")[0] + "]]>" + "</" + split_list[1]
                lines[i] = new_line
    with open("taskInfo.xml", "w", encoding="gbk") as f_in:
        f_in.writelines(lines)

def create_and_start_task():
    '''
    使用当前路径下生成的taskInfo.xml文件常见任务
    生成taskInfo.xml文件后，执行该函数创建并启动任务
    :return:
    '''
    myHandle = CarbonHandle()
    taskid = myHandle.create_task()
    if taskid is not None:
        is_ready = myHandle.wait_until_task_is_ready(taskid)
        print('-------------------------', is_ready)
        if is_ready:
            print('ready')
            myHandle.start_task(taskid)
            return taskid

def main(info, svnInfo, dataList):
    if info["script_type"] not in ["TB", "ACT", "Netconf", "Custom"]:
        print("Error:脚本类型script_type参数错误，必须是TB/ACT/Netconf/Custom")
        return
    '''
    if not os.path.exists(info["excel_path"]):
        print("Error: excel_path 错误，不存在该文件")
        return
    '''
    rack_id_list = rack_list_convert(info["rack_list"])
    config = {
        "name": None,
        "username": info["username"],
        "email": info["email_list"],
        "rack_list": rack_id_list,
        "dut_list": info["dut_list"],
        "script_list": None
    }
    date = datetime.datetime.now()
    time = date.strftime("%Y%m%d[%H:%M:%S]")
    taskname = "脚本执行_comware_" + info["version"] + "_" + time
    config["name"] = taskname
    all_topo_dir_list = []
    scriptDict = {}
    for each in dataList:
        if each['featureName'] not in scriptDict:
            scriptDict[each['featureName']] = []
            scriptDict[each['featureName']].append(each['scriptName'])
        else:
            if each['scriptName'] not in scriptDict[each['featureName']]:
                scriptDict[each['featureName']].append(each['scriptName'])
        if each['featureName'] not in all_topo_dir_list:
            all_topo_dir_list.append(each['featureName'])
    print(scriptDict)
    '''
    for each in dataList:
        if each['featureName'] not in scriptDict:
            scriptDict[each['featureName']] = []
            scriptDict[each['featureName']].append(each['scriptName'])
        else:
            if each['scriptName'] not in scriptDict[each['featureName']]:
                scriptDict[each['featureName']].append(each['scriptName'])
        if each['featureName'] not in all_topo_dir_list:
            all_topo_dir_list.append(each['featureName'])
    '''
    # custom_topo_dir_list = custom_svn_files(svn_url)
    print(all_topo_dir_list)
    #
    svn_script_info = {
        'script_module_list' : all_topo_dir_list,
        #'svn_id' : '42',
        'svn_id' : svnInfo['svn_id'],
        #"root_path" : 'B75/DistributeSimware'
        "root_path" : svnInfo['root_path']
        }
    config["script_list"] = svn_script_info["script_module_list"]
    # 写入svn_id和svn_root_path
    for rask in config["dut_list"]:
        rask["svn_id"] = svn_script_info["svn_id"]
        rask["svn_root_path"] = svn_script_info["root_path"]
    # uid
    handle = CarbonHandle()
    uid = handle.get_userid_by_username(info["username"])
    if uid is not None:
        config["uid"] = uid
    else:
        return
    convert_info_to_xml(config, scriptDict)
    taskid = create_and_start_task()
    return taskid

def rack_list_convert(rack_list):
    '''
    lab,rack 转id
    :param rack_list:
    :return:
    '''
    handle = CarbonHandle()
    rack_id_list = []
    for item in rack_list:
        labname = item["lab"]
        labid = handle.get_lab_id(labname)
        if labid is not None:
            temp_info = {"lab": labid, "rack": []}
            for rackname in item["rack"]:
                rackid = handle.get_rack_id(labid, rackname)
                if rackid is not None:
                    temp_info["rack"].append(rackid)
            rack_id_list.append(temp_info)
    return rack_id_list

def genDatalist(script):
    #D:\Gerrit-脚本\10500\ROUTE_MCAST\30.1.6.21_IPv6-Multicast-BGP4plus\IPv6-Multicast-BGP4plus_30.1.6.21.2.3.2_1_1_1.tcl
    #http://10.153.3.214/comware-test-script/04.TestbladeV3.0/V9/08.simwarev9/WAN_QACL/30.1.14.15_BFD/Python/BFD_5_6_2_1/bfdforstaticvpws/test_BFD_20_1_14_15_T127_P90955_1_1_1.py
    #['WAN_QACL/30.1.14.15_BFD/Python/BFD_5_6_2_1/bfdforstaticvpws/test_BFD_20_1_14_15_T127_P90955_1_1_1.py','WAN_QACL/30.1.14.15_BFD/Python/BFD_5_6_2_1/bfdforvpwssrv6/test_BFD_20_1_14_15_T127_P87222_1_1_2.py']
    #[{'featureName' : featureName , 'scriptName' : scriptName}]
    scriptList = []
    for each in script:
        pathList = each.split('/')
        featureName = '('
        scriptName = pathList[len(pathList) - 1]
        for i in range(0, len(pathList)-2):
            featureName += pathList[i] + '/'
        featureName = featureName.strip('/')
        featureName += ')' + pathList[len(pathList) - 2]
        scriptList.append({'featureName' : featureName , 'scriptName' : scriptName})
    '''
    scriptList = scriptPath.split('\\')
    print(scriptList)
    if len(scriptList) == 1:
        scriptList = scriptPath.split('/')
        print(scriptList)
    
    #{'svn_id': '42', 'root_path': 'V9/08.simwarev9/WAN_QACL/30.1.14.15_BFD/Python/BFD_5_6_2_1/bfdforstaticvpws/test_BFD_20_1_14_15_T127_P90955_1_1_1.py'}
    scriptList = res['root_path'].split('/')
    scriptName = scriptList[len(scriptList) - 1]
    featureName = scriptList[len(scriptList) - 2]
    root_path = '/'.join(scriptList[:len(scriptList) - 2])
    '''

    return scriptList

def match_svn_id_and_root_path(svn_path, svn_map):
    '''
    XML的DUT部分内容需要
    根据excel表的svn路径获取到svn_id和根路径
    for example: svn_map:[['1', 'http://h3cbj01-svn.h3c.com/TestbladeV5/TestbladeV2.1/']]
    svn_path："http://h3cbj01-svn.h3c.com/TestbladeV5/TestbladeV2.1/基线/20.01 Basic Function"
    return : {'id': '1', 'root_path': '基线/20.01 Basic Function'}
    :param svn_path:
    :param svn_map:
    :return:
    '''
    # 数据库里的路径都是/结尾的
    if not svn_path.endswith("/"):
        svn_path = svn_path + "/"
    match_list = []
    if svn_map is None:
        return None
    for item in svn_map:
        path = item[1]
        if svn_path.startswith(path):
            match_list.append(item)
    if len(match_list) == 0:
        return None
    elif len(match_list) > 1:
        svn_match = match_list[0]
        n = len(match_list[0][1])
        # 找到最长匹配的项目
        for item in match_list[1:]:
            if len(item[1]) > n:
                svn_match = item
                n = len(item[1])
        id = svn_match[0]
        root_path = svn_path.replace(svn_match[1],'')
        root_path = root_path.rstrip("/")
        return {"svn_id": id, "root_path": root_path}
    else:
        svn_match = match_list[0]
        id = svn_match[0]
        root_path = svn_path.replace(svn_match[1],'')
        root_path = root_path.rstrip("/")
        return {"svn_id": id, "root_path": root_path}

def getScriptTaskId(svn_path):
    import os as _os
    json_path = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "config_v9.json")
    with open(json_path, "r", encoding="utf-8") as f:
        config_json = json.load(f)
        print(config_json)
    taskId = []
    handle = CarbonHandle()
    svn_id_map = handle.get_svnlist()
    for each in svn_path:
        res = match_svn_id_and_root_path(each, svn_id_map)  # {'id': '1', 'root_path': '基线/20.01 Basic Function'}
        if res is None:
            print("无法从数据库中查询到svn路径{}对应的id信息".format(svn_path))
            continue
        print(genDatalist(svn_path[each]))
        print(res)
        taskId.append(main(config_json, res, genDatalist(svn_path[each])))
    return taskId

def getScriptTaskIdWithRacks(svn_path, rack_list=None, username=None):
    """
    支持动态Rack选择的任务提交接口（Carbon协议）
    
    Args:
        svn_path: Dict[str, List[str]] 格式，key为SVN基础路径，value为相对脚本路径列表
        rack_list: 可选，自定义Rack列表，格式 [{'lab': 'lab_name', 'rack': ['rack_name1', ...]}]
                   如果为None或空，则使用config_v9.json中的默认配置
        username: 可选，指定执行任务的域账号，默认使用config_v9.json中的配置
    
    Returns:
        任务ID列表
    """
    import os as _os
    json_path = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "config_v9.json")
    with open(json_path, "r", encoding="utf-8") as f:
        config_json = json.load(f)
    
    # 如果提供了自定义Rack列表，覆盖默认配置
    if rack_list:
        config_json["rack_list"] = rack_list
        print(f"使用自定义Rack列表: {rack_list}")
    else:
        print(f"使用默认Rack列表: {config_json.get('rack_list')}")
    
    # 如果提供了自定义用户名，覆盖默认配置
    if username:
        config_json["username"] = username
        print(f"使用自定义用户名: {username}")
    else:
        print(f"使用默认用户名: {config_json.get('username')}")
    
    taskId = []
    handle = CarbonHandle()
    svn_id_map = handle.get_svnlist()
    for each in svn_path:
        res = match_svn_id_and_root_path(each, svn_id_map)
        if res is None:
            print("无法从数据库中查询到svn路径{}对应的id信息".format(svn_path))
            continue
        print(genDatalist(svn_path[each]))
        print(res)
        taskId.append(main(config_json, res, genDatalist(svn_path[each])))
    return taskId


# if __name__ == '__main__':
#     #wb = openpyxl.load_workbook('0826.xlsx')
#     svn_path = {
#         'http://10.153.3.214/comware-test-script/04.TestbladeV3.0/V9/08.simwarev9/' : ['WAN_QACL/30.1.14.15_BFD/Python/BFD_5_6_2_1/bfdforstaticvpws/test_BFD_20_1_14_15_T127_P90955_1_1_1.py','WAN_QACL/30.1.14.15_BFD/Python/BFD_5_6_2_1/bfdforvpwssrv6/test_BFD_20_1_14_15_T127_P87222_1_1_2.py'],
#         'http://10.153.3.214/comware-test-script/04.TestbladeV3.0/确定性设计/V9/' : ['40.04_SUPPORT/40.04.03_GRPC/GRPC_1_0_1_1/test_Grpc_ifmgr_20_1_1_15_1_1_1_2_1_1_76_1_1_3_1.py']
#     }
#     print(getScriptTaskId(svn_path))
#

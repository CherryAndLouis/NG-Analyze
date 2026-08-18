#!/usr/bin/env python3
"""
ITC任务查询模块
查询ITC任务执行信息，识别NG/ERROR状态的任务
"""

import logging
import requests
from typing import Dict, List, Optional
from pathlib import Path
import yaml


class ITCQuery:
    """ITC任务查询器"""

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化ITC查询器

        Args:
            config_path: 配置文件路径
        """
        self.logger = logging.getLogger(__name__)

        # 加载配置
        if config_path is None:
            script_dir = Path(__file__).parent.parent
            config_path = script_dir / "config" / "itc_svn_config.yaml"

        self.config = self._load_config(config_path)
        self.itc_config = self.config.get("itc", {})

        # ITC API配置 - 使用配置文件或默认值
        default_base_url = "http://Rdtest.h3c.com/api/consumer/sec/RdTestiTCTaskManageService_no"
        self.base_url = self.itc_config.get("base_url", default_base_url)
        self.log_url = self.itc_config.get("log_url", f"{default_base_url}/task/log")
        self.task_scripts_url = self.itc_config.get("task_scripts_url", f"{default_base_url}/task/scripts")
        self.headers = self.itc_config.get("headers", {
            "Content-Type": "application/json"
        })

        # 设置默认headers
        if "Accept" not in self.headers:
            self.headers["Accept"] = "application/json, text/plain, */*"

    def _load_config(self, config_path: str) -> Dict:
        """加载配置文件"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        except Exception as e:
            self.logger.warning(f"无法加载配置文件 {config_path}: {e}")
            return {}

    def query_task_info(self, task_id: str) -> Dict:
        """
        查询ITC任务基本信息

        Args:
            task_id: 任务ID

        Returns:
            {'success': bool, 'data': Dict, 'error': str}
        """
        url = f"{self.base_url}/task/info?taskId={task_id}"

        try:
            response = requests.get(url, headers=self.headers, timeout=30)

            if response.status_code == 200:
                data = response.json()
                self.logger.info(f"查询任务信息成功: {task_id}")
                return {
                    'success': True,
                    'data': data,
                    'error': ''
                }
            else:
                error_msg = f"查询任务信息失败: HTTP {response.status_code}"
                self.logger.error(error_msg)
                return {
                    'success': False,
                    'data': {},
                    'error': error_msg
                }

        except Exception as e:
            error_msg = f"查询任务信息异常: {str(e)}"
            self.logger.error(error_msg)
            return {
                'success': False,
                'data': {},
                'error': error_msg
            }

    def query_task_scripts(self, task_id: str) -> Dict:
        """
        查询任务中的所有脚本执行信息

        Args:
            task_id: 任务ID

        Returns:
            {'success': bool, 'scripts': List[Dict], 'error': str}
        """
        url = f"{self.task_scripts_url}?taskId={task_id}"

        try:
            response = requests.get(url, headers=self.headers, timeout=30)

            if response.status_code == 200:
                data = response.json()
                scripts = data.get("result", [])  # API返回的是result字段
                self.logger.info(f"查询任务脚本成功: {task_id}, 共{len(scripts)}个脚本")
                return {
                    'success': True,
                    'scripts': scripts,
                    'error': ''
                }
            else:
                error_msg = f"查询任务脚本失败: HTTP {response.status_code}"
                self.logger.error(error_msg)
                return {
                    'success': False,
                    'scripts': [],
                    'error': error_msg
                }

        except Exception as e:
            error_msg = f"查询任务脚本异常: {str(e)}"
            self.logger.error(error_msg)
            return {
                'success': False,
                'scripts': [],
                'error': error_msg
            }

    def get_ng_scripts(self, task_id: str) -> List[Dict]:
        """
        获取任务中所有NG状态的脚本

        Args:
            task_id: 任务ID

        Returns:
            NG脚本列表
        """
        result = self.query_task_scripts(task_id)

        if not result['success']:
            self.logger.error(f"获取NG脚本失败: {result['error']}")
            return []

        ng_scripts = []
        for script in result['scripts']:
            script_result = script.get('scriptResult', '').upper()
            if script_result in ['NG', 'FAIL', 'ERROR']:
                ng_scripts.append(script)

        self.logger.info(f"任务{task_id}中有{len(ng_scripts)}个NG脚本")
        return ng_scripts

    def filter_config_not_cleared(self, scripts: List[Dict]) -> List[Dict]:
        """
        过滤出"配置未清除"类型的失败脚本

        Args:
            scripts: 脚本列表

        Returns:
            配置未清除的脚本列表
        """
        config_cleanup_patterns = [
            "配置未清除",
            "残留配置",
            "配置清理失败",
            "环境清理不完整",
            "清理不完整",
            "配置未恢复",
            "残留未清理"
        ]

        filtered = []

        for script in scripts:
            ng_reason = script.get('ngReason', '')
            log_message = script.get('logMessage', '')

            # 检查NG原因或日志消息中是否包含配置清理相关关键词
            match = False
            for pattern in config_cleanup_patterns:
                if pattern in ng_reason or pattern in log_message:
                    match = True
                    break

            if match:
                filtered.append(script)

        self.logger.info(f"过滤出{len(filtered)}个配置未清除类型的失败脚本")
        return filtered

    def get_task_script_root(self, task_id: str) -> Optional[str]:
        """
        获取任务的脚本根路径

        Args:
            task_id: 任务ID

        Returns:
            脚本根路径（HTTP路径），失败返回None
        """
        result = self.query_task_info(task_id)

        if not result['success']:
            self.logger.error(f"获取任务脚本根路径失败: {result['error']}")
            return None

        data = result['data']
        
        # API返回的数据结构可能是:
        # 1. {'result': {'versionInfo': [...]}} 或
        # 2. {'versionInfo': [...]} 直接在顶层
        version_info = data.get('versionInfo', [])
        if not version_info:
            # 尝试从result字段获取
            inner_result = data.get('result', {})
            version_info = inner_result.get('versionInfo', [])

        if version_info and len(version_info) > 0:
            script_path = version_info[0].get('scriptPath', '')
            if script_path:
                # 标准化域名
                script_path = self._normalize_svn_path(script_path)
                self.logger.info(f"任务脚本根路径: {script_path}")
                return script_path
            else:
                self.logger.warning(f"versionInfo[0]中没有scriptPath字段")
        else:
            self.logger.warning(f"任务信息中没有versionInfo: {list(data.keys())}")

        return None

    def _normalize_svn_path(self, svn_path: str) -> str:
        """
        标准化SVN路径，统一域名用于匹配
        
        将不同域名都转换为 10.153.3.214，方便与数据库中的script_path比对
        
        Args:
            svn_path: 原始SVN路径
            
        Returns:
            标准化后的SVN路径
        """
        if not svn_path:
            return svn_path
        
        # 域名映射表 - 统一为 10.153.3.214
        domain_mapping = {
            'h3cbj27-svn.h3c.com': '10.153.3.214',
            '10.153.3.214': '10.153.3.214',
            # 可以根据需要添加更多域名映射
        }
        
        # 替换域名
        for old_domain, new_domain in domain_mapping.items():
            if old_domain in svn_path:
                svn_path = svn_path.replace(old_domain, new_domain)
                break
        
        return svn_path

    def get_script_svn_path(self, script_info: Dict, script_root_path: Optional[str] = None) -> Optional[str]:
        """
        从脚本信息中提取脚本SVN完整路径

        注意：返回的是SVN仓库中的脚本路径，不是ITC日志路径。
        返回的路径已标准化域名（统一为10.153.3.214）。

        Args:
            script_info: 脚本信息字典
            script_root_path: 脚本根路径（HTTP），用于提取相对路径（可选）

        Returns:
            脚本完整SVN路径（HTTP URL形式），如果无法提取返回None

        路径构造规则：
        1. 优先使用taskScriptDetail.path字段（完整HTTP路径）
        2. 如果taskScriptDetail.path为None，从featureName构造：
           - featureName格式：(path)dir_name
           - 解析出括号内的路径和括号后的目录名
           - 拼接：script_root_path/path/dir_name/scriptName
        3. 如果以上都失败，返回None（不要使用logFile，那是日志路径不是SVN路径）
        """
        # 方案1: 使用taskScriptDetail.path字段（完整SVN路径）
        task_detail = script_info.get('taskScriptDetail', {})
        full_http_path = task_detail.get('path', '') if task_detail else ''
        
        if full_http_path:
            normalized_path = self._normalize_svn_path(full_http_path)
            self.logger.debug(f"从taskScriptDetail.path获取SVN路径: {normalized_path}")
            return normalized_path
        
        # 方案2: 从script_root_path构造SVN路径
        feature_name = script_info.get('featureName', '')
        script_name = script_info.get('scriptName', '')
        
        if script_name and script_root_path:
            # 先标准化script_root_path的域名
            script_root_path = self._normalize_svn_path(script_root_path)
            
            # featureName格式可能是:
            # 1. (path)dir_name - 括号格式
            # 2. dir_name - 直接目录名
            
            import re
            match = re.match(r'\(([^)]+)\)(.+)', feature_name)
            
            if match:
                # 括号格式: (path)dir_name
                path_in_parens = match.group(1)  # 括号内的路径
                dir_name = match.group(2).strip()  # 括号后的目录名
                full_http_path = f"{script_root_path}/{path_in_parens}/{dir_name}/{script_name}"
                self.logger.debug(f"从featureName构造SVN路径(括号格式): {full_http_path}")
            else:
                # 直接目录名格式: featureName就是目录名
                # SVN路径 = script_root_path + scriptName
                full_http_path = f"{script_root_path}/{script_name}"
                self.logger.debug(f"从script_root_path构造SVN路径(直接格式): {full_http_path}")
            
            return full_http_path
        
        # 方案3: 无法获取SVN路径
        # 注意：不使用logFile，因为logFile是ITC日志存储路径，不是SVN脚本路径
        # logFile格式: 10.154.243.47:8080/atcc/files/tasks_new/xxx/logs/...
        # SVN路径格式: http://10.153.3.214/comware-test-script/...
        # 两者完全不同，无法匹配
        
        self.logger.warning(f"无法获取SVN路径: script_name={script_name}, feature_name={feature_name}, script_root_path={script_root_path}")
        return None

    def get_task_logs(self, task_id: str, script_id: Optional[str] = None) -> Dict:
        """
        获取任务执行日志

        Args:
            task_id: 任务ID
            script_id: 脚本ID（可选，用于获取特定脚本日志）

        Returns:
            {'success': bool, 'content': str, 'error': str}
        """
        try:
            params = {'taskId': task_id}
            if script_id:
                params['scriptId'] = script_id

            response = requests.get(
                self.log_url,
                headers=self.headers,
                params=params,
                timeout=30
            )

            if response.status_code == 200:
                content = response.text
                self.logger.info(f"获取任务日志成功: {task_id}, 大小{len(content)}字节")
                return {
                    'success': True,
                    'content': content,
                    'error': ''
                }
            else:
                error_msg = f"获取任务日志失败: HTTP {response.status_code}"
                self.logger.error(error_msg)
                return {
                    'success': False,
                    'content': '',
                    'error': error_msg
                }

        except Exception as e:
            error_msg = f"获取任务日志异常: {str(e)}"
            self.logger.error(error_msg)
            return {
                'success': False,
                'content': '',
                'error': error_msg
            }

    def get_script_logs(self, task_id: str, script_info: Dict) -> Dict:
        """
        获取特定脚本的执行日志

        Args:
            task_id: 任务ID
            script_info: 脚本信息字典

        Returns:
            {'success': bool, 'content': str, 'error': str}
        """
        # 优先使用 logFile 字段（直接URL）
        log_file = script_info.get('logFile', '')
        if log_file:
            try:
                # 确保 URL 有协议前缀
                if not log_file.startswith('http://') and not log_file.startswith('https://'):
                    log_file = f'http://{log_file}'

                response = requests.get(log_file, headers=self.headers, timeout=30)
                if response.status_code == 200:
                    self.logger.info(f"从 logFile 获取日志成功: {script_info.get('scriptName')}")
                    return {
                        'success': True,
                        'content': response.text,
                        'error': ''
                    }
            except Exception as e:
                self.logger.warning(f"从 logFile 获取日志失败: {e}, 尝试使用 task/log API")

        # 回退到使用 task/log API
        script_id = script_info.get('scriptId', '') or script_info.get('id', '')
        return self.get_task_logs(task_id, script_id if script_id else None)

    def get_all_config_cleanup_issues(self, task_id: str, result_types: Optional[List[int]] = None) -> List[Dict]:
        """
        获取任务中所有配置未清除问题

        Args:
            task_id: 任务ID
            result_types: 要筛选的resultType列表，默认None表示查找所有unclearConfig=1的脚本

        Returns:
            配置未清除问题列表，每个元素包含:
            - script_info: 脚本信息
            - svn_path: SVN路径
            - ng_reason: 失败原因
            - result_type: 结果类型
            - script_result: 执行结果
        """
        # 获取任务脚本
        result = self.query_task_scripts(task_id)

        if not result['success']:
            return []

        scripts = result['scripts']

        # 获取任务脚本根路径
        script_root_path = self.get_task_script_root(task_id)

        # 筛选条件:
        # 1. unclearConfig=1 (配置未清除标记)
        # 2. resultTypeName='OK' (执行成功) - 只关注执行成功但有配置残留的情况
        # 注意: API返回的是resultTypeName字段，不是scriptResult
        config_issues_scripts = [
            s for s in scripts
            if s.get('unclearConfig', 0) == 1 and s.get('resultTypeName', '').upper() == 'OK'
        ]

        self.logger.info(f"任务{task_id}中有{len(config_issues_scripts)}个执行成功但有配置残留的脚本")

        # 如果指定了result_type，进一步筛选
        if result_types is not None:
            config_issues_scripts = [
                s for s in config_issues_scripts
                if s.get('resultType') in result_types
            ]

        # 提取SVN路径
        issues = []
        for script in config_issues_scripts:
            svn_path = self.get_script_svn_path(script, script_root_path)
            if svn_path:
                issues.append({
                    'script_info': script,
                    'svn_path': svn_path,
                    'ng_reason': script.get('ngReason', ''),
                    'script_id': script.get('scriptId', ''),
                    'script_name': script.get('scriptName', ''),
                    'result_type': script.get('resultType'),
                    'result_type_name': script.get('resultTypeName', ''),
                    'feature_name': script.get('featureName', ''),
                    'script_result': script.get('scriptResult', ''),
                    'unclear_config': script.get('unclearConfig', 0)
                })
            else:
                self.logger.warning(f"脚本{script.get('scriptName')}无法获取SVN路径，跳过")

        self.logger.info(f"任务{task_id}中有{len(issues)}个配置未清除问题")
        return issues

    def get_config_residue_details(self, script_info: Dict, task_id: str) -> Dict:
        """
        获取脚本的配置未清除详细信息

        从框架附加检查的output.log和config_compare HTML文件中提取配置差异信息，包括：
        - 哪个设备有配置残留
        - 增加的配置具体是什么
        - 配置所在的接口/视图上下文
        - 配置未清除检查结果

        Args:
            script_info: 脚本信息字典
            task_id: 任务ID

        Returns:
            {'success': bool, 'device': str, 'added_configs': List[Dict], 'raw_info': str, 'error': str}
            其中 added_configs 每个元素包含:
            - 'config': 配置命令
            - 'interface': 所在接口（如果有）
            - 'view': 所在视图（interface/system等）
        """
        import re

        try:
            # 获取logFile路径
            log_file = script_info.get('logFile', '')
            if not log_file:
                return {
                    'success': False,
                    'device': '',
                    'added_configs': [],
                    'raw_info': '',
                    'error': 'logFile字段为空'
                }

            # 构造output.log URL
            log_dir = '/'.join(log_file.split('/')[:-1])

            # 从pytestlog.json获取Output_Path
            import requests
            import json

            output_url = None
            try:
                pytestlog_url = f"http://{log_file}"
                response = requests.get(pytestlog_url, timeout=30)
                if response.status_code == 200:
                    log_data = json.loads(response.text)
                    output_path = log_data.get('Output_Path', '')
                    if output_path:
                        match = re.search(r'_LINK:\["([^"]+)","([^"]+)"\]', output_path)
                        if match:
                            filename = match.group(2)
                            output_url = f"http://{log_dir}/{filename}"
            except Exception as e:
                self.logger.debug(f"无法从pytestlog.json获取Output_Path: {e}")

            if not output_url:
                return {
                    'success': False,
                    'device': '',
                    'added_configs': [],
                    'raw_info': '',
                    'error': '无法构造output.log URL'
                }

            # 获取output.log内容
            response = requests.get(output_url, timeout=30)
            if response.status_code != 200:
                return {
                    'success': False,
                    'device': '',
                    'added_configs': [],
                    'raw_info': '',
                    'error': f'获取output.log失败: HTTP {response.status_code}'
                }

            content = response.text

            # 1. 提取设备信息和原始配置差异
            device = None
            added_configs_simple = []
            raw_info = ''

            config_diff_pattern = r'设备\s+(\S+-->\S+)\s+增加的配置:\s+(\[[^\]]+\])'
            matches = re.findall(config_diff_pattern, content)

            if matches:
                for device_match, configs_match in matches:
                    device = device_match.split('-->')[0]
                    try:
                        configs = eval(configs_match)
                        if isinstance(configs, list):
                            added_configs_simple.extend(configs)
                    except:
                        pass

                for device_match, configs_match in matches:
                    match_str = f'设备 {device_match} 增加的配置: {configs_match}'
                    idx = content.find(match_str)
                    start = max(0, idx - 200)
                    end = min(len(content), idx + 500)
                    raw_info += content[start:end] + '\n'

            # 2. 提取config_compare HTML文件，获取配置的接口/视图上下文
            added_configs = []

            # 查找HTML文件引用
            html_pattern = r'<a href="([^"]*_config_compare_[^"]+)\.html">'
            html_matches = re.findall(html_pattern, content)

            if html_matches:
                for html_file in html_matches:
                    html_url = f"http://{log_dir}/{html_file}.html"
                    try:
                        html_response = requests.get(html_url, timeout=30)
                        if html_response.status_code == 200:
                            html_content = html_response.text

                            # 提取所有diff_add的新增配置
                            diff_add_pattern = r'<span class="diff_add">([^<]+)</span>'
                            add_configs_html = re.findall(diff_add_pattern, html_content)

                            for config_html in add_configs_html:
                                # 解码HTML实体（&nbsp; -> 空格）
                                import html as html_module
                                config = html_module.unescape(config_html).strip()

                                # 只处理与output.log中一致的配置
                                if any(config in simple for simple in added_configs_simple):
                                    # 查找配置所在的接口上下文
                                    config_pos = html_content.find(f'<span class="diff_add">{config_html}</span>')
                                    interface = None
                                    view = 'interface'

                                    if config_pos != -1:
                                        search_content = html_content[:config_pos]

                                        # 查找最近的interface声明
                                        interface_pattern = r'interface[&nbsp;]+([^\s<]+)'
                                        interface_matches = list(re.finditer(interface_pattern, search_content))
                                        if interface_matches:
                                            interface = interface_matches[-1].group(1)

                                    added_configs.append({
                                        'config': config,
                                        'interface': interface,
                                        'view': view if interface else 'system'
                                    })

                            self.logger.info(f"从HTML {html_file} 提取到配置上下文")
                    except Exception as e:
                        self.logger.warning(f"无法获取HTML {html_file}: {e}")

            # 如果HTML解析失败，使用简化的配置列表
            if not added_configs and added_configs_simple:
                for config in added_configs_simple:
                    added_configs.append({
                        'config': config,
                        'interface': None,
                        'view': 'unknown'
                    })

            if added_configs:
                self.logger.info(f"获取到配置残留详情: 设备={device}, 配置={added_configs}")
                return {
                    'success': True,
                    'device': device,
                    'added_configs': added_configs,
                    'raw_info': raw_info,
                    'error': ''
                }
            else:
                return {
                    'success': False,
                    'device': device if device else '',
                    'added_configs': [],
                    'raw_info': raw_info,
                    'error': '未找到配置差异信息'
                }

        except Exception as e:
            return {
                'success': False,
                'device': '',
                'added_configs': [],
                'raw_info': '',
                'error': f'获取配置残留详情异常: {str(e)}'
            }

    def get_script_type(self, script_path: str) -> str:
        """
        根据文件路径判断脚本类型

        Args:
            script_path: 脚本路径

        Returns:
            'python' 或 'tcl'
        """
        script_path_lower = script_path.lower()
        if script_path_lower.endswith('.py'):
            return 'python'
        elif script_path_lower.endswith('.tcl'):
            return 'tcl'
        else:
            # 默认返回python
            return 'python'


def main():
    """测试函数"""
    logging.basicConfig(level=logging.INFO)

    # 创建ITC查询器
    query = ITCQuery()

    # 测试查询任务信息
    test_task_id = "230483"
    print(f"查询任务信息: {test_task_id}")
    result = query.query_task_info(test_task_id)
    if result['success']:
        print(f"任务信息: {result['data']}")

    # 测试查询任务脚本
    print(f"\n查询任务脚本: {test_task_id}")
    scripts_result = query.query_task_scripts(test_task_id)
    if scripts_result['success']:
        print(f"脚本数量: {len(scripts_result['scripts'])}")

        # 获取NG脚本
        ng_scripts = query.get_ng_scripts(test_task_id)
        print(f"NG脚本数量: {len(ng_scripts)}")

        # 过滤配置未清除
        config_issues = query.filter_config_not_cleared(ng_scripts)
        print(f"配置未清除数量: {len(config_issues)}")

        # 获取所有配置未清除问题
        issues = query.get_all_config_cleanup_issues(test_task_id)
        for i, issue in enumerate(issues, 1):
            print(f"\n{i}. 脚本: {issue['script_name']}")
            print(f"   SVN路径: {issue['svn_path']}")
            print(f"   失败原因: {issue['ng_reason']}")


if __name__ == '__main__':
    main()
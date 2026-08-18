"""
Gerrit API 查询模块
用于查询评审状态（ITC用户评分）
"""
import requests
import logging
import time  # 添加时间模块用于请求间隔

logger = logging.getLogger(__name__)

# Gerrit 服务器配置
GERRIT_URL = "http://10.99.72.149:8080"
GERRIT_USER = "admin"                  # 如无需认证，可设为 None 并删掉 auth
GERRIT_PASS = "IYvGlhEbmzZzEjngHNqzRzyDlLChX18f+vKiKMhk/Q"         # HTTP 密码或 API Token

# 是否启用 Gerrit 检查（设为 False 可跳过 Gerrit API 调用）
GERRIT_ENABLED = True

# ITC 用户标识（用于识别ITC的评审）
ITC_USERNAME = "itc"

# 请求间隔（秒）- 避免触发Gerrit限流
GERRIT_REQUEST_INTERVAL = 0.5  # 每次请求间隔0.5秒

# 重试配置
GERRIT_MAX_RETRY = 3  # 最大重试次数
GERRIT_RETRY_INTERVAL = 2  # 重试间隔（秒）


class GerritAPI:
    """Gerrit API 客户端"""

    def __init__(self, url=GERRIT_URL, user=GERRIT_USER, password=GERRIT_PASS):
        self.url = url.rstrip('/')
        self.user = user
        self.password = password
        # 使用 Basic 认证（元组形式）
        if user and password:
            self.auth = (user, password)
        else:
            self.auth = None
    
    def get_change_detail(self, change_id):
        """
        获取变更详情（带重试机制）
        
        Args:
            change_id: Gerrit Change ID (数字ID或Change-Id)
        
        Returns:
            dict: 变更详情，包含labels等信息
        """
        # 添加请求间隔，避免触发Gerrit限流
        time.sleep(GERRIT_REQUEST_INTERVAL)
        
        for retry in range(GERRIT_MAX_RETRY):
            try:
                endpoint = f"{self.url}/a/changes/?q={change_id}&o=DETAILED_ACCOUNTS&o=LABELS&o=DETAILED_LABELS"
                logger.info(f"请求Gerrit API: {endpoint}, 用户: {self.user}, 认证类型: {'Basic' if self.auth else 'None'}, 重试: {retry+1}/{GERRIT_MAX_RETRY}")

                # 发送请求，使用 Basic 认证
                if self.auth:
                    response = requests.get(endpoint, auth=self.auth, timeout=30)
                else:
                    response = requests.get(endpoint, timeout=30)

                if response.status_code == 401:
                    logger.warning(f"查询Gerrit变更失败: HTTP 401 (认证失败)，重试 {retry+1}/{GERRIT_MAX_RETRY}")
                    if retry < GERRIT_MAX_RETRY - 1:
                        time.sleep(GERRIT_RETRY_INTERVAL)
                        continue
                    logger.error(f"认证失败，已达到最大重试次数，请检查用户名和密码配置")
                    logger.error(f"当前配置 - URL: {self.url}, 用户: {self.user}")
                    return None
                elif response.status_code != 200:
                    logger.warning(f"查询Gerrit变更失败: HTTP {response.status_code}, 重试 {retry+1}/{GERRIT_MAX_RETRY}")
                    if retry < GERRIT_MAX_RETRY - 1:
                        time.sleep(GERRIT_RETRY_INTERVAL)
                        continue
                    logger.error(f"请求失败，已达到最大重试次数，响应: {response.text[:200]}")
                    return None
                
                # 请求成功，处理响应
                content = response.text
                
                # 检查空内容
                if not content or not content.strip():
                    logger.error(f"Gerrit返回了空内容，可能是服务器无响应")
                    return None
                
                # 检查是否返回了HTML页面（错误页面或登录页面）
                if content.strip().startswith('<') or '<!doctype' in content.lower() or '<html' in content.lower():
                    logger.error(f"Gerrit返回了HTML页面而非JSON，可能是认证失败或服务器错误")
                    logger.error(f"响应内容前200字符: {content[:200]}")
                    return None
                
                # Gerrit API 返回的JSON前面有 )]}' 前缀，需要去掉
                if content.startswith(")]}'"):
                    content = content[4:].lstrip()
                elif content.startswith(")]}"):
                    content = content[3:].lstrip()
                
                import json
                try:
                    changes = json.loads(content)
                except json.JSONDecodeError as je:
                    logger.error(f"Gerrit返回内容JSON解析失败: {je}")
                    logger.error(f"响应内容前300字符: {content[:300]}")
                    return None
                
                if not changes:
                    logger.warning(f"未找到Gerrit变更: {change_id}")
                    return None
                
                return changes[0]
                
            except requests.exceptions.RequestException as e:
                logger.warning(f"查询Gerrit变更网络异常: {e}, 重试 {retry+1}/{GERRIT_MAX_RETRY}")
                if retry < GERRIT_MAX_RETRY - 1:
                    time.sleep(GERRIT_RETRY_INTERVAL)
                    continue
                logger.error(f"网络异常，已达到最大重试次数: {e}")
                return None
        
        return None
    
    def get_itc_review_status(self, change_id):
        """
        获取ITC用户对变更的评审状态
        
        Args:
            change_id: Gerrit Change ID
        
        Returns:
            dict: {
                'success': bool,  # 是否成功获取状态
                'status': 'approved'|'rejected'|'pending'|'merged'|'abandoned',
                'itc_score': int or None,  # ITC用户评分 (-2, -1, 0, +1, +2)
                'itc_name': str,  # ITC用户显示名
                'checked_at': datetime
            }
        """
        from datetime import datetime
        
        change = self.get_change_detail(change_id)
        if not change:
            # Gerrit API调用失败时，返回失败状态，不更新数据库
            logger.warning(f"无法获取Gerrit变更 {change_id} 的详情，可能是认证失败或网络问题")
            return {
                'success': False,  # 标记为失败
                'status': None,    # 不返回任何状态
                'itc_score': None,
                'itc_name': None,
                'checked_at': datetime.now()
            }
        
        # 首先检查change本身的状态
        change_status = change.get('status', 'NEW').upper()
        print(f"[DEBUG] 变更 {change_id} 的状态: {change_status}")
        
        # 如果change已经MERGED或ABANDONED，直接返回对应状态
        if change_status == 'MERGED':
            return {
                'success': True,
                'status': 'merged',
                'itc_score': None,
                'itc_name': None,
                'checked_at': datetime.now()
            }
        elif change_status == 'ABANDONED':
            return {
                'success': True,
                'status': 'abandoned',
                'itc_score': None,
                'itc_name': None,
                'checked_at': datetime.now()
            }
        
        # 获取labels信息
        labels = change.get('labels', {})
        code_review = labels.get('Code-Review', {})

        # 调试：打印完整的labels信息
        print(f"[DEBUG] 变更 {change_id} 的 labels: {labels}")
        print(f"[DEBUG] 变更 {change_id} 的 Code-Review: {code_review}")

        # 查找ITC用户的评分
        itc_score = None
        itc_name = None

        # 方式1：检查 all 数组（如果有）
        all_votes = code_review.get('all', [])
        if all_votes:
            print(f"[DEBUG] 变更 {change_id} 的所有投票: {all_votes}")
            for vote in all_votes:
                username = vote.get('username', '')
                name = vote.get('name', '')
                display_name = vote.get('display_name', '')
                email = vote.get('email', '')
                value = vote.get('value', 0)

                print(f"[DEBUG] 检查投票 - 用户: {username}, 名称: {name}, 显示名: {display_name}, 分值: {value}")

                # 检查是否是ITC用户（通过用户名、显示名、名称或邮箱判断）
                # display_name 可能是 'ITC'，或者 username 可能是 'admin'（ITC系统账户）
                if (username and str(username).lower() == ITC_USERNAME) or \
                   (display_name and str(display_name).upper() == 'ITC') or \
                   (name and ITC_USERNAME in name.lower()) or \
                   (email and ITC_USERNAME in email.lower()):
                    itc_score = value
                    itc_name = display_name or name or username
                    print(f"[DEBUG] 找到ITC用户评分: {itc_score}")
                    break

        # 方式2：检查 recommended/rejected 字段（Gerrit 的简化格式）
        if itc_score is None:
            # 检查 recommended 字段
            recommended = code_review.get('recommended')
            if recommended:
                username = recommended.get('username', '')
                name = recommended.get('name', '')
                display_name = recommended.get('display_name', '')
                print(f"[DEBUG] 检查 recommended - 用户: {username}, 名称: {name}, 显示名: {display_name}")
                if (username and str(username).lower() == ITC_USERNAME) or \
                   (name and ITC_USERNAME in name.lower()) or \
                   (display_name and ITC_USERNAME in display_name.lower()):
                    itc_score = 1  # recommended = +1
                    itc_name = name or display_name or username
                    print(f"[DEBUG] 找到ITC用户评分 (recommended): {itc_score}")

            # 检查 rejected 字段
            rejected = code_review.get('rejected')
            if rejected and itc_score is None:
                username = rejected.get('username', '')
                name = rejected.get('name', '')
                display_name = rejected.get('display_name', '')
                print(f"[DEBUG] 检查 rejected - 用户: {username}, 名称: {name}, 显示名: {display_name}")
                if (username and str(username).lower() == ITC_USERNAME) or \
                   (name and ITC_USERNAME in name.lower()) or \
                   (display_name and ITC_USERNAME in display_name.lower()):
                    itc_score = -1  # rejected = -1
                    itc_name = name or display_name or username
                    print(f"[DEBUG] 找到ITC用户评分 (rejected): {itc_score}")
        
        # 确定状态
        if itc_score is None:
            status = 'pending'
        elif itc_score >= 1:
            status = 'approved'
        elif itc_score <= -1:
            status = 'rejected'
        else:
            status = 'pending'
        
        return {
            'success': True,
            'status': status,
            'itc_score': itc_score,
            'itc_name': itc_name,
            'checked_at': datetime.now()
        }


def check_gerrit_review_status(change_id):
    """
    便捷的查询函数

    Args:
        change_id: Gerrit Change ID (如 '7925')

    Returns:
        dict: 评审状态信息
    """
    from datetime import datetime

    # 如果 Gerrit 检查被禁用，返回默认状态
    if not GERRIT_ENABLED:
        logger.info(f"Gerrit 检查已禁用，跳过变更 {change_id} 的状态查询")
        return {
            'success': True,  # 禁用视为成功，但不更新
            'status': 'pending',
            'itc_score': None,
            'itc_name': None,
            'checked_at': datetime.now()
        }

    api = GerritAPI()
    return api.get_itc_review_status(change_id)


def get_display_gerrit_status(gerrit_status, itc_score, latest_script_status=None):
    """
    获取用于显示的Gerrit评审状态（6种状态）
    
    状态定义：
    - 评审中：没有ITC评分，且不是merged/abandoned
    - merged：已经merge
    - abandon：abandoned
    - 已通过：已经merge并且最近一次脚本执行结果是OK
    - itc执行失败：ITC扣了一分 (itc_score <= -1)
    - itc执行成功：ITC+1分 (itc_score >= 1)
    
    Args:
        gerrit_status: 原始Gerrit状态 (merged, abandoned, approved, rejected, pending)
        itc_score: ITC评分 (-2, -1, 0, +1, +2)
        latest_script_status: 最近一次脚本执行状态 (OK, NG, ERROR等)
    
    Returns:
        str: 显示状态
    """
    # 首先处理 merged 和 abandoned
    if gerrit_status == 'merged':
        # 如果已经merge，检查最近一次执行结果
        if latest_script_status == 'OK':
            return '已通过'
        return 'merged'
    
    if gerrit_status == 'abandoned':
        return 'abandon'
    
    # 处理ITC评分状态
    if itc_score is not None:
        if itc_score >= 1:
            return 'itc执行成功'
        elif itc_score <= -1:
            return 'itc执行失败'
    
    # 默认状态：评审中
    return '评审中'


def get_display_status_color(display_status):
    """
    获取显示状态对应的颜色
    
    Returns:
        str: CSS颜色值
    """
    color_map = {
        '评审中': '#ffc107',      # 黄色
        'merged': '#17a2b8',      # 青色
        'abandon': '#6c757d',     # 灰色
        '已通过': '#28a745',      # 绿色
        'itc执行失败': '#dc3545', # 红色
        'itc执行成功': '#28a745'  # 绿色
    }
    return color_map.get(display_status, '#999')


if __name__ == '__main__':
    # 测试
    import sys
    if len(sys.argv) > 1:
        change_id = sys.argv[1]
        result = check_gerrit_review_status(change_id)
        print(f"变更 {change_id} 的ITC评审状态:")
        print(f"  状态: {result['status']}")
        print(f"  ITC评分: {result['itc_score']}")
        print(f"  ITC用户: {result['itc_name']}")
    else:
        print("用法: python gerrit_api.py <change_id>")

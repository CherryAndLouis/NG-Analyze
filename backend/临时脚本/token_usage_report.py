"""
Token使用统计报告脚本

功能：
1. 读取Excel统计数据和用户组映射
2. 统计每个组和每个人的Token使用情况
3. 计算平均值，生成Top10排行
4. 生成详细的HTML报告邮件（使用Outlook发送）
5. 支持定时发送

作者：Qoder
日期：2026-05-09
"""

import os
import sys
import yaml
import pandas as pd
import win32com.client as win32
from datetime import datetime, timedelta
import logging
from typing import Dict, List, Tuple, Optional
from collections import defaultdict

# 添加backend目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)


class TokenUsageReporter:
    """Token使用统计报告器"""
    
    def __init__(self, 
                 usage_excel_path: str,
                 user_group_yml_path: str,
                 report_period: str = None):
        """
        初始化
        
        Args:
            usage_excel_path: Token使用统计Excel文件路径
            user_group_yml_path: 用户组映射YAML文件路径
            report_period: 报告周期描述，如 '2026-05' 或 '2026-05-09'
        """
        self.usage_excel_path = usage_excel_path
        self.user_group_yml_path = user_group_yml_path
        self.report_period = report_period or datetime.now().strftime('%Y-%m')
        
        # 用户-组映射
        self.user_group_map: Dict[str, str] = {}
        # 令牌-用户名映射
        self.token_user_map: Dict[str, str] = {}
        # 统计数据
        self.usage_data: pd.DataFrame = None
        self.group_stats: Dict = {}
        self.user_stats: Dict = {}
        # 各组总人数（用于活跃度计算）
        self.group_total_count: Dict[str, int] = {}
        # 活跃度统计
        self.activity_stats: Dict = {}
        
    def load_user_group_mapping(self) -> Dict[str, str]:
        """加载用户组映射"""
        with open(self.user_group_yml_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        self.user_group_map = data.get('module', {})
        logger.info(f"加载用户组映射: {len(self.user_group_map)} 个用户")
        return self.user_group_map
    
    def match_token_to_user(self, token: str) -> Tuple[str, str]:
        """将令牌名称匹配到用户名和组"""
        digits = token[1:] if len(token) > 1 else token
        
        for username, group in self.user_group_map.items():
            if username.endswith(digits):
                self.token_user_map[token] = username
                return username, group
        
        return token, '未分组'
    
    def load_usage_data(self) -> pd.DataFrame:
        """加载Token使用统计数据"""
        self.usage_data = pd.read_excel(self.usage_excel_path)
        logger.info(f"加载使用数据: {len(self.usage_data)} 条记录")
        return self.usage_data
    
    def process_data(self) -> Tuple[Dict, Dict]:
        """处理数据，合并同一用户的多个模型数据"""
        self.load_user_group_mapping()
        self.load_usage_data()
        
        user_summary: Dict[str, Dict] = defaultdict(lambda: {
            'username': '',
            'group': '',
            'call_count': 0,
            'input_tokens': 0,
            'output_tokens': 0,
            'total_tokens': 0,
            'model_count': 0
        })
        
        group_users: Dict[str, List[str]] = defaultdict(list)
        
        for _, row in self.usage_data.iterrows():
            token = row['令牌名称']
            username, group = self.match_token_to_user(token)
            
            user_key = username
            user_summary[user_key]['username'] = username
            user_summary[user_key]['group'] = group
            user_summary[user_key]['call_count'] += int(row['调用次数'])
            user_summary[user_key]['input_tokens'] += int(row['输入Token'])
            user_summary[user_key]['output_tokens'] += int(row['输出Token'])
            user_summary[user_key]['total_tokens'] += int(row['总Token'])
            user_summary[user_key]['model_count'] += 1
            
            if username not in group_users[group]:
                group_users[group].append(username)
        
        # 计算组统计
        group_summary: Dict[str, Dict] = defaultdict(lambda: {
            'user_count': 0,
            'total_call_count': 0,
            'total_input_tokens': 0,
            'total_output_tokens': 0,
            'total_tokens': 0,
            'avg_tokens_per_user': 0,
            'avg_call_count_per_user': 0
        })
        
        for group, users in group_users.items():
            group_total_tokens = sum(user_summary[u]['total_tokens'] for u in users)
            group_total_calls = sum(user_summary[u]['call_count'] for u in users)
            group_total_input = sum(user_summary[u]['input_tokens'] for u in users)
            group_total_output = sum(user_summary[u]['output_tokens'] for u in users)
            
            group_summary[group]['user_count'] = len(users)
            group_summary[group]['total_call_count'] = group_total_calls
            group_summary[group]['total_input_tokens'] = group_total_input
            group_summary[group]['total_output_tokens'] = group_total_output
            group_summary[group]['total_tokens'] = group_total_tokens
            group_summary[group]['avg_tokens_per_user'] = round(group_total_tokens / len(users), 2) if len(users) > 0 else 0
            group_summary[group]['avg_call_count_per_user'] = round(group_total_calls / len(users), 2) if len(users) > 0 else 0
        
        self.group_stats = dict(group_summary)
        self.user_stats = dict(user_summary)
        
        # 计算各组总人数和活跃度
        self._calculate_activity_stats(group_users)
        
        logger.info(f"处理完成: {len(self.group_stats)} 个组, {len(self.user_stats)} 个用户")
        return self.group_stats, self.user_stats
    
    def _calculate_activity_stats(self, active_group_users: Dict[str, List[str]]):
        """计算各组活跃度统计"""
        # 统计每个组的总人数
        group_total_users: Dict[str, int] = defaultdict(int)
        for username, group in self.user_group_map.items():
            group_total_users[group] += 1
        
        self.group_total_count = dict(group_total_users)
        
        # 计算活跃度（排除开发组）
        activity_stats = {}
        exclude_groups = ['开发']
        
        total_active = 0
        total_members = 0
        
        for group, total_count in group_total_users.items():
            if group in exclude_groups:
                continue
            
            active_count = len(active_group_users.get(group, []))
            activity_rate = round(active_count / total_count * 100, 1) if total_count > 0 else 0
            
            activity_stats[group] = {
                'total_members': total_count,
                'active_users': active_count,
                'activity_rate': activity_rate
            }
            
            total_active += active_count
            total_members += total_count
        
        # 总体活跃度
        total_activity_rate = round(total_active / total_members * 100, 1) if total_members > 0 else 0
        activity_stats['总体'] = {
            'total_members': total_members,
            'active_users': total_active,
            'activity_rate': total_activity_rate
        }
        
        self.activity_stats = activity_stats
        logger.info(f"活跃度统计: 总体 {total_active}/{total_members} = {total_activity_rate}%")
    
    def get_top10_users(self) -> List[Tuple[str, Dict]]:
        """获取Token使用量Top10用户"""
        sorted_users = sorted(
            self.user_stats.items(),
            key=lambda x: x[1]['total_tokens'],
            reverse=True
        )
        return sorted_users[:10]
    
    def format_token_number(self, num: int) -> str:
        """格式化Token数量（转换为K或M单位）"""
        if num >= 1_000_000:
            return f"{num / 1_000_000:.2f}M"
        elif num >= 1_000:
            return f"{num / 1_000:.2f}K"
        else:
            return str(num)
    
    def generate_html_report(self) -> str:
        """生成HTML格式的统计报告"""
        self.process_data()
        top10 = self.get_top10_users()
        
        total_users = len(self.user_stats)
        total_tokens = sum(u['total_tokens'] for u in self.user_stats.values())
        total_calls = sum(u['call_count'] for u in self.user_stats.values())
        avg_tokens_per_user = round(total_tokens / total_users, 2) if total_users > 0 else 0
        
        now = datetime.now()
        report_date = now.strftime('%Y-%m-%d')
        
        html_content = f"""
<html>
<head>
    <meta charset="utf-8">
</head>
<body style="font-family: 'Microsoft YaHei', Arial, sans-serif; font-size: 12px;">
    <table width="600" border="0" cellpadding="10" cellspacing="0" align="center" bgcolor="#ffffff">
        <!-- 标题 -->
        <tr>
            <td align="center" style="border-bottom: 1px solid #1890ff; padding-bottom: 8px;">
                <font color="#1890ff" size="4"><b>Token使用统计报告</b></font><br/>
                <font color="#666" size="2">统计周期: {self.report_period} | 生成日期: {report_date}</font>
            </td>
        </tr>
        
        <!-- 总体统计 -->
        <tr>
            <td bgcolor="#1890ff" style="padding: 8px;">
                <font color="#ffffff" size="3"><b>总体使用情况</b></font><br/><br/>
                <table width="100%" border="0" cellpadding="5" cellspacing="0">
                    <tr>
                        <td align="center" bgcolor="#1890ff">
                            <font color="#ffffff" size="3"><b>{total_users}</b></font><br/>
                            <font color="#ffffff" size="2">活跃用户数</font>
                        </td>
                        <td align="center" bgcolor="#1890ff">
                            <font color="#ffffff" size="3"><b>{self.format_token_number(total_tokens)}</b></font><br/>
                            <font color="#ffffff" size="2">总Token消耗</font>
                        </td>
                        <td align="center" bgcolor="#1890ff">
                            <font color="#ffffff" size="3"><b>{total_calls}</b></font><br/>
                            <font color="#ffffff" size="2">总调用次数</font>
                        </td>
                        <td align="center" bgcolor="#1890ff">
                            <font color="#ffffff" size="3"><b>{self.format_token_number(avg_tokens_per_user)}</b></font><br/>
                            <font color="#ffffff" size="2">人均Token消耗</font>
                        </td>
                    </tr>
                </table>
            </td>
        </tr>
        
        <!-- 各组活跃度统计 -->
        <tr>
            <td style="padding-top: 10px;">
                <font color="#333" size="3"><b>&nbsp;&nbsp;各组人员活跃度统计</b></font><font color="#999" size="2">（排除开发组）</font>
            </td>
        </tr>
        <tr>
            <td>
                <table width="100%" border="1" cellpadding="4" cellspacing="0" style="border-color: #ddd;">
                    <tr bgcolor="#f0f0f0">
                        <th><font size="2">组名</font></th>
                        <th><font size="2">总人数</font></th>
                        <th><font size="2">活跃人数</font></th>
                        <th><font size="2">活跃率</font></th>
                    </tr>
                    {self._generate_activity_rows_outlook()}
                </table>
            </td>
        </tr>
        
        <!-- Top10用户 -->
        <tr>
            <td style="padding-top: 10px;">
                <font color="#333" size="3"><b>&nbsp;&nbsp;Token使用量 Top10 用户</b></font>
            </td>
        </tr>
        <tr>
            <td>
                <table width="100%" border="1" cellpadding="4" cellspacing="0" style="border-color: #ddd;">
                    <tr bgcolor="#f0f0f0">
                        <th><font size="2">排名</font></th>
                        <th><font size="2">用户名</font></th>
                        <th><font size="2">所属组</font></th>
                        <th><font size="2">调用次数</font></th>
                        <th><font size="2">输入Token</font></th>
                        <th><font size="2">输出Token</font></th>
                        <th><font size="2">总Token</font></th>
                    </tr>
                    {self._generate_top10_rows_outlook(top10)}
                </table>
            </td>
        </tr>
        
        <!-- 各组统计 -->
        <tr>
            <td style="padding-top: 10px;">
                <font color="#333" size="3"><b>&nbsp;&nbsp;各组Token使用统计</b></font>
            </td>
        </tr>
        <tr>
            <td>
                <table width="100%" border="1" cellpadding="4" cellspacing="0" style="border-color: #ddd;">
                    <tr bgcolor="#f0f0f0">
                        <th><font size="2">组名</font></th>
                        <th><font size="2">用户数</font></th>
                        <th><font size="2">总调用次数</font></th>
                        <th><font size="2">输入Token</font></th>
                        <th><font size="2">输出Token</font></th>
                        <th><font size="2">总Token</font></th>
                        <th><font size="2">人均Token</font></th>
                        <th><font size="2">人均调用</font></th>
                    </tr>
                    {self._generate_group_rows_outlook()}
                </table>
            </td>
        </tr>
        
        <!-- 各组详细 -->
        <tr>
            <td style="padding-top: 10px;">
                <font color="#333" size="3"><b>&nbsp;&nbsp;各组用户详细使用情况</b></font>
            </td>
        </tr>
        {self._generate_group_user_details_outlook()}
        
        <!-- 页脚 -->
        <tr>
            <td align="center" style="border-top: 1px solid #ddd; padding-top: 8px;">
                <font color="#999" size="2">本报告由自动化系统生成 | 统计周期: {self.report_period}</font>
            </td>
        </tr>
    </table>
</body>
</html>
"""
        return html_content
    
    def _generate_top10_rows_outlook(self, top10: List[Tuple[str, Dict]]) -> str:
        """生成Top10表格行(Outlook兼容)"""
        rows = []
        colors = ['#ffd700', '#c0c0c0', '#cd7f32', '#fffbe6', '#fffbe6', '#fffbe6', '#fffbe6', '#fffbe6', '#fffbe6', '#fffbe6']
        for i, (username, data) in enumerate(top10, 1):
            bg_color = colors[i-1] if i <= 10 else '#fffbe6'
            rows.append(f"""
                    <tr bgcolor="{bg_color}">
                        <td><font size="2"><b>{i}</b></font></td>
                        <td><font size="2">{username}</font></td>
                        <td><font size="2">{data['group']}</font></td>
                        <td><font size="2">{data['call_count']}</font></td>
                        <td><font size="2">{self.format_token_number(data['input_tokens'])}</font></td>
                        <td><font size="2">{self.format_token_number(data['output_tokens'])}</font></td>
                        <td><font size="2"><b>{self.format_token_number(data['total_tokens'])}</b></font></td>
                    </tr>""")
        return ''.join(rows)
    
    def _generate_activity_rows_outlook(self) -> str:
        """生成活跃度表格行(Outlook兼容)"""
        rows = []
        # 按活跃率排序（总体放在最后）
        sorted_activity = sorted(
            [(k, v) for k, v in self.activity_stats.items() if k != '总体'],
            key=lambda x: x[1]['activity_rate'],
            reverse=True
        )
        
        for group, data in sorted_activity:
            # 活跃率颜色：>80%绿色，>50%黄色，<50%红色
            rate = data['activity_rate']
            if rate >= 80:
                rate_color = '#52c41a'  # 绿色
            elif rate >= 50:
                rate_color = '#faad14'  # 黄色
            else:
                rate_color = '#f5222d'  # 红色
            
            rows.append(f"""
                    <tr>
                        <td><font size="2"><b>{group}</b></font></td>
                        <td><font size="2">{data['total_members']}</font></td>
                        <td><font size="2">{data['active_users']}</font></td>
                        <td><font size="2" color="{rate_color}"><b>{data['activity_rate']}%</b></font></td>
                    </tr>""")
        
        # 总体行（蓝色背景）
        if '总体' in self.activity_stats:
            total_data = self.activity_stats['总体']
            rows.append(f"""
                    <tr bgcolor="#e6f7ff">
                        <td><font size="2"><b>总体</b></font></td>
                        <td><font size="2"><b>{total_data['total_members']}</b></font></td>
                        <td><font size="2"><b>{total_data['active_users']}</b></font></td>
                        <td><font size="2" color="#1890ff"><b>{total_data['activity_rate']}%</b></font></td>
                    </tr>""")
        
        return ''.join(rows)
    
    def _generate_group_rows_outlook(self) -> str:
        """生成组统计表格行(Outlook兼容)"""
        sorted_groups = sorted(self.group_stats.items(), key=lambda x: x[1]['total_tokens'], reverse=True)
        rows = []
        for group, data in sorted_groups:
            rows.append(f"""
                    <tr>
                        <td><font size="2"><b>{group}</b></font></td>
                        <td><font size="2">{data['user_count']}</font></td>
                        <td><font size="2">{data['total_call_count']}</font></td>
                        <td><font size="2">{self.format_token_number(data['total_input_tokens'])}</font></td>
                        <td><font size="2">{self.format_token_number(data['total_output_tokens'])}</font></td>
                        <td><font size="2"><b>{self.format_token_number(data['total_tokens'])}</b></font></td>
                        <td><font size="2">{self.format_token_number(int(data['avg_tokens_per_user']))}</font></td>
                        <td><font size="2">{data['avg_call_count_per_user']}</font></td>
                    </tr>""")
        return ''.join(rows)
    
    def _generate_group_user_details_outlook(self) -> str:
        """生成各组用户详细列表(Outlook兼容)"""
        group_users: Dict[str, List[Tuple[str, Dict]]] = defaultdict(list)
        for username, data in self.user_stats.items():
            group_users[data['group']].append((username, data))
        
        sorted_groups = sorted(group_users.items(), key=lambda x: sum(u[1]['total_tokens'] for u in x[1]), reverse=True)
        
        sections = []
        for group, users in sorted_groups:
            sorted_users = sorted(users, key=lambda x: x[1]['total_tokens'], reverse=True)
            
            user_rows = []
            for username, data in sorted_users:
                user_rows.append(f"""
                        <tr>
                            <td><font size="2">{username}</font></td>
                            <td><font size="2">{data['call_count']}</font></td>
                            <td><font size="2">{self.format_token_number(data['input_tokens'])}</font></td>
                            <td><font size="2">{self.format_token_number(data['output_tokens'])}</font></td>
                            <td><font size="2">{self.format_token_number(data['total_tokens'])}</font></td>
                        </tr>""")
            
            sections.append(f"""
            <tr>
                <td style="padding-top: 8px;">
                    <font color="#1890ff" size="2"><b>{group}组 (共{len(users)}人)</b></font><br/>
                    <table width="100%" border="1" cellpadding="4" cellspacing="0" style="border-color: #ddd;">
                        <tr bgcolor="#f0f0f0">
                            <th><font size="2">用户名</font></th>
                            <th><font size="2">调用次数</font></th>
                            <th><font size="2">输入Token</font></th>
                            <th><font size="2">输出Token</font></th>
                            <th><font size="2">总Token</font></th>
                        </tr>
                        {''.join(user_rows)}
                    </table>
                </td>
            </tr>""")
        
        return ''.join(sections)
    
    def _generate_top10_rows(self, top10: List[Tuple[str, Dict]]) -> str:
        """生成Top10表格行"""
        rows = []
        for i, (username, data) in enumerate(top10, 1):
            rows.append(f"""
            <tr class="top-user">
                <td><strong>{i}</strong></td>
                <td>{username}</td>
                <td>{data['group']}</td>
                <td>{data['call_count']}</td>
                <td>{self.format_token_number(data['input_tokens'])}</td>
                <td>{self.format_token_number(data['output_tokens'])}</td>
                <td><strong>{self.format_token_number(data['total_tokens'])}</strong></td>
            </tr>
""")
        return ''.join(rows)
    
    def _generate_group_rows(self) -> str:
        """生成组统计表格行"""
        sorted_groups = sorted(
            self.group_stats.items(),
            key=lambda x: x[1]['total_tokens'],
            reverse=True
        )
        rows = []
        for group, data in sorted_groups:
            rows.append(f"""
            <tr>
                <td><strong>{group}</strong></td>
                <td>{data['user_count']}</td>
                <td>{data['total_call_count']}</td>
                <td>{self.format_token_number(data['total_input_tokens'])}</td>
                <td>{self.format_token_number(data['total_output_tokens'])}</td>
                <td><strong>{self.format_token_number(data['total_tokens'])}</strong></td>
                <td>{self.format_token_number(int(data['avg_tokens_per_user']))}</td>
                <td>{data['avg_call_count_per_user']}</td>
            </tr>
""")
        return ''.join(rows)
    
    def _generate_group_user_details(self) -> str:
        """生成各组用户详细列表"""
        group_users: Dict[str, List[Tuple[str, Dict]]] = defaultdict(list)
        for username, data in self.user_stats.items():
            group_users[data['group']].append((username, data))
        
        sorted_groups = sorted(
            group_users.items(),
            key=lambda x: sum(u[1]['total_tokens'] for u in x[1]),
            reverse=True
        )
        
        sections = []
        for group, users in sorted_groups:
            sorted_users = sorted(users, key=lambda x: x[1]['total_tokens'], reverse=True)
            
            user_rows = []
            for username, data in sorted_users:
                user_rows.append(f"""
                <tr>
                    <td>{username}</td>
                    <td>{data['call_count']}</td>
                    <td>{self.format_token_number(data['input_tokens'])}</td>
                    <td>{self.format_token_number(data['output_tokens'])}</td>
                    <td>{self.format_token_number(data['total_tokens'])}</td>
                </tr>
""")
            
            sections.append(f"""
        <div class="group-summary">
            <h3 style="color: #1890ff; margin-bottom: 5px; font-size: 13px;">{group}组 (共{len(users)}人)</h3>
            <table>
                <tr>
                    <th>用户名</th>
                    <th>调用次数</th>
                    <th>输入Token</th>
                    <th>输出Token</th>
                    <th>总Token</th>
                </tr>
                {''.join(user_rows)}
            </table>
        </div>
""")
        
        return ''.join(sections)
    
    def save_report_to_file(self, output_path: str = None) -> str:
        """保存报告到文件"""
        if output_path is None:
            output_path = os.path.join(
                os.path.dirname(self.usage_excel_path),
                f"token_usage_report_{self.report_period}.html"
            )
        
        html_content = self.generate_html_report()
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        logger.info(f"报告已保存: {output_path}")
        return output_path


def send_mail_with_outlook(to_list: List[str], 
                           subject: str,
                           html_body: str,
                           cc_list: List[str] = None,
                           attachments: List[str] = None) -> bool:
    """
    使用Outlook发送邮件
    
    Args:
        to_list: 收件人列表
        cc_list: 抄送列表
        subject: 邮件主题
        html_body: HTML正文
        attachments: 附件路径列表
        
    Returns:
        是否发送成功
    """
    try:
        outlook = win32.Dispatch('Outlook.Application')
        mail = outlook.CreateItem(0)  # 0 = MailItem
        
        mail.To = ";".join(to_list)
        if cc_list:
            mail.CC = ";".join(cc_list)
        
        mail.Subject = subject
        mail.HTMLBody = html_body
        
        # 添加附件
        if attachments:
            for path in attachments:
                abs_path = os.path.abspath(path)
                if os.path.exists(abs_path):
                    mail.Attachments.Add(abs_path)
        
        # 发送邮件
        mail.Send()
        logger.info(f"邮件发送成功，收件人: {to_list}")
        return True
        
    except Exception as e:
        logger.error(f"邮件发送失败: {e}")
        return False


# ============================================
# 统一入口函数 - 只需修改文件名和时间范围
# ============================================

def generate_and_send_token_report(
    excel_filename: str = "usage_stats_20260509_150313.xlsx",
    period_type: str = "daily",  # "daily" 或 "weekly"
    to_list: List[str] = None,
    cc_list: List[str] = None,
    send_email: bool = True,
    save_file: bool = True
) -> TokenUsageReporter:
    """
    统一入口：生成Token使用统计报告并发送邮件
    
    Args:
        excel_filename: Excel数据文件名（只需修改这个）
        period_type: 统计周期类型
            - "daily": 当天统计，报告周期显示为 YYYY-MM-DD
            - "weekly": 一周统计，报告周期显示为 YYYY-MM-DD ~ YYYY-MM-DD
        to_list: 收件人邮箱列表，默认使用配置中的收件人
        cc_list: 抄送邮箱列表
        send_email: 是否发送邮件，默认True
        save_file: 是否保存HTML文件，默认True
        
    Returns:
        TokenUsageReporter实例，可获取详细统计数据
        
    使用示例:
        # 发送当天统计报告
        reporter = generate_and_send_token_report(
            excel_filename="usage_stats_20260509_150313.xlsx",
            period_type="daily"
        )
        
        # 发送一周统计报告
        reporter = generate_and_send_token_report(
            excel_filename="usage_stats_weekly_202605.xlsx",
            period_type="weekly"
        )
        
        # 仅生成报告不发送邮件
        reporter = generate_and_send_token_report(
            excel_filename="usage_stats.xlsx",
            period_type="daily",
            send_email=False
        )
    """
    # 获取脚本目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # 文件路径
    excel_path = os.path.join(script_dir, excel_filename)
    user_group_path = os.path.join(script_dir, "user_list.yml")
    
    # 检查文件是否存在
    if not os.path.exists(excel_path):
        raise FileNotFoundError(f"Excel文件不存在: {excel_path}")
    if not os.path.exists(user_group_path):
        raise FileNotFoundError(f"用户组映射文件不存在: {user_group_path}")
    
    # 计算报告周期
    now = datetime.now()
    if period_type == "daily":
        report_period = now.strftime('%Y-%m-%d')
        subject_period = f"当天({report_period})"
    elif period_type == "weekly":
        # 一周：从7天前到今天
        week_start = now - timedelta(days=7)
        report_period = f"{week_start.strftime('%Y-%m-%d')} ~ {now.strftime('%Y-%m-%d')}"
        subject_period = f"本周({report_period})"
    else:
        report_period = now.strftime('%Y-%m')
        subject_period = f"本月({report_period})"
    
    # 创建报告器
    reporter = TokenUsageReporter(
        usage_excel_path=excel_path,
        user_group_yml_path=user_group_path,
        report_period=report_period
    )
    
    # 处理数据
    reporter.process_data()
    
    # 生成HTML报告
    html_content = reporter.generate_html_report()
    
    # 保存文件
    if save_file:
        output_filename = f"token_report_{period_type}_{now.strftime('%Y%m%d_%H%M%S')}.html"
        output_path = os.path.join(script_dir, output_filename)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        logger.info(f"报告已保存: {output_path}")
    
    # 发送邮件
    if send_email:
        # 默认收件人（可修改）
        default_to_list = [
            "liuxinyu18630@h3c.com",  # 替换为实际收件人
        ]
        # 默认抄送（可修改）
        default_cc_list = [
            "team@h3c.com",  # 替换为实际抄送
        ]
        actual_to_list = to_list or default_to_list
        actual_cc_list = cc_list or default_cc_list
        
        subject = f"Token使用统计报告 - {subject_period}"
        
        success = send_mail_with_outlook(
            to_list=actual_to_list,
            cc_list=actual_cc_list,
            subject=subject,
            html_body=html_content
        )
        
        if success:
            print(f"✅ 邮件发送成功！收件人: {actual_to_list}, 抄送: {actual_cc_list}")
        else:
            print(f"❌ 邮件发送失败！")
    
    # 打印摘要
    print_summary(reporter, period_type)
    
    return reporter


def print_summary(reporter: TokenUsageReporter, period_type: str):
    """打印统计摘要"""
    total_users = len(reporter.user_stats)
    total_tokens = sum(u['total_tokens'] for u in reporter.user_stats.values())
    total_calls = sum(u['call_count'] for u in reporter.user_stats.values())
    
    print("\n" + "="*60)
    print(f"📊 Token使用统计摘要 ({period_type})")
    print("="*60)
    print(f"统计周期: {reporter.report_period}")
    print(f"活跃用户: {total_users} 人")
    print(f"活跃组数: {len(reporter.group_stats)} 个")
    print(f"总Token消耗: {reporter.format_token_number(total_tokens)}")
    print(f"总调用次数: {total_calls}")
    print(f"人均Token: {reporter.format_token_number(total_tokens // total_users) if total_users > 0 else 0}")
    
    print("\n🏆 Top10 用户:")
    top10 = reporter.get_top10_users()
    for i, (username, data) in enumerate(top10, 1):
        print(f"  {i:2d}. {username}({data['group']:8s}): {reporter.format_token_number(data['total_tokens']):>10s} ({data['call_count']}次调用)")
    
    print("\n📊 各组统计:")
    sorted_groups = sorted(reporter.group_stats.items(), key=lambda x: x[1]['total_tokens'], reverse=True)
    for group, data in sorted_groups:
        print(f"  {group:10s}: {data['user_count']}人, 总{reporter.format_token_number(data['total_tokens']):>10s}, 人均{reporter.format_token_number(int(data['avg_tokens_per_user'])):>10s}")
    
    print("="*60)


# ============================================
# 快捷调用函数
# ============================================

def send_daily_report(excel_filename: str = None):
    """发送当天统计报告（快捷函数）"""
    # 如果不指定文件名，自动查找今天的文件
    if excel_filename is None:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        today = datetime.now().strftime('%Y%m%d')
        # 查找匹配今天日期的文件
        import glob
        pattern = os.path.join(script_dir, f"usage_stats_{today}*.xlsx")
        files = glob.glob(pattern)
        if files:
            excel_filename = os.path.basename(files[0])
        else:
            # 使用默认文件名
            excel_filename = "usage_stats_20260509_150313.xlsx"
    
    return generate_and_send_token_report(
        excel_filename=excel_filename,
        period_type="daily"
    )


def send_weekly_report(excel_filename: str = None):
    """发送一周统计报告（快捷函数）"""
    if excel_filename is None:
        excel_filename = "usage_stats_20260509_150313.xlsx"
    
    return generate_and_send_token_report(
        excel_filename=excel_filename,
        period_type="weekly"
    )


def preview_report(excel_filename: str = None, period_type: str = "daily"):
    """仅预览报告，不发送邮件"""
    if excel_filename is None:
        excel_filename = "usage_stats_20260509_150313.xlsx"
    
    return generate_and_send_token_report(
        excel_filename=excel_filename,
        period_type=period_type,
        send_email=False
    )


# ============================================
# 主函数入口
# ============================================

def main():
    """
    主函数 - 直接运行即可生成并发送报告
    
    使用方式:
        1. 发送当天报告: python token_usage_report.py
        2. 发送一周报告: python token_usage_report.py weekly
        3. 仅预览不发送: python token_usage_report.py preview
    """
    import argparse
    
    parser = argparse.ArgumentParser(description='Token使用统计报告')
    parser.add_argument('mode', nargs='?', default='daily', 
                        choices=['daily', 'weekly', 'preview'],
                        help='运行模式: daily(当天), weekly(一周), preview(仅预览)')
    parser.add_argument('--file', '-f', type=str, default=None,
                        help='指定Excel文件名')
    parser.add_argument('--to', '-t', type=str, nargs='+', default=None,
                        help='收件人邮箱')
    parser.add_argument('--cc', '-c', type=str, nargs='+', default=None,
                        help='抄送邮箱')
    
    args = parser.parse_args()
    
    if args.mode == 'preview':
        preview_report(args.file, 'daily')
    elif args.mode == 'weekly':
        generate_and_send_token_report(
            excel_filename=args.file or "usage_stats_20260509_150313.xlsx",
            period_type="weekly",
            to_list=args.to,
            cc_list=args.cc
        )
    else:  # daily
        generate_and_send_token_report(
            excel_filename=args.file or "usage_stats_20260509_150313.xlsx",
            period_type="daily",
            to_list=args.to,
            cc_list=args.cc
        )


if __name__ == '__main__':
    main()
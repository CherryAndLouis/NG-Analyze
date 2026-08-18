"""
SVN脚本增量同步 - 标记删除的脚本并添加新脚本（按版本区分）
"""
import subprocess
import re
import os
from datetime import datetime
from urllib.parse import quote
import xml.etree.ElementTree as ET
import pymysql
import logging

# 配置日志 - 使用统一日志模块
from log_config import setup_svn_sync_logger
logger = setup_svn_sync_logger()

# SVN配置 - 与sync_config.py保持一致
SVN_REPOS = [
    {
        'url': 'http://10.153.3.214/comware-test-script/04.TestbladeV3.0/确定性设计/V9',
        'version': 'V9',
        'name': 'V9确定性',
        'team_level': 1
    },
    {
        'url': 'http://10.153.3.214/comware-test-script/50.多环境移植/多产品组网脚本/CR脚本_TB',
        'version': 'CR脚本',
        'name': 'CR产品',
        'team_level': 2
    },
    {
        'url': 'http://10.153.3.214/comware-test-script/04.TestbladeV3.0/V9/08.simwarev9',
        'version': 'V9',
        'name': 'V9Simware',
        'team_level': 1
    },
    {
        'url': 'http://10.153.3.214/comware-test-script/04.TestbladeV3.0/version_notsupport/V9',
        'version': 'Version_notsupport',
        'name': 'Version_notsupport',
        'team_level': 3
    },
    {
        'url': 'http://10.153.3.214/comware-test-script/50.多环境移植/多产品组网脚本/SR66I_确定性',
        'version': 'VPP',
        'name': 'VPP_SR66I确定性',
        'team_level': 1
    },
    {
        'url': 'http://10.153.3.214/comware-test-script/50.多环境移植/多产品组网脚本/SR66I_simwarev9',
        'version': 'VPP',
        'name': 'VPP_SR66I_simwarev9',
        'team_level': 1
    }
]

SVN_USERNAME = 'l18630'
SVN_PASSWORD = 'fkubth)0'

# 数据库配置
DB_CONFIG = {
    'host': '55.96.80.202',
    'port': 3306,
    'user': 'comwaretest',
    'password': '123456',
    'database': 'test_dashboard'
}

# 小组名称映射
TEAM_NAME_MAPPING = {
    '40.01_ROUTE&MPLS': 'ROUTE',
    '40.02_LAN': 'LAN',
    '40.03_WAN': 'WAN',
    '40.04_SUPPORT': 'SUPPORT',
    '40.05_IP&VPN': 'IP',
    '80.01_ACT_ROUTE&MPLS': 'ROUTE',
    'IP_IP': 'IP',
    'IP_IPBASE': 'IP',
    'IP_IPSRV': 'IP',
    'LAN_ACCESS': 'LAN',
    'LAN_LAN': 'LAN',
    'LAN_LINK': 'LAN',
    'LAN_NAT': 'LAN',
    'MPLS_L2VPN': 'ROUTE',
    'MPLS_LSM': 'ROUTE',
    'ROUTE': 'ROUTE',
    'ROUTE_BGP': 'ROUTE',
    'ROUTE_IGP': 'ROUTE',
    'ROUTE_MCAST': 'ROUTE',
    'SEC': 'SEC',
    'SUPPORT_DEV': 'SUPPORT',
    'SUPPORT_IFVLAN': 'SUPPORT',
    'SUPPORT_UI': 'SUPPORT',
    'VPN_RIR': 'IP',
    'VPN_VPN': 'IP',
    'WAN_NETFWD': 'WAN',
    'WAN_QACL': 'WAN',
    'X86': 'WAN',
    'VXLAN_20_1_10_16': 'ROUTE',  # VXLAN小组映射到ROUTE
}


def map_team_name(team_name):
    """映射小组名称"""
    if not team_name:
        return team_name
    return TEAM_NAME_MAPPING.get(team_name, team_name)


class SVNIncrementalSync:
    def __init__(self):
        # 按版本存储SVN脚本: {version: {path: script_info}}
        self.svn_scripts_by_version = {}
        # 按版本存储数据库脚本: {version: {path: script_info}}
        self.db_scripts_by_version = {}
        self.db_conn = None
        
    def connect_db(self):
        """连接数据库"""
        logger.info("连接数据库...")
        self.db_conn = pymysql.connect(**DB_CONFIG)
        logger.info("数据库连接成功")
        
    def close_db(self):
        """关闭数据库连接"""
        if self.db_conn:
            self.db_conn.close()
            
    def run_svn_command(self, command):
        """执行SVN命令"""
        cmd = ['svn'] + command
        cmd.extend(['--username', SVN_USERNAME, '--password', SVN_PASSWORD])
        cmd.extend(['--non-interactive', '--trust-server-cert-failures=unknown-ca'])
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300,
                encoding='utf-8',
                errors='ignore'
            )
            if result.returncode != 0:
                logger.error(f"SVN命令失败: {result.stderr}")
                return None
            return result.stdout
        except subprocess.TimeoutExpired:
            logger.error("SVN命令超时")
            return None
        except Exception as e:
            logger.error(f"SVN命令异常: {e}")
            return None
            
    def list_directory(self, path):
        """列出SVN目录内容"""
        output = self.run_svn_command(['list', '--xml', path])
        if not output:
            return []
        
        try:
            root = ET.fromstring(output)
            entries = []
            for entry in root.findall('.//entry'):
                name = entry.find('name')
                kind = entry.get('kind')
                if name is not None:
                    entries.append({
                        'name': name.text,
                        'kind': kind,
                        'path': path + '/' + name.text
                    })
            return entries
        except Exception as e:
            logger.error(f"解析SVN列表失败: {e}")
            return []
            
    def extract_team_name(self, script_path, svn_url, team_level):
        """从脚本路径提取小组名称"""
        relative_path = script_path.replace(svn_url, '').strip('/')
        parts = relative_path.split('/')
        if len(parts) > team_level:
            raw_team_name = parts[team_level - 1]
            return map_team_name(raw_team_name)
        return None
        
    def scan_svn_directory(self, path, team_level, svn_url, version, depth=0, max_depth=10):
        """递归扫描SVN目录"""
        if depth > max_depth:
            return
            
        entries = self.list_directory(path)
        
        for entry in entries:
            if entry['kind'] == 'file':
                name = entry['name']
                # 排除特殊文件
                if name in ['__init__.py', 'conftest.py']:
                    continue
                if any(p in name.lower() for p in ['_clear_', '_setup_', '_cleanup_']):
                    continue
                    
                # 只处理Python和TCL脚本
                if name.endswith('.py') or name.endswith('.tcl'):
                    team_name = self.extract_team_name(entry['path'], svn_url, team_level)
                    # 初始化该版本的字典
                    if version not in self.svn_scripts_by_version:
                        self.svn_scripts_by_version[version] = {}
                    self.svn_scripts_by_version[version][entry['path']] = {
                        'name': name,
                        'path': entry['path'],
                        'team_name': team_name,
                        'type': 'python' if name.endswith('.py') else 'tcl',
                        'version': version
                    }
                    
            elif entry['kind'] == 'dir':
                self.scan_svn_directory(entry['path'], team_level, svn_url, version, depth + 1, max_depth)
                
    def scan_all_svn(self):
        """扫描所有SVN仓库"""
        logger.info("开始扫描SVN仓库...")
        
        for repo in SVN_REPOS:
            logger.info(f"扫描仓库: {repo['name']} ({repo['version']}) - {repo['url']}")
            self.scan_svn_directory(repo['url'], repo['team_level'], repo['url'], repo['version'])
            
        # 统计每个版本的数量
        for version, scripts in self.svn_scripts_by_version.items():
            logger.info(f"版本 {version} SVN脚本数: {len(scripts)}")
            
        total = sum(len(s) for s in self.svn_scripts_by_version.values())
        logger.info(f"SVN扫描完成，共找到 {total} 个脚本")
        
    def load_db_scripts(self, version):
        """从数据库加载指定版本的脚本列表"""
        logger.info(f"从数据库加载 {version} 版本脚本...")
        
        cursor = self.db_conn.cursor()
        cursor.execute("""
            SELECT id, script_name, script_path, team_name, svn_status, deleted_at
            FROM test_scripts
            WHERE version = %s
        """, (version,))
        
        rows = cursor.fetchall()
        cursor.close()
        
        if version not in self.db_scripts_by_version:
            self.db_scripts_by_version[version] = {}
            
        for row in rows:
            script_id, script_name, script_path, team_name, svn_status, deleted_at = row
            # 使用script_path作为key，如果为空则用script_name
            key = script_path if script_path else script_name
            self.db_scripts_by_version[version][key] = {
                'id': script_id,
                'name': script_name,
                'path': script_path,
                'team_name': team_name,
                'svn_status': svn_status,
                'deleted_at': deleted_at
            }
            
        logger.info(f"数据库 {version} 版本加载完成，共 {len(self.db_scripts_by_version[version])} 个脚本")
        
    def analyze_diff(self, version):
        """分析指定版本的SVN和数据库差异
        
        安全保护机制：
        1. 如果SVN扫描结果为空（可能为网络/认证/超时等问题），跳过删除操作
        2. 如果删除比例过高（>30%），可能是异常情况，跳过删除并给出警告
        """
        svn_scripts = self.svn_scripts_by_version.get(version, {})
        db_scripts = self.db_scripts_by_version.get(version, {})
        
        svn_paths = set(svn_scripts.keys())
        db_paths = set(db_scripts.keys())
        
        # 安全保护1：如果SVN扫描结果为空，说明SVN扫描失败，跳过删除操作
        if not svn_paths:
            logger.error(f"版本 {version} SVN扫描结果为空！可能SVN扫描失败，跳过删除操作避免误删除")
            return {
                'version': version,
                'new_scripts': set(),
                'to_mark_deleted': set(),  # 空集，不执行删除
                'already_deleted': set(),
                'common_scripts': set(),
                'svn_count': 0,
                'db_count': len(db_paths),
                'skipped': True,
                'skip_reason': 'SVN扫描结果为空'
            }
        
        # SVN新增的脚本（数据库中没有）
        new_scripts = svn_paths - db_paths
        
        # SVN删除的脚本（数据库中有，SVN没有）
        deleted_scripts = db_paths - svn_paths
        
        # 需要检查状态的脚本（两者都有）
        common_scripts = svn_paths & db_paths
        
        # 筛选出已经是deleted状态的脚本，跳过
        already_deleted = set()
        to_mark_deleted = set()
        
        for path in deleted_scripts:
            db_script = db_scripts[path]
            if db_script['svn_status'] == 'deleted':
                already_deleted.add(path)
            else:
                to_mark_deleted.add(path)
        
        # 安全保护2：如果删除比例超过30%，可能是异常情况，跳过删除
        # 计算逻辑：(要删除的脚本数 / 数据库中的active脚本数) > 30%
        active_db_count = len(db_paths) - len(already_deleted)
        if active_db_count > 0:
            delete_ratio = len(to_mark_deleted) / active_db_count
            if delete_ratio > 0.3:
                logger.error(
                    f"版本 {version} 删除比例过高: {delete_ratio*100:.1f}% "
                    f"({len(to_mark_deleted)}/{active_db_count})，跳过删除避免误删！"
                )
                logger.warning(f"  如果确认删除，请使用 --force 参数执行")
                return {
                    'version': version,
                    'new_scripts': new_scripts,
                    'to_mark_deleted': set(),  # 空集，不执行删除
                    'already_deleted': already_deleted,
                    'common_scripts': common_scripts,
                    'svn_count': len(svn_paths),
                    'db_count': len(db_paths),
                    'skipped': True,
                    'skip_reason': f'删除比例过高({delete_ratio*100:.1f}%)'
                }
        
        logger.info(f"版本 {version} 分析结果:")
        logger.info(f"  - SVN脚本数: {len(svn_paths)}")
        logger.info(f"  - 数据库脚本数: {len(db_paths)}")
        logger.info(f"  - SVN新增脚本: {len(new_scripts)}")
        logger.info(f"  - SVN删除脚本（需标记）: {len(to_mark_deleted)}")
        logger.info(f"  - SVN删除脚本（已标记）: {len(already_deleted)}")
        logger.info(f"  - 共有脚本: {len(common_scripts)}")
        
        return {
            'version': version,
            'new_scripts': new_scripts,
            'to_mark_deleted': to_mark_deleted,
            'already_deleted': already_deleted,
            'common_scripts': common_scripts,
            'svn_count': len(svn_paths),
            'db_count': len(db_paths)
        }
        
    def mark_deleted(self, version, paths):
        """标记指定版本的脚本为已删除"""
        if not paths:
            return 0
            
        db_scripts = self.db_scripts_by_version.get(version, {})
        logger.info(f"开始标记 {version} 版本 {len(paths)} 个脚本为已删除...")
        
        cursor = self.db_conn.cursor()
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        marked_count = 0
        for path in paths:
            db_script = db_scripts.get(path)
            if not db_script:
                continue
            try:
                cursor.execute("""
                    UPDATE test_scripts
                    SET svn_status = 'deleted', deleted_at = %s
                    WHERE id = %s
                """, (now, db_script['id']))
                marked_count += 1
                logger.debug(f"标记删除: {db_script['name']} (ID: {db_script['id']})")
            except Exception as e:
                logger.error(f"标记失败: {db_script['name']}, {e}")
                
        self.db_conn.commit()
        cursor.close()
        
        logger.info(f"{version} 版本标记完成，共标记 {marked_count} 个脚本")
        return marked_count
        
    def add_new_scripts(self, version, paths):
        """新增SVN中新发现的脚本到数据库
        
        Args:
            version: 版本号
            paths: 脚本路径集合
        """
        if not paths:
            return 0
        
        svn_scripts = self.svn_scripts_by_version.get(version, {})
        logger.info(f"开始新增 {version} 版本 {len(paths)} 个脚本...")
        
        cursor = self.db_conn.cursor()
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        added_count = 0
        for path in paths:
            svn_script = svn_scripts.get(path)
            if not svn_script:
                continue
            try:
                # 新增脚本，默认状态
                # is_flaky = 0（非Flaky）
                # status = NULL（无执行记录）
                # svn_status = 'active'（SVN中存在）
                cursor.execute("""
                    INSERT INTO test_scripts 
                    (version, script_name, script_path, team_name, status, is_flaky, svn_status, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, NULL, 0, 'active', %s, %s)
                """, (version, svn_script['name'], path, svn_script.get('team_name'), now, now))
                added_count += 1
                logger.debug(f"新增: {svn_script['name']} (路径: {path})")
            except Exception as e:
                logger.error(f"新增失败: {svn_script['name']}, {e}")
        
        self.db_conn.commit()
        cursor.close()
        
        logger.info(f"{version} 版本新增完成，共新增 {added_count} 个脚本")
        return added_count
        
    def generate_report(self, diff_results, marked_counts):
        """生成同步报告"""
        report = []
        report.append("=" * 80)
        report.append("SVN脚本增量同步报告")
        report.append(f"同步时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("=" * 80)
        report.append("")
        
        total_svn = 0
        total_db = 0
        total_new = 0
        total_to_mark = 0
        total_marked = 0
        
        for result in diff_results:
            version = result['version']
            report.append(f"版本: {version}")
            report.append(f"  - SVN脚本数: {result['svn_count']}")
            report.append(f"  - 数据库脚本数: {result['db_count']}")
            report.append(f"  - SVN新增: {len(result['new_scripts'])} 个")
            report.append(f"  - 实际新增: {result.get('added_count', 0)} 个")
            report.append(f"  - SVN删除（需标记）: {len(result['to_mark_deleted'])} 个")
            report.append(f"  - SVN删除（已标记）: {len(result['already_deleted'])} 个")
            report.append(f"  - 实际标记: {marked_counts.get(version, 0)} 个")
            report.append("")
            
            total_svn += result['svn_count']
            total_db += result['db_count']
            total_new += len(result['new_scripts'])
            total_to_mark += len(result['to_mark_deleted'])
            total_marked += marked_counts.get(version, 0)
            
        report.append("汇总:")
        report.append(f"  - SVN脚本总数: {total_svn}")
        report.append(f"  - 数据库脚本总数: {total_db}")
        report.append(f"  - SVN新增总数: {total_new}")
        report.append(f"  - 需标记删除总数: {total_to_mark}")
        report.append(f"  - 实际标记总数: {total_marked}")
        report.append("")
        report.append("=" * 80)
        
        return "\n".join(report)
        
    def run(self, add_new=False, preview=False, force=False):
        """执行增量同步
        
        Args:
            add_new: 是否添加SVN新增的脚本
            preview: 是否只预览不执行
            force: 是否强制执行删除（跳过安全保护）
        """
        try:
            # 1. 连接数据库
            self.connect_db()
            
            # 2. 扫描SVN（按版本存储）
            self.scan_all_svn()
            
            # 3. 获取所有涉及的版本
            versions = set(repo['version'] for repo in SVN_REPOS)
            logger.info(f"涉及版本: {versions}")
            
            # 安全检查：如果所有SVN仓库都扫描失败，中止同步
            total_svn_scanned = sum(len(s) for s in self.svn_scripts_by_version.values())
            if total_svn_scanned == 0:
                logger.error("SVN扫描结果全为空！可能SVN服务器不可达，同步中止")
                logger.error("请检查：")
                logger.error("  1. SVN服务器是否可达 (10.153.3.214)")
                logger.error("  2. SVN认证是否成功 (用户名/密码)")
                logger.error("  3. 网络连接是否正常")
                return []
            logger.info(f"SVN扫描完成，总计 {total_svn_scanned} 个脚本")
            
            if not force:
                logger.info("安全保护已启用：如SVN扫描失败或删除比例过高，将自动跳过")
                logger.info("  如需强制执行删除，请使用 --force 参数")
            else:
                logger.warning("⚠️ 强制模式已启用：将跳过安全保护，可能造成误删除！")
            
            # 4. 按版本分别处理
            diff_results = []
            marked_counts = {}
            added_counts = {}
            skipped_versions = []
            
            for version in versions:
                # 加载该版本的数据库脚本
                self.load_db_scripts(version)
                
                # 分析差异
                diff_result = self.analyze_diff(version)
                diff_results.append(diff_result)
                
                # 如果被跳过，记录并继续
                if diff_result.get('skipped'):
                    skip_reason = diff_result.get('skip_reason', '未知原因')
                    logger.warning(f"版本 {version} 被跳过：{skip_reason}")
                    skipped_versions.append((version, skip_reason))
                    marked_counts[version] = 0
                    added_counts[version] = 0
                    # 即使跳过删除，仍可添加新脚本
                    if add_new and diff_result.get('new_scripts'):
                        added_counts[version] = self.add_new_scripts(version, diff_result['new_scripts'])
                    continue
                    
                if preview:
                    marked_counts[version] = 0
                    added_counts[version] = 0
                    continue
                    
                # 标记删除的脚本
                if diff_result['to_mark_deleted']:
                    marked_counts[version] = self.mark_deleted(version, diff_result['to_mark_deleted'])
                else:
                    marked_counts[version] = 0
                
                # 新增SVN新发现的脚本
                if add_new and diff_result['new_scripts']:
                    added_counts[version] = self.add_new_scripts(version, diff_result['new_scripts'])
                else:
                    added_counts[version] = 0
                
                # 更新diff_result中的added_count
                diff_result['added_count'] = added_counts[version]
            
            # 输出跳过版本汇总
            if skipped_versions:
                logger.warning("\n以下版本被跳过（未执行删除操作）：")
                for v, reason in skipped_versions:
                    logger.warning(f"  - {v}: {reason}")
            
            # 5. 生成报告
            report = self.generate_report(diff_results, marked_counts)
            logger.info("\n" + report)
            
            if preview:
                logger.info("预览模式，未执行任何操作")
            
            return diff_results
            
        finally:
            self.close_db()


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='SVN脚本增量同步（按版本区分）')
    parser.add_argument('--preview', action='store_true', help='只预览不执行')
    parser.add_argument('--add-new', action='store_true', help='添加SVN新增的脚本')
    parser.add_argument('--version', type=str, default=None, help='指定同步的版本（默认全部）')
    parser.add_argument('--force', action='store_true', help='强制执行删除（跳过安全保护，慎用！）')
    
    args = parser.parse_args()
    
    sync = SVNIncrementalSync()
    
    logger.info("=" * 80)
    logger.info("SVN脚本增量同步工具（按版本区分）")
    logger.info("=" * 80)
    
    if args.preview:
        logger.info("运行模式: 预览模式（不执行任何操作）")
    else:
        logger.info("运行模式: 执行模式")
        logger.info(f"  - 添加新脚本: {'是' if args.add_new else '否'}")
        logger.info(f"  - 强制删除: {'是' if args.force else '否'}")
        if args.version:
            logger.info(f"  - 指定版本: {args.version}")
        else:
            logger.info("  - 同步版本: 全部")
    
    sync.run(add_new=args.add_new, preview=args.preview, force=args.force)
    
    logger.info("\n同步完成！")


if __name__ == '__main__':
    main()

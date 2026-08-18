"""SVN仓库扫描工具 - 扫描Python和TCL脚本"""
import subprocess
import re
import os
from datetime import datetime
from urllib.parse import quote
import xml.etree.ElementTree as ET

# 小组名称映射表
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
    'X86_X86': 'WAN',
    'VXLAN_20_1_10_16': 'ROUTE',  # VXLAN小组映射到ROUTE
}


def map_team_name(team_name):
    """映射小组名称
    
    Args:
        team_name: 原始小组名称
        
    Returns:
        映射后的小组名称，如果没有映射则返回原名称
    """
    if not team_name:
        return team_name
    return TEAM_NAME_MAPPING.get(team_name, team_name)


class SVNScanner:
    def __init__(self, svn_url, username=None, password=None, team_level=None):
        self.svn_url = svn_url
        self.username = username
        self.password = password
        self.team_level = team_level  # 小组名称所在的目录层级
        self.scripts = []
        # 排除的文件列表
        self.excluded_files = ['__init__.py', 'conftest.py']
        # 排除的文件名模式（包含这些关键字的文件会被排除）
        self.excluded_patterns = ['_clear_', '_setup_', '_cleanup_']
    
    def _run_svn_command(self, command):
        """执行SVN命令"""
        cmd = ['svn'] + command
        
        if self.username and self.password:
            cmd.extend(['--username', self.username, '--password', self.password])
        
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
                print(f"SVN命令执行失败: {' '.join(cmd)}")
                print(f"错误: {result.stderr}")
                return None
            
            return result.stdout
        except subprocess.TimeoutExpired:
            print(f"SVN命令超时: {' '.join(cmd)}")
            return None
        except Exception as e:
            print(f"执行SVN命令出错: {e}")
            return None
    
    def _list_directory(self, path):
        """列出SVN目录内容"""
        output = self._run_svn_command(['list', '--xml', path])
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
                        'kind': kind,  # 'file' or 'dir'
                        'path': path + '/' + name.text
                    })
            
            return entries
        except Exception as e:
            print(f"解析SVN列表失败: {e}")
            return []
    
    def _extract_team_name(self, script_path):
        """从脚本路径中提取小组名称
        
        Args:
            script_path: 脚本的完整SVN路径
            
        Returns:
            小组名称，如果未配置team_level则返回None
        """
        if self.team_level is None:
            return None
        
        # 移除SVN基础URL，获取相对路径
        relative_path = script_path.replace(self.svn_url, '').strip('/')
        
        # 分割路径
        parts = relative_path.split('/')
        
        # 提取指定层级的目录名作为小组名
        if len(parts) > self.team_level:
            raw_team_name = parts[self.team_level - 1]  # team_level从1开始计数
            # 应用小组名称映射
            return map_team_name(raw_team_name)
        
        return None
    
    def _scan_directory(self, path, depth=0, max_depth=10):
        """递归扫描目录"""
        if depth > max_depth:
            print(f"达到最大深度限制: {path}")
            return
        
        print(f"{'  ' * depth}扫描: {path}")
        
        entries = self._list_directory(path)
        
        for entry in entries:
            if entry['kind'] == 'file':
                # 排除特殊文件
                if entry['name'] in self.excluded_files:
                    print(f"{'  ' * depth}  ⊗ 跳过: {entry['name']} (排除文件)")
                    continue
                
                # 排除包含特定模式的文件
                if any(pattern in entry['name'].lower() for pattern in self.excluded_patterns):
                    print(f"{'  ' * depth}  ⊗ 跳过: {entry['name']} (辅助脚本)")
                    continue
                
                # 检查是否是Python或TCL脚本
                if entry['name'].endswith('.py') or entry['name'].endswith('.tcl'):
                    # 提取小组名称
                    team_name = self._extract_team_name(entry['path'])
                    
                    self.scripts.append({
                        'name': entry['name'],
                        'path': entry['path'],
                        'type': 'python' if entry['name'].endswith('.py') else 'tcl',
                        'team_name': team_name
                    })
                    print(f"{'  ' * depth}  ✓ 找到脚本: {entry['name']}" + (f" (小组: {team_name})" if team_name else ""))
            
            elif entry['kind'] == 'dir':
                # 递归扫描子目录
                self._scan_directory(entry['path'], depth + 1, max_depth)
    
    def scan(self):
        """开始扫描"""
        print(f"\n开始扫描SVN仓库: {self.svn_url}")
        print(f"排除文件: {', '.join(self.excluded_files)}")
        print(f"排除模式: {', '.join(self.excluded_patterns)}")
        print("=" * 80)
        
        self.scripts = []
        self._scan_directory(self.svn_url)
        
        print("=" * 80)
        print(f"扫描完成！共找到 {len(self.scripts)} 个脚本")
        print(f"  - Python脚本: {sum(1 for s in self.scripts if s['type'] == 'python')}")
        print(f"  - TCL脚本: {sum(1 for s in self.scripts if s['type'] == 'tcl')}")
        
        return self.scripts


def parse_script_path(script_path, svn_base_url):
    """
    从脚本路径中解析出模块、规格点、测试点信息
    
    示例路径:
    http://10.153.3.214/comware-test-script/04.TestbladeV3.0/V9/08.simwarev9/模块名/规格点/测试点/script.py
    """
    # 移除SVN基础URL
    relative_path = script_path.replace(svn_base_url, '').strip('/')
    
    # 分割路径
    parts = relative_path.split('/')
    
    # 提取信息
    module = None
    spec_name = None
    point_name = None
    
    if len(parts) >= 3:
        module = parts[-3] if len(parts) >= 3 else None
        spec_name = parts[-2] if len(parts) >= 2 else None
        point_name = parts[-1].replace('.py', '').replace('.tcl', '')
    
    return {
        'module': module,
        'spec_name': spec_name,
        'point_name': point_name
    }


def import_scripts_to_db(scripts, version, svn_base_url, clear_existing=False):
    """将扫描到的脚本导入数据库
    
    Args:
        scripts: 脚本列表
        version: 版本号
        svn_base_url: SVN基础URL
        clear_existing: 是否清空现有数据
    """
    from app import app, db
    from models import Specification, TestPoint, TestScript
    
    print("\n开始导入脚本到数据库...")
    print("=" * 80)
    
    with app.app_context():
        # 如果需要清空现有数据
        if clear_existing:
            print("\n清空现有数据...")
            TestScript.query.delete()
            TestPoint.query.delete()
            Specification.query.delete()
            db.session.commit()
            print("✓ 现有数据已清空")
        
        imported_count = 0
        skipped_count = 0
        
        for script in scripts:
            try:
                # 解析路径信息
                info = parse_script_path(script['path'], svn_base_url)
                
                if not info['module'] or not info['spec_name']:
                    print(f"跳过: {script['name']} (无法解析路径)")
                    skipped_count += 1
                    continue
                
                # 查找或创建规格点
                spec = Specification.query.filter_by(
                    version=version,
                    spec_name=info['spec_name'],
                    module=info['module']
                ).first()
                
                if not spec:
                    spec = Specification(
                        version=version,
                        spec_name=info['spec_name'],
                        module=info['module'],
                        description=f"从SVN导入: {info['spec_name']}"
                    )
                    db.session.add(spec)
                    db.session.flush()
                
                # 查找或创建测试点
                point = TestPoint.query.filter_by(
                    spec_id=spec.id,
                    point_name=info['point_name']
                ).first()
                
                if not point:
                    point = TestPoint(
                        spec_id=spec.id,
                        version=version,
                        point_name=info['point_name'],
                        priority='medium',
                        is_automated=True
                    )
                    db.session.add(point)
                    db.session.flush()
                
                # 检查脚本是否已存在
                existing_script = TestScript.query.filter_by(
                    point_id=point.id,
                    script_name=script['name']
                ).first()
                
                if existing_script:
                    # 增量导入模式：跳过已存在的脚本，不更新
                    if not clear_existing:
                        print(f"跳过: {script['name']} (已存在)")
                        skipped_count += 1
                        continue
                    else:
                        # 清空模式：更新脚本路径和小组名
                        existing_script.script_path = script['path']
                        existing_script.team_name = script.get('team_name')
                        print(f"更新: {script['name']}")
                else:
                    # 创建新脚本，状态为空
                    new_script = TestScript(
                        point_id=point.id,
                        version=version,
                        script_name=script['name'],
                        script_path=script['path'],
                        team_name=script.get('team_name'),
                        status=None,  # 默认状态为空
                        execution_time=None
                    )
                    db.session.add(new_script)
                    print(f"导入: {script['name']}" + (f" (小组: {script.get('team_name')})" if script.get('team_name') else ""))
                    imported_count += 1
                
                # 每100条提交一次
                if (imported_count + skipped_count) % 100 == 0:
                    db.session.commit()
                    print(f"已处理 {imported_count + skipped_count} 个脚本...")
            
            except Exception as e:
                print(f"导入失败 {script['name']}: {e}")
                skipped_count += 1
                continue
        
        # 最终提交
        db.session.commit()
        
        print("=" * 80)
        print(f"导入完成！")
        print(f"  - 成功导入: {imported_count}")
        print(f"  - 跳过: {skipped_count}")
        print(f"  - 总计: {len(scripts)}")


if __name__ == '__main__':
    # SVN仓库配置
    SVN_REPOS = [
        {
            'url': 'http://10.153.3.214/comware-test-script/04.TestbladeV3.0/V9/08.simwarev9',
            'version': 'V9',
            'name': 'simwarev9',
            'team_level': 1  # 第1级目录是小组名
        },
        {
            'url': 'http://10.153.3.214/comware-test-script/04.TestbladeV3.0/确定性设计/V9',
            'version': 'V9',
            'name': '确定性设计',
            'team_level': 1  # 第1级目录是小组名
        }
    ]
    
    # SVN认证信息（如果需要）
    SVN_USERNAME = 'l18630'  # SVN用户名
    SVN_PASSWORD = 'fkubth)0'  # SVN密码
    
    all_scripts = []
    
    # 扫描所有仓库
    for repo in SVN_REPOS:
        print(f"\n{'=' * 80}")
        print(f"仓库: {repo['name']}")
        print(f"{'=' * 80}")
        
        scanner = SVNScanner(
            repo['url'], 
            SVN_USERNAME, 
            SVN_PASSWORD,
            team_level=repo.get('team_level')
        )
        scripts = scanner.scan()
        
        # 添加版本信息
        for script in scripts:
            script['version'] = repo['version']
            script['repo_name'] = repo['name']
        
        all_scripts.extend(scripts)
    
    # 显示总结
    print(f"\n\n{'=' * 80}")
    print("扫描总结")
    print(f"{'=' * 80}")
    print(f"总共找到 {len(all_scripts)} 个脚本")
    
    # 询问是否导入数据库
    print(f"\n是否将这些脚本导入数据库？")
    print("注意：首次导入会清空现有数据")
    print("选项：")
    print("  1. 清空并导入（首次导入，推荐）")
    print("  2. 增量导入（保留现有数据）")
    print("  3. 取消")
    choice = input("请选择 (1/2/3): ").strip()
    
    if choice == '1':
        clear_existing = True
        print("\n将清空现有数据并导入...")
    elif choice == '2':
        clear_existing = False
        print("\n将增量导入，保留现有数据...")
    else:
        print("\n取消导入")
        sys.exit(0)
    
    for repo in SVN_REPOS:
        repo_scripts = [s for s in all_scripts if s['repo_name'] == repo['name']]
        if repo_scripts:
            print(f"\n导入仓库: {repo['name']}")
            import_scripts_to_db(repo_scripts, repo['version'], repo['url'], clear_existing)
            # 只在第一个仓库清空数据
            clear_existing = False
    
    print("\n✓ 所有脚本已导入数据库！")

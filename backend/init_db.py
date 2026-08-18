"""初始化数据库并创建演示数据"""
import pymysql
import sys
import os

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datetime import datetime, timedelta
import random

def create_database():
    """创建数据库"""
    print("正在连接MySQL服务器...")
    try:
        connection = pymysql.connect(
            host='55.96.80.202',
            user='comwaretest',
            password='123456',
            charset='utf8mb4',
            connect_timeout=10
        )
    except Exception as e:
        print(f"连接MySQL失败: {e}")
        print("请检查：")
        print("1. MySQL服务器地址是否正确")
        print("2. 用户名和密码是否正确")
        print("3. 网络连接是否正常")
        return False
    
    try:
        with connection.cursor() as cursor:
            cursor.execute("CREATE DATABASE IF NOT EXISTS test_dashboard CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        connection.commit()
        print("✓ 数据库 test_dashboard 创建成功！")
        return True
    except Exception as e:
        print(f"创建数据库失败: {e}")
        return False
    finally:
        connection.close()

def create_demo_data():
    """创建演示数据"""
    # 延迟导入，确保数据库已创建
    from app import app, db
    from models import Specification, TestPoint, TestScript, ScriptExecution
    
    print("\n正在创建数据表...")
    with app.app_context():
        try:
            db.create_all()
            print("✓ 数据表创建成功！")
        except Exception as e:
            print(f"创建数据表失败: {e}")
            return False
        
        print("\n正在生成演示数据...")
        # 清空现有数据
        db.drop_all()
        db.create_all()
        
        versions = ['V9', 'B75', 'B70', 'B64']
        modules = ['路由模块', 'VLAN模块', 'ACL模块', '安全模块', '接口模块']
        priorities = ['high', 'medium', 'low']
        statuses = ['pass', 'fail', 'skip']
        
        for version in versions:
            # 为每个版本创建规格点
            for i, module in enumerate(modules):
                for j in range(3):  # 每个模块3个规格点
                    spec = Specification(
                        version=version,
                        spec_name=f'{module}-规格点{j+1}',
                        module=module,
                        description=f'{module}的第{j+1}个规格点描述'
                    )
                    db.session.add(spec)
                    db.session.flush()
                    
                    # 每个规格点创建3-5个测试点
                    num_points = random.randint(3, 5)
                    for k in range(num_points):
                        is_automated = random.choice([True, True, False])  # 70%自动化
                        point = TestPoint(
                            spec_id=spec.id,
                            version=version,
                            point_name=f'{spec.spec_name}-测试点{k+1}',
                            priority=random.choice(priorities),
                            is_automated=is_automated
                        )
                        db.session.add(point)
                        db.session.flush()
                        
                        # 如果已自动化，创建1-2个脚本
                        if is_automated:
                            num_scripts = random.randint(1, 2)
                            for s in range(num_scripts):
                                status = random.choices(statuses, weights=[70, 25, 5])[0]
                                
                                # 生成错误信息和失败分类
                                error_msg = None
                                failure_cat = None
                                if status == 'fail':
                                    error_types = [
                                        ('AssertionError: Expected value not found', 'assertion_error'),
                                        ('TimeoutError: Command execution timeout', 'timeout'),
                                        ('ConnectionError: Device unreachable', 'connection_error'),
                                        ('EnvironmentError: Missing configuration', 'environment_error'),
                                        ('ValueError: Invalid test data', 'data_error'),
                                        ('ImportError: Module not found', 'script_error'),
                                        ('RuntimeError: Unknown error', 'unknown')
                                    ]
                                    error_msg, failure_cat = random.choice(error_types)
                                
                                script = TestScript(
                                    point_id=point.id,
                                    version=version,
                                    script_name=f'test_{module.replace("模块", "")}_{j+1}_{k+1}_{s+1}.py',
                                    script_path=f'/tests/{module}/{spec.spec_name}/test_{k+1}_{s+1}.py',
                                    status=status,
                                    execution_time=round(random.uniform(0.5, 30.0), 2),
                                    error_message=error_msg,
                                    failure_category=failure_cat,
                                    last_run=datetime.utcnow() - timedelta(hours=random.randint(1, 48))
                                )
                                db.session.add(script)
                                db.session.flush()
                                
                                # 为每个脚本创建5-10条执行历史
                                for e in range(random.randint(5, 10)):
                                    exec_status = random.choices(statuses, weights=[75, 20, 5])[0]
                                    
                                    # 生成错误信息和分类
                                    error_msg = None
                                    failure_cat = None
                                    if exec_status == 'fail':
                                        error_types = [
                                            ('AssertionError: Expected value 100 but got 50', 'assertion_error'),
                                            ('TimeoutError: Operation timed out after 30s', 'timeout'),
                                            ('ConnectionError: Failed to connect to device', 'connection_error'),
                                            ('EnvironmentError: Config file not found', 'environment_error'),
                                            ('ValueError: Invalid data format', 'data_error'),
                                            ('SyntaxError: Invalid syntax in script', 'script_error'),
                                            ('Unknown error occurred', 'unknown')
                                        ]
                                        error_msg, failure_cat = random.choice(error_types)
                                    
                                    execution = ScriptExecution(
                                        script_id=script.id,
                                        status=exec_status,
                                        execution_time=round(random.uniform(0.5, 30.0), 2),
                                        error_message=error_msg,
                                        failure_category=failure_cat,
                                        task_id=f'ITC-{random.randint(10000, 99999)}',
                                        executed_at=datetime.utcnow() - timedelta(days=e)
                                    )
                                    db.session.add(execution)
                                
                                # 更新脚本的失败分类（使用最近一次失败的分类）
                                if script.status == 'fail':
                                    latest_fail = ScriptExecution.query.filter_by(
                                        script_id=script.id,
                                        status='fail'
                                    ).order_by(ScriptExecution.executed_at.desc()).first()
                                    if latest_fail:
                                        script.failure_category = latest_fail.failure_category
        
        db.session.commit()
        print("✓ 演示数据创建成功！")
        
        # 打印统计信息
        print(f"\n📊 数据统计:")
        print(f"  - 规格点总数: {Specification.query.count()}")
        print(f"  - 测试点总数: {TestPoint.query.count()}")
        print(f"  - 脚本总数: {TestScript.query.count()}")
        print(f"  - 执行历史总数: {ScriptExecution.query.count()}")
        return True

if __name__ == '__main__':
    print("=" * 50)
    print("测试看板系统 - 数据库初始化")
    print("=" * 50)
    
    # 步骤1: 创建数据库
    print("\n[步骤 1/2] 创建数据库")
    if not create_database():
        print("\n❌ 初始化失败！")
        sys.exit(1)
    
    # 步骤2: 创建演示数据
    print("\n[步骤 2/2] 创建演示数据")
    if not create_demo_data():
        print("\n❌ 初始化失败！")
        sys.exit(1)
    
    print("\n" + "=" * 50)
    print("✓ 初始化完成！")
    print("=" * 50)
    print("\n现在可以运行以下命令启动服务：")
    print("  python app.py")
    print("\n或者访问：")
    print("  http://localhost:5000/")
    print("=" * 50)

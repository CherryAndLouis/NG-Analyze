"""
迁移脚本 Step 1: 创建新数据库和表结构（修复版V2）

使用更安全的方法处理外键约束
"""

import pymysql
import re
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 数据库配置
DB_HOST = '55.96.80.202'
DB_PORT = 3306
DB_USER = 'comwaretest'
DB_PASSWORD = '123456'
OLD_DB = 'test_dashboard'
NEW_DB = 'test_dashboard_all'


def remove_foreign_keys(create_sql):
    """安全地移除CREATE TABLE中的外键约束"""
    # 匹配并移除 CONSTRAINT ... FOREIGN KEY ... REFERENCES ...
    # 模式: CONSTRAINT `name` FOREIGN KEY (`col`) REFERENCES `table` (`col`) [ON DELETE ...] [ON UPDATE ...]
    pattern = r',?\s*CONSTRAINT\s+`[^`]+`\s+FOREIGN\s+KEY\s*\([^)]+\)\s+REFERENCES\s+`[^`]+`\s*\([^)]+\)(?:\s+ON\s+DELETE\s+(?:CASCADE|SET\s+NULL|NO\s+ACTION|RESTRICT))?(?:\s+ON\s+UPDATE\s+(?:CASCADE|SET\s+NULL|NO\s+ACTION|RESTRICT))?'
    
    result = re.sub(pattern, '', create_sql, flags=re.IGNORECASE)
    
    # 清理可能残留的逗号
    result = re.sub(r',\s*\)', '\n)', result)
    result = re.sub(r',\s*,', ',', result)
    
    return result


def create_new_database():
    """创建新数据库"""
    connection = pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD
    )
    
    try:
        with connection.cursor() as cursor:
            cursor.execute(f"SHOW DATABASES LIKE '{NEW_DB}'")
            result = cursor.fetchone()
            
            if result:
                logger.info(f"数据库 {NEW_DB} 已存在，先删除...")
                cursor.execute(f"DROP DATABASE {NEW_DB}")
            
            cursor.execute(f"""
                CREATE DATABASE {NEW_DB} 
                CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci
            """)
            logger.info(f"数据库 {NEW_DB} 创建成功")
        
        connection.commit()
    finally:
        connection.close()


def get_all_tables_ordered():
    """获取所有表，按依赖关系排序"""
    connection = pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=OLD_DB
    )
    
    try:
        with connection.cursor() as cursor:
            cursor.execute("SHOW TABLES")
            tables = [row[0] for row in cursor.fetchall()]
            return tables
    finally:
        connection.close()


def copy_table_structure():
    """复制表结构"""
    connection = pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD
    )
    
    success_count = 0
    failed_tables = []
    
    # 获取所有表
    tables = get_all_tables_ordered()
    
    # 先创建独立表（没有外键依赖的）
    # 然后创建依赖表
    
    try:
        with connection.cursor() as cursor:
            cursor.execute(f"USE {NEW_DB}")
            
            # 设置外键检查为关闭
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
            
            for table_name in tables:
                try:
                    # 获取原表的创建SQL
                    cursor.execute(f"SHOW CREATE TABLE {OLD_DB}.{table_name}")
                    result = cursor.fetchone()
                    if not result:
                        continue
                    
                    create_sql = result[1]
                    
                    # 特殊处理test_scripts表：version -> product
                    if table_name == 'test_scripts':
                        create_sql = create_sql.replace('`version` VARCHAR(50) NOT NULL', '`product` VARCHAR(100) NOT NULL')
                        logger.info(f"表 {table_name}: version -> product")
                    
                    # 移除所有外键约束
                    create_sql = remove_foreign_keys(create_sql)
                    
                    # 执行创建表
                    cursor.execute(create_sql)
                    success_count += 1
                    logger.info(f"表 {table_name} 创建成功")
                    
                except Exception as e:
                    failed_tables.append(table_name)
                    logger.error(f"创建表 {table_name} 失败: {e}")
            
            # 恢复外键检查
            cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
            
            connection.commit()
            
    finally:
        connection.close()
    
    logger.info(f"表结构复制完成: 成功 {success_count}, 失败 {len(failed_tables)}")
    return success_count, failed_tables


def create_extra_tables():
    """创建额外的表（version历史表和ID映射表）"""
    connection = pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=NEW_DB
    )
    
    try:
        with connection.cursor() as cursor:
            # version历史表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS script_version_history (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    script_id INT NOT NULL,
                    version VARCHAR(50) NOT NULL,
                    old_script_id INT,
                    status VARCHAR(20),
                    svn_status VARCHAR(20),
                    script_path VARCHAR(500),
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_script_id (script_id),
                    INDEX idx_old_script_id (old_script_id),
                    INDEX idx_version (version)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            logger.info("script_version_history 表创建成功")
            
            # ID映射表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS script_id_mapping (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    old_id INT NOT NULL,
                    new_id INT NOT NULL,
                    old_version VARCHAR(50) NOT NULL,
                    script_name VARCHAR(200),
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_old_id (old_id),
                    INDEX idx_new_id (new_id),
                    INDEX idx_old_version (old_version)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            logger.info("script_id_mapping 表创建成功")
            
            connection.commit()
    finally:
        connection.close()


def verify_tables():
    """验证表创建结果"""
    connection = pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=NEW_DB
    )
    
    try:
        with connection.cursor() as cursor:
            cursor.execute("SHOW TABLES")
            tables = [row[0] for row in cursor.fetchall()]
            logger.info(f"新数据库中的表数量: {len(tables)}")
            return tables
    finally:
        connection.close()


def main():
    logger.info("=" * 60)
    logger.info("开始 Step 1: 创建新数据库和表结构")
    logger.info("=" * 60)
    
    # 1. 创建新数据库
    logger.info("1. 创建新数据库...")
    create_new_database()
    
    # 2. 复制表结构
    logger.info("2. 复制表结构...")
    success, failed = copy_table_structure()
    
    # 3. 创建额外表
    logger.info("3. 创建额外表...")
    create_extra_tables()
    
    # 4. 验证结果
    logger.info("4. 验证表创建结果...")
    tables = verify_tables()
    
    logger.info("=" * 60)
    logger.info(f"Step 1 完成! 共创建 {len(tables)} 个表")
    if failed:
        logger.warning(f"失败的表: {failed}")
    logger.info("=" * 60)


if __name__ == '__main__':
    main()
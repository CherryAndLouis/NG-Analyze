"""
数据迁移脚本：将test_scripts表的status字段从单值转换为JSON格式
"""

from app import app
from models import db
from sqlalchemy import text

def migrate_status_to_json():
    """将status字段从单值转换为JSON格式"""
    
    with app.app_context():
        print("=" * 60)
        print("Step 5: 数据迁移 - status转为JSON格式")
        print("=" * 60)
        
        # 1. 检查当前status字段格式
        print("\n检查当前数据...")
        result = db.session.execute(text("""
            SELECT COUNT(*) FROM test_scripts 
            WHERE status IS NOT NULL 
            AND status != '' 
            AND JSON_VALID(status) = 0
        """)).fetchone()
        
        non_json_count = result[0]
        print(f"  需要转换的记录数: {non_json_count}")
        
        if non_json_count == 0:
            print("  所有status已经是JSON格式，无需转换")
            return
        
        # 2. 执行转换
        print("\n开始转换...")
        
        # 对于每个脚本，根据product字段将status转为JSON
        db.session.execute(text("""
            UPDATE test_scripts 
            SET status = JSON_OBJECT(
                SUBSTRING_INDEX(product, ',', 1),
                status
            )
            WHERE status IS NOT NULL 
            AND status != ''
            AND JSON_VALID(status) = 0
            AND product IS NOT NULL
            AND product != ''
        """))
        db.session.commit()
        
        # 3. 验证转换结果
        print("\n验证转换结果...")
        result = db.session.execute(text("""
            SELECT COUNT(*) FROM test_scripts 
            WHERE status IS NOT NULL 
            AND status != '' 
            AND JSON_VALID(status) = 0
        """)).fetchone()
        
        remaining = result[0]
        print(f"  未转换的记录数: {remaining}")
        
        # 4. 显示示例
        samples = db.session.execute(text("""
            SELECT script_name, product, status 
            FROM test_scripts 
            WHERE status IS NOT NULL AND status != ''
            LIMIT 5
        """)).fetchall()
        
        print("\n  转换后的示例:")
        for row in samples:
            print(f"    {row[0]}: product={row[1]}, status={row[2]}")
        
        print("\n" + "=" * 60)
        print("数据迁移完成!")
        print("=" * 60)

if __name__ == "__main__":
    migrate_status_to_json()
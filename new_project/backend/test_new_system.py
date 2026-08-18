"""测试新系统API"""

from app import app
from models import db
from sqlalchemy import text

with app.test_client() as client:
    print("=" * 60)
    print("Step 6: 测试验证")
    print("=" * 60)
    
    # 1. 测试/api/products API
    print("\n1. 测试 /api/products...")
    response = client.get('/api/products')
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        products = response.json
        print(f"   Products: {products}")
    
    # 2. 测试/api/versions API (兼容)
    print("\n2. 测试 /api/versions (兼容API)...")
    response = client.get('/api/versions')
    print(f"   Status: {response.status_code}")
    
    # 3. 测试产品过滤
    print("\n3. 测试产品过滤...")
    response = client.get('/api/dashboard/basic-stats?product=V9')
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        stats = response.json
        print(f"   V9 Stats: total={stats.get('total')}, ok={stats.get('ok')}, ng={stats.get('ng')}")
    
    # 4. 测试状态解析
    print("\n4. 测试状态解析...")
    with app.app_context():
        result = db.session.execute(text("""
            SELECT script_name, product, status 
            FROM test_scripts 
            WHERE JSON_VALID(status) = 1
            LIMIT 3
        """)).fetchall()
        print("   示例数据:")
        for row in result:
            print(f"     {row[0]}: product={row[1]}, status={row[2]}")
    
    print("\n" + "=" * 60)
    print("测试完成!")
    print("=" * 60)
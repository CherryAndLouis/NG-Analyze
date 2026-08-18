# -*- coding: utf-8 -*-
"""
同步VPP版本脚本状态 - 基于历史执行记录（批量优化版）
只同步VPP版本，使用批量SQL查询提升性能
规则：NOT TEST不作为有效结果，取最近一次有效执行结果
"""
from app import app
from models import db
from sqlalchemy import text
from datetime import datetime

def sync_vpp_status():
    """同步VPP版本脚本状态 - 批量优化版
    规则：NOT TEST不作为有效结果，取最近一次有效（非NOT TEST）执行结果
    """
    with app.app_context():
        print("=" * 60)
        print("同步VPP版本脚本状态（批量优化版）")
        print("规则：NOT TEST不作为有效结果")
        print("=" * 60)
        
        # 1. 统计同步前状态
        print("\n统计同步前状态...")
        result_before = db.session.execute(text("""
            SELECT status, COUNT(*) as cnt
            FROM test_scripts
            WHERE version = 'VPP' AND svn_status != 'deleted'
            GROUP BY status
        """)).all()
        
        print("同步前状态分布:")
        for r in result_before:
            print(f"  {r[0] or 'None'}: {r[1]}")
        
        # 2. 批量更新 - 使用SQL直接更新
        # 找出每个脚本的最新有效执行记录（排除NOT TEST），然后批量更新test_scripts表
        print("\n开始批量更新...")
        
        # 2.1 更新有有效执行记录的脚本（排除NOT TEST）
        update_sql = text("""
            UPDATE test_scripts ts
            INNER JOIN (
                SELECT 
                    se.script_id,
                    se.status,
                    se.error_message,
                    se.execution_time,
                    se.executed_at
                FROM script_executions se
                INNER JOIN (
                    -- 找出每个脚本最近一次非NOT TEST的执行时间
                    SELECT script_id, MAX(executed_at) as max_executed_at
                    FROM script_executions
                    WHERE status != 'NOT TEST'
                    GROUP BY script_id
                ) latest ON se.script_id = latest.script_id AND se.executed_at = latest.max_executed_at
            ) exec_data ON ts.id = exec_data.script_id
            SET 
                ts.status = exec_data.status,
                ts.error_message = exec_data.error_message,
                ts.execution_time = exec_data.execution_time,
                ts.updated_at = NOW()
            WHERE ts.version = 'VPP' 
            AND ts.svn_status != 'deleted'
            AND (ts.status IS NULL OR ts.status != exec_data.status)
        """)
        
        result = db.session.execute(update_sql)
        updated_count = result.rowcount
        db.session.commit()
        
        print(f"更新了 {updated_count} 个脚本状态")
        
        # 3. 统计同步后状态
        print("\n统计同步后状态...")
        result_after = db.session.execute(text("""
            SELECT status, COUNT(*) as cnt
            FROM test_scripts
            WHERE version = 'VPP' AND svn_status != 'deleted'
            GROUP BY status
        """)).all()
        
        print("同步后状态分布:")
        for r in result_after:
            print(f"  {r[0] or 'None'}: {r[1]}")
        
        print("\n" + "=" * 60)
        print("同步完成!")
        print("=" * 60)


if __name__ == '__main__':
    sync_vpp_status()
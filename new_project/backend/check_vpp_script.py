# -*- coding: utf-8 -*-
"""检查VPP脚本状态"""
from app import app
from models import db, TestScript, ScriptExecution
from sqlalchemy import text

with app.app_context():
    # 查询test_scripts表中VPP版本的test_AAA_T85_P48214_7.py脚本
    script = TestScript.query.filter(
        TestScript.version == 'VPP',
        TestScript.script_name.like('%test_AAA_T85_P48214_7%')
    ).first()
    
    if script:
        print(f'脚本ID: {script.id}')
        print(f'脚本名称: {script.script_name}')
        print(f'脚本路径: {script.script_path}')
        print(f'状态: {script.status}')
        print(f'execution_time: {script.execution_time}')
        print(f'error_message: {script.error_message}')
        print(f'svn_status: {script.svn_status}')
        
        # 查询执行记录
        execs = ScriptExecution.query.filter_by(script_id=script.id).order_by(ScriptExecution.executed_at.desc()).limit(10).all()
        print(f'\n执行记录数: {len(execs)}')
        for e in execs:
            print(f'  - {e.executed_at}: {e.status}, task_id={e.task_id}')
    else:
        print('未在test_scripts表找到该脚本')
    
    # 查询VPP版本所有脚本的统计
    print('\n' + '='*60)
    print('VPP版本脚本状态统计:')
    result = db.session.execute(text('''
        SELECT status, COUNT(*) as cnt
        FROM test_scripts
        WHERE version = 'VPP' AND svn_status != 'deleted'
        GROUP BY status
    ''')).all()
    for r in result:
        print(f'  {r[0] or "None"}: {r[1]}')
    
    # 查询ITC任务表中VPP版本的任务
    print('\n' + '='*60)
    print('ITC任务表中VPP版本的任务:')
    from models import ITCTask
    tasks = ITCTask.query.filter_by(version='VPP').order_by(ITCTask.created_at.desc()).limit(10).all()
    print(f'任务数: {len(tasks)}')
    for t in tasks:
        print(f'  task_id={t.task_id}, status={t.status}, created_at={t.created_at}')
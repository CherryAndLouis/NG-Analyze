# Python脚本源码传递修改记录

## 修改时间
2026-05-14

## 修改内容

### 1. analyze_script 函数 (ai_analysis_tasks.py)
**位置**: 第200行左右

**原代码**:
```python
else:
    # 需要AI分析（非TCL脚本不传脚本内容）
    result_data = call_minimax_ai(script_name, log_content, rule_result, None)
```

**修改后**:
```python
else:
    # 需要AI分析（Python脚本也传递源码）
    script_content = None
    if script.script_path:
        try:
            if os.path.exists(script.script_path):
                with open(script.script_path, 'r', encoding='utf-8', errors='ignore') as f:
                    script_content = f.read()
                logger.info(f"读取Python脚本内容: {script_name}, 长度: {len(script_content) if script_content else 0}")
        except Exception as e:
            logger.warning(f"读取Python脚本失败: {script_name}, 错误: {e}")
    result_data = call_minimax_ai(script_name, log_content, rule_result, script_content)
```

### 2. run_flaky_ai_analysis_batch 函数 (ai_analysis_tasks.py)
**位置**: 第440行左右

**原代码**:
```python
            # 调用AI分析
            result = integrated_analysis.analyze_failure(
                script_name=script.script_name,
                error_message=script.error_message,
                log_content=log_content,
                script_content=None,
```

**修改后**:
```python
            # 获取Python脚本源码
            script_content = None
            if script.script_path:
                try:
                    script_content = integrated_analysis.ai_service.read_script_content(script.script_path)
                except Exception as e:
                    logger.warning(f"读取Python脚本源码失败: {script.script_name}, {e}")
            
            # 调用AI分析
            result = integrated_analysis.analyze_failure(
                script_name=script.script_name,
                error_message=script.error_message,
                log_content=log_content,
                script_content=script_content,
```

## 回退说明

根据用户要求，以上修改已回退：
- Python脚本不再传递源码信息
- 只传递日志内容 (log_content)
- TCL脚本仍传递源码

## 回退时间
2026-05-14 20:12

## 回退操作
运行 `revert_script_content.py` 脚本完成回退
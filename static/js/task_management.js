// Task Management JS v2 - 20260317-002
console.log('Loading Task Management JS v2 - 20260317-002');

let currentVersion = 'V9';
let currentStatusFilter = '';
let currentPage = 1;

// 页面加载时执行
document.addEventListener('DOMContentLoaded', () => {
    // 检查URL参数，看是否需要显示特定脚本的执行记录
    const urlParams = new URLSearchParams(window.location.search);
    const scriptId = urlParams.get('script_id');
    
    if (scriptId) {
        // 显示脚本执行记录
        loadScriptExecutions(scriptId);
    } else {
        // 显示任务列表
        loadStatistics();
        loadTasks();
    }
    
    // 每30秒自动刷新一次
    setInterval(() => {
        if (document.getElementById('tasks-section').style.display !== 'none') {
            loadStatistics();
            loadTasks();
        }
    }, 30000);
});

// 加载统计信息
function loadStatistics() {
    fetch('/api/task-management/statistics')
        .then(res => res.json())
        .then(data => {
            document.getElementById('recent-tasks').textContent = data.recent_tasks_7days;
            document.getElementById('success-rate').textContent = data.overall_success_rate + '%';
            document.getElementById('total-tested').textContent = data.total_tested;
            document.getElementById('total-passed').textContent = data.total_passed;
        })
        .catch(error => console.error('加载统计信息失败:', error));
}

// 加载任务列表
function loadTasks() {
    let url = `/api/task-management/rerun/tasks?page=${currentPage}&per_page=20`;
    if (currentStatusFilter) {
        url += `&status=${currentStatusFilter}`;
    }
    
    fetch(url)
        .then(res => res.json())
        .then(data => {
            const tbody = document.getElementById('tasks-tbody');
            
            if (!data.items || data.items.length === 0) {
                tbody.innerHTML = '<tr><td colspan="8" style="text-align: center; padding: 40px; color: #999;">暂无任务记录</td></tr>';
                return;
            }
            
            const statusMap = {
                'pending': '待执行',
                'running': '运行中',
                'completed': '已完成',
                'failed': '失败',
                'retry_pending': '等待重试',
                'cancelled': '已取消'
            };
            
            const taskTypeMap = {
                'failed': '失败脚本',
                'not_executed': '未执行脚本',
                'all': '全部脚本'
            };
            
            tbody.innerHTML = data.items.map(task => `
                <tr>
                    <td><code>${task.id}</code></td>
                    <td>${taskTypeMap[task.task_type] || task.task_type}</td>
                    <td><span class="badge badge-${task.status}">${statusMap[task.status] || task.status}</span></td>
                    <td>
                        <div style="display: flex; align-items: center; gap: 10px;">
                            <div style="flex: 1; background: #e0e0e0; height: 8px; border-radius: 4px; overflow: hidden;">
                                <div style="height: 100%; background: ${getProgressColor(task.status)}; width: ${task.progress}%;"></div>
                            </div>
                            <span style="min-width: 45px;">${task.progress.toFixed(1)}%</span>
                        </div>
                    </td>
                    <td>
                        <span style="color: #28a745;">${task.passed_scripts}</span> / 
                        <span style="color: #dc3545;">${task.failed_scripts}</span>
                    </td>
                    <td>${task.retry_count}</td>
                    <td>${new Date(task.created_at).toLocaleString('zh-CN')}</td>
                    <td>
                        <button class="btn-small" onclick="viewTaskDetail(${task.id})">查看详情</button>
                    </td>
                </tr>
            `).join('');
            
            // 添加分页
            if (data.pages > 1) {
                tbody.innerHTML += `
                    <tr>
                        <td colspan="8" style="text-align: center; padding: 20px;">
                            <div style="display: flex; justify-content: center; align-items: center; gap: 10px;">
                                <button class="btn-small" onclick="loadPage(${currentPage - 1})" ${currentPage <= 1 ? 'disabled' : ''}>上一页</button>
                                <span>第 ${currentPage} / ${data.pages} 页 (共 ${data.total} 条)</span>
                                <button class="btn-small" onclick="loadPage(${currentPage + 1})" ${currentPage >= data.pages ? 'disabled' : ''}>下一页</button>
                            </div>
                        </td>
                    </tr>
                `;
            }
        })
        .catch(error => {
            console.error('加载任务列表失败:', error);
            document.getElementById('tasks-tbody').innerHTML = 
                '<tr><td colspan="8" style="text-align: center; padding: 40px; color: #dc3545;">加载失败</td></tr>';
        });
}

function getProgressColor(status) {
    const colors = {
        'completed': '#28a745',
        'failed': '#dc3545',
        'running': '#3498db',
        'pending': '#ffc107'
    };
    return colors[status] || '#3498db';
}

function loadPage(page) {
    if (page < 1) return;
    currentPage = page;
    loadTasks();
}

function filterTasks() {
    currentStatusFilter = document.getElementById('status-filter').value;
    currentPage = 1;
    loadTasks();
}

function refreshData() {
    loadStatistics();
    loadTasks();
}

// 同步对话框
let syncStatusPollTimer = null;

// 模式切换：按任务号 / 按最近N次
function toggleSyncMode() {
    const mode = document.querySelector('input[name="sync-mode"]:checked').value;
    document.getElementById('sync-single-mode').style.display = (mode === 'single') ? 'block' : 'none';
    document.getElementById('sync-recent-mode').style.display = (mode === 'recent') ? 'block' : 'none';
    // 隐藏状态提示区
    document.getElementById('sync-status-area').style.display = 'none';
}

function showSyncDialog() {
    document.getElementById('sync-dialog').style.display = 'block';
    // 隐藏状态提示区
    document.getElementById('sync-status-area').style.display = 'none';
    document.getElementById('sync-submit-btn').disabled = false;
    // 加载版本列表
    fetch('/api/task-management/versions').then(r => r.json()).then(d => {
        if (d.success) {
            const sel = document.getElementById('sync-version');
            sel.innerHTML = d.versions.map(v => `<option value="${v}">${v}</option>`).join('');
            // 默认选当前 currentVersion
            if (typeof currentVersion !== 'undefined' && currentVersion) {
                sel.value = currentVersion;
            }
        }
    }).catch(e => {
        console.error('加载版本列表失败:', e);
    });
}

function closeSyncDialog() {
    document.getElementById('sync-dialog').style.display = 'none';
    // 清理状态轮询
    if (syncStatusPollTimer) {
        clearInterval(syncStatusPollTimer);
        syncStatusPollTimer = null;
    }
}

function executeSync() {
    const mode = document.querySelector('input[name="sync-mode"]:checked').value;
    
    if (mode === 'single') {
        // 按任务号同步
        const taskId = document.getElementById('sync-task-id').value.trim();
        const version = document.getElementById('sync-version').value;
        if (!taskId) { alert('请输入ITC任务号'); return; }
        if (!version) { alert('请选择版本'); return; }
        if (!confirm(`确定同步任务 ${taskId}（版本 ${version}）的结果吗？`)) return;
        
        fetch('/api/task-management/sync-single-task', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({task_id: taskId, version: version})
        })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                // 显示状态提示，开始轮询
                const statusArea = document.getElementById('sync-status-area');
                const statusText = document.getElementById('sync-status-text');
                statusArea.style.display = 'block';
                statusText.textContent = '🔄 ' + data.message;
                document.getElementById('sync-submit-btn').disabled = true;
                // 轮询状态
                pollSyncStatus();
            } else {
                alert('同步失败: ' + (data.error || '未知错误'));
            }
        })
        .catch(e => { alert('同步失败: ' + e.message); });
    } else {
        // 按最近N次同步（原有逻辑）
        const recentCount = document.getElementById('sync-recent-count').value;
        if (!confirm(`确定要同步最近 ${recentCount} 次任务的结果吗？`)) return;
        fetch('/api/task-management/sync', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({version: currentVersion, recent_count: parseInt(recentCount)})
        })
        .then(r => r.json())
        .then(d => {
            if (d.success) { alert('同步任务已启动，请稍后查看结果'); closeSyncDialog(); }
            else { alert('同步失败: ' + (d.error||'未知错误')); }
        })
        .catch(e => { alert('同步失败: ' + e.message); });
    }
}

// 轮询单任务同步状态
function pollSyncStatus() {
    if (syncStatusPollTimer) clearInterval(syncStatusPollTimer);
    syncStatusPollTimer = setInterval(() => {
        fetch('/api/task-management/sync-single-task/status')
        .then(r => r.json())
        .then(d => {
            const statusText = document.getElementById('sync-status-text');
            const btn = document.getElementById('sync-submit-btn');
            if (d.running) {
                statusText.textContent = '🔄 同步进行中...（任务号: ' + d.last_task_id + '）';
            } else {
                // 同步结束
                clearInterval(syncStatusPollTimer);
                syncStatusPollTimer = null;
                btn.disabled = false;
                const result = d.last_result;
                if (result && result.success) {
                    statusText.innerHTML = '✅ 同步完成！<br>' +
                        '总脚本数: ' + (result.total_scripts || 0) + '，' +
                        '匹配: ' + (result.matched || 0) + '，' +
                        'history新增: ' + (result.history_new || 0) + '，' +
                        'exec新增: ' + (result.exec_new || 0) + '，' +
                        '清理: ' + (result.cleaned || 0) + '条，' +
                        'OK: ' + (result.ok_count || 0) + '，NG: ' + (result.ng_count || 0);
                } else if (result && !result.success) {
                    statusText.innerHTML = '❌ 同步失败: ' + (result.error || '未知错误');
                }
            }
        })
        .catch(e => {
            console.error('查询同步状态失败:', e);
        });
    }, 3000); // 每3秒查询一次
}

// 重跑对话框
function showRerunDialog() {
    console.log('showRerunDialog called');
    const dialog = document.getElementById('rerun-dialog');
    console.log('dialog element:', dialog);
    if (dialog) {
        dialog.classList.add('show');
        dialog.style.display = 'block';
        console.log('dialog shown');
    } else {
        console.error('rerun-dialog element not found');
    }
}

function closeRerunDialog() {
    const dialog = document.getElementById('rerun-dialog');
    if (dialog) {
        dialog.classList.remove('show');
        dialog.style.display = 'none';
    }
}

function executeRerun() {
    const taskType = document.getElementById('rerun-task-type').value;
    const failRate = parseFloat(document.getElementById('rerun-fail-rate').value);
    
    console.log('开始执行重跑:', { taskType, failRate });
    
    if (!confirm(`确定要触发重跑任务吗？\n类型: ${taskType}\n失败率阈值: ${failRate}`)) {
        console.log('用户取消了重跑操作');
        return;
    }
    
    // 显示加载状态
    const button = event.target;
    const originalText = button.textContent;
    button.textContent = '提交中...';
    button.disabled = true;
    
    console.log('发送重跑请求到服务器...');
    
    fetch('/api/task-management/rerun/trigger', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
            version: currentVersion,
            task_type: taskType,
            min_fail_rate: failRate
        })
    })
    .then(res => {
        console.log('收到响应，状态码:', res.status);
        if (!res.ok) {
            return res.json().then(err => {
                throw new Error(err.error || `HTTP ${res.status}`);
            });
        }
        return res.json();
    })
    .then(data => {
        console.log('重跑任务创建成功:', data);
        if (data.success) {
            alert(`重跑任务已创建！\n任务ID: ${data.task_id}\n脚本数: ${data.total_scripts}\n\n${data.message}`);
            closeRerunDialog();
            refreshData();
        } else {
            throw new Error(data.error || '未知错误');
        }
    })
    .catch(error => {
        console.error('创建任务失败:', error);
        alert('创建任务失败: ' + error.message);
    })
    .finally(() => {
        button.textContent = originalText;
        button.disabled = false;
    });
}

// AI分析对话框
function showAIAnalysisDialog() {
    // 直接跳转到AI分析页面
    window.location.href = '/ai_analysis';
}

function closeAIDialog() {
    document.getElementById('ai-dialog').style.display = 'none';
}

function executeAIAnalysis() {
    const scope = document.getElementById('ai-scope').value;
    
    if (!confirm('确定要开始AI分析吗？\n注意：此功能需要配置AI API')) {
        return;
    }
    
    const requestData = {
        version: currentVersion
    };
    
    if (scope === 'latest_task') {
        // 获取最近一次任务ID
        // TODO: 实现获取最近任务ID的逻辑
    }
    
    fetch('/api/task-management/ai-analysis/trigger', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(requestData)
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            alert(data.message + '\n脚本数: ' + data.scripts_count);
            closeAIDialog();
        } else {
            alert('AI分析失败: ' + (data.error || '未知错误'));
        }
    })
    .catch(error => {
        console.error('AI分析失败:', error);
        alert('AI分析失败: ' + error.message);
    });
}

// 查看任务详情
function viewTaskDetail(taskId) {
    fetch(`/api/task-management/rerun/tasks/${taskId}`)
        .then(res => res.json())
        .then(data => {
            const statusMap = {
                'pending': '待执行',
                'running': '运行中',
                'completed': '已完成',
                'failed': '失败',
                'retry_pending': '等待重试',
                'cancelled': '已取消'
            };
            
            const taskTypeMap = {
                'failed': '失败脚本重跑',
                'not_executed': '未执行脚本',
                'all': '全部脚本'
            };
            
            const categoryNames = {
                'assertion_error': '断言失败',
                'timeout': '超时',
                'connection_error': '连接错误',
                'environment_error': '环境问题',
                'data_error': '数据问题',
                'script_error': '脚本错误',
                'unknown': '未知错误'
            };
            
            document.getElementById('task-detail-title').textContent = `任务详情 #${data.id}`;
            document.getElementById('task-detail-body').innerHTML = `
                <div class="script-info">
                    <p><strong>任务类型:</strong> ${taskTypeMap[data.task_type] || data.task_type}</p>
                    <p><strong>任务状态:</strong> <span class="badge badge-${data.status}">${statusMap[data.status] || data.status}</span></p>
                    <p><strong>ITC任务ID:</strong> <code>${data.itc_task_id || 'N/A'}</code></p>
                    <p><strong>总脚本数:</strong> ${data.total_scripts}</p>
                    <p><strong>已完成:</strong> ${data.completed_scripts}</p>
                    <p><strong>已通过:</strong> <span style="color: #28a745;">${data.passed_scripts}</span></p>
                    <p><strong>已失败:</strong> <span style="color: #dc3545;">${data.failed_scripts}</span></p>
                    <p><strong>重试次数:</strong> ${data.retry_count}</p>
                    <p><strong>创建时间:</strong> ${new Date(data.created_at).toLocaleString('zh-CN')}</p>
                    <p><strong>更新时间:</strong> ${new Date(data.updated_at).toLocaleString('zh-CN')}</p>
                    ${data.completed_at ? `<p><strong>完成时间:</strong> ${new Date(data.completed_at).toLocaleString('zh-CN')}</p>` : ''}
                </div>
                
                <h3 style="margin-top: 20px; margin-bottom: 15px;">脚本执行详情</h3>
                <div class="table-responsive">
                    <table class="detail-table">
                        <thead>
                            <tr>
                                <th>脚本名称</th>
                                <th>状态</th>
                                <th>失败原因</th>
                                <th>更新时间</th>
                                <th>操作</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${data.scripts && data.scripts.length > 0 ? data.scripts.map(s => `
                                <tr>
                                    <td style="max-width: 300px; word-break: break-word;">${s.script_name || 'N/A'}</td>
                                    <td><span class="badge badge-${s.status}">${s.status}</span></td>
                                    <td>
                                        ${s.executions && s.executions.length > 0 && s.executions[0].failure_category ? 
                                            `<span class="badge badge-category-${s.executions[0].failure_category}">
                                                ${categoryNames[s.executions[0].failure_category] || '未知'}
                                            </span>` 
                                            : '<span style="color: #999;">-</span>'}
                                    </td>
                                    <td>${s.updated_at ? new Date(s.updated_at).toLocaleString('zh-CN') : 'N/A'}</td>
                                    <td>
                                        ${s.executions && s.executions.length > 0 && s.executions[0].has_log ? 
                                            `<button class="btn-small" onclick="viewScriptLog(${s.script_id}, ${s.executions[0].id})">查看日志</button>
                                             <button class="btn-small" style="background: #ff9800; margin-left: 5px;" onclick="debugScript(${s.script_id}, ${s.executions[0].id})">调试</button>
                                             <button class="btn-small" style="background: #007bff; margin-left: 5px;" onclick="openScriptPage(${s.script_id})" title="跳转脚本">脚本</button>` 
                                            : '<span style="color: #999;">无日志</span>'}
                                    </td>
                                </tr>
                            `).join('') : '<tr><td colspan="5" style="text-align: center; color: #999;">暂无脚本记录</td></tr>'}
                        </tbody>
                    </table>
                </div>
            `;
            document.getElementById('task-detail-modal').style.display = 'block';
        })
        .catch(error => {
            console.error('加载任务详情失败:', error);
            alert('加载任务详情失败');
        });
}

function closeTaskDetailModal() {
    document.getElementById('task-detail-modal').style.display = 'none';
}

function viewScriptLog(scriptId, executionId) {
    // 复用dashboard.js中的日志查看功能
    fetch(`/api/scripts/${scriptId}/executions/${executionId}/log`)
        .then(res => res.json())
        .then(data => {
            console.log('收到日志数据:', data); // 调试信息
            
            if (data.success) {
                let logHtml = '';
                
                // 检查是否是TCL结构化日志
                if (data.log_type === 'tcl_structured' && data.log_entries && Array.isArray(data.log_entries)) {
                    console.log('处理TCL结构化日志，条目数:', data.log_entries.length);
                    
                    // 以表格形式展示TCL日志
                    logHtml = `
                        <div style="overflow-x: auto;">
                            <table class="log-table" style="width: 100%; border-collapse: collapse; font-size: 0.85em;">
                                <thead>
                                    <tr style="background-color: #f8f9fa; border-bottom: 2px solid #dee2e6;">
                                        <th style="padding: 10px; text-align: left; border: 1px solid #dee2e6; width: 150px;">时间</th>
                                        <th style="padding: 10px; text-align: left; border: 1px solid #dee2e6; width: 100px;">对象</th>
                                        <th style="padding: 10px; text-align: left; border: 1px solid #dee2e6; width: 80px;">级别</th>
                                        <th style="padding: 10px; text-align: left; border: 1px solid #dee2e6;">信息</th>
                                    </tr>
                                </thead>
                                <tbody>
                    `;
                    
                    data.log_entries.forEach((entry, index) => {
                        // 根据级别设置颜色
                        let levelColor = '#6c757d';
                        const level = entry.level || '';
                        if (level === 'warning') levelColor = '#ffc107';
                        else if (level === 'error') levelColor = '#dc3545';
                        else if (level === 'info') levelColor = '#17a2b8';
                        
                        // 确保content不为空，并转换为字符串
                        let content = '';
                        if (entry.content !== null && entry.content !== undefined) {
                            content = String(entry.content);
                            
                            // 高亮内容中的关键字
                            try {
                                content = content
                                    .replace(/(ERROR|FAIL|FAILED|Exception|Traceback|failed)/gi, '<span style="color: #dc3545; font-weight: bold;">$1</span>')
                                    .replace(/(PASS|PASSED|SUCCESS|OK|Succeeded)/gi, '<span style="color: #28a745; font-weight: bold;">$1</span>')
                                    .replace(/(WARNING|WARN|Timeout)/gi, '<span style="color: #ffc107; font-weight: bold;">$1</span>');
                            } catch (e) {
                                console.error('高亮关键字失败:', e);
                            }
                        }
                        
                        logHtml += `
                            <tr style="border-bottom: 1px solid #dee2e6; ${index % 2 === 0 ? 'background-color: #ffffff;' : 'background-color: #f8f9fa;'}">
                                <td style="padding: 8px; border: 1px solid #dee2e6; vertical-align: top; font-size: 0.8em;">${entry.time || ''}</td>
                                <td style="padding: 8px; border: 1px solid #dee2e6; vertical-align: top;">${entry.origin || ''}</td>
                                <td style="padding: 8px; border: 1px solid #dee2e6; vertical-align: top;">
                                    <span style="color: ${levelColor}; font-weight: bold;">${level}</span>
                                </td>
                                <td style="padding: 8px; border: 1px solid #dee2e6; white-space: pre-wrap; word-wrap: break-word;">${content}</td>
                            </tr>
                        `;
                    });
                    
                    logHtml += `
                                </tbody>
                            </table>
                        </div>
                    `;
                } else {
                    console.log('处理普通文本日志');
                    
                    // 普通文本日志
                    let formattedLog = '';
                    if (data.log_content !== null && data.log_content !== undefined) {
                        formattedLog = String(data.log_content);
                        
                        // 高亮关键字
                        try {
                            formattedLog = formattedLog
                                .replace(/(ERROR|FAIL|FAILED|Exception|Traceback)/gi, '<span style="color: #dc3545; font-weight: bold;">$1</span>')
                                .replace(/(PASS|PASSED|SUCCESS|OK)/gi, '<span style="color: #28a745; font-weight: bold;">$1</span>')
                                .replace(/(WARNING|WARN)/gi, '<span style="color: #ffc107; font-weight: bold;">$1</span>')
                                .replace(/(INFO|DEBUG)/gi, '<span style="color: #17a2b8;">$1</span>');
                        } catch (e) {
                            console.error('高亮关键字失败:', e);
                        }
                    }
                    
                    logHtml = `
                        <div class="log-container">
                            <pre id="log-content" style="margin: 0; white-space: pre-wrap; word-wrap: break-word; font-size: 0.85em; line-height: 1.5;">${formattedLog}</pre>
                        </div>
                    `;
                }
                
                // 安全地获取execution_info
                const execInfo = data.execution_info || {};
                
                document.getElementById('task-detail-title').textContent = '执行日志';
                document.getElementById('task-detail-body').innerHTML = `
                    <div class="script-info">
                        <p><strong>脚本名称:</strong> ${execInfo.script_name || 'N/A'}</p>
                        <p><strong>执行状态:</strong> <span class="badge badge-${execInfo.status || 'unknown'}">${execInfo.status || 'unknown'}</span></p>
                        <p><strong>执行时间:</strong> ${execInfo.executed_at ? new Date(execInfo.executed_at).toLocaleString('zh-CN') : 'N/A'}</p>
                        <p><strong>耗时:</strong> ${execInfo.execution_time || 'N/A'} 秒</p>
                        ${data.script_type ? `<p><strong>脚本类型:</strong> ${data.script_type.toUpperCase()}</p>` : ''}
                    </div>
                    
                    <div style="display: flex; justify-content: space-between; align-items: center; margin: 20px 0 10px 0;">
                        <h3 style="margin: 0;">日志内容</h3>
                        <button class="btn-small" onclick="copyLogContent()">复制日志</button>
                    </div>
                    ${logHtml}
                `;
            } else {
                alert('获取日志失败: ' + (data.error || '未知错误'));
            }
        })
        .catch(error => {
            console.error('获取日志失败:', error);
            alert('获取日志失败: ' + error.message);
        });
}

function copyLogContent() {
    const logContent = document.getElementById('log-content');
    if (logContent) {
        const text = logContent.innerText;
        navigator.clipboard.writeText(text).then(() => {
            alert('日志已复制到剪贴板');
        }).catch(err => {
            console.error('复制失败:', err);
            alert('复制失败，请手动选择复制');
        });
    }
}

// 点击模态框外部关闭
window.onclick = function(event) {
    const syncDialog = document.getElementById('sync-dialog');
    if (event.target === syncDialog) {
        closeSyncDialog();
    }
    
    const rerunDialog = document.getElementById('rerun-dialog');
    if (event.target === rerunDialog) {
        closeRerunDialog();
    }
    
    const aiDialog = document.getElementById('ai-dialog');
    if (event.target === aiDialog) {
        closeAIDialog();
    }
    
    const taskDetailModal = document.getElementById('task-detail-modal');
    if (event.target === taskDetailModal) {
        closeTaskDetailModal();
    }
    
    const svnSyncDialog = document.getElementById('svn-sync-dialog');
    if (event.target === svnSyncDialog) {
        closeSVNSyncDialog();
    }
};


// 导出今日报告
function exportDailyReport() {
    if (!confirm('确定要导出今日测试报告吗？\n报告将包含今日执行情况、失败脚本和未执行脚本详情。')) {
        return;
    }
    
    // 显示加载提示
    const loadingMsg = document.createElement('div');
    loadingMsg.id = 'export-loading';
    loadingMsg.style.cssText = `
        position: fixed;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        background: white;
        padding: 30px 50px;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.3);
        z-index: 10000;
        text-align: center;
    `;
    loadingMsg.innerHTML = `
        <div style="font-size: 18px; margin-bottom: 15px;">正在生成报告...</div>
        <div id="export-progress" style="color: #666;">正在查询数据...</div>
        <div style="margin-top: 15px; color: #999; font-size: 12px;">数据量较大时可能需要较长时间，请耐心等待</div>
    `;
    document.body.appendChild(loadingMsg);
    
    // 创建 AbortController 用于超时控制
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 600000); // 10分钟超时（数据量较大）
    
    // 更新进度提示
    const progressEl = document.getElementById('export-progress');
    if (progressEl) progressEl.textContent = '正在处理数据，请稍候...';
    
    // 使用fetch下载文件
    fetch('/api/task-management/export/daily-report', {
        signal: controller.signal
    })
        .then(response => {
            clearTimeout(timeoutId);
            if (!response.ok) {
                throw new Error('导出失败: ' + response.statusText);
            }
            return response.blob();
        })
        .then(blob => {
            // 创建下载链接
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.style.display = 'none';
            a.href = url;
            
            // 生成文件名
            const today = new Date();
            const dateStr = today.getFullYear() + 
                          String(today.getMonth() + 1).padStart(2, '0') + 
                          String(today.getDate()).padStart(2, '0');
            a.download = `测试报告_${dateStr}.xlsx`;
            
            document.body.appendChild(a);
            a.click();
            
            // 清理
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
            
            // 移除加载提示
            const loading = document.getElementById('export-loading');
            if (loading) {
                document.body.removeChild(loading);
            }
            
            alert('报告导出成功！');
        })
        .catch(error => {
            clearTimeout(timeoutId);
            console.error('导出失败:', error);
            
            // 移除加载提示
            const loading = document.getElementById('export-loading');
            if (loading) {
                document.body.removeChild(loading);
            }
            
            if (error.name === 'AbortError') {
                alert('导出超时，请稍后重试或联系管理员');
            } else {
                alert('导出失败: ' + error.message);
            }
        });
}

// 导出连续OK后NG分析报告
function exportConsecutiveOkNg() {
    if (!confirm('确定要导出连续N次OK后NG分析报告吗？\n报告将分析最近几次执行中状态变化的脚本。')) {
        return;
    }
    
    const version = document.getElementById('version-select').value;
    const loadingMsg = document.createElement('div');
    loadingMsg.id = 'export-loading';
    loadingMsg.style.cssText = `
        position: fixed;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        background: white;
        padding: 30px 50px;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.3);
        z-index: 10000;
        text-align: center;
    `;
    loadingMsg.innerHTML = `
        <div style="font-size: 18px; margin-bottom: 15px;">正在生成分析报告...</div>
        <div style="margin-top: 15px; color: #999; font-size: 12px;">可能需要30-60秒</div>
    `;
    document.body.appendChild(loadingMsg);
    
    fetch(`/api/task-management/export/consecutive-ok-ng?version=${version}`)
        .then(response => {
            if (!response.ok) throw new Error('导出失败');
            return response.blob();
        })
        .then(blob => {
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            const dateStr = new Date().toISOString().slice(0, 10);
            a.href = url;
            a.download = `连续OK后NG分析_${version}_${dateStr}.xlsx`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
            document.body.removeChild(loadingMsg);
            alert('报告导出成功！');
        })
        .catch(error => {
            document.body.removeChild(loadingMsg);
            console.error('导出失败:', error);
            alert('导出失败: ' + error.message);
        });
}

// 导出稳定后失败分析报告
function exportStableThenFail() {
    if (!confirm('确定要导出稳定后失败分析报告吗？\n报告将分析曾经连续9次OK后一直NG的脚本，这些脚本可能存在潜在bug。')) {
        return;
    }
    
    const version = document.getElementById('version-select').value;
    const loadingMsg = document.createElement('div');
    loadingMsg.id = 'export-loading';
    loadingMsg.style.cssText = `
        position: fixed;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        background: white;
        padding: 30px 50px;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.3);
        z-index: 10000;
        text-align: center;
    `;
    loadingMsg.innerHTML = `
        <div style="font-size: 18px; margin-bottom: 15px;">正在生成分析报告...</div>
        <div style="margin-top: 15px; color: #999; font-size: 12px;">分析历史执行数据，可能需要1-2分钟</div>
    `;
    document.body.appendChild(loadingMsg);
    
    fetch(`/api/task-management/export/stable-then-fail?version=${version}`)
        .then(response => {
            if (!response.ok) throw new Error('导出失败');
            return response.blob();
        })
        .then(blob => {
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            const dateStr = new Date().toISOString().slice(0, 10);
            a.href = url;
            a.download = `稳定后失败分析_${version}_${dateStr}.xlsx`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
            document.body.removeChild(loadingMsg);
            alert('报告导出成功！\n这些脚本曾经稳定运行9次，之后持续失败，可能存在代码缺陷或环境变化。');
        })
        .catch(error => {
            document.body.removeChild(loadingMsg);
            console.error('导出失败:', error);
            alert('导出失败: ' + error.message);
        });
}

// 加载脚本执行记录
function loadScriptExecutions(scriptId) {
    // 隐藏任务列表，显示脚本执行记录
    document.getElementById('tasks-section').style.display = 'none';
    document.getElementById('script-executions-section').style.display = 'block';
    
    // 获取脚本信息
    fetch(`/api/scripts/${scriptId}`)
        .then(res => res.json())
        .then(scriptData => {
            document.getElementById('script-executions-title').textContent = `脚本执行记录: ${scriptData.name}`;
            document.getElementById('script-executions-subtitle').textContent = 
                `脚本路径: ${scriptData.path || 'N/A'} | 当前状态: ${scriptData.status}`;
        })
        .catch(error => {
            console.error('加载脚本信息失败:', error);
            document.getElementById('script-executions-title').textContent = '脚本执行记录';
        });
    
    // 获取执行记录
    fetch(`/api/scripts/${scriptId}/executions`)
        .then(res => res.json())
        .then(data => {
            const tbody = document.getElementById('script-executions-tbody');
            
            if (!data.executions || data.executions.length === 0) {
                tbody.innerHTML = '<tr><td colspan="7" style="text-align: center; padding: 40px; color: #999;">暂无执行记录</td></tr>';
                return;
            }
            
            const categoryNames = {
                'assertion_error': '断言失败',
                'timeout': '超时',
                'connection_error': '连接错误',
                'environment_error': '环境问题',
                'data_error': '数据问题',
                'script_error': '脚本错误',
                'configuration_error': '配置错误',
                'resource_error': '资源不足',
                'unknown': '未知错误'
            };
            
            tbody.innerHTML = data.executions.map(exec => `
                <tr>
                    <td>${new Date(exec.executed_at).toLocaleString('zh-CN')}</td>
                    <td><span class="badge badge-${exec.status}">${exec.status}</span></td>
                    <td>${exec.execution_time || 'N/A'}</td>
                    <td><code>${exec.task_id || 'N/A'}</code></td>
                    <td>${exec.test_env_ip || 'N/A'}</td>
                    <td>
                        ${exec.failure_category ? 
                            `<span class="category-badge category-${exec.failure_category}">
                                ${categoryNames[exec.failure_category] || exec.failure_category}
                            </span>` 
                            : '<span style="color: #999;">-</span>'}
                        ${exec.error_message ? 
                            `<div style="font-size: 0.85em; color: #666; margin-top: 5px; max-width: 300px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;" title="${exec.error_message}">${exec.error_message}</div>` 
                            : ''}
                    </td>
                    <td>
                        ${exec.has_log ? 
                            `<button class="btn-small" onclick="viewExecutionLog(${scriptId}, ${exec.id})">查看日志</button>
                             <button class="btn-small" style="background: #ff9800; margin-left: 5px;" onclick="debugScript(${scriptId}, ${exec.id})">调试</button>
                             <button class="btn-small" style="background: #007bff; margin-left: 5px;" onclick="openScriptPage(${scriptId})" title="跳转脚本">脚本</button>` 
                            : '<span style="color: #999;">无日志</span>'}
                    </td>
                </tr>
            `).join('');
        })
        .catch(error => {
            console.error('加载执行记录失败:', error);
            document.getElementById('script-executions-tbody').innerHTML = 
                '<tr><td colspan="7" style="text-align: center; padding: 40px; color: #dc3545;">加载失败</td></tr>';
        });
}

// 返回任务列表
function backToTasksList() {
    document.getElementById('script-executions-section').style.display = 'none';
    document.getElementById('tasks-section').style.display = 'block';
    
    // 清除URL参数
    window.history.pushState({}, '', '/task_management');
    
    // 重新加载任务列表
    loadStatistics();
    loadTasks();
}

// 查看执行日志
function viewExecutionLog(scriptId, executionId) {
    viewScriptLog(scriptId, executionId);
}

// 打开脚本页面
function openScriptPage(scriptId) {
    if (!scriptId) {
        alert('缺少脚本ID');
        return;
    }
    const scriptUrl = `https://rdtest.h3c.com/wrapperview/script/index?scriptId=${scriptId}`;
    window.open(scriptUrl, '_blank');
}


// 调试脚本功能已在 debug_helper.js 中定义（全局引入）
// 不需要在这里重复定义


// ==================== SVN同步功能 ====================

let svnSyncInterval = null;

function showSVNSyncDialog() {
    document.getElementById('svn-sync-dialog').style.display = 'block';
    // 自动检查当前同步状态
    checkSVNSyncStatus();
}

function closeSVNSyncDialog() {
    document.getElementById('svn-sync-dialog').style.display = 'none';
    // 停止轮询
    if (svnSyncInterval) {
        clearInterval(svnSyncInterval);
        svnSyncInterval = null;
    }
}

function executeSVNSync() {
    if (!confirm('确定要执行SVN同步吗？\n同步过程预计需要30-40分钟完成。\n同步过程中页面可以关闭，后台会继续执行。')) {
        return;
    }
    
    const btn = document.getElementById('svn-sync-btn');
    const originalText = btn.innerHTML;
    btn.innerHTML = '<span style="margin-right: 5px;">⏳</span>启动中...';
    btn.disabled = true;
    
    fetch('/api/task-management/svn-sync/trigger', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'}
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            alert('SVN同步已启动！\n' + data.message);
            // 显示状态区域
            document.getElementById('svn-sync-status').style.display = 'block';
            document.getElementById('svn-sync-progress').textContent = '正在扫描SVN仓库...';
            document.getElementById('svn-sync-check-btn').style.display = 'inline-block';
            btn.innerHTML = '<span style="margin-right: 5px;">⏳</span>同步中...';
            
            // 开始轮询状态
            svnSyncInterval = setInterval(checkSVNSyncStatus, 30000); // 每30秒检查一次
        } else {
            alert('启动失败: ' + (data.error || '未知错误'));
            btn.innerHTML = originalText;
            btn.disabled = false;
        }
    })
    .catch(error => {
        console.error('启动SVN同步失败:', error);
        alert('启动失败: ' + error.message);
        btn.innerHTML = originalText;
        btn.disabled = false;
    });
}

function checkSVNSyncStatus() {
    fetch('/api/task-management/svn-sync/status')
    .then(res => res.json())
    .then(data => {
        const statusDiv = document.getElementById('svn-sync-status');
        const progressSpan = document.getElementById('svn-sync-progress');
        const startTimeSpan = document.getElementById('svn-sync-start-time');
        const resultSpan = document.getElementById('svn-sync-result');
        const btn = document.getElementById('svn-sync-btn');
        const checkBtn = document.getElementById('svn-sync-check-btn');
        
        statusDiv.style.display = 'block';
        progressSpan.textContent = data.progress || '-';
        checkBtn.style.display = 'inline-block';
        
        if (data.start_time) {
            startTimeSpan.textContent = new Date(data.start_time).toLocaleString('zh-CN');
        }
        
        if (data.running) {
            btn.innerHTML = '<span style="margin-right: 5px;">⏳</span>同步进行中...';
            btn.disabled = true;
            resultSpan.textContent = '等待完成...';
            resultSpan.style.color = '#666';
        } else {
            btn.innerHTML = '<span style="margin-right: 5px;">📁</span>开始同步';
            btn.disabled = false;
            
            if (data.error) {
                resultSpan.textContent = '失败: ' + data.error;
                resultSpan.style.color = '#dc3545';
                progressSpan.textContent = '同步失败';
            } else if (data.result) {
                let resultHtml = `成功！标记删除: <strong style="color: #dc3545;">${data.result.deleted_count}</strong> 个, SVN新增: <strong style="color: #28a745;">${data.result.new_count}</strong> 个`;
                
                // 显示被跳过的版本信息（安全保护）
                if (data.result.skipped_versions && data.result.skipped_versions.length > 0) {
                    resultHtml += `<br><span style="color: #ffc107; font-size: 12px;">⚠️ 跳过 ${data.result.skipped_versions.length} 个版本（安全保护）：</span><br>`;
                    data.result.skipped_versions.forEach(sv => {
                        resultHtml += `<span style="color: #ffc107; font-size: 11px; margin-left: 10px;">• ${sv.version}: ${sv.reason} (SVN: ${sv.svn_count}, DB: ${sv.db_count})</span><br>`;
                    });
                }
                
                resultSpan.innerHTML = resultHtml;
                
                // 如果有跳过的版本，使用橙色显示
                if (data.result.skipped_versions && data.result.skipped_versions.length > 0) {
                    resultSpan.style.color = '#fd7e14';
                    progressSpan.textContent = `同步完成（跳过 ${data.result.skipped_versions.length} 个版本）`;
                } else {
                    resultSpan.style.color = '#28a745';
                    progressSpan.textContent = '同步完成';
                }
                // 停止轮询
                if (svnSyncInterval) {
                    clearInterval(svnSyncInterval);
                    svnSyncInterval = null;
                }
            }
        }
    })
    .catch(error => {
        console.error('获取SVN同步状态失败:', error);
    });
}

// =====================================================
// ITC任务AI分析功能
// =====================================================

let itcAIInterval = null;
let itcAIVersionList = [];

function showITCAIAnalysisDialog() {
    document.getElementById('itc-ai-dialog').style.display = 'block';
    document.getElementById('itc-ai-status').style.display = 'none';
    document.getElementById('itc-ai-btn').disabled = false;
    document.getElementById('itc-ai-btn').innerHTML = '<span style="margin-right: 5px;">🎯</span>开始分析';
    document.getElementById('itc-ai-check-btn').style.display = 'none';
    document.getElementById('itc-ai-result-btn').style.display = 'none';
    
    // 加载版本列表
    loadVersionList();
    
    // 重置version选择状态
    document.getElementById('itc-ai-version-label').style.display = 'none';
    document.getElementById('itc-ai-stable-select').value = 'false';
}

function loadVersionList() {
    fetch('/api/task-management/versions')
    .then(res => res.json())
    .then(data => {
        if (data.success && data.versions) {
            itcAIVersionList = data.versions;
            const select = document.getElementById('itc-ai-version-select');
            select.innerHTML = '';
            
            // 添加选项
            data.versions.forEach(version => {
                const option = document.createElement('option');
                option.value = version;
                option.textContent = version;
                select.appendChild(option);
            });
            
            // 默认选择第一个（通常是最新版本）
            if (data.versions.length > 0) {
                select.value = data.versions[0];
            }
        }
    })
    .catch(error => {
        console.error('加载版本列表失败:', error);
    });
}

function toggleVersionSelect() {
    const onlyStable = document.getElementById('itc-ai-stable-select').value === 'true';
    const versionLabel = document.getElementById('itc-ai-version-label');
    
    if (onlyStable) {
        versionLabel.style.display = 'block';
    } else {
        versionLabel.style.display = 'none';
    }
}

function closeITCAIAnalysisDialog() {
    document.getElementById('itc-ai-dialog').style.display = 'none';
    if (itcAIInterval) {
        clearInterval(itcAIInterval);
        itcAIInterval = null;
    }
}

function executeITCAIAnalysis() {
    const taskIds = document.getElementById('itc-task-ids').value.trim();
    const onlyStable = document.getElementById('itc-ai-stable-select').value === 'true';
    const version = document.getElementById('itc-ai-version-select').value;
    
    if (!taskIds) {
        alert('请输入任务ID列表');
        return;
    }
    
    // 如果选择只分析稳定脚本，必须选择version
    if (onlyStable && !version) {
        alert('请选择版本');
        return;
    }
    
    const btn = document.getElementById('itc-ai-btn');
    btn.innerHTML = '<span style="margin-right: 5px;">⏳</span>启动中...';
    btn.disabled = true;
    
    fetch('/api/task-management/itc-ai-analysis/start', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            task_ids: taskIds,
            only_stable: onlyStable,
            version: version
        })
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            document.getElementById('itc-ai-status').style.display = 'block';
            document.getElementById('itc-ai-progress').textContent = '初始化...';
            document.getElementById('itc-ai-start-time').textContent = new Date().toLocaleString('zh-CN');
            document.getElementById('itc-ai-result').textContent = '分析进行中...';
            document.getElementById('itc-ai-check-btn').style.display = 'inline-block';
            
            // 开始轮询状态
            itcAIInterval = setInterval(checkITCAIAnalysisStatus, 5000);
        } else {
            alert('启动失败: ' + (data.error || '未知错误'));
            btn.innerHTML = '<span style="margin-right: 5px;">🎯</span>开始分析';
            btn.disabled = false;
        }
    })
    .catch(error => {
        console.error('启动ITC AI分析失败:', error);
        alert('启动失败: ' + error.message);
        btn.innerHTML = '<span style="margin-right: 5px;">🎯</span>开始分析';
        btn.disabled = false;
    });
}

function checkITCAIAnalysisStatus() {
    fetch('/api/task-management/itc-ai-analysis/status')
    .then(res => res.json())
    .then(data => {
        const progressSpan = document.getElementById('itc-ai-progress');
        const startTimeSpan = document.getElementById('itc-ai-start-time');
        const resultSpan = document.getElementById('itc-ai-result');
        const btn = document.getElementById('itc-ai-btn');
        const resultBtn = document.getElementById('itc-ai-result-btn');
        
        progressSpan.textContent = data.progress || '-';
        
        if (data.start_time) {
            startTimeSpan.textContent = new Date(data.start_time).toLocaleString('zh-CN');
        }
        
        if (data.running) {
            btn.innerHTML = '<span style="margin-right: 5px;">⏳</span>分析进行中...';
            btn.disabled = true;
            resultSpan.textContent = '等待完成...';
            resultSpan.style.color = '#666';
        } else {
            btn.innerHTML = '<span style="margin-right: 5px;">🎯</span>开始分析';
            btn.disabled = false;
            resultBtn.style.display = 'inline-block';
            
            if (data.error) {
                resultSpan.textContent = '失败: ' + data.error;
                resultSpan.style.color = '#dc3545';
                progressSpan.textContent = '分析失败';
            } else if (data.result_file) {
                resultSpan.textContent = '分析完成！结果文件: ' + data.result_file;
                resultSpan.style.color = '#28a745';
                progressSpan.textContent = '分析完成';
                // 停止轮询
                if (itcAIInterval) {
                    clearInterval(itcAIInterval);
                    itcAIInterval = null;
                }
            }
        }
    })
    .catch(error => {
        console.error('获取ITC AI分析状态失败:', error);
    });
}

function showITCAIAnalysisResult() {
    fetch('/api/task-management/itc-ai-analysis/result')
    .then(res => res.json())
    .then(data => {
        if (data.error) {
            alert('获取结果失败: ' + data.error);
            return;
        }
        
        // 显示统计卡片
        const statsDiv = document.getElementById('itc-ai-stats');
        statsDiv.style.display = 'block';
        
        // 更新统计数字
        const categories = data.stats.categories || {};
        const statCards = statsDiv.querySelectorAll('div[style*="grid-template-columns"] > div');
        
        // 总计
        statCards[0].querySelector('span').textContent = data.stats.total;
        // 软件问题
        statCards[1].querySelector('span').textContent = categories['software'] || 0;
        // 环境问题
        statCards[2].querySelector('span').textContent = categories['environment'] || categories['environment_error'] || 0;
        // 脚本问题
        statCards[3].querySelector('span').textContent = categories['script'] || 0;
        // 其他
        let otherCount = data.stats.total;
        ['software', 'environment', 'environment_error', 'script'].forEach(cat => {
            otherCount -= (categories[cat] || 0);
        });
        statCards[4].querySelector('span').textContent = otherCount;
        
        // 显示结果表格
        const tableDiv = document.getElementById('itc-ai-result-table');
        tableDiv.style.display = 'block';
        
        const tbody = document.getElementById('itc-ai-results-tbody');
        tbody.innerHTML = ''; // 清空之前的数据
        
        data.data.forEach(item => {
            const tr = document.createElement('tr');
            
            // 根据分类设置行背景色
            let bgColor = '#fff';
            const category = item['AI分析分类'] || 'unknown';
            if (category === 'software') bgColor = '#ffebee';
            else if (category === 'environment' || category === 'environment_error') bgColor = '#fff3e0';
            else if (category === 'script') bgColor = '#e8f5e9';
            else bgColor = '#f3e5f5';
            
            tr.style.background = bgColor;
            
            const scriptName = item['脚本名称'] || item['script_name'] || '-';
            const aiCategory = item['AI分析分类'] || '-';
            const aiReason = (item['AI分析原因'] || '-').substring(0, 100) + '...'; // 截断显示
            const confidence = item['AI分析置信度'] || 0;
            
            tr.innerHTML = `
                <td style="padding: 8px; border: 1px solid #ddd;">${scriptName}</td>
                <td style="padding: 8px; border: 1px solid #ddd;">${aiCategory}</td>
                <td style="padding: 8px; border: 1px solid #ddd; font-size: 0.85em;">${aiReason}</td>
                <td style="padding: 8px; border: 1px solid #ddd; text-align: center;">${confidence}</td>
            `;
            tbody.appendChild(tr);
        });
        
        // 显示下载按钮
        document.getElementById('itc-ai-download-btn').style.display = 'inline-block';
    })
    .catch(error => {
        console.error('获取ITC AI分析结果失败:', error);
        alert('获取结果失败: ' + error.message);
    });
}

function downloadITCAIAnalysisResult() {
    fetch('/api/task-management/itc-ai-analysis/result')
    .then(res => res.json())
    .then(data => {
        if (data.error) {
            alert('获取文件失败: ' + data.error);
            return;
        }
        
        // 直接打开文件路径让用户下载
        if (data.file) {
            // 构造下载URL（通过API返回文件）
            const downloadUrl = `/api/task-management/itc-ai-analysis/download?file=${encodeURIComponent(data.file)}`;
            window.open(downloadUrl, '_blank');
        }
    })
    .catch(error => {
        console.error('下载失败:', error);
        alert('下载失败: ' + error.message);
    });
}

// ============================================================
// ITC执行任务相关函数
// ============================================================

let itcScripts = [];  // 存储当前页的脚本列表
let itcAllScriptIds = [];  // 存储所有脚本ID（用于提交任务）
let itcRacks = [];    // 存储Rack列表
let itcCurrentPage = 1;  // 当前页码
let itcPerPage = 50;     // 每页数量
let itcTotalCount = 0;   // 总数量
let itcTotalPages = 0;   // 总页数

// 打开ITC执行任务对话框
function showITCTaskDialog() {
    document.getElementById('itc-task-dialog').style.display = 'block';
    // 加载版本列表（加载完成后自动加载小组）
    loadITCVersions();
    // 加载Rack列表
    loadITCRacks();
    // 设置默认任务名称
    const now = new Date();
    const dateStr = now.toISOString().slice(0, 10).replace(/-/g, '');
    document.getElementById('itc-task-name-input').value = 'ITC任务_' + dateStr;
    // 重置分页状态
    itcCurrentPage = 1;
    itcAllScriptIds = [];itcScripts = [];
    // 重置Excel导入区域
    document.getElementById('itc-excel-input').value = '';
    document.getElementById('itc-import-result').style.display = 'none';
    document.getElementById('itc-import-result').innerHTML = '';
}

// 关闭ITC执行任务对话框
function closeITCTaskDialog() {
    document.getElementById('itc-task-dialog').style.display = 'none';
}

// =====================================================
// Excel 导入功能
// =====================================================

// 下载Excel模板
function downloadITCTemplate() {
    // 使用原生 fetch 以支持下载文件
    const url = '/api/itc-task/download-template';
    fetch(url, {
        method: 'GET',
        credentials: 'same-origin'
    })
    .then(res => {
        if (!res.ok) {
            throw new Error('下载失败: ' + res.status);
        }
        return res.blob();
    })
    .then(blob => {
        // 创建下载链接
        const downloadUrl = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.style.display = 'none';
        a.href = downloadUrl;
        a.download = 'ITC任务脚本导入模板.xlsx';
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(downloadUrl);
        document.body.removeChild(a);
    })
    .catch(error => {
        console.error('下载模板失败:', error);
        alert('下载模板失败: ' + error.message);
    });
}

// 上传Excel并校验脚本
function importITCScripts() {
    const fileInput = document.getElementById('itc-excel-input');
    const file = fileInput.files[0];
    
    if (!file) {
        alert('请先选择要上传的Excel文件');
        return;
    }
    
    if (!file.name.match(/\.(xlsx|xls)$/i)) {
        alert('只支持 .xlsx 或 .xls 格式的Excel文件');
        return;
    }
    
    // 禁用按钮
    const importBtn = document.getElementById('itc-import-btn');
    const originalText = importBtn.innerHTML;
    importBtn.disabled = true;
    importBtn.innerHTML = '校验中...';
    
    // 显示加载状态
    const resultDiv = document.getElementById('itc-import-result');
    resultDiv.style.display = 'block';
    resultDiv.innerHTML = '<p style="color: #666; text-align: center;">正在上传并校验，请稍候...</p>';
    
    // 构建 FormData
    const formData = new FormData();
    formData.append('file', file);
    
    // 使用 authFetch 上传文件
    authFetch('/api/itc-task/import-scripts', {
        method: 'POST',
        body: formData  // 不要设置 Content-Type，浏览器会自动设置 multipart/form-data
    })
    .then(res => res.json())
    .then(data => {
        importBtn.disabled = false;
        importBtn.innerHTML = originalText;
        
        if (data.success) {
            // 显示校验结果
            displayImportResult(data);
            // 将匹配的脚本加入已选列表
            applyImportedScripts(data.matched_scripts);
        } else {
            resultDiv.innerHTML = '<p style="color: red;">导入失败: ' + (data.error || '未知错误') + '</p>';
        }
    })
    .catch(error => {
        importBtn.disabled = false;
        importBtn.innerHTML = originalText;
        console.error('上传Excel失败:', error);
        resultDiv.innerHTML = '<p style="color: red;">上传失败: ' + error.message + '</p>';
    });
}

// 显示导入校验结果
function displayImportResult(data) {
    const resultDiv = document.getElementById('itc-import-result');
    
    let html = '<div style="margin-bottom: 10px;">';
    html += '<strong style="color: #4CAF50;">✓ 校验完成</strong><br>';
    html += `<span style="color: #666;">总计: <strong>${data.total_count}</strong> 个, `;
    html += `匹配: <strong style="color: #4CAF50;">${data.matched_count}</strong> 个, `;
    html += `未匹配: <strong style="color: #f44336;">${data.unmatched_count}</strong> 个, `;
    html += `无效: <strong style="color: #ff9800;">${data.invalid_count}</strong> 个</span>`;
    html += '</div>';
    
    // 如果有未匹配的脚本，显示详情
    if (data.unmatched_items && data.unmatched_items.length > 0) {
        html += '<div style="margin-top: 10px;">';
        html += '<strong style="color: #f44336;">⚠ 未匹配的脚本（数据库中不存在）：</strong>';
        html += '<div style="max-height: 150px; overflow-y: auto; margin-top: 5px; border: 1px solid #ffcdd2; background: #fff5f5; padding: 8px; border-radius: 4px;">';
        data.unmatched_items.forEach(item => {
            html += `<div style="padding: 3px 0; border-bottom: 1px solid #ffebee;">`;
            html += `<span style="color: #666;">[行${item.row_num}]</span> `;
            html += `<strong>${item.script_name}</strong> `;
            html += `<span style="color: #999;">(${item.version})</span>`;
            html += `</div>`;
        });
        html += '</div></div>';
    }
    
    // 如果有无效数据，显示详情
    if (data.invalid_items && data.invalid_items.length > 0) {
        html += '<div style="margin-top: 10px;">';
        html += '<strong style="color: #ff9800;">⚠ 无效数据（字段缺失）：</strong>';
        html += '<div style="max-height: 100px; overflow-y: auto; margin-top: 5px; border: 1px solid #ffe0b2; background: #fff8e1; padding: 8px; border-radius: 4px;">';
        data.invalid_items.forEach(item => {
            html += `<div style="padding: 3px 0;">`;
            html += `<span style="color: #666;">[行${item.row_num}]</span> `;
            html += `<span style="color: #666;">版本: ${item.version || '(空)'}, 名称: ${item.script_name || '(空)'}</span>`;
            html += `</div>`;
        });
        html += '</div></div>';
    }
    
    // 操作按钮
    if (data.matched_count > 0) {
        html += '<div style="margin-top: 10px; text-align: right;">';
        html += `<span style="color: #4CAF50; font-size: 0.9em;">✓ ${data.matched_count} 个脚本已加入列表（下方脚本列表区域查看）</span>`;
        html += '</div>';
    }
    
    resultDiv.innerHTML = html;
}

// 将导入的匹配脚本加入已选脚本列表并显示
function applyImportedScripts(matchedScripts) {
    // 将导入的脚本加入 itcAllScriptIds（去重）
    matchedScripts.forEach(s => {
        if (!itcAllScriptIds.includes(s.script_id)) {
            itcAllScriptIds.push(s.script_id);
        }
    });
    
    // 同时在脚本列表区域展示导入的脚本
    itcScripts = matchedScripts;
    itcTotalCount = matchedScripts.length;
    itcTotalPages = 1;
    itcCurrentPage = 1;
    
    // 更新脚本列表显示
    const scriptListDiv = document.getElementById('itc-script-list');
    document.getElementById('itc-script-count').textContent = '(导入 ' + matchedScripts.length + ' 个)';
    
    if (matchedScripts.length === 0) {
        scriptListDiv.innerHTML = '<p style="color: #999; text-align: center;">没有匹配的脚本</p>';
        return;
    }
    
    let html = matchedScripts.map((script) => 
        '<div style="padding: 5px; border-bottom: 1px solid #eee; background: #f1f8e9; display: flex; align-items: center; gap: 6px;">' +
        '<input type="checkbox" value="' + script.script_id + '" checked onchange="updateScriptSelection(' + script.script_id + ', this.checked)" style="flex: 0 0 auto;" />' +
        '<span title="' + (script.script_path || '') + '" style="flex: 1 1 auto; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;"><strong>' + script.script_name + '</strong></span>' +
        '<span style="color: #666; flex: 0 0 auto; font-size: 0.85em;">(' + (script.status || '') + ', ' + (script.team_name || '') + ', ' + (script.version || '') + ')</span>' +
        '<span style="color: #1565C0; flex: 0 0 auto; font-size: 0.85em;"> 维护人: ' + (script.assignee || '-') + '</span>' +
        '<span style="color: #4CAF50; flex: 0 0 auto; font-size: 0.85em;"> [导入]</span>' +
        '</div>'
    ).join('');
    
    scriptListDiv.innerHTML = html;
}

// 加载版本列表
function loadITCVersions() {
    authFetch('/api/itc-task/get-versions')
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                const select = document.getElementById('itc-version-select');
                select.innerHTML = '';  // 清空现有选项
                data.versions.forEach(v => {
                    const option = document.createElement('option');
                    option.value = v.version;
                    option.textContent = v.version + ' (' + v.script_count + '个脚本)';
                    if (v.version === 'V9') option.selected = true;  // 默认选中V9
                    select.appendChild(option);
                });
                // 版本列表加载完成后，加载对应版本的小组列表
                loadITCTeamsByVersion();
                loadITCAssigneesByVersion();
            }
        })
        .catch(error => console.error('加载版本列表失败:', error));
}

// 版本选择改变时刷新小组列表与维护人列表
function onITCVersionChange() {
    loadITCTeamsByVersion();
    loadITCAssigneesByVersion();
}

// 加载维护人列表（根据选中的版本过滤）
function loadITCAssigneesByVersion() {
    const versions = Array.from(document.getElementById('itc-version-select').selectedOptions).map(o => o.value);
    const version = versions.length > 0 ? versions[0] : 'V9';
    
    const select = document.getElementById('itc-assignee-select');
    if (!select) return;
    select.innerHTML = '<option value="">加载中...</option>';
    
    authFetch('/api/scripts/assignees?version=' + encodeURIComponent(version))
        .then(res => res.json())
        .then(assignees => {
            // 保留「全部」和「未指派」两个静态选项
            select.innerHTML = '<option value="">全部</option><option value="__unassigned__">未指派</option>';
            assignees.forEach(name => {
                const option = document.createElement('option');
                option.value = name;
                option.textContent = name;
                select.appendChild(option);
            });
        })
        .catch(error => {
            console.error('加载维护人列表失败:', error);
            select.innerHTML = '<option value="">加载失败</option>';
        });
}

// 将维护人 select 值转为 API 参数
function buildAssigneeFilterParams(selectVal) {
    if (selectVal === '__unassigned__') {
        return { has_assignee: 'false' };
    } else if (selectVal) {
        return { assignee: selectVal };
    }
    return {};
}

// 加载小组列表（根据选中的版本过滤）
function loadITCTeamsByVersion() {
    // 获取选中的版本列表
    const versions = Array.from(document.getElementById('itc-version-select').selectedOptions).map(o => o.value);
    const version = versions.length > 0 ? versions[0] : '';  // 取第一个选中版本
    
    const select = document.getElementById('itc-team-select');
    select.innerHTML = '<option value="">加载中...</option>';  // 显示加载状态
    
    authFetch('/api/itc-task/get-teams?version=' + encodeURIComponent(version))
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                select.innerHTML = '';  // 清空现有选项
                data.teams.forEach(t => {
                    const option = document.createElement('option');
                    option.value = t.team_name;
                    option.textContent = t.team_name + ' (' + t.script_count + '个)';
                    select.appendChild(option);
                });
            } else {
                select.innerHTML = '<option value="">加载失败</option>';;
            }
        })
        .catch(error => {
            console.error('加载小组列表失败:', error);
            select.innerHTML = '<option value="">加载失败</option>';
        });
}

// 加载Rack列表
function loadITCRacks() {
    authFetch('/api/itc-task/get-racks')
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                itcRacks = data.racks;
                const rackListDiv = document.getElementById('itc-rack-list');
                document.getElementById('itc-rack-count').textContent = '(共' + data.total + '个可用)';
                
                if (data.racks.length === 0) {
                    rackListDiv.innerHTML = '<p style="color: #999; text-align: center;">暂无可用Rack</p>';                    
                } else {
                    rackListDiv.innerHTML = data.racks.map((rack, idx) => 
                        '<div style="padding: 5px; border-bottom: 1px solid #eee;">' +
                        '<input type="checkbox" id="rack-' + idx + '" value="' + rack.id + '" checked> ' +
                        '<strong>' + rack.rack_name + '</strong> ' +
                        '<span style="color: #666;">(' + rack.status + ', ' + rack.lab_name + ')</span>' +
                        '</div>'
                    ).join('');
                }
            } else {
                document.getElementById('itc-rack-list').innerHTML = '<p style="color: red; text-align: center;">加载失败: ' + data.error + '</p>';                
            }
        })
        .catch(error => {
            console.error('加载Rack列表失败:', error);
            document.getElementById('itc-rack-list').innerHTML = '<p style="color: red; text-align: center;">加载失败: ' + error.message + '</p>';            
        });
}

// 查询脚本（支持分页）
function queryITCScripts(page = 1) {
    // 更新当前页码
    itcCurrentPage = page;
    // 收集过滤条件
    const versions = Array.from(document.getElementById('itc-version-select').selectedOptions).map(o => o.value);
    const teams = Array.from(document.getElementById('itc-team-select').selectedOptions).map(o => o.value);
    const statuses = Array.from(document.getElementById('itc-status-select').selectedOptions).map(o => o.value);
    const execStatus = document.getElementById('itc-exec-status-select').value;
    const flaky = document.getElementById('itc-flaky-select').value;
    const keyword = document.getElementById('itc-keyword-input').value;
    const assigneeSelectVal = document.getElementById('itc-assignee-select') ? document.getElementById('itc-assignee-select').value : '';
    const perPageSelect = document.getElementById('itc-per-page-select');
    itcPerPage = perPageSelect ? parseInt(perPageSelect.value) : 50;
    
    const filterData = Object.assign({
        version: versions,
        team_name: teams,
        status: statuses,
        execution_status: execStatus,
        is_flaky: flaky === '' ? null : flaky === 'true',
        keyword: keyword,
        page: itcCurrentPage,
        per_page: itcPerPage
    }, buildAssigneeFilterParams(assigneeSelectVal));
    
    // 显示加载状态
    document.getElementById('itc-script-list').innerHTML = '<p style="color: #999; text-align: center;">正在查询...</p>';    
    
    authFetch('/api/itc-task/filter-scripts', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(filterData)
    })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                itcScripts = data.scripts;
                itcTotalCount = data.total_count;
                itcTotalPages = data.total_pages;
                itcCurrentPage = data.page;
                itcPerPage = data.per_page;
                
                // 更新显示
                document.getElementById('itc-script-count').textContent = '(共' + data.total_count + '个, 第' + data.page + '/' + data.total_pages + '页)';
                
                if (data.scripts.length === 0) {
                    document.getElementById('itc-script-list').innerHTML = '<p style="color: #999; text-align: center;">没有找到符合条件的脚本</p>';
                } else {
                    // 渲染脚本列表
                    let html = data.scripts.map((script, idx) => 
                        '<div style="padding: 5px; border-bottom: 1px solid #eee; display: flex; align-items: center; gap: 6px;">' +
                        '<input type="checkbox" id="script-' + script.script_id + '" value="' + script.script_id + '" checked onchange="updateScriptSelection(' + script.script_id + ', this.checked)" style="flex: 0 0 auto;" />' +
                        '<span title="' + script.script_path + '" style="flex: 1 1 auto; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;"><strong>' + script.script_name + '</strong></span>' +
                        '<span style="color: #666; flex: 0 0 auto; font-size: 0.85em;">(' + script.status + ', ' + script.team_name + ', ' + script.version + ')</span>' +
                        '<span style="color: #1565C0; flex: 0 0 auto; font-size: 0.85em;"> 维护人: ' + (script.assignee || '-') + '</span>' +
                        '</div>'
                    ).join('');
                    
                    // 添加分页导航
                    if (data.total_pages > 1) {
                        html += '<div style="padding: 10px; text-align: center; border-top: 2px solid #ddd;">';
                        html += '<button class="btn-small" onclick="queryITCScripts(' + (itcCurrentPage - 1) + ')" ' + (itcCurrentPage <= 1 ? 'disabled' : '') + '>上一页</button> ';
                        html += '<span style="margin: 0 10px;">第 ' + itcCurrentPage + ' / ' + itcTotalPages + ' 页</span> ';
                        html += '<button class="btn-small" onclick="queryITCScripts(' + (itcCurrentPage + 1) + ')" ' + (itcCurrentPage >= itcTotalPages ? 'disabled' : '') + '>下一页</button> ';
                        html += '<input type="number" min="1" max="' + itcTotalPages + '" value="' + itcCurrentPage + '" style="width: 50px; margin-left: 10px;" onchange="queryITCScripts(parseInt(this.value))" />';
                        html += '</div>';
                    }
                    
                    document.getElementById('itc-script-list').innerHTML = html;
                    
                    // 同步所有脚本ID（默认全选所有页）
                    data.scripts.forEach(s => {
                        if (!itcAllScriptIds.includes(s.script_id)) {
                            itcAllScriptIds.push(s.script_id);
                        }
                    });
                }
            } else {
                document.getElementById('itc-script-list').innerHTML = '<p style="color: red; text-align: center;">查询失败: ' + data.error + '</p>';                
            }
        })
        .catch(error => {
            console.error('查询脚本失败:', error);
            document.getElementById('itc-script-list').innerHTML = '<p style="color: red; text-align: center;">查询失败: ' + error.message + '</p>';            
        });
}

// 更新脚本选择状态
function updateScriptSelection(scriptId, checked) {
    if (checked) {
        if (!itcAllScriptIds.includes(scriptId)) {
            itcAllScriptIds.push(scriptId);
        }
    } else {
        const idx = itcAllScriptIds.indexOf(scriptId);
        if (idx > -1) {
            itcAllScriptIds.splice(idx, 1);
        }
    }
}

// 全选当前页脚本
function selectAllITCScripts() {
    document.querySelectorAll('#itc-script-list input[type="checkbox"]').forEach(cb => {
        cb.checked = true;
        const scriptId = parseInt(cb.value);
        if (!itcAllScriptIds.includes(scriptId)) {
            itcAllScriptIds.push(scriptId);
        }
    });
}

// 取消全选当前页脚本
function deselectAllITCScripts() {
    document.querySelectorAll('#itc-script-list input[type="checkbox"]').forEach(cb => {
        cb.checked = false;
        const scriptId = parseInt(cb.value);
        const idx = itcAllScriptIds.indexOf(scriptId);
        if (idx > -1) {
            itcAllScriptIds.splice(idx, 1);
        }
    });
}

// 清空所有已选脚本（跨页清空）
function clearAllITCScripts() {
    itcAllScriptIds = [];document.querySelectorAll('#itc-script-list input[type="checkbox"]').forEach(cb => cb.checked = false);
    alert('已清空所有已选脚本');
}

// 全选所有页（通过后端API获取全部匹配的脚本ID）
function selectAllPagesITCScripts() {
    // 收集当前过滤条件
    const versions = Array.from(document.getElementById('itc-version-select').selectedOptions).map(o => o.value);
    const teams = Array.from(document.getElementById('itc-team-select').selectedOptions).map(o => o.value);
    const statuses = Array.from(document.getElementById('itc-status-select').selectedOptions).map(o => o.value);
    const execStatus = document.getElementById('itc-exec-status-select').value;
    const flaky = document.getElementById('itc-flaky-select').value;
    const keyword = document.getElementById('itc-keyword-input').value;
    const assigneeSelectVal = document.getElementById('itc-assignee-select') ? document.getElementById('itc-assignee-select').value : '';
    
    const filterData = Object.assign({
        version: versions,
        team_name: teams,
        status: statuses,
        execution_status: execStatus,
        is_flaky: flaky === '' ? null : flaky === 'true',
        keyword: keyword
    }, buildAssigneeFilterParams(assigneeSelectVal));
    
    // 显示加载提示
    const btn = event.target;
    const originalText = btn.textContent;
    btn.disabled = true;
    btn.textContent = '加载中...';
    
    authFetch('/api/itc-task/get-all-script-ids', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(filterData)
    })
    .then(res => res.json())
    .then(data => {
        btn.disabled = false;
        btn.textContent = originalText;
        
        if (data.success) {
            // 用后端返回的完整ID列表替换itcAllScriptIds
            itcAllScriptIds = data.script_ids;
            // 当前页的checkbox也勾上
            document.querySelectorAll('#itc-script-list input[type="checkbox"]').forEach(cb => {
                cb.checked = true;
            });
            // 更新显示
            document.getElementById('itc-script-count').textContent = '(共' + itcTotalCount + '个, 已选' + itcAllScriptIds.length + '个)';
            alert('已全选所有页，共 ' + itcAllScriptIds.length + ' 个脚本');
        } else {
            alert('获取脚本ID失败: ' + (data.error || '未知错误'));
        }
    })
    .catch(error => {
        btn.disabled = false;
        btn.textContent = originalText;
        console.error('全选所有页失败:', error);
        alert('全选所有页失败: ' + error.message);
    });
}

// 全选Rack
function selectAllITCRacks() {
    document.querySelectorAll('#itc-rack-list input[type="checkbox"]').forEach(cb => cb.checked = true);
}

// 取消全选Rack
function deselectAllITCRacks() {
    document.querySelectorAll('#itc-rack-list input[type="checkbox"]').forEach(cb => cb.checked = false);
}

// 提交ITC任务
function submitITCTask() {
    // 使用所有选中的脚本ID（跨页选择）
    const scriptIds = itcAllScriptIds;
    
    // 收集选中的Rack ID
    const rackIds = Array.from(document.querySelectorAll('#itc-rack-list input[type="checkbox"]:checked')).map(cb => parseInt(cb.value));
    
    // 收集任务名称、描述和执行账号
    const taskName = document.getElementById('itc-task-name-input').value;
    const taskDesc = document.getElementById('itc-task-desc-input').value;
    const username = document.getElementById('itc-username-input').value.trim();
    
    // 获取主要版本（从过滤条件获取）
    const versions = Array.from(document.getElementById('itc-version-select').selectedOptions).map(o => o.value);
    const version = versions.length > 0 ? versions[0] : 'V9';
    
    if (scriptIds.length === 0) {
        alert('请选择要执行的脚本（当前已选择 0 个）\n提示: 可以点击"全选所有页"按钮选中全部筛选结果');
        return;
    }
    
    if (rackIds.length === 0) {
        alert('请选择要使用的Rack');
        return;
    }
    
    // 如果筛选总数大于已选数，提醒用户
    let confirmMsg = '确认提交任务？\n任务名称: ' + taskName + '\n执行账号: ' + username + '\n脚本数: ' + scriptIds.length + ' 个\nRack数: ' + rackIds.length + ' 个';
    if (itcTotalCount > scriptIds.length) {
        confirmMsg += '\n\n⚠ 提示: 筛选结果共 ' + itcTotalCount + ' 个脚本，当前只选中了 ' + scriptIds.length + ' 个。\n如需提交全部脚本，请先点击"全选所有页"按钮。';
    }
    
    if (!confirm(confirmMsg)) {
        return;
    }
    
    // 禁用提交按钮
    const submitBtn = document.getElementById('itc-submit-btn');
    submitBtn.disabled = true;
    submitBtn.textContent = '提交中...';
    
    const requestData = {
        task_name: taskName,
        version: version,
        script_ids: scriptIds,
        rack_ids: rackIds,
        description: taskDesc,
        username: username
    };
    
    authFetch('/api/itc-task/create', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(requestData)
    })
        .then(res => res.json())
        .then(data => {
            submitBtn.disabled = false;
            submitBtn.textContent = '提交任务';
            
            if (data.success) {
                alert('任务提交成功！\n任务ID: ' + data.task_id + '\nITC任务ID: ' + data.itc_task_ids.join(', ') + '\n脚本数: ' + data.total_scripts);
                closeITCTaskDialog();
                // 刷新任务列表
                loadStatistics();
                loadTasks();
                // 跳转到任务列表页面
                window.location.href = '/rerun_tasks';
            } else {
                alert('任务提交失败: ' + data.error);
            }
        })
        .catch(error => {
            submitBtn.disabled = false;
            submitBtn.textContent = '提交任务';
            console.error('提交任务失败:', error);
            alert('提交任务失败: ' + error.message);
        });
}
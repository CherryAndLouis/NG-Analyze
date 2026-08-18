// Rerun Tasks Management JS
console.log('Loading Rerun Tasks Management JS');

// 自动刷新定时器
let autoRefreshTimer = null;

// 分页状态
let paginationState = {
    currentPage: 1,
    perPage: 30,
    totalItems: 0,
    totalPages: 1
};

// 页面加载时初始化
document.addEventListener('DOMContentLoaded', function() {
    loadStats();
    loadStatuses();
    loadRerunTasks();
});

// 加载统计数据
function loadStats() {
    fetch('/api/rerun/stats')
        .then(response => response.json())
        .then(data => {
            document.getElementById('total-tasks').textContent = data.total || 0;
            document.getElementById('running-tasks').textContent = data.running || 0;
            document.getElementById('completed-tasks').textContent = data.completed || 0;
            document.getElementById('failed-tasks').textContent = data.failed || 0;
        })
        .catch(error => console.error('加载统计失败:', error));
}

// 预览重跑脚本（不提交任务）
function previewRerun() {
    const version = document.getElementById('rerun-version').value;
    const previewDiv = document.getElementById('rerun-preview');
    previewDiv.innerHTML = '<p style="color: #666;">正在查询...</p>';
    
    fetch(`/api/rerun/preview?version=${version}`)
        .then(response => response.json())
        .then(data => {
            if (data.error) {
                previewDiv.innerHTML = `<p style="color: #dc3545;">查询失败: ${data.error}</p>`;
                return;
            }
            if (data.total === 0) {
                previewDiv.innerHTML = `<p style="color: #666;">当前没有符合策略的脚本（版本: ${version}）</p>`;
                return;
            }
            const scriptList = data.scripts.slice(0, 10).map(s => 
                `<li style="padding: 3px 0; color: #333;">${escapeHtml(s.script_name)}</li>`
            ).join('');
            const moreText = data.total > 10 ? `<li style="color: #666;">...等共 ${data.total} 个脚本</li>` : '';
            previewDiv.innerHTML = `
                <div style="background: #f0f9ff; border: 1px solid #bee3f8; border-radius: 6px; padding: 12px 15px;">
                    <strong style="color: #2b6cb0;">共找到 ${data.total} 个符合条件的脚本：</strong>
                    <ul style="margin: 8px 0 0 0; padding-left: 20px;">
                        ${scriptList}
                        ${moreText}
                    </ul>
                </div>
            `;
        })
        .catch(error => {
            previewDiv.innerHTML = `<p style="color: #dc3545;">请求失败: ${error.message}</p>`;
        });
}

// 触发重跑任务
function triggerRerun(strategy) {
    const version = document.getElementById('rerun-version').value;
    const strategyText = {
        'failed': '失败脚本重跑（最近一次NG，前三次OK）',
        'not_executed': '未执行脚本重跑',
        'not_executed_3days': '超过三天未执行的脚本（排除暂不支持和Netconf）',
        'all': '所有需要重跑的脚本'
    };
    
    if (!confirm(`确认提交版本 ${version} 的重跑任务？\n\n策略：${strategyText[strategy] || strategy}`)) {
        return;
    }
    
    const btn = document.getElementById('trigger-btn');
    btn.disabled = true;
    btn.textContent = '提交中...';
    
    fetch('/api/rerun/trigger', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ version, strategy })
    })
        .then(response => response.json())
        .then(data => {
            btn.disabled = false;
            btn.textContent = '▶ 开始重跑';
            if (data.error) {
                alert('触发失败: ' + data.error);
                return;
            }
            alert(`重跑任务已提交！\n任务ID: ${data.task_id}\n脚本数量: ${data.total_scripts}\n${data.message}`);
            loadStats();
            loadRerunTasks();
        })
        .catch(error => {
            btn.disabled = false;
            btn.textContent = '▶ 开始重跑';
            alert('请求失败: ' + error.message);
        });
}

// 加载状态列表（动态获取数据库中实际存在的状态）
function loadStatuses() {
    fetch('/api/rerun/tasks/statuses')
        .then(response => response.json())
        .then(data => {
            const select = document.getElementById('status-filter');
            const currentValue = select.value;

            // 保留第一个"全部状态"选项
            select.innerHTML = '<option value="">全部状态</option>';

            if (data.statuses && data.statuses.length > 0) {
                data.statuses.forEach(status => {
                    const option = document.createElement('option');
                    option.value = status.value;
                    option.textContent = `${status.label} (${status.count})`;
                    select.appendChild(option);
                });
            }

            // 恢复之前的选择
            if (currentValue) {
                select.value = currentValue;
            }
        })
        .catch(error => {
            console.error('加载状态列表失败:', error);
        });
}

// 过滤条件改变
function onFilterChange() {
    paginationState.currentPage = 1;
    loadRerunTasks();
}

// 每页数量改变
function onPageSizeChange() {
    paginationState.perPage = parseInt(document.getElementById('page-size').value);
    paginationState.currentPage = 1;
    loadRerunTasks();
}

// 切换页面
function changePage(delta) {
    const newPage = paginationState.currentPage + delta;
    if (newPage >= 1 && newPage <= paginationState.totalPages) {
        paginationState.currentPage = newPage;
        loadRerunTasks();
    }
}

// 跳转到指定页
function goToPage(page) {
    if (page >= 1 && page <= paginationState.totalPages) {
        paginationState.currentPage = page;
        loadRerunTasks();
    }
}

// 加载重跑任务列表
function loadRerunTasks() {
    const status = document.getElementById('status-filter').value;
    const container = document.getElementById('tasks-container');

    // 显示加载状态
    container.innerHTML = `
        <div class="loading-state">
            <div class="spinner"></div>
            <p>加载中...</p>
        </div>
    `;

    let url = `/api/rerun/tasks?page=${paginationState.currentPage}&per_page=${paginationState.perPage}`;
    if (status) {
        url += `&status=${status}`;
    }

    fetch(url)
        .then(response => response.json())
        .then(data => {
            // 更新分页状态
            paginationState.totalItems = data.total || 0;
            paginationState.totalPages = data.pages || 1;

            const tasks = data.items || [];

            if (tasks.length === 0) {
                container.innerHTML = `
                    <div class="empty-state">
                        <div class="empty-icon">📋</div>
                        <p>暂无重跑任务</p>
                    </div>
                `;
                updatePagination();
                stopAutoRefresh();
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

            const statusColors = {
                'pending': '#ffc107',
                'running': '#17a2b8',
                'completed': '#28a745',
                'failed': '#dc3545',
                'retry_pending': '#ff9800',
                'cancelled': '#6c757d'
            };

            const taskTypeMap = {
                'failed_scripts': '失败脚本重跑',
                'specific_scripts': '指定脚本重跑',
                'all_scripts': '全部脚本重跑',
                'recent_ng_prev_ok': '近一次NG前三次OK',
                'failed': '失败脚本重跑',
                'not_executed': '未执行脚本重跑'
            };

            container.innerHTML = `
                <div class="task-table-wrapper">
                    <table class="task-table">
                        <thead>
                            <tr>
                                <th class="col-id">任务ID</th>
                                <th class="col-type">任务类型</th>
                                <th class="col-itc">ITC任务ID</th>
                                <th class="col-status">状态</th>
                                <th class="col-progress">进度</th>
                                <th class="col-result">通过/失败</th>
                                <th class="col-time">创建时间</th>
                                <th class="col-action">操作</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${tasks.map(task => {
                                const progress = task.total_scripts > 0
                                    ? Math.round((task.completed_scripts / task.total_scripts) * 100)
                                    : 0;

                                return `
                                    <tr class="task-row" data-task-id="${task.id}">
                                        <td class="col-id">
                                            <span class="task-id">#${task.id}</span>
                                        </td>
                                        <td class="col-type">
                                            <span class="task-type-badge">${taskTypeMap[task.task_type] || task.task_type}</span>
                                        </td>
                                        <td class="col-itc">
                                            <code class="itc-id" title="${task.itc_task_id || ''}">${task.itc_task_id || 'N/A'}</code>
                                        </td>
                                        <td class="col-status">
                                            <span class="status-badge" style="background-color: ${statusColors[task.status]}">
                                                ${statusMap[task.status] || task.status}
                                            </span>
                                        </td>
                                        <td class="col-progress">
                                            <div class="progress-bar-container">
                                                <div class="progress-bar" style="width: ${progress}%; background-color: ${statusColors[task.status]};"></div>
                                                <span class="progress-text">${task.completed_scripts}/${task.total_scripts}</span>
                                            </div>
                                        </td>
                                        <td class="col-result">
                                            <span class="result-pass">${task.passed_scripts}</span>
                                            <span class="result-separator">/</span>
                                            <span class="result-fail">${task.failed_scripts}</span>
                                        </td>
                                        <td class="col-time">
                                            <span class="time-text">${formatDateTime(task.created_at)}</span>
                                        </td>
                                        <td class="col-action">
                                            <div class="action-buttons">
                                                <button class="btn-action btn-view" onclick="openTaskDetail(${task.id})" title="查看详情">
                                                    👁️ 查看
                                                </button>
                                                <button class="btn-action btn-export" onclick="event.stopPropagation(); exportTaskResults(${task.id})" title="导出结果">
                                                    📊 导出
                                                </button>
                                                ${task.status === 'running' ? `
                                                    <button class="btn-action btn-poll" onclick="event.stopPropagation(); pollTask(${task.id})" title="轮询结果">
                                                        🔄 轮询
                                                    </button>
                                                    <button class="btn-action btn-cancel" onclick="event.stopPropagation(); cancelTask(${task.id})" title="取消任务">
                                                        ❌ 取消
                                                    </button>
                                                ` : ''}
                                            </div>
                                        </td>
                                    </tr>
                                `;
                            }).join('')}
                        </tbody>
                    </table>
                </div>
            `;

            updatePagination();

            // 如果有running状态任务，启动自动刷新
            const hasRunning = tasks.some(t => t.status === 'running');
            if (hasRunning) {
                startAutoRefresh();
            } else {
                stopAutoRefresh();
            }
        })
        .catch(error => {
            console.error('加载任务列表失败:', error);
            container.innerHTML = `
                <div class="error-state">
                    <div class="error-icon">⚠️</div>
                    <p>加载失败，请稍后重试</p>
                    <button onclick="loadRerunTasks()" class="btn btn-retry">重新加载</button>
                </div>
            `;
        });
}

// 更新分页控件
function updatePagination() {
    const paginationContainer = document.getElementById('pagination-container');

    if (paginationState.totalItems === 0) {
        paginationContainer.style.display = 'none';
        return;
    }

    paginationContainer.style.display = 'flex';

    // 更新分页信息
    document.getElementById('total-count').textContent = paginationState.totalItems;
    document.getElementById('current-page').textContent = paginationState.currentPage;
    document.getElementById('total-pages').textContent = paginationState.totalPages;

    // 更新按钮状态
    document.getElementById('prev-page').disabled = paginationState.currentPage <= 1;
    document.getElementById('next-page').disabled = paginationState.currentPage >= paginationState.totalPages;

    // 生成页码
    const pageNumbers = document.getElementById('page-numbers');
    pageNumbers.innerHTML = generatePageNumbers();
}

// 生成页码HTML
function generatePageNumbers() {
    const current = paginationState.currentPage;
    const total = paginationState.totalPages;
    let html = '';

    // 简化的页码显示：最多显示5个页码
    let startPage = Math.max(1, current - 2);
    let endPage = Math.min(total, startPage + 4);

    if (endPage - startPage < 4) {
        startPage = Math.max(1, endPage - 4);
    }

    for (let i = startPage; i <= endPage; i++) {
        const activeClass = i === current ? 'active' : '';
        html += `<button class="page-number ${activeClass}" onclick="goToPage(${i})">${i}</button>`;
    }

    return html;
}

// 格式化日期时间
function formatDateTime(dateStr) {
    if (!dateStr) return 'N/A';
    const date = new Date(dateStr);
    return date.toLocaleString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit'
    });
}

// 在新窗口打开任务详情
function openTaskDetail(taskId) {
    window.open(`/rerun/task/${taskId}`, '_blank');
}

// 启动自动刷新（每30秒）
function startAutoRefresh() {
    if (!autoRefreshTimer) {
        autoRefreshTimer = setInterval(() => {
            loadStats();
            loadRerunTasks();
        }, 30000);
        console.log('自动刷新已启动（30秒间隔）');
    }
}

// 停止自动刷新
function stopAutoRefresh() {
    if (autoRefreshTimer) {
        clearInterval(autoRefreshTimer);
        autoRefreshTimer = null;
        console.log('自动刷新已停止');
    }
}

// 手动轮询任务结果
function pollTask(taskId) {
    fetch(`/api/rerun/tasks/${taskId}/poll`, { method: 'POST' })
        .then(response => response.json())
        .then(data => {
            if (data.error) {
                alert('轮询失败: ' + data.error);
                return;
            }
            const status = data.done ? '已全部完成' : '执行中';
            alert(`轮询成功\n状态：${status}\n通过：${data.passed}\n失败：${data.failed}\n待执行：${data.pending}`);
            loadStats();
            loadRerunTasks();
        })
        .catch(error => alert('轮询请求失败: ' + error.message));
}

// 取消任务
function cancelTask(taskId) {
    if (!confirm('确定要取消这个任务吗？')) {
        return;
    }
    
    fetch(`/api/rerun/tasks/${taskId}/cancel`, {
        method: 'POST'
    })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                alert('任务已取消');
                loadStats();
                loadRerunTasks();
            } else {
                alert('取消任务失败: ' + (data.message || '未知错误'));
            }
        })
        .catch(error => {
            console.error('取消任务失败:', error);
            alert('取消任务失败');
        });
}

// 导出任务结果
function exportTaskResults(taskId) {
    // 直接通过浏览器下载
    const url = `/api/rerun/tasks/${taskId}/export`;
    fetch(url, {
        method: 'GET',
        credentials: 'same-origin'
    })
    .then(res => {
        if (!res.ok) {
            throw new Error('导出失败: ' + res.status);
        }
        return res.blob();
    })
    .then(blob => {
        const downloadUrl = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.style.display = 'none';
        a.href = downloadUrl;
        a.download = `任务结果_${taskId}.xlsx`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(downloadUrl);
        document.body.removeChild(a);
    })
    .catch(error => {
        console.error('导出任务结果失败:', error);
        alert('导出失败: ' + error.message);
    });
}

// HTML转义
function escapeHtml(text) {
    if (!text) return '';
    return String(text)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
}

// ==================== 策略选择弹窗 ====================
function showStrategyDialog() {
    console.log('showStrategyDialog called');
    const dialog = document.getElementById('strategy-dialog');
    if (dialog) {
        dialog.style.display = 'block';
        dialog.classList.add('show');
        console.log('dialog shown');
    } else {
        console.error('strategy-dialog element not found');
        alert('弹窗元素未找到');
    }
}

function closeStrategyDialog() {
    const dialog = document.getElementById('strategy-dialog');
    if (dialog) {
        dialog.style.display = 'none';
        dialog.classList.remove('show');
    }
}

function executeStrategyRerun() {
    const strategy = document.getElementById('strategy-select').value;
    console.log('选择的策略:', strategy);
    closeStrategyDialog();
    triggerRerun(strategy);
}

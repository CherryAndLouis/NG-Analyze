// AI分析页面脚本

let currentPage = 1;
const perPage = 50;

// 页面加载时初始化
document.addEventListener('DOMContentLoaded', function() {
    loadStatistics();
    loadAnalysisResults();
});

// 加载统计信息
async function loadStatistics() {
    try {
        const response = await fetch('/api/task-management/ai-analysis/statistics');
        const data = await response.json();
        
        // 更新统计卡片
        document.getElementById('total-analyzed').textContent = data.total_analyzed;
        document.getElementById('analyzing').textContent = data.analyzing;
        document.getElementById('avg-confidence').textContent = 
            (data.avg_confidence * 100).toFixed(1) + '%';
        document.getElementById('category-count').textContent = data.category_stats.length;
        
        // 渲染类别统计
        renderCategoryStats(data.category_stats);
        
        // 更新类别筛选器
        updateCategoryFilter(data.category_stats);
        
    } catch (error) {
        console.error('加载统计信息失败:', error);
        showMessage('加载统计信息失败', 'error');
    }
}

// 渲染类别统计 - 紧凑标签样式
function renderCategoryStats(stats) {
    const container = document.getElementById('category-stats');
    
    if (stats.length === 0) {
        container.innerHTML = '<div style="color: #999;">暂无分析数据</div>';
        return;
    }
    
    // 按数量排序
    stats.sort((a, b) => b.count - a.count);
    
    container.innerHTML = stats.map(stat => `
        <div onclick="filterByCategory('${stat.category}')" style="
            background: #fff;
            padding: 8px 15px;
            border-radius: 20px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            gap: 8px;
            transition: all 0.2s;
        " onmouseover="this.style.transform='translateY(-2px)'; this.style.boxShadow='0 2px 5px rgba(0,0,0,0.15)';" 
           onmouseout="this.style.transform=''; this.style.boxShadow='0 1px 3px rgba(0,0,0,0.1)';">
            <span class="category-badge category-${stat.category}" style="font-size: 0.85em;">
                ${stat.category_name}
            </span>
            <span style="font-weight: bold; color: #333;">${stat.count}</span>
            <span style="color: #999; font-size: 0.85em;">${(stat.avg_confidence * 100).toFixed(0)}%</span>
        </div>
    `).join('');
}

// 更新类别筛选器
function updateCategoryFilter(stats) {
    const select = document.getElementById('category-filter');
    const currentValue = select.value;
    
    // 保留"全部"选项
    select.innerHTML = '<option value="">全部</option>';
    
    stats.forEach(stat => {
        const option = document.createElement('option');
        option.value = stat.category;
        option.textContent = `${stat.category_name} (${stat.count})`;
        select.appendChild(option);
    });
    
    // 恢复之前的选择
    select.value = currentValue;
}

// 按类别筛选
function filterByCategory(category) {
    document.getElementById('category-filter').value = category;
    currentPage = 1;
    loadAnalysisResults();
}

// 加载分析结果
async function loadAnalysisResults() {
    const category = document.getElementById('category-filter').value;
    const status = document.getElementById('status-filter').value;
    
    const params = new URLSearchParams({
        page: currentPage,
        per_page: perPage
    });
    
    if (category) params.append('category', category);
    if (status) params.append('status', status);
    
    try {
        const response = await fetch(`/api/task-management/ai-analysis/results?${params}`);
        const data = await response.json();
        
        renderAnalysisResults(data.items);
        renderPagination(data.page, data.pages, data.total);
        
    } catch (error) {
        console.error('加载分析结果失败:', error);
        showMessage('加载分析结果失败', 'error');
    }
}

// 渲染分析结果
function renderAnalysisResults(results) {
    const container = document.getElementById('analysis-results');
    
    if (results.length === 0) {
        container.innerHTML = '<div class="empty-state">暂无分析结果</div>';
        return;
    }
    
    container.innerHTML = `
        <table class="data-table">
            <thead>
                <tr>
                    <th>脚本名称</th>
                    <th>所属小组</th>
                    <th>失败类别</th>
                    <th>失败原因</th>
                    <th>修复建议</th>
                    <th>置信度</th>
                    <th>分析时间</th>
                    <th>状态</th>
                    <th>操作</th>
                </tr>
            </thead>
            <tbody>
                ${results.map(r => `
                    <tr onclick="viewAnalysisDetail(${r.script_id}, ${r.id})" style="cursor: pointer;">
                        <td title="${r.script_name || 'N/A'}">
                            <a href="/script/${r.script_id}" class="script-link" onclick="event.stopPropagation();">
                                ${r.script_name || 'N/A'}
                            </a>
                        </td>
                        <td>${r.team_name ? `<span class="badge" style="background-color: #6c757d;">${r.team_name}</span>` : 'N/A'}</td>
                        <td>
                            <span class="category-badge category-${r.category}">
                                ${getCategoryName(r.category)}
                            </span>
                        </td>
                        <td class="reason-cell" title="${r.reason || '-'}">${r.reason || '-'}</td>
                        <td class="suggestion-cell" title="${r.suggestion || '-'}">${r.suggestion || '-'}</td>
                        <td>
                            <div class="confidence-bar">
                                <div class="confidence-fill" style="width: ${(r.confidence * 100)}%"></div>
                                <span class="confidence-text">${(r.confidence * 100).toFixed(0)}%</span>
                            </div>
                        </td>
                        <td>${formatDateTime(r.analyzed_at)}</td>
                        <td>
                            <span class="status-badge status-${r.status}">
                                ${getStatusName(r.status)}
                            </span>
                        </td>
                        <td onclick="event.stopPropagation();">
                            <button class="btn-small" onclick="reanalyzeScript(${r.script_id}, ${r.id})" style="background: #17a2b8; margin-right: 5px;">重新分析</button>
                            <button class="btn-small" onclick="deleteAnalysisResult(${r.id})" style="background: #dc3545;">删除</button>
                        </td>
                    </tr>
                `).join('')}
            </tbody>
        </table>
    `;
}

// 渲染分页
function renderPagination(page, pages, total) {
    const container = document.getElementById('pagination');
    
    if (pages <= 1) {
        container.innerHTML = '';
        return;
    }
    
    let html = `<div class="pagination-info">共 ${total} 条记录，第 ${page}/${pages} 页</div>`;
    html += '<div class="pagination-buttons">';
    
    if (page > 1) {
        html += `<button onclick="goToPage(${page - 1})">上一页</button>`;
    }
    
    // 显示页码
    const startPage = Math.max(1, page - 2);
    const endPage = Math.min(pages, page + 2);
    
    for (let i = startPage; i <= endPage; i++) {
        const active = i === page ? 'active' : '';
        html += `<button class="${active}" onclick="goToPage(${i})">${i}</button>`;
    }
    
    if (page < pages) {
        html += `<button onclick="goToPage(${page + 1})">下一页</button>`;
    }
    
    html += '</div>';
    container.innerHTML = html;
}

// 跳转页面
function goToPage(page) {
    currentPage = page;
    loadAnalysisResults();
}

// 触发AI分析对话框
function triggerAIAnalysis() {
    document.getElementById('ai-analysis-dialog').style.display = 'block';
    // 重置为批量模式
    document.getElementById('analysis-mode').value = 'batch';
    toggleScriptSelector();
}

// 切换脚本选择器显示
function toggleScriptSelector() {
    const mode = document.getElementById('analysis-mode').value;
    const batchOptions = document.getElementById('batch-options');
    const singleOptions = document.getElementById('single-script-options');
    
    if (mode === 'single') {
        batchOptions.style.display = 'none';
        singleOptions.style.display = 'block';
        loadFailedScriptsForSelection();
    } else {
        batchOptions.style.display = 'block';
        singleOptions.style.display = 'none';
    }
}

// 加载失败脚本列表供选择
async function loadFailedScriptsForSelection() {
    const selector = document.getElementById('script-selector');
    selector.innerHTML = '<option value="">加载中...</option>';
    
    try {
        const response = await fetch('/api/scripts?version=V9&status=NG,ERROR&per_page=100');
        const data = await response.json();
        const scripts = data.items || data;
        
        if (scripts.length === 0) {
            selector.innerHTML = '<option value="">没有失败的脚本</option>';
            return;
        }
        
        selector.innerHTML = '<option value="">请选择脚本...</option>' +
            scripts.map(s => `<option value="${s.id}">${s.name}</option>`).join('');
        
    } catch (error) {
        console.error('加载脚本列表失败:', error);
        selector.innerHTML = '<option value="">加载失败</option>';
    }
}

// 关闭AI分析对话框
function closeAIAnalysisDialog() {
    document.getElementById('ai-analysis-dialog').style.display = 'none';
}

// 执行AI分析
async function executeAIAnalysis() {
    const mode = document.getElementById('analysis-mode').value;
    
    try {
        let requestBody = {
            version: 'V9'
        };
        
        // 单个脚本模式
        if (mode === 'single') {
            const scriptId = document.getElementById('script-selector').value;
            if (!scriptId) {
                showMessage('请选择要分析的脚本', 'error');
                return;
            }
            requestBody.script_id = parseInt(scriptId);
        }
        
        closeAIAnalysisDialog();
        
        // 显示分析中警告
        showAnalysisWarning();
        showMessage('正在启动AI分析...', 'info');
        
        const response = await fetch('/api/task-management/ai-analysis/trigger', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(requestBody)
        });
        
        const data = await response.json();
        
        if (data.success) {
            showMessage(data.message + ' - 请勿刷新页面', 'success');
            // 每5秒刷新一次数据，直到分析完成
            startProgressPolling();
        } else {
            hideAnalysisWarning();
            showMessage(data.error || 'AI分析启动失败', 'error');
        }
        
    } catch (error) {
        console.error('执行AI分析失败:', error);
        hideAnalysisWarning();
        showMessage('执行AI分析失败', 'error');
    }
}

// 显示分析中警告
function showAnalysisWarning() {
    let warning = document.getElementById('analysis-warning');
    if (!warning) {
        warning = document.createElement('div');
        warning.id = 'analysis-warning';
        warning.style.cssText = `
            position: fixed;
            top: 70px;
            left: 50%;
            transform: translateX(-50%);
            background: #fff3cd;
            border: 2px solid #ffc107;
            border-radius: 8px;
            padding: 15px 20px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
            z-index: 9999;
            max-width: 500px;
            animation: slideDown 0.3s ease-out;
        `;
        warning.innerHTML = `
            <div style="display: flex; align-items: center; gap: 10px;">
                <span style="font-size: 24px;">⚠️</span>
                <div>
                    <strong style="color: #856404;">AI分析进行中</strong><br>
                    <span style="color: #856404; font-size: 0.9em;">
                        请勿刷新页面或关闭浏览器，分析完成后会自动更新结果
                    </span>
                </div>
            </div>
        `;
        document.body.appendChild(warning);
    }
    warning.style.display = 'block';
}

// 隐藏分析中警告
function hideAnalysisWarning() {
    const warning = document.getElementById('analysis-warning');
    if (warning) {
        warning.style.display = 'none';
    }
}

// 开始轮询进度
let pollingInterval = null;
function startProgressPolling() {
    // 清除之前的轮询
    if (pollingInterval) {
        clearInterval(pollingInterval);
    }
    
    let pollCount = 0;
    const maxPolls = 60; // 最多轮询5分钟（60次 * 5秒）
    
    pollingInterval = setInterval(async () => {
        pollCount++;
        
        try {
            // 刷新统计数据
            await loadStatistics();
            await loadAnalysisResults();
            
            // 检查是否还有分析中的任务
            const response = await fetch('/api/task-management/ai-analysis/statistics');
            const data = await response.json();
            
            if (data.analyzing === 0 || pollCount >= maxPolls) {
                // 分析完成或超时
                clearInterval(pollingInterval);
                pollingInterval = null;
                hideAnalysisWarning();
                showMessage('AI分析已完成', 'success');
            }
        } catch (error) {
            console.error('轮询进度失败:', error);
        }
    }, 5000); // 每5秒轮询一次
}

// 刷新数据
function refreshData() {
    loadStatistics();
    loadAnalysisResults();
    showMessage('数据已刷新', 'success');
}

// 获取类别名称
function getCategoryName(category) {
    const names = {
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
    return names[category] || category;
}

// 获取状态名称
function getStatusName(status) {
    const names = {
        'pending': '待分析',
        'analyzing': '分析中',
        'completed': '已完成',
        'failed': '失败'
    };
    return names[status] || status;
}

// 格式化日期时间
function formatDateTime(dateStr) {
    if (!dateStr) return '-';
    const date = new Date(dateStr);
    return date.toLocaleString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit'
    });
}

// 删除分析结果
async function deleteAnalysisResult(analysisId) {
    if (!confirm('确定要删除这条AI分析结果吗？')) {
        return;
    }
    
    try {
        const response = await fetch(`/api/task-management/ai-analysis/results/${analysisId}`, {
            method: 'DELETE'
        });
        
        const data = await response.json();
        
        if (data.success) {
            showMessage('删除成功', 'success');
            loadAnalysisResults();
            loadStatistics();
        } else {
            showMessage(data.error || '删除失败', 'error');
        }
    } catch (error) {
        console.error('删除失败:', error);
        showMessage('删除失败', 'error');
    }
}

// 重新分析脚本
async function reanalyzeScript(scriptId, analysisId) {
    if (!confirm('确定要重新分析这个脚本吗？\n将使用最新的日志重新进行AI分析。')) {
        return;
    }
    
    try {
        showMessage('正在重新分析...', 'info');
        
        const response = await fetch('/api/task-management/ai-analysis/trigger', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                version: 'V9',
                script_id: scriptId
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            showMessage('重新分析已启动，请稍后刷新查看结果', 'success');
            // 5秒后刷新数据
            setTimeout(() => {
                loadAnalysisResults();
                loadStatistics();
            }, 5000);
        } else {
            showMessage(data.error || '重新分析失败', 'error');
        }
    } catch (error) {
        console.error('重新分析失败:', error);
        showMessage('重新分析失败', 'error');
    }
}

// 查看分析详情
function viewAnalysisDetail(scriptId, analysisId) {
    // 创建模态框（如果不存在）
    let modal = document.getElementById('analysis-detail-modal');
    if (!modal) {
        modal = document.createElement('div');
        modal.id = 'analysis-detail-modal';
        modal.className = 'modal';
        modal.innerHTML = `
            <div class="modal-content">
                <span class="close" onclick="closeAnalysisDetailModal()">&times;</span>
                <h2 id="analysis-detail-title"></h2>
                <div id="analysis-detail-body"></div>
            </div>
        `;
        document.body.appendChild(modal);
    }
    
    // 显示加载状态
    document.getElementById('analysis-detail-title').textContent = 'AI分析详情';
    document.getElementById('analysis-detail-body').innerHTML = '<p style="text-align: center; padding: 40px;">加载中...</p>';
    modal.style.display = 'block';
    
    // 获取脚本详情和分析结果
    Promise.all([
        fetch(`/api/scripts/${scriptId}`).then(res => res.json()),
        fetch(`/api/task-management/ai-analysis/results?script_id=${scriptId}`).then(res => res.json())
    ]).then(([scriptData, analysisData]) => {
        const analysis = analysisData.items ? analysisData.items.find(a => a.id === analysisId) : null;
        
        if (!analysis) {
            document.getElementById('analysis-detail-body').innerHTML = '<p style="color: #dc3545;">未找到分析结果</p>';
            return;
        }
        
        document.getElementById('analysis-detail-title').textContent = scriptData.name;
        document.getElementById('analysis-detail-body').innerHTML = `
            <div class="script-info">
                <h3>脚本信息</h3>
                <p><strong>脚本名称:</strong> ${scriptData.name}</p>
                <p><strong>当前状态:</strong> <span class="badge badge-${scriptData.status}">${scriptData.status}</span></p>
                <p><strong>脚本路径:</strong> <code>${scriptData.path || 'N/A'}</code></p>
                <p><strong>最后运行:</strong> ${scriptData.last_run ? new Date(scriptData.last_run).toLocaleString('zh-CN') : 'N/A'}</p>
                ${scriptData.error_message ? `
                    <div class="error-box" style="margin-top: 10px;">
                        <strong>错误信息:</strong>
                        <pre style="white-space: pre-wrap; word-wrap: break-word;">${scriptData.error_message}</pre>
                    </div>
                ` : ''}
            </div>
            
            <div class="script-info" style="margin-top: 20px;">
                <h3>AI分析结果</h3>
                <p><strong>失败类别:</strong> 
                    <span class="category-badge category-${analysis.category}">
                        ${getCategoryName(analysis.category)}
                    </span>
                </p>
                <p><strong>失败原因:</strong> ${analysis.reason || '-'}</p>
                <p><strong>修复建议:</strong> ${analysis.suggestion || '-'}</p>
                ${analysis.is_script_related === false ? `
                    <p style="color: #ff9800;"><strong>⚠ 注意:</strong> 此错误与脚本代码无关，可能是环境、配置或网络问题</p>
                ` : ''}
                ${analysis.error_code_location ? `
                    <div style="margin-top: 10px;">
                        <p><strong>错误代码位置:</strong></p>
                        <pre style="background: #f5f5f5; padding: 10px; border-radius: 4px; white-space: pre-wrap; word-wrap: break-word; border-left: 3px solid #dc3545;">${analysis.error_code_location}</pre>
                    </div>
                ` : ''}
                <p><strong>置信度:</strong> 
                    <div class="confidence-bar" style="display: inline-block; width: 200px; margin-left: 10px;">
                        <div class="confidence-fill" style="width: ${(analysis.confidence * 100)}%"></div>
                        <span class="confidence-text">${(analysis.confidence * 100).toFixed(0)}%</span>
                    </div>
                </p>
                <p><strong>分析时间:</strong> ${formatDateTime(analysis.analyzed_at)}</p>
                <p><strong>分析状态:</strong> 
                    <span class="status-badge status-${analysis.status}">
                        ${getStatusName(analysis.status)}
                    </span>
                </p>
            </div>
            
            <div style="margin-top: 20px; text-align: center;">
                <button class="btn" onclick="window.location.href='/script/${scriptId}'">查看脚本详情</button>
            </div>
        `;
    }).catch(error => {
        console.error('加载详情失败:', error);
        document.getElementById('analysis-detail-body').innerHTML = '<p style="color: #dc3545;">加载失败，请稍后重试</p>';
    });
}

// 关闭分析详情模态框
function closeAnalysisDetailModal() {
    const modal = document.getElementById('analysis-detail-modal');
    if (modal) {
        modal.style.display = 'none';
    }
}

// 显示消息
function showMessage(message, type = 'info') {
    // 创建消息元素
    const messageDiv = document.createElement('div');
    messageDiv.className = `message message-${type}`;
    messageDiv.textContent = message;
    messageDiv.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 15px 20px;
        background: ${type === 'success' ? '#4CAF50' : type === 'error' ? '#f44336' : '#2196F3'};
        color: white;
        border-radius: 4px;
        box-shadow: 0 2px 5px rgba(0,0,0,0.2);
        z-index: 10000;
        animation: slideIn 0.3s ease-out;
    `;
    
    document.body.appendChild(messageDiv);
    
    // 3秒后自动移除
    setTimeout(() => {
        messageDiv.style.animation = 'slideOut 0.3s ease-out';
        setTimeout(() => {
            document.body.removeChild(messageDiv);
        }, 300);
    }, 3000);
}

// 点击模态框外部关闭
window.onclick = function(event) {
    const dialog = document.getElementById('ai-analysis-dialog');
    if (event.target === dialog) {
        closeAIAnalysisDialog();
    }
    
    const detailModal = document.getElementById('analysis-detail-modal');
    if (event.target === detailModal) {
        closeAnalysisDetailModal();
    }
}


// ==================== 训练管理功能 ====================

// 打开训练管理对话框
async function openTrainingDialog() {
    document.getElementById('training-dialog').style.display = 'block';
    await loadTrainingStats();
    await loadTrainingCases();
}

// 关闭训练管理对话框
function closeTrainingDialog() {
    document.getElementById('training-dialog').style.display = 'none';
}

// 切换训练标签页
async function switchTrainingTab(tab) {
    // 更新标签按钮状态
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.getElementById(`tab-${tab}`).classList.add('active');
    
    // 显示对应内容
    document.querySelectorAll('.training-tab-content').forEach(content => {
        content.style.display = 'none';
    });
    document.getElementById(`training-tab-${tab}`).style.display = 'block';
    
    // 加载对应数据
    if (tab === 'cases') {
        await loadTrainingCases();
    } else if (tab === 'knowledge') {
        await loadKnowledgeRules();
    } else if (tab === 'feedback') {
        await loadFeedbackList();
    }
}

// 加载训练统计
async function loadTrainingStats() {
    try {
        const response = await fetch('/api/ai_training/stats');
        const data = await response.json();
        
        if (data.success) {
            document.getElementById('training-cases-count').textContent = 
                data.stats.training_cases.total;
            document.getElementById('knowledge-rules-count').textContent = 
                data.stats.knowledge_base.active;
            document.getElementById('feedback-count').textContent = 
                data.stats.feedback.total;
        }
    } catch (error) {
        console.error('加载训练统计失败:', error);
    }
}

// 加载训练案例列表
async function loadTrainingCases() {
    const container = document.getElementById('training-cases-list');
    container.innerHTML = '<div class="loading">加载中...</div>';
    
    try {
        const response = await fetch('/api/ai_training/cases?per_page=50');
        const data = await response.json();
        
        if (data.success && data.cases.length > 0) {
            container.innerHTML = data.cases.map(case_ => `
                <div style="background: #f8f9fa; padding: 15px; margin-bottom: 10px; border-radius: 6px; border-left: 4px solid #28a745;">
                    <div style="display: flex; justify-content: space-between; align-items: start; margin-bottom: 10px;">
                        <div style="flex: 1;">
                            <div style="font-weight: bold; color: #333; margin-bottom: 5px;">
                                ${case_.script_name || '未命名脚本'}
                            </div>
                            <div style="font-size: 0.9em; color: #666; margin-bottom: 5px;">
                                ${case_.error_message ? case_.error_message.substring(0, 100) + '...' : '无错误信息'}
                            </div>
                        </div>
                        <div style="display: flex; align-items: center; gap: 10px;">
                            <span class="category-badge category-${case_.correct_category}">
                                ${getCategoryName(case_.correct_category)}
                            </span>
                            <button class="btn-small" onclick="deleteTrainingCase(${case_.id})" style="background: #dc3545; padding: 4px 8px;" title="删除">
                                🗑️
                            </button>
                        </div>
                    </div>
                    ${case_.natural_language_description ? `
                        <div style="background: #fff; padding: 10px; border-radius: 4px; margin-bottom: 10px; border-left: 3px solid #17a2b8;">
                            <strong>💬 原始描述:</strong><br>
                            <span style="color: #555; font-size: 0.9em;">${case_.natural_language_description}</span>
                        </div>
                    ` : ''}
                    <div style="font-size: 0.9em; color: #555; margin-bottom: 5px;">
                        <strong>原因:</strong> ${case_.correct_reason}
                    </div>
                    ${case_.correct_suggestion ? `
                        <div style="font-size: 0.9em; color: #555; margin-bottom: 5px;">
                            <strong>建议:</strong> ${case_.correct_suggestion}
                        </div>
                    ` : ''}
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 10px; padding-top: 10px; border-top: 1px solid #dee2e6;">
                        <div style="font-size: 0.85em; color: #999;">
                            标注人: ${case_.annotator || '未知'} | 
                            来源: ${case_.source || 'manual'} | 
                            使用次数: ${case_.used_count || 0}
                        </div>
                        <div style="font-size: 0.85em; color: #999;">
                            ${case_.created_at ? new Date(case_.created_at).toLocaleString('zh-CN') : ''}
                        </div>
                    </div>
                </div>
            `).join('');
        } else {
            container.innerHTML = '<div style="text-align: center; color: #999; padding: 40px;">暂无训练案例</div>';
        }
    } catch (error) {
        console.error('加载训练案例失败:', error);
        container.innerHTML = '<div style="text-align: center; color: #dc3545; padding: 40px;">加载失败</div>';
    }
}

// 加载知识库规则列表
async function loadKnowledgeRules() {
    const container = document.getElementById('knowledge-rules-list');
    container.innerHTML = '<div class="loading">加载中...</div>';
    
    try {
        const response = await fetch('/api/ai_training/knowledge');
        const data = await response.json();
        
        if (data.success && data.knowledge.length > 0) {
            container.innerHTML = data.knowledge.map(rule => {
                // 根据规则类型显示不同的图标和说明
                let typeIcon = '🔤';
                let typeText = '关键词';
                if (rule.rule_type === 'semantic') {
                    typeIcon = '🧠';
                    typeText = '语义匹配';
                } else if (rule.rule_type === 'pattern') {
                    typeIcon = '🔍';
                    typeText = '正则表达式';
                }
                
                return `
                <div style="background: #f8f9fa; padding: 15px; margin-bottom: 10px; border-radius: 6px; border-left: 4px solid ${rule.is_active ? '#17a2b8' : '#6c757d'};">
                    <div style="display: flex; justify-content: space-between; align-items: start; margin-bottom: 10px;">
                        <div style="flex: 1;">
                            <div style="font-weight: bold; color: #333; margin-bottom: 5px;">
                                ${typeIcon} ${rule.rule_name}
                                ${!rule.is_active ? '<span style="color: #999; font-size: 0.85em;">(已禁用)</span>' : ''}
                            </div>
                            <div style="font-size: 0.9em; color: #666;">
                                类型: ${typeText} | 优先级: ${rule.priority}
                            </div>
                        </div>
                        <div style="display: flex; align-items: center; gap: 5px;">
                            <span class="category-badge category-${rule.category}">
                                ${getCategoryName(rule.category)}
                            </span>
                            <button class="btn-small" onclick="toggleKnowledgeRule(${rule.id}, ${rule.is_active})" style="background: ${rule.is_active ? '#ffc107' : '#28a745'}; padding: 4px 8px;" title="${rule.is_active ? '禁用' : '启用'}">
                                ${rule.is_active ? '⏸️' : '▶️'}
                            </button>
                            <button class="btn-small" onclick="deleteKnowledgeRule(${rule.id})" style="background: #dc3545; padding: 4px 8px;" title="删除">
                                🗑️
                            </button>
                        </div>
                    </div>
                    ${rule.rule_type === 'semantic' ? `
                        <div style="font-size: 0.9em; color: #555; margin-bottom: 5px; background: #fff; padding: 10px; border-radius: 4px; border-left: 3px solid #17a2b8;">
                            <strong>📝 规则描述:</strong><br>
                            ${rule.pattern || '无'}
                        </div>
                    ` : `
                        <div style="font-size: 0.9em; color: #555; margin-bottom: 5px;">
                            <strong>匹配模式:</strong> <code style="background: #fff; padding: 2px 6px; border-radius: 3px;">${rule.pattern || '无'}</code>
                        </div>
                    `}
                    ${rule.description ? `
                        <div style="font-size: 0.9em; color: #555; margin-bottom: 5px;">
                            <strong>说明:</strong> ${rule.description}
                        </div>
                    ` : ''}
                    ${rule.example_input ? `
                        <div style="font-size: 0.85em; color: #666; margin-top: 8px; padding: 8px; background: #fff; border-radius: 4px;">
                            <strong>示例输入:</strong> ${rule.example_input.substring(0, 150)}${rule.example_input.length > 150 ? '...' : ''}
                        </div>
                    ` : ''}
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 10px; padding-top: 10px; border-top: 1px solid #dee2e6;">
                        <div style="font-size: 0.85em; color: #999;">
                            匹配次数: ${rule.match_count || 0} | 
                            成功次数: ${rule.success_count || 0} | 
                            准确率: ${rule.accuracy ? (rule.accuracy * 100).toFixed(1) + '%' : 'N/A'}
                        </div>
                        <div style="font-size: 0.85em; color: #999;">
                            置信度: ${(rule.confidence * 100).toFixed(0)}%
                        </div>
                    </div>
                </div>
            `}).join('');
        } else {
            container.innerHTML = '<div style="text-align: center; color: #999; padding: 40px;">暂无知识库规则</div>';
        }
    } catch (error) {
        console.error('加载知识库规则失败:', error);
        container.innerHTML = '<div style="text-align: center; color: #dc3545; padding: 40px;">加载失败</div>';
    }
}

// 加载反馈列表
async function loadFeedbackList() {
    const container = document.getElementById('feedback-list');
    container.innerHTML = '<div class="loading">加载中...</div>';
    
    try {
        const response = await fetch('/api/ai_training/feedback?per_page=50');
        const data = await response.json();
        
        if (data.success && data.feedbacks.length > 0) {
            container.innerHTML = data.feedbacks.map(fb => `
                <div style="background: #f8f9fa; padding: 15px; margin-bottom: 10px; border-radius: 6px; border-left: 4px solid ${
                    fb.feedback_type === 'correct' ? '#28a745' : 
                    fb.feedback_type === 'incorrect' ? '#dc3545' : '#ffc107'
                };">
                    <div style="display: flex; justify-content: space-between; align-items: start; margin-bottom: 10px;">
                        <div style="flex: 1;">
                            <div style="font-weight: bold; color: #333; margin-bottom: 5px;">
                                反馈类型: ${
                                    fb.feedback_type === 'correct' ? '✓ 正确' : 
                                    fb.feedback_type === 'incorrect' ? '✗ 错误' : '⚠ 部分正确'
                                }
                            </div>
                            <div style="font-size: 0.9em; color: #666;">
                                原始分类: <span class="category-badge category-${fb.original_category}">${getCategoryName(fb.original_category)}</span>
                                ${fb.corrected_category ? `→ 纠正为: <span class="category-badge category-${fb.corrected_category}">${getCategoryName(fb.corrected_category)}</span>` : ''}
                            </div>
                        </div>
                        <button class="btn-small" onclick="deleteFeedback(${fb.id})" style="background: #dc3545; padding: 4px 8px;" title="删除">
                            🗑️
                        </button>
                    </div>
                    ${fb.corrected_reason ? `
                        <div style="font-size: 0.9em; color: #555; margin-bottom: 5px;">
                            <strong>纠正原因:</strong> ${fb.corrected_reason}
                        </div>
                    ` : ''}
                    ${fb.feedback_comment ? `
                        <div style="font-size: 0.9em; color: #555; margin-bottom: 5px;">
                            <strong>反馈说明:</strong> ${fb.feedback_comment}
                        </div>
                    ` : ''}
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 10px; padding-top: 10px; border-top: 1px solid #dee2e6;">
                        <div style="font-size: 0.85em; color: #999;">
                            反馈人: ${fb.user_name || '匿名'} | 
                            状态: ${fb.status === 'pending' ? '待处理' : fb.status === 'reviewed' ? '已审核' : '已应用'}
                        </div>
                        <div style="font-size: 0.85em; color: #999;">
                            ${fb.created_at ? new Date(fb.created_at).toLocaleString('zh-CN') : ''}
                        </div>
                    </div>
                </div>
            `).join('');
        } else {
            container.innerHTML = '<div style="text-align: center; color: #999; padding: 40px;">暂无反馈记录</div>';
        }
    } catch (error) {
        console.error('加载反馈列表失败:', error);
        container.innerHTML = '<div style="text-align: center; color: #dc3545; padding: 40px;">加载失败</div>';
    }
}

// 打开添加训练案例对话框
function openAddCaseDialog() {
    document.getElementById('add-case-dialog').style.display = 'block';
    // 重置表单
    document.getElementById('add-case-form').reset();
    document.getElementById('case-custom-category').style.display = 'none';
}

// 关闭添加训练案例对话框
function closeAddCaseDialog() {
    document.getElementById('add-case-dialog').style.display = 'none';
    document.getElementById('add-case-form').reset();
    document.getElementById('case-custom-category').style.display = 'none';
}

// 切换自定义类别输入框
function toggleCustomCategory() {
    const select = document.getElementById('case-category');
    const customInput = document.getElementById('case-custom-category');
    
    if (select.value === 'custom') {
        customInput.style.display = 'block';
        customInput.required = true;
    } else {
        customInput.style.display = 'none';
        customInput.required = false;
        customInput.value = '';
    }
}

// 切换案例结构化字段
function toggleCaseStructuredFields() {
    const checkbox = document.getElementById('case-use-structured');
    const structuredFields = document.getElementById('case-structured-fields');
    const descriptionField = document.getElementById('case-description');
    const reasonField = document.getElementById('case-reason');
    const suggestionField = document.getElementById('case-suggestion');
    
    if (checkbox.checked) {
        structuredFields.style.display = 'block';
        descriptionField.required = false;
        reasonField.required = true;
    } else {
        structuredFields.style.display = 'none';
        descriptionField.required = true;
        reasonField.required = false;
        suggestionField.required = false;
    }
}

// 从AI分析结果添加训练案例
async function addAsTrainingCase(analysisId, scriptId) {
    try {
        // 获取分析结果详情
        const response = await fetch(`/api/task-management/ai-analysis/results?script_id=${scriptId}`);
        const data = await response.json();
        
        // 找到对应的分析结果
        const analysis = data.items.find(item => item.id === analysisId);
        
        if (!analysis) {
            showMessage('未找到分析结果', 'error');
            return;
        }
        
        // 打开对话框并填充数据
        document.getElementById('add-case-dialog').style.display = 'block';
        document.getElementById('case-script-name').value = analysis.script_name || '';
        document.getElementById('case-error-message').value = analysis.error_message || '';
        document.getElementById('case-category').value = analysis.category || '';
        
        // 使用结构化字段模式
        document.getElementById('case-use-structured').checked = true;
        toggleCaseStructuredFields();
        
        document.getElementById('case-reason').value = analysis.reason || '';
        document.getElementById('case-suggestion').value = analysis.suggestion || '';
        
        // 存储分析ID和脚本ID，用于提交时关联
        document.getElementById('add-case-form').dataset.analysisId = analysisId;
        document.getElementById('add-case-form').dataset.scriptId = scriptId;
        
    } catch (error) {
        console.error('获取分析结果失败:', error);
        showMessage('获取分析结果失败', 'error');
    }
}

// 提交训练案例
async function submitTrainingCase(event) {
    event.preventDefault();
    
    const form = document.getElementById('add-case-form');
    const categorySelect = document.getElementById('case-category');
    const customCategory = document.getElementById('case-custom-category');
    const useStructured = document.getElementById('case-use-structured').checked;
    
    // 确定最终的类别
    let finalCategory = categorySelect.value;
    if (finalCategory === 'custom') {
        finalCategory = customCategory.value.trim();
        if (!finalCategory) {
            showMessage('请输入自定义类别', 'error');
            return;
        }
        // 验证自定义类别格式（只允许字母、数字和下划线）
        if (!/^[a-z0-9_]+$/.test(finalCategory)) {
            showMessage('自定义类别只能包含小写字母、数字和下划线', 'error');
            return;
        }
    }
    
    let caseReason, caseSuggestion, naturalLanguageDescription = null;
    
    if (useStructured) {
        // 使用结构化字段
        caseReason = document.getElementById('case-reason').value.trim();
        caseSuggestion = document.getElementById('case-suggestion').value.trim();
        
        if (!caseReason) {
            showMessage('请填写失败原因', 'error');
            return;
        }
    } else {
        // 使用自然语言描述，让AI解析
        naturalLanguageDescription = document.getElementById('case-description').value.trim();
        
        if (!naturalLanguageDescription) {
            showMessage('请填写案例描述', 'error');
            return;
        }
        
        // 使用AI解析自然语言描述
        showMessage('正在解析案例描述...', 'info');
        
        try {
            const parseResult = await parseNaturalLanguageCase(naturalLanguageDescription, finalCategory);
            if (parseResult.success) {
                caseReason = parseResult.reason;
                caseSuggestion = parseResult.suggestion;
            } else {
                showMessage('解析案例描述失败，请使用结构化字段', 'error');
                return;
            }
        } catch (error) {
            console.error('解析案例描述失败:', error);
            showMessage('解析案例描述失败，请使用结构化字段', 'error');
            return;
        }
    }
    
    const data = {
        script_name: document.getElementById('case-script-name').value,
        error_message: document.getElementById('case-error-message').value,
        natural_language_description: naturalLanguageDescription,  // 保存自然语言描述
        correct_category: finalCategory,
        correct_reason: caseReason,
        correct_suggestion: caseSuggestion,
        annotator: 'web_user',
        source: 'manual',
        confidence: 1.0
    };
    
    // 如果是从分析结果添加的，关联script_id和analysis_id
    if (form.dataset.scriptId) {
        data.script_id = parseInt(form.dataset.scriptId);
    }
    
    try {
        const response = await fetch('/api/ai_training/cases', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (result.success) {
            showMessage('训练案例添加成功！', 'success');
            closeAddCaseDialog();
            
            // 如果是从分析结果添加的，可以提交反馈
            if (form.dataset.analysisId) {
                await submitFeedbackForAnalysis(
                    parseInt(form.dataset.analysisId),
                    'correct',
                    finalCategory,
                    data.correct_reason,
                    data.correct_suggestion
                );
            }
            
            // 清除dataset
            delete form.dataset.analysisId;
            delete form.dataset.scriptId;
            
            await loadTrainingStats();
            if (document.getElementById('training-dialog').style.display === 'block') {
                await loadTrainingCases();
            }
        } else {
            showMessage('添加失败: ' + result.error, 'error');
        }
    } catch (error) {
        console.error('提交训练案例失败:', error);
        showMessage('提交失败', 'error');
    }
}

// 使用AI解析自然语言案例描述
async function parseNaturalLanguageCase(description, category) {
    try {
        const response = await fetch('/api/ai_training/parse_case_description', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                description: description,
                category: category
            })
        });
        
        const result = await response.json();
        return result;
        
    } catch (error) {
        console.error('解析案例描述失败:', error);
        return { success: false, error: error.message };
    }
}

// 提交反馈（内部使用）
async function submitFeedbackForAnalysis(analysisId, feedbackType, correctedCategory, correctedReason, correctedSuggestion) {
    try {
        const feedbackData = {
            analysis_id: analysisId,
            feedback_type: feedbackType,
            corrected_category: correctedCategory,
            corrected_reason: correctedReason,
            corrected_suggestion: correctedSuggestion,
            user_name: 'web_user',
            feedback_comment: '从训练案例添加'
        };
        
        await fetch('/api/ai_training/feedback', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(feedbackData)
        });
    } catch (error) {
        console.error('提交反馈失败:', error);
    }
}

// 打开添加知识库规则对话框
function openAddRuleDialog() {
    document.getElementById('add-rule-dialog').style.display = 'block';
    // 重置表单
    document.getElementById('add-rule-form').reset();
    document.getElementById('rule-custom-category').style.display = 'none';
    // 初始化规则类型字段
    toggleRuleTypeFields();
}

// 关闭添加知识库规则对话框
function closeAddRuleDialog() {
    document.getElementById('add-rule-dialog').style.display = 'none';
    document.getElementById('add-rule-form').reset();
    document.getElementById('rule-custom-category').style.display = 'none';
}

// 切换规则自定义类别输入框
function toggleRuleCustomCategory() {
    const select = document.getElementById('rule-category');
    const customInput = document.getElementById('rule-custom-category');
    
    if (select.value === 'custom') {
        customInput.style.display = 'block';
        customInput.required = true;
    } else {
        customInput.style.display = 'none';
        customInput.required = false;
        customInput.value = '';
    }
}

// 切换规则类型字段
function toggleRuleTypeFields() {
    const ruleType = document.getElementById('rule-type').value;
    const patternLabel = document.getElementById('pattern-label');
    const patternInput = document.getElementById('rule-pattern');
    const patternHint = document.getElementById('pattern-hint');
    const ruleTypeHint = document.getElementById('rule-type-hint');
    
    if (ruleType === 'semantic') {
        patternLabel.textContent = '规则描述:';
        patternInput.placeholder = '用自然语言描述这个规则，例如：当错误信息中提到连接超时、网络不可达或socket错误时，说明是网络连接问题';
        patternInput.rows = 3;
        patternHint.textContent = '用自然语言描述什么情况下应该匹配这个规则';
        ruleTypeHint.textContent = '使用自然语言描述规则，AI会自动理解并匹配';
    } else if (ruleType === 'keyword') {
        patternLabel.textContent = '关键词列表:';
        patternInput.placeholder = '用逗号分隔多个关键词，如: timeout,超时,timed out';
        patternInput.rows = 2;
        patternHint.textContent = '用逗号分隔多个关键词，匹配任意一个即可';
        ruleTypeHint.textContent = '快速匹配，适合明确的关键词';
    } else if (ruleType === 'pattern') {
        patternLabel.textContent = '正则表达式:';
        patternInput.placeholder = '输入正则表达式，如: (timeout|timed out|超时)';
        patternInput.rows = 2;
        patternHint.textContent = '使用正则表达式进行精确匹配';
        ruleTypeHint.textContent = '高级匹配，需要了解正则表达式语法';
    }
}

// 提交知识库规则
async function submitKnowledgeRule(event) {
    event.preventDefault();
    
    const categorySelect = document.getElementById('rule-category');
    const customCategory = document.getElementById('rule-custom-category');
    
    // 确定最终的类别
    let finalCategory = categorySelect.value;
    if (finalCategory === 'custom') {
        finalCategory = customCategory.value.trim();
        if (!finalCategory) {
            showMessage('请输入自定义类别', 'error');
            return;
        }
        // 验证自定义类别格式
        if (!/^[a-z0-9_]+$/.test(finalCategory)) {
            showMessage('自定义类别只能包含小写字母、数字和下划线', 'error');
            return;
        }
    }
    
    const data = {
        rule_name: document.getElementById('rule-name').value,
        rule_type: document.getElementById('rule-type').value,
        category: finalCategory,
        pattern: document.getElementById('rule-pattern').value,
        description: document.getElementById('rule-description').value,
        example_input: document.getElementById('rule-example-input').value,
        priority: parseInt(document.getElementById('rule-priority').value),
        confidence: 0.9,
        source: 'manual',
        is_active: true
    };
    
    try {
        const response = await fetch('/api/ai_training/knowledge', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (result.success) {
            showMessage('知识库规则添加成功！', 'success');
            closeAddRuleDialog();
            await loadTrainingStats();
            if (document.getElementById('training-dialog').style.display === 'block') {
                await loadKnowledgeRules();
            }
        } else {
            showMessage('添加失败: ' + result.error, 'error');
        }
    } catch (error) {
        console.error('提交知识库规则失败:', error);
        showMessage('提交失败', 'error');
    }
}

// 获取类别中文名称
function getCategoryName(category) {
    const names = {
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
    return names[category] || category;
}

// 删除训练案例
async function deleteTrainingCase(caseId) {
    if (!confirm('确定要删除这个训练案例吗？\n删除后将无法恢复，且不再用于AI训练。')) {
        return;
    }
    
    try {
        const response = await fetch(`/api/ai_training/cases/${caseId}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (result.success) {
            showMessage('训练案例删除成功', 'success');
            await loadTrainingStats();
            await loadTrainingCases();
        } else {
            showMessage('删除失败: ' + result.error, 'error');
        }
    } catch (error) {
        console.error('删除训练案例失败:', error);
        showMessage('删除失败', 'error');
    }
}

// 删除知识库规则
async function deleteKnowledgeRule(ruleId) {
    if (!confirm('确定要删除这个知识库规则吗？\n删除后将无法恢复，且不再用于AI匹配。')) {
        return;
    }
    
    try {
        const response = await fetch(`/api/ai_training/knowledge/${ruleId}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (result.success) {
            showMessage('知识库规则删除成功', 'success');
            await loadTrainingStats();
            await loadKnowledgeRules();
        } else {
            showMessage('删除失败: ' + result.error, 'error');
        }
    } catch (error) {
        console.error('删除知识库规则失败:', error);
        showMessage('删除失败', 'error');
    }
}

// 启用/禁用知识库规则
async function toggleKnowledgeRule(ruleId, isActive) {
    const action = isActive ? '禁用' : '启用';
    
    if (!confirm(`确定要${action}这个知识库规则吗？`)) {
        return;
    }
    
    try {
        const response = await fetch(`/api/ai_training/knowledge/${ruleId}/toggle`, {
            method: 'POST'
        });
        
        const result = await response.json();
        
        if (result.success) {
            showMessage(`知识库规则已${action}`, 'success');
            await loadKnowledgeRules();
        } else {
            showMessage(`${action}失败: ` + result.error, 'error');
        }
    } catch (error) {
        console.error(`${action}知识库规则失败:`, error);
        showMessage(`${action}失败`, 'error');
    }
}

// 删除反馈记录
async function deleteFeedback(feedbackId) {
    if (!confirm('确定要删除这条反馈记录吗？\n删除后将无法恢复。')) {
        return;
    }
    
    try {
        const response = await fetch(`/api/ai_training/feedback/${feedbackId}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (result.success) {
            showMessage('反馈记录删除成功', 'success');
            await loadTrainingStats();
            await loadFeedbackList();
        } else {
            showMessage('删除失败: ' + result.error, 'error');
        }
    } catch (error) {
        console.error('删除反馈记录失败:', error);
        showMessage('删除失败', 'error');
    }
}

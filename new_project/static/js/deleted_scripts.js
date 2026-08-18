/**
 * 已删除脚本管理页面JS
 */

// 当前页码和每页数量
let currentPage = 1;
let perPage = 30;
let totalItems = 0;

// 页面加载完成后执行
document.addEventListener('DOMContentLoaded', function() {
    loadStats();
    loadTeams();
    loadDeletedScripts();
});

// 加载统计数据
function loadStats() {
    const version = document.getElementById('version-select').value;
    
    fetch(`/api/deleted-scripts/stats?version=${version}`)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                document.getElementById('total-deleted').textContent = data.total_deleted || 0;
                document.getElementById('with-executions').textContent = data.with_executions || 0;
                document.getElementById('with-ng-analysis').textContent = data.with_ng_analysis || 0;
                document.getElementById('with-ng-fixed').textContent = data.with_ng_fixed || 0;
            }
        })
        .catch(error => console.error('加载统计失败:', error));
}

// 加载小组列表
function loadTeams() {
    const version = document.getElementById('version-select').value;
    
    fetch(`/api/deleted-scripts/teams?version=${version}`)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                const select = document.getElementById('team-filter');
                select.innerHTML = '<option value="">全部</option>';
                data.teams.forEach(t => {
                    const option = document.createElement('option');
                    option.value = t.team;
                    option.textContent = `${t.team} (${t.count})`;
                    select.appendChild(option);
                });
            }
        })
        .catch(error => console.error('加载小组失败:', error));
}

// 加载已删除脚本列表
function loadDeletedScripts() {
    const version = document.getElementById('version-select').value;
    const team = document.getElementById('team-filter').value;
    const search = document.getElementById('search-input').value;
    
    const params = new URLSearchParams({
        version: version,
        page: currentPage,
        per_page: perPage
    });
    
    if (team) params.append('team', team);
    if (search) params.append('search', search);
    
    fetch(`/api/deleted-scripts/list?${params.toString()}`)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                totalItems = data.total;
                renderScriptsTable(data.scripts);
                renderPagination();
            }
        })
        .catch(error => {
            console.error('加载脚本列表失败:', error);
            document.getElementById('scripts-table').innerHTML = 
                '<tr><td colspan="8" style="text-align: center; color: #dc3545;">加载失败</td></tr>';
        });
}

// 渲染脚本表格
function renderScriptsTable(scripts) {
    const tbody = document.getElementById('scripts-table');
    
    if (!scripts || scripts.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" style="text-align: center; color: #666;">暂无数据</td></tr>';
        return;
    }
    
    tbody.innerHTML = scripts.map((s, index) => `
        <tr>
            <td>${(currentPage - 1) * perPage + index + 1}</td>
            <td style="color: #dc3545;">
                <span style="margin-right: 5px;">🗑️</span>
                ${escapeHtml(s.script_name)}
            </td>
            <td>${escapeHtml(s.team_name)}</td>
            <td style="color: #999; font-size: 0.85em;">${escapeHtml(s.script_path || 'N/A')}</td>
            <td>${s.status}</td>
            <td>${s.last_run}</td>
            <td>${s.deleted_at}</td>
            <td>
                <button class="btn-small" onclick="showDetail(${s.id})" title="查看详情">查看</button>
                <button class="btn-small" onclick="restoreScript(${s.id})" style="background: #28a745;" title="恢复脚本">恢复</button>
            </td>
        </tr>
    `).join('');
}

// 渲染分页
function renderPagination() {
    const totalPages = Math.ceil(totalItems / perPage);
    const pagination = document.getElementById('pagination');
    
    if (totalPages <= 1) {
        pagination.style.display = 'none';
        return;
    }
    
    pagination.style.display = 'flex';
    document.getElementById('page-info').textContent = `第 ${currentPage} 页，共 ${totalPages} 页（总计 ${totalItems} 条）`;
    
    document.getElementById('prev-btn').disabled = currentPage <= 1;
    document.getElementById('next-btn').disabled = currentPage >= totalPages;
}

// 上一页
function prevPage() {
    if (currentPage > 1) {
        currentPage--;
        loadDeletedScripts();
    }
}

// 下一页
function nextPage() {
    const totalPages = Math.ceil(totalItems / perPage);
    if (currentPage < totalPages) {
        currentPage++;
        loadDeletedScripts();
    }
}

// 重置筛选条件
function resetFilters() {
    document.getElementById('team-filter').value = '';
    document.getElementById('search-input').value = '';
    currentPage = 1;
    loadDeletedScripts();
}

// 显示脚本详情
function showDetail(scriptId) {
    fetch(`/api/deleted-scripts/detail/${scriptId}`)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                const script = data.script;
                document.getElementById('detail-title').textContent = script.script_name;
                
                let html = `
                    <div style="margin-bottom: 20px;">
                        <h3 style="margin-bottom: 10px;">基本信息</h3>
                        <table class="detail-table">
                            <tr><td>脚本路径:</td><td>${escapeHtml(script.script_path || 'N/A')}</td></tr>
                            <tr><td>小组:</td><td>${escapeHtml(script.team_name || 'N/A')}</td></tr>
                            <tr><td>版本:</td><td>${script.version}</td></tr>
                            <tr><td>最后状态:</td><td>${script.status || '未执行'}</td></tr>
                            <tr><td>最后执行:</td><td>${script.last_run || '从未执行'}</td></tr>
                            <tr><td>删除时间:</td><td style="color: #dc3545;">${script.deleted_at || 'N/A'}</td></tr>
                        </table>
                    </div>
                `;
                
                // 执行历史
                if (data.executions && data.executions.length > 0) {
                    html += `
                        <div style="margin-bottom: 20px;">
                            <h3 style="margin-bottom: 10px;">执行历史（最近10次）</h3>
                            <table class="detail-table">
                                <tr><th>状态</th><th>执行时间</th><th>耗时</th></tr>
                                ${data.executions.map(e => `
                                    <tr>
                                        <td>${e.status}</td>
                                        <td>${e.executed_at || 'N/A'}</td>
                                        <td>${e.execution_time ? e.execution_time.toFixed(2) + 's' : 'N/A'}</td>
                                    </tr>
                                `).join('')}
                            </table>
                        </div>
                    `;
                }
                
                // NG分析记录
                if (data.ng_analysis && data.ng_analysis.assignee) {
                    html += `
                        <div style="margin-bottom: 20px;">
                            <h3 style="margin-bottom: 10px;">NG分析记录</h3>
                            <table class="detail-table">
                                <tr><td>修改人:</td><td>${escapeHtml(data.ng_analysis.assignee)}</td></tr>
                                <tr><td>分析结果:</td><td>${escapeHtml(data.ng_analysis.analysis_result || 'N/A')}</td></tr>
                                <tr><td>分析时间:</td><td>${data.ng_analysis.created_at || 'N/A'}</td></tr>
                            </table>
                        </div>
                    `;
                }
                
                // 修复记录
                if (data.ng_fixed && data.ng_fixed.fixer) {
                    html += `
                        <div style="margin-bottom: 20px;">
                            <h3 style="margin-bottom: 10px;">修复记录</h3>
                            <table class="detail-table">
                                <tr><td>修复人:</td><td>${escapeHtml(data.ng_fixed.fixer)}</td></tr>
                                <tr><td>修复类型:</td><td>${escapeHtml(data.ng_fixed.fix_type || 'N/A')}</td></tr>
                                <tr><td>修复时间:</td><td>${data.ng_fixed.fixed_at || 'N/A'}</td></tr>
                            </table>
                        </div>
                    `;
                }
                
                // 重跑记录
                html += `
                    <div>
                        <h3 style="margin-bottom: 10px;">重跑任务</h3>
                        <p>关联重跑任务数: <strong>${data.rerun_count}</strong></p>
                    </div>
                `;
                
                document.getElementById('detail-body').innerHTML = html;
                document.getElementById('detail-modal').style.display = 'block';
            }
        })
        .catch(error => {
            console.error('加载详情失败:', error);
            alert('加载详情失败');
        });
}

// 关闭详情弹窗
function closeDetailModal() {
    document.getElementById('detail-modal').style.display = 'none';
}

// 恢复脚本
function restoreScript(scriptId) {
    if (!confirm('确定要恢复这个脚本吗？恢复后脚本将重新显示在看板中。')) {
        return;
    }
    
    fetch(`/api/deleted-scripts/restore/${scriptId}`, {
        method: 'POST'
    })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                alert(data.message);
                loadStats();
                loadTeams();
                loadDeletedScripts();
            } else {
                alert('恢复失败: ' + data.error);
            }
        })
        .catch(error => {
            console.error('恢复失败:', error);
            alert('恢复失败');
        });
}

// 导出已删除脚本报告
function exportDeletedScripts() {
    const version = document.getElementById('version-select').value;
    const team = document.getElementById('team-filter').value;
    const search = document.getElementById('search-input').value;
    
    let url = `/api/deleted-scripts/export?version=${version}`;
    if (team) url += `&team=${encodeURIComponent(team)}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;
    
    window.open(url, '_blank');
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
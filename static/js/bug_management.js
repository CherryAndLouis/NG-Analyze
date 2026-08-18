// BUG管理页面JS

let currentPage = 1;
let currentBugId = null;

// 页面加载时初始化
document.addEventListener('DOMContentLoaded', function() {
    loadStatistics();
    loadFilterOptions();
    loadBugList();
});

// 刷新BUG状态（根据脚本状态更新）
function refreshBugStatus() {
    authFetch('/api/bug/refresh-status', {method: 'POST'})
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                alert('刷新完成！更新了 ' + data.updated + ' 条BUG状态');
                loadStatistics();
                loadBugList();
            } else {
                alert('刷新失败：' + data.message);
            }
        })
        .catch(err => {
            console.error('刷新BUG状态失败:', err);
            alert('刷新失败');
        });
}

// 加载统计数据
function loadStatistics() {
    authFetch('/api/bug/statistics')
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                document.getElementById('total-bugs').textContent = data.total_bugs;
                document.getElementById('bug-ng-scripts').textContent = data.bug_ng_scripts || 0;
                document.getElementById('open-bugs').textContent = data.open_bugs;
                document.getElementById('in-progress-bugs').textContent = data.in_progress_bugs;
                document.getElementById('resolved-bugs').textContent = data.resolved_bugs;
                document.getElementById('month-new').textContent = data.month_new;
            }
        })
        .catch(err => console.error('加载统计失败:', err));
}

// 加载过滤选项
function loadFilterOptions() {
    authFetch('/api/bug/filter-options')
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                // 填充小组下拉框
                const teamSelect = document.getElementById('team-filter');
                data.teams.forEach(team => {
                    const option = document.createElement('option');
                    option.value = team;
                    option.textContent = team;
                    teamSelect.appendChild(option);
                });
            }
        })
        .catch(err => console.error('加载过滤选项失败:', err));
}

// 加载BUG列表
function loadBugList(page = 1) {
    currentPage = page;
    
    const status = document.getElementById('status-filter').value;
    const team = document.getElementById('team-filter').value;
    const severity = document.getElementById('severity-filter').value;
    const search = document.getElementById('search-input').value;
    
    let url = `/api/bug/list?page=${page}&per_page=30`;
    if (status) url += `&status=${status}`;
    if (team) url += `&team=${encodeURIComponent(team)}`;
    if (severity) url += `&severity=${severity}`;
    if (search) url += `&search=${encodeURIComponent(search)}`;
    
    authFetch(url)
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                renderBugList(data.items);
                renderPagination(data.pages, data.page);
            }
        })
        .catch(err => console.error('加载列表失败:', err));
}

// 渲染BUG列表
function renderBugList(bugs) {
    const tbody = document.getElementById('bug-tbody');
    
    if (bugs.length === 0) {
        tbody.innerHTML = '<tr><td colspan="9" style="text-align: center; color: #999; padding: 20px;">暂无BUG记录</td></tr>';
        return;
    }
    
    const statusLabels = {
        'open': '待处理',
        'in_progress': '处理中',
        'resolved': '已解决',
        'closed': '已关闭'
    };
    
    const scriptStatusLabels = {
        'OK': 'OK',
        'NG': 'NG',
        'ERROR': 'ERROR',
        'NOT TEST': '未测试',
        'NOT SUPPORT': '不支持'
    };
    
    const scriptStatusColors = {
        'OK': '#28a745',
        'NG': '#dc3545',
        'ERROR': '#dc3545',
        'NOT TEST': '#6c757d',
        'NOT SUPPORT': '#6c757d'
    };
    
    const severityLabels = {
        'critical': '严重',
        'major': '主要',
        'minor': '次要'
    };
    
    const sourceLabels = {
        'ng_fixed': 'NG修复',
        'ng_analysis': 'NG分析',
        'manual_import': '手动添加',
        'excel_import': 'Excel导入'
    };
    
    tbody.innerHTML = bugs.map(bug => `
        <tr>
            <td style="padding: 10px; border-bottom: 1px solid #eee;">
                <a href="#" onclick="openDetail(${bug.id})" style="color: #007bff;">${bug.bug_ticket}</a>
            </td>
            <td style="padding: 10px; border-bottom: 1px solid #eee;">
                ${bug.script_name ? `<a href="/script/${bug.script_id}" target="_blank">${bug.script_name}</a>` : '-'}
            </td>
            <td style="padding: 10px; border-bottom: 1px solid #eee;">
                <span style="color: ${scriptStatusColors[bug.script_status] || '#666'}; font-weight: bold;">${scriptStatusLabels[bug.script_status] || bug.script_status || '-'}</span>
            </td>
            <td style="padding: 10px; border-bottom: 1px solid #eee;">
                <span class="status-badge status-${bug.status}">${statusLabels[bug.status] || bug.status}</span>
            </td>
            <td style="padding: 10px; border-bottom: 1px solid #eee;">${formatDate(bug.discovered_at)}</td>
            <td style="padding: 10px; border-bottom: 1px solid #eee;">${severityLabels[bug.severity] || bug.severity || '-'}</td>
            <td style="padding: 10px; border-bottom: 1px solid #eee;">${bug.team_name || '-'}</td>
            <td style="padding: 10px; border-bottom: 1px solid #eee;">${sourceLabels[bug.discovery_source] || bug.discovery_source}</td>
            <td style="padding: 10px; border-bottom: 1px solid #eee;">
                <button onclick="openDetail(${bug.id})" style="padding: 4px 8px; background: #007bff; color: white; border: none; border-radius: 4px; cursor: pointer;">详情</button>
            </td>
        </tr>
    `).join('');
}

// 格式化日期
function formatDate(dateStr) {
    if (!dateStr) return '-';
    const date = new Date(dateStr);
    return date.toLocaleDateString();
}

// 渲染分页
function renderPagination(totalPages, currentPage) {
    const pagination = document.getElementById('pagination');
    
    if (totalPages <= 1) {
        pagination.innerHTML = '';
        return;
    }
    
    let html = '';
    
    // 上一页
    if (currentPage > 1) {
        html += `<button onclick="loadBugList(${currentPage - 1})" style="padding: 5px 10px; margin: 2px;">上一页</button>`;
    }
    
    // 页码
    const startPage = Math.max(1, currentPage - 2);
    const endPage = Math.min(totalPages, currentPage + 2);
    
    for (let i = startPage; i <= endPage; i++) {
        if (i === currentPage) {
            html += `<button style="padding: 5px 10px; margin: 2px; background: #007bff; color: white;">${i}</button>`;
        } else {
            html += `<button onclick="loadBugList(${i})" style="padding: 5px 10px; margin: 2px;">${i}</button>`;
        }
    }
    
    // 下一页
    if (currentPage < totalPages) {
        html += `<button onclick="loadBugList(${currentPage + 1})" style="padding: 5px 10px; margin: 2px;">下一页</button>`;
    }
    
    pagination.innerHTML = html;
}

// 打开导入弹窗
function openImportModal() {
    document.getElementById('import-modal').style.display = 'block';
}

// 关闭导入弹窗
function closeImportModal() {
    document.getElementById('import-modal').style.display = 'none';
    // 清空表单
    document.getElementById('excel-file').value = '';
    document.getElementById('manual-bug-ticket').value = '';
    document.getElementById('manual-script-name').value = '';
    document.getElementById('manual-title').value = '';
    document.getElementById('manual-description').value = '';
    document.getElementById('manual-severity').value = '';
    document.getElementById('manual-team').value = '';
}

// 切换导入Tab
function switchImportTab(tab) {
    document.getElementById('import-excel').style.display = tab === 'excel' ? 'block' : 'none';
    document.getElementById('import-manual').style.display = tab === 'manual' ? 'block' : 'none';
    
    document.getElementById('tab-excel').classList.toggle('active', tab === 'excel');
    document.getElementById('tab-manual').classList.toggle('active', tab === 'manual');
}

// Excel导入
function importExcel() {
    const fileInput = document.getElementById('excel-file');
    const file = fileInput.files[0];
    
    if (!file) {
        alert('请选择Excel文件');
        return;
    }
    
    const formData = new FormData();
    formData.append('file', file);
    
    // 使用authFetch携带认证token
    authFetch('/api/bug/import-excel', {
        method: 'POST',
        body: formData
    })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                alert('导入完成！创建' + data.created + '条， 更新' + data.updated + '条');
                closeImportModal();
                loadStatistics();
                loadBugList();
            } else {
                alert('导入失败: ' + data.message);
            }
        })
        .catch(err => {
            alert('导入失败');
            console.error(err);
        });
}

// 手动创建BUG
function createManualBug() {
    const bugTicket = document.getElementById('manual-bug-ticket').value.trim();
    
    if (!bugTicket) {
        alert('BUG单号必填');
        return;
    }
    
    const data = {
        bug_ticket: bugTicket,
        script_name: document.getElementById('manual-script-name').value.trim(),
        title: document.getElementById('manual-title').value.trim(),
        description: document.getElementById('manual-description').value.trim(),
        severity: document.getElementById('manual-severity').value,
        team_name: document.getElementById('manual-team').value.trim()
    };
    
    authFetch('/api/bug/create', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(data)
    })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                alert('创建成功！');
                closeImportModal();
                loadStatistics();
                loadBugList();
            } else {
                alert('创建失败: ' + data.message);
            }
        })
        .catch(err => {
            alert('创建失败');
            console.error(err);
        });
}

// 打开详情弹窗
function openDetail(bugId) {
    currentBugId = bugId;
    document.getElementById('detail-modal').style.display = 'block';
    
    authFetch(`/api/bug/${bugId}`)
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                renderBugDetail(data.bug);
                document.getElementById('new-status').value = data.bug.status;
            }
        })
        .catch(err => console.error('加载详情失败:', err));
}

// 渲染BUG详情
function renderBugDetail(bug) {
    const content = document.getElementById('bug-detail-content');
    
    const statusLabels = {
        'open': '待处理',
        'in_progress': '处理中',
        'resolved': '已解决',
        'closed': '已关闭'
    };
    
    const severityLabels = {
        'critical': '严重',
        'major': '主要',
        'minor': '次要'
    };
    
    content.innerHTML = `
        <div style="display: grid; gap: 10px;">
            <div><strong>BUG单号:</strong> ${bug.bug_ticket}</div>
            <div><strong>脚本名称:</strong> ${bug.script_name || '-'}</div>
            <div><strong>发现时间:</strong> ${formatDate(bug.discovered_at)}</div>
            <div><strong>状态:</strong> ${statusLabels[bug.status] || bug.status}</div>
            <div><strong>严重程度:</strong> ${severityLabels[bug.severity] || bug.severity || '-'}</div>
            <div><strong>责任小组:</strong> ${bug.team_name || '-'}</div>
            <div><strong>标题:</strong> ${bug.title || '-'}</div>
            <div><strong>描述:</strong> ${bug.description || '-'}</div>
            <div><strong>来源:</strong> ${bug.discovery_source}</div>
            ${bug.external_url ? `<div><strong>外部链接:</strong> <a href="${bug.external_url}" target="_blank">${bug.external_url}</a></div>` : ''}
            ${bug.resolved_at ? `<div><strong>解决时间:</strong> ${formatDate(bug.resolved_at)}</div>` : ''}
            ${bug.resolver ? `<div><strong>解决人:</strong> ${bug.resolver}</div>` : ''}
        </div>
    `;
}

// 关闭详情弹窗
function closeDetailModal() {
    document.getElementById('detail-modal').style.display = 'none';
    currentBugId = null;
}

// 更新状态
function updateStatus() {
    if (!currentBugId) return;
    
    const newStatus = document.getElementById('new-status').value;
    
    authFetch(`/api/bug/${currentBugId}/status`, {
        method: 'PUT',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({status: newStatus})
    })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                alert('状态更新成功');
                closeDetailModal();
                loadStatistics();
                loadBugList(currentPage);
            } else {
                alert('更新失败: ' + data.message);
            }
        })
        .catch(err => {
            alert('更新失败');
            console.error(err);
        });
}

// 从NG记录同步
function syncFromNG() {
    if (!confirm('确认从NG分析/修复记录同步BUG数据？')) return;
    
    authFetch('/api/bug/sync-from-ng', {
        method: 'POST'
    })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                alert(`同步完成！创建${data.created}条新记录`);
                loadStatistics();
                loadBugList();
            } else {
                alert('同步失败: ' + data.message);
            }
        })
        .catch(err => {
            alert('同步失败');
            console.error(err);
        });
}

// 导出BUG报告
function exportBugs() {
    const status = document.getElementById('status-filter').value;
    const team = document.getElementById('team-filter').value;
    
    let url = '/api/bug/export?';
    if (status) url += `status=${status}&`;
    if (team) url += `team=${encodeURIComponent(team)}`;
    
    window.open(url, '_blank');
}
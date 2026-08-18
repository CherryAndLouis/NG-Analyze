// BUG导致NG脚本列表页面
// 双表联合查询：ng_analyses + ng_fixed

let currentVersion = 'V9';
let currentTeam = '';  // 支持小组过滤
let currentPage = 1;
let perPage = 50;

// 初始化
document.addEventListener('DOMContentLoaded', function() {
    // 检查URL参数
    const urlParams = new URLSearchParams(window.location.search);
    const urlVersion = urlParams.get('version');
    const urlTeam = urlParams.get('team');
    if (urlVersion) {
        currentVersion = urlVersion;
        const sel = document.getElementById('version-select');
        if (sel) sel.value = urlVersion;
    }
    if (urlTeam) {
        currentTeam = urlTeam;
    }
    
    loadBugNGScripts();
});

// 切换版本
function changeVersion() {
    currentVersion = document.getElementById('version-select').value;
    currentPage = 1;
    loadBugNGScripts();
}

// 加载BUG导致NG脚本列表
function loadBugNGScripts(page) {
    if (page) currentPage = page;
    
    let url = `/api/bug-ng-scripts/list?version=${currentVersion}&page=${currentPage}&per_page=${perPage}`;
    if (currentTeam) {
        url += `&team=${encodeURIComponent(currentTeam)}`;
    }
    
    const tbody = document.getElementById('bug-ng-tbody');
    if (!tbody) return;
    
    tbody.innerHTML = '<tr><td colspan="10" style="text-align: center; color: #999;">正在加载...</td></tr>';
    
    fetch(url)
        .then(res => res.json())
        .then(data => {
            if (!data.success) {
                tbody.innerHTML = '<tr><td colspan="10" style="text-align: center; color: #dc3545;">加载失败</td></tr>';
                return;
            }
            
            // 更新统计
            document.getElementById('bug-ng-total').textContent = data.stats.total;
            document.getElementById('from-ng-analyses').textContent = data.stats.from_ng_analyses;
            document.getElementById('from-ng-fixed').textContent = data.stats.from_ng_fixed;
            document.getElementById('fixing-count').textContent = data.stats.fixing_count;
            
            // 渲染列表
            if (data.items.length === 0) {
                tbody.innerHTML = '<tr><td colspan="10" style="text-align: center; color: #999;">暂无数据</td></tr>';
                renderPagination(0, 1);
                return;
            }
            
            tbody.innerHTML = data.items.map((item, index) => {
                // 状态样式
                const statusClass = item.script_status === 'NG' ? 'status-ng' : 'status-error';
                // 来源样式
                const sourceText = item.source === 'both' ? '双表' : 
                                   item.source === 'ng_analyses' ? 'ng_analyses' : 'ng_fixed';
                const sourceClass = item.source === 'both' ? 'source-both' : 
                                    item.source === 'ng_analyses' ? 'source-analyses' : 'source-fixed';
                
                // 时间显示
                const timeDisplay = item.time_display ? new Date(item.time_display).toLocaleString() : '-';
                
                return `
                    <tr>
                        <td>${(currentPage - 1) * perPage + index + 1}</td>
                        <td style="max-width: 300px; overflow: hidden; text-overflow: ellipsis;">${escapeHtml(item.script_name)}</td>
                        <td class="${statusClass}">${item.script_status}</td>
                        <td>${escapeHtml(item.bug_ticket)}</td>
                        <td>${escapeHtml(item.team_name || '-')}</td>
                        <td>${escapeHtml(item.fixer || '-')}</td>
                        <td class="${sourceClass}">${sourceText}</td>
                        <td>${escapeHtml(item.gerrit_status || '-')}</td>
                        <td>${timeDisplay}</td>
                        <td>
                            <button class="btn-small btn-info" onclick="viewScriptDetail(${item.script_id})">详情</button>
                        </td>
                    </tr>
                `;
            }).join('');
            
            // 渲染分页
            renderPagination(data.total, data.pages);
        })
        .catch(err => {
            console.error('加载失败:', err);
            tbody.innerHTML = '<tr><td colspan="10" style="text-align: center; color: #dc3545;">加载失败: ' + err.message + '</td></tr>';
        });
}

// 渲染分页
function renderPagination(total, pages) {
    const pagination = document.getElementById('pagination');
    if (!pagination) return;
    
    if (total === 0 || pages <= 1) {
        pagination.innerHTML = '';
        return;
    }
    
    let html = '';
    
    // 上一页
    if (currentPage > 1) {
        html += `<button onclick="loadBugNGScripts(${currentPage - 1})">上一页</button>`;
    }
    
    // 页码
    const startPage = Math.max(1, currentPage - 2);
    const endPage = Math.min(pages, currentPage + 2);
    
    for (let i = startPage; i <= endPage; i++) {
        const activeStyle = i === currentPage ? 'background: #007bff; color: white;' : '';
        html += `<button onclick="loadBugNGScripts(${i})" style="${activeStyle}">${i}</button>`;
    }
    
    // 下一页
    if (currentPage < pages) {
        html += `<button onclick="loadBugNGScripts(${currentPage + 1})">下一页</button>`;
    }
    
    // 页数信息
    html += `<span style="margin-left: 10px; color: #666;">第 ${currentPage} / ${pages} 页（共 ${total} 条）</span>`;
    
    pagination.innerHTML = html;
}

// 查看脚本详情
function viewScriptDetail(scriptId) {
    window.location.href = `/script-detail?id=${scriptId}&version=${currentVersion}`;
}

// 导出报告
function exportBugNGScripts() {
    const url = `/api/bug-ng-scripts/export?version=${currentVersion}`;
    window.open(url, '_blank');
}

// HTML转义
function escapeHtml(str) {
    if (!str) return '';
    return str.replace(/&/g, '&amp;')
              .replace(/</g, '&lt;')
              .replace(/>/g, '&gt;')
              .replace(/"/g, '&quot;')
              .replace(/'/g, '&#039;');
}
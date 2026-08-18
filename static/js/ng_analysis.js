// NG Analysis JS v2 - 20260319-001
console.log('Loading NG Analysis JS v2 - 20260403-002');

let currentVersion = 'V9';
let currentCategory = '';
let currentTeam = '';
let currentMinFailRate = '';
let currentAssignee = '';  // 维护人过滤
let currentHasAssignee = '';  // true/false/'' 用于过滤未指派
let currentPage = 1;
let totalFailed = 0;
let searchTimeout = null;
let currentSearch = '';
let ngCategories = [];  // 存储NG分析分类
let ngUsers = [];  // 用户列表缓存（用于NG分析弹窗修改人选择）
let currentTab = 'pending';  // 当前 Tab: pending / analyzed / fixing / fixed / high_priority
let analyzedPage = 1;
let fixingPage = 1;
let fixedPage = 1;
let highPriorityPage = 1;

// 高优分析数据缓存和过滤状态
let highPriorityData = [];
let highPriorityFilters = {
    search: '',
    category: '',
    team: '',
    minFailRate: '',
    assignee: '',  // 维护人过滤
    hasAssignee: ''  // true/false/'' 用于过滤未指派
};

// 已分析记录数据缓存和过滤状态
let analyzedData = [];
let analyzedFilters = {
    script_name: '',
    category: '',
    assignee: '',
    analyst: '',
    team: '',
    has_bug_ticket: '',  // BUG导致NG过滤
    script_assignee: '',  // 脚本维护人过滤
    script_has_assignee: ''  // true/false/'' 用于过滤未指派
};

// 已修复记录过滤状态
let fixedFilters = {
    fixer: '',
    gerrit_status: '',
    fix_type: '',
    team: '',
    script_name: '',
    assignee: '',  // 维护人过滤
    hasAssignee: ''  // true/false/'' 用于过滤未指派
};

// 已修复过滤选项缓存
let fixedFilterOptions = {
    fixers: [],
    gerrit_statuses: [],
    fix_types: [],
    teams: []
};

// 已分析过滤选项缓存
let analyzedFilterOptions = {
    assignees: [],
    analysts: [],
    teams: [],
    categories: []
};

// HTML转义函数
function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ==================== Tab 切换 ====================

function switchTab(tab) {
    currentTab = tab;
    console.log('Switching to tab:', tab);

    // 更新 Tab 样式
    const tabColors = { 'high-priority': '#9c27b0', 'pending': '#ffc107', 'analyzed': '#17a2b8', 'fixing': '#ff9800', 'fixed': '#28a745' };
    ['high-priority', 'pending', 'analyzed', 'fixing', 'fixed'].forEach(t => {
        const btn = document.getElementById(`tab-${t}`);
        if (!btn) {
            console.log('Button not found:', `tab-${t}`);
            return;
        }
        if (t === tab) {
            btn.style.setProperty('border-bottom', `3px solid ${tabColors[t]}`, 'important');
            btn.style.setProperty('color', '#333', 'important');
            btn.style.setProperty('font-weight', 'bold', 'important');
            btn.classList.add('active');
            console.log('Activated tab:', t, 'with color:', tabColors[t]);
        } else {
            btn.style.setProperty('border-bottom', '3px solid transparent', 'important');
            btn.style.setProperty('color', '#666', 'important');
            btn.style.setProperty('font-weight', 'normal', 'important');
            btn.classList.remove('active');
        }
    });

    // 显示/隐藏视图
    document.getElementById('view-pending').style.display = tab === 'pending' ? '' : 'none';
    document.getElementById('view-high-priority').style.display = tab === 'high-priority' ? '' : 'none';
    document.getElementById('view-analyzed').style.display = tab === 'analyzed' ? '' : 'none';
    document.getElementById('view-fixing').style.display = tab === 'fixing' ? '' : 'none';
    document.getElementById('view-fixed').style.display = tab === 'fixed' ? '' : 'none';

    if (tab === 'high-priority') {
        highPriorityPage = 1;
        // 延迟加载，优先渲染页面，并加载维护人列表
        setTimeout(() => {
            loadHighPriorityAssignees();
            loadHighPriorityRecords();
        }, 100);
    } else if (tab === 'analyzed') {
        analyzedPage = 1;
        // 并行加载过滤选项和数据
        setTimeout(() => {
            loadAnalyzedFilterOptions();
            loadAnalyzedScriptAssignees();  // 加载脚本维护人列表
            // 使用带过滤参数的加载函数
            loadAnalyzedRecordsWithFilters();
        }, 50);
    } else if (tab === 'fixing') {
        fixingPage = 1;
        // 并行加载过滤选项和数据
        setTimeout(() => {
            loadFixingFilterOptions();
            loadFixingAssignees();  // 加载维护人列表
            loadFixingRecords();
        }, 50);
    } else if (tab === 'fixed') {
        fixedPage = 1;
        // 并行加载过滤选项和数据
        setTimeout(() => {
            loadFixedFilterOptions();
            loadFixedAssignees();  // 加载维护人列表
            loadFixedRecords();
        }, 50);
    } else if (tab === 'pending') {
        // 待分析标签页 - 加载NG分析数据
        currentPage = 1;
        setTimeout(() => {
            loadNGAnalysis();
        }, 50);
    }
    
    // 不再每次切换Tab都刷新统计数据，统计数据在changeVersion时已加载
    // 如果需要手动刷新，用户可以点击刷新按钮或切换版本
}

// 加载高优分析记录
function loadHighPriorityRecords() {
    let url = `/api/ng-analysis/high-priority?version=${currentVersion}&per_page=1000`;
    // 添加维护人过滤参数
    if (highPriorityFilters.assignee) {
        url += `&assignee=${encodeURIComponent(highPriorityFilters.assignee)}`;
    }
    if (highPriorityFilters.hasAssignee) {
        url += `&has_assignee=${encodeURIComponent(highPriorityFilters.hasAssignee)}`;
    }
    const tbody = document.getElementById('high-priority-tbody');
    if (!tbody) {
        console.error('high-priority-tbody not found');
        return;
    }
    tbody.innerHTML = '<tr><td colspan="9" style="text-align:center;color:#999;">正在加载...</td></tr>';

    fetch(url)
        .then(res => {
            if (!res.ok) {
                throw new Error('HTTP ' + res.status);
            }
            return res.json();
        })
        .then(data => {
            if (data.error) {
                throw new Error(data.error);
            }
            // 缓存数据
            highPriorityData = data.items || [];
            // 填充过滤下拉框
            populateHighPriorityFilters();
            // 应用过滤并渲染（带分页）
            renderHighPriorityListWithPagination();
        })
        .catch(err => {
            console.error('加载高优分析记录失败:', err);
            tbody.innerHTML = '<tr><td colspan="9" style="text-align:center;color:#dc3545;">加载失败: ' + err.message + '</td></tr>';
        });
}

// 填充高优分析过滤下拉框
function populateHighPriorityFilters() {
    // 提取唯一值
    const categories = [...new Set(highPriorityData.map(i => i.failure_category).filter(Boolean))];
    const teams = [...new Set(highPriorityData.map(i => i.team_name).filter(Boolean))];
    
    // 填充失败原因
    const catSelect = document.getElementById('high-priority-category-filter');
    if (catSelect) {
        const currentCategory = catSelect.value; // 保存当前选择
        catSelect.innerHTML = '<option value="">全部</option>' + 
            categories.map(c => `<option value="${escapeHtml(c)}">${escapeHtml(c)}</option>`).join('');
        // 恢复之前的选择（如果该选项仍然存在）
        if (currentCategory) {
            catSelect.value = currentCategory;
        }
    }
    
    // 填充小组
    const teamSelect = document.getElementById('high-priority-team-filter');
    if (teamSelect) {
        const currentTeam = teamSelect.value; // 保存当前选择
        teamSelect.innerHTML = '<option value="">全部小组</option>' + 
            teams.map(t => `<option value="${escapeHtml(t)}">${escapeHtml(t)}</option>`).join('');
        // 恢复之前的选择（如果该选项仍然存在）
        if (currentTeam) {
            teamSelect.value = currentTeam;
        }
    }
}

// 获取过滤后的高优分析数据
function getFilteredHighPriorityData() {
    return highPriorityData.filter(item => {
        if (highPriorityFilters.search && !item.script_name.toLowerCase().includes(highPriorityFilters.search.toLowerCase())) {
            return false;
        }
        if (highPriorityFilters.category && item.failure_category !== highPriorityFilters.category) {
            return false;
        }
        if (highPriorityFilters.team && item.team_name !== highPriorityFilters.team) {
            return false;
        }
        // 注意：highPriorityFilters.minFailRate实际是筛选"不通过率"
        // 如果设置了阈值，筛选不通过率>=阈值的（即通过率<=(100-阈值）)
        if (highPriorityFilters.minFailRate) {
            const minFailRate = parseFloat(highPriorityFilters.minFailRate);
            const passRate = item.pass_rate || 0;
            // 不通过率 = 100 - 通过率
            if ((100 - passRate) < minFailRate) {
                return false;
            }
        }
        return true;
    });
}

// 渲染高优分析列表（带过滤和分页）
function renderHighPriorityListWithPagination() {
    const tbody = document.getElementById('high-priority-tbody');
    if (!tbody) return;
    
    const filtered = getFilteredHighPriorityData();
    const total = filtered.length;
    const pages = Math.ceil(total / 30);
    
    if (total === 0) {
        tbody.innerHTML = '<tr><td colspan="9" style="text-align:center;color:#999;">暂无符合条件的高优分析脚本</td></tr>';
        renderPagination('high-priority-pagination', 0, 1, 1, 'loadHighPriorityPage');
        return;
    }
    
    // 确保页码有效
    if (highPriorityPage > pages) highPriorityPage = pages;
    if (highPriorityPage < 1) highPriorityPage = 1;
    
    // 分页切片
    const start = (highPriorityPage - 1) * 30;
    const pageData = filtered.slice(start, start + 30);
    
    tbody.innerHTML = pageData.map(r => renderHighPriorityRow(r)).join('');
    renderPagination('high-priority-pagination', total, pages, highPriorityPage, 'loadHighPriorityPage');
}

// 高优分析分页加载
function loadHighPriorityPage(page) {
    highPriorityPage = page;
    renderHighPriorityListWithPagination();
}

// 高优分析过滤函数
function filterHighPriorityBySearch() {
    highPriorityFilters.search = document.getElementById('high-priority-search').value;
    highPriorityPage = 1;
    renderHighPriorityListWithPagination();
}

function filterHighPriorityByCategory() {
    highPriorityFilters.category = document.getElementById('high-priority-category-filter').value;
    highPriorityPage = 1;
    renderHighPriorityListWithPagination();
}

function filterHighPriorityByTeam() {
    highPriorityFilters.team = document.getElementById('high-priority-team-filter').value;
    highPriorityPage = 1;
    renderHighPriorityListWithPagination();
}

function filterHighPriorityByFailRate() {
    highPriorityFilters.minFailRate = document.getElementById('high-priority-fail-rate-filter').value;
    highPriorityPage = 1;
    renderHighPriorityListWithPagination();
}

function filterHighPriorityByAssignee() {
    const select = document.getElementById('high-priority-assignee-filter');
    const val = select ? select.value : '';
    if (val === '__unassigned__') {
        highPriorityFilters.hasAssignee = 'false';
        highPriorityFilters.assignee = '';
    } else {
        highPriorityFilters.hasAssignee = '';
        highPriorityFilters.assignee = val;
    }
    highPriorityPage = 1;
    // 重新从服务器加载（后端过滤）
    loadHighPriorityRecords();
}

// 渲染高优分析行（与待分析列表保持一致）
function renderHighPriorityRow(item) {
    try {
        const recent3 = (item.recent_executions || []).slice(0, 3);
        const recentHtml = recent3.map(s => {
            const color = s === 'OK' ? '#28a745' : (s === 'NG' ? '#dc3545' : '#fd7e14');
            return `<span style="display:inline-block;width:18px;height:18px;line-height:18px;text-align:center;border-radius:3px;background:${color};color:#fff;font-size:10px;margin-right:1px;">${s === 'OK' ? 'O' : (s === 'NG' ? 'N' : 'E')}</span>`;
        }).join('');

        const passRate = item.pass_rate || 0;
        const passRateColor = passRate <= 20 ? '#dc3545' : (passRate <= 50 ? '#fd7e14' : '#28a745');

        const scriptNameEscaped = (item.script_name || '').replace(/'/g, "\\'").replace(/"/g, '&quot;');
        const scriptName = escapeHtml(item.script_name || 'N/A');
        const lastRunShort = item.last_run ? (new Date(item.last_run)).toLocaleDateString() : '-';
        
        return `<tr>
            <td><a href="javascript:void(0)" onclick="viewDetail(${item.script_id})" title="${scriptName}">${scriptName}</a></td>
            <td>${escapeHtml(item.team_name || '-')}</td>
            <td>${escapeHtml(item.assignee || '-')}</td>
            <td>${escapeHtml(item.failure_category || '未分类')}</td>
            <td style="color:${passRateColor};font-weight:bold">${passRate}%</td>
            <td>${recentHtml}</td>
            <td>${item.recent_fail_count || 0}</td>
            <td>${lastRunShort}</td>
            <td onclick="event.stopPropagation()">
                <button class="btn-small" onclick="event.stopPropagation(); openNGAnalysisModal(${item.script_id}, '${scriptNameEscaped}', '')" style="background:#17a2b8;padding:2px 5px;font-size:0.7em">分析</button>
                <button class="btn-small" onclick="event.stopPropagation(); openNGFixedModal(${item.script_id}, '${scriptNameEscaped}')" style="background:#28a745;padding:2px 5px;font-size:0.7em">修复</button>
            </td>
        </tr>`;
    } catch (e) {
        console.error('renderHighPriorityRow error:', e, item);
        return `<tr><td colspan="9" style="color:red;">渲染错误: ${e.message}</td></tr>`;
    }
}

// 加载已分析记录
function loadAnalyzedRecords(page) {
    if (page) analyzedPage = page;
    // 使用后端分页，每页50条，只查询状态为analyzed的记录
    const url = `/api/ng-analysis/records?version=${currentVersion}&status=analyzed&page=${analyzedPage}&per_page=50`;
    console.log('加载已分析记录:', url);
    const tbody = document.getElementById('analyzed-tbody');
    if (!tbody) {
        console.error('analyzed-tbody 元素不存在');
        return;
    }
    tbody.innerHTML = '<tr><td colspan="10" style="text-align:center;color:#999;">正在加载...</td></tr>';

    fetch(url)
        .then(res => {
            console.log('API响应状态:', res.status);
            if (!res.ok) {
                throw new Error('HTTP ' + res.status);
            }
            return res.json();
        })
        .then(data => {
            console.log('API返回数据:', data);
            if (!data.items || data.items.length === 0) {
                tbody.innerHTML = '<tr><td colspan="11" style="text-align:center;color:#999;">暂无已分析记录</td></tr>';
                const pagination = document.getElementById('analyzed-pagination');
                if (pagination) pagination.innerHTML = '';
                analyzedData = [];
                return;
            }
            analyzedData = data.items;
            console.log('已分析数据条数:', analyzedData.length, '总页数:', data.pages);
            // 直接渲染（后端已分页），过滤选项由loadAnalyzedFilterOptions()通过API维护，不在此覆盖
            renderAnalyzedRecordsFromServer(data.total, data.pages);
        })
        .catch(err => {
            console.error('加载已分析记录失败:', err);
            tbody.innerHTML = '<tr><td colspan="11" style="text-align:center;color:#dc3545;">加载失败: ' + err.message + '</td></tr>';
        });
}

// 直接渲染后端返回的数据（后端已分页）
function renderAnalyzedRecordsFromServer(total, pages) {
    console.log('renderAnalyzedRecordsFromServer called, data length:', analyzedData.length);
    const tbody = document.getElementById('analyzed-tbody');
    if (!tbody) {
        console.error('analyzed-tbody 元素不存在');
        return;
    }
    
    if (analyzedData.length === 0) {
        tbody.innerHTML = '<tr><td colspan="11" style="text-align:center;color:#999;">没有匹配的记录</td></tr>';
        const pagination = document.getElementById('analyzed-pagination');
        if (pagination) pagination.innerHTML = '';
        return;
    }

    tbody.innerHTML = analyzedData.map(r => renderAnalyzedRow(r)).join('');
    renderRecordPagination('analyzed-pagination', total, pages, analyzedPage, 'loadAnalyzedRecordsWithFilters');
}

// 渲染已分析记录（带过滤）
function renderAnalyzedRecords() {
    console.log('renderAnalyzedRecords called, analyzedData length:', analyzedData.length);
    const tbody = document.getElementById('analyzed-tbody');
    if (!tbody) {
        console.error('analyzed-tbody 元素不存在');
        return;
    }
    
    // 应用过滤
    let filtered = analyzedData.filter(r => {
        if (analyzedFilters.assignee && r.assignee !== analyzedFilters.assignee) return false;
        if (analyzedFilters.analyst && r.analyst !== analyzedFilters.analyst) return false;
        if (analyzedFilters.team && r.team_name !== analyzedFilters.team) return false;
        if (analyzedFilters.category && r.category_name !== analyzedFilters.category) return false;
        if (analyzedFilters.search) {
            const searchLower = analyzedFilters.search.toLowerCase();
            const scriptName = (r.script_name || '').toLowerCase();
            if (!scriptName.includes(searchLower)) return false;
        }
        return true;
    });

    console.log('过滤后记录数:', filtered.length);

    if (filtered.length === 0) {
        tbody.innerHTML = '<tr><td colspan="10" style="text-align:center;color:#999;">没有匹配的记录</td></tr>';
        const pagination = document.getElementById('analyzed-pagination');
        if (pagination) pagination.innerHTML = '';
        return;
    }

    // 分页
    const perPage = 30;
    const total = filtered.length;
    const pages = Math.ceil(total / perPage);
    const start = (analyzedPage - 1) * perPage;
    const pageData = filtered.slice(start, start + perPage);

    console.log('渲染分页:', 'total=', total, 'pages=', pages, 'currentPage=', analyzedPage);

    tbody.innerHTML = pageData.map(r => renderAnalyzedRow(r)).join('');
    renderRecordPagination('analyzed-pagination', total, pages, analyzedPage, 'loadAnalyzedRecordsWithFilters');
}

// 修改人过滤
function filterAnalyzedByAssignee() {
    const select = document.getElementById('analyzed-assignee-filter');
    analyzedFilters.assignee = select ? select.value : '';
    analyzedPage = 1;
    renderAnalyzedRecords();
}

// 分析人过滤
function filterAnalyzedByAnalyst() {
    const select = document.getElementById('analyzed-analyst-filter');
    analyzedFilters.analyst = select ? select.value : '';
    analyzedPage = 1;
    renderAnalyzedRecords();
}

// 责任小组过滤
function filterAnalyzedByTeam() {
    const select = document.getElementById('analyzed-team-filter');
    analyzedFilters.team = select ? select.value : '';
    analyzedPage = 1;
    renderAnalyzedRecords();
}

// 原因分类过滤
function filterAnalyzedByCategory() {
    const select = document.getElementById('analyzed-category-filter');
    analyzedFilters.category = select ? select.value : '';
    analyzedPage = 1;
    renderAnalyzedRecords();
}

// 搜索过滤
function filterAnalyzedBySearch() {
    const input = document.getElementById('analyzed-search');
    analyzedFilters.search = input ? input.value : '';
    analyzedPage = 1;
    renderAnalyzedRecords();
}

// 切换BUG问题单号输入框显示/必填
function toggleBugTicketInput() {
    const categorySelect = document.getElementById('ng-category');
    const bugTicketContainer = document.getElementById('bug-ticket-container');
    const bugTicketInput = document.getElementById('ng-bug-ticket');
    
    if (!categorySelect || !bugTicketContainer || !bugTicketInput) return;
    
    const selectedOption = categorySelect.options[categorySelect.selectedIndex];
    const categoryName = selectedOption ? selectedOption.dataset.name || selectedOption.text : '';
    
    // 检查是否选择了BUG相关的分类
    const isBugCategory = categoryName.toLowerCase().includes('bug');
    
    if (isBugCategory) {
        bugTicketContainer.style.display = 'block';
        bugTicketInput.required = true;
    } else {
        bugTicketContainer.style.display = 'none';
        bugTicketInput.required = false;
        bugTicketInput.value = ''; // 清空输入
    }
}

// 加载已修复记录
function loadFixedRecords(page) {
    if (page) fixedPage = page;
    
    // 维护人过滤
    const assigneeSelect = document.getElementById('fixed-assignee-filter');
    const assigneeVal = assigneeSelect?.value || '';
    if (assigneeVal === '__unassigned__') {
        fixedFilters.hasAssignee = 'false';
        fixedFilters.assignee = '';
    } else {
        fixedFilters.hasAssignee = '';
        fixedFilters.assignee = assigneeVal;
    }
    
    // 构建URL，添加过滤参数（已修复：merged + 已通过）
    let url = `/api/ng-fixed/records?version=${currentVersion}&page=${fixedPage}&per_page=30&status_type=fixed`;
    if (fixedFilters.fixer) url += `&fixer=${encodeURIComponent(fixedFilters.fixer)}`;
    if (fixedFilters.gerrit_status) url += `&gerrit_status=${encodeURIComponent(fixedFilters.gerrit_status)}`;
    if (fixedFilters.fix_type) url += `&fix_type=${encodeURIComponent(fixedFilters.fix_type)}`;
    if (fixedFilters.team) url += `&team=${encodeURIComponent(fixedFilters.team)}`;
    if (fixedFilters.script_name) url += `&script_name=${encodeURIComponent(fixedFilters.script_name)}`;
    if (fixedFilters.assignee) url += `&assignee=${encodeURIComponent(fixedFilters.assignee)}`;
    if (fixedFilters.hasAssignee) url += `&has_assignee=${encodeURIComponent(fixedFilters.hasAssignee)}`;
    
    const tbody = document.getElementById('fixed-tbody');
    tbody.innerHTML = '<tr><td colspan="10" style="text-align:center;color:#999;">正在加载...</td></tr>';

    fetch(url)
        .then(res => res.json())
        .then(data => {
            if (!data.items || data.items.length === 0) {
                tbody.innerHTML = '<tr><td colspan="10" style="text-align:center;color:#999;">暂无已修复记录</td></tr>';
                document.getElementById('fixed-pagination').innerHTML = '';
                return;
            }
            tbody.innerHTML = data.items.map(r => renderFixedRow(r)).join('');
            renderRecordPagination('fixed-pagination', data.total, data.pages, fixedPage, 'loadFixedRecords');
        })
        .catch(err => {
            console.error('加载已修复记录失败:', err);
            tbody.innerHTML = '<tr><td colspan="10" style="text-align:center;color:#dc3545;">加载失败</td></tr>';
        });
}

// 修复中过滤状态
let fixingFilters = {
    script_name: '',
    fixer: '',
    gerrit_status: '',
    fix_type: '',
    team: '',
    assignee: '',  // 维护人过滤
    hasAssignee: ''  // true/false/'' 用于过滤未指派
};

// 加载修复中记录
function loadFixingRecords(page) {
    if (page) fixingPage = page;
    
    // 从过滤控件获取值
    fixingFilters.script_name = document.getElementById('fixing-script-search')?.value || '';
    fixingFilters.fixer = document.getElementById('fixing-fixer-filter')?.value || ''; 
    fixingFilters.gerrit_status = document.getElementById('fixing-gerrit-status-filter')?.value || '';
    fixingFilters.fix_type = document.getElementById('fixing-fix-type-filter')?.value || '';
    fixingFilters.team = document.getElementById('fixing-team-filter')?.value || '';
    
    // 维护人过滤
    const assigneeSelect = document.getElementById('fixing-assignee-filter');
    const assigneeVal = assigneeSelect?.value || '';
    if (assigneeVal === '__unassigned__') {
        fixingFilters.hasAssignee = 'false';
        fixingFilters.assignee = '';
    } else {
        fixingFilters.hasAssignee = '';
        fixingFilters.assignee = assigneeVal;
    }
    
    // 构建URL，添加过滤参数（修复中：非merged和非已通过）
    let url = `/api/ng-fixed/records?version=${currentVersion}&page=${fixingPage}&per_page=30&status_type=fixing`;
    if (fixingFilters.script_name) url += `&script_name=${encodeURIComponent(fixingFilters.script_name)}`;
    if (fixingFilters.fixer) url += `&fixer=${encodeURIComponent(fixingFilters.fixer)}`;
    if (fixingFilters.gerrit_status) url += `&gerrit_status=${encodeURIComponent(fixingFilters.gerrit_status)}`;
    if (fixingFilters.fix_type) url += `&fix_type=${encodeURIComponent(fixingFilters.fix_type)}`;
    if (fixingFilters.team) url += `&team=${encodeURIComponent(fixingFilters.team)}`;
    if (fixingFilters.assignee) url += `&assignee=${encodeURIComponent(fixingFilters.assignee)}`;
    if (fixingFilters.hasAssignee) url += `&has_assignee=${encodeURIComponent(fixingFilters.hasAssignee)}`;
    
    const tbody = document.getElementById('fixing-tbody');
    tbody.innerHTML = '<tr><td colspan="10" style="text-align:center;color:#999;">正在加载...</td></tr>';
    
    fetch(url)
        .then(res => res.json())
        .then(data => {
            if (!data.items || data.items.length === 0) {
                tbody.innerHTML = '<tr><td colspan="10" style="text-align:center;color:#999;">暂无修复中记录</td></tr>';
                document.getElementById('fixing-pagination').innerHTML = '';
                return;
            }
            tbody.innerHTML = data.items.map(r => renderFixedRow(r)).join('');
            renderRecordPagination('fixing-pagination', data.total, data.pages, fixingPage, 'loadFixingRecords');
        })
        .catch(err => {
            console.error('加载修复中记录失败:', err);
            tbody.innerHTML = '<tr><td colspan="10" style="text-align:center;color:#dc3545;">加载失败</td></tr>';
        });
}

// 修复中过滤变化
function onFixingFilterChange() {
    fixingFilters.fixer = document.getElementById('fixing-fixer-filter')?.value || '';
    fixingFilters.gerrit_status = document.getElementById('fixing-gerrit-status-filter')?.value || '';
    fixingFilters.fix_type = document.getElementById('fixing-fix-type-filter')?.value || '';
    fixingFilters.team = document.getElementById('fixing-team-filter')?.value || '';
    fixingFilters.script_name = document.getElementById('fixing-script-search')?.value || '';
    fixingPage = 1;
    loadFixingRecords();
}

// ==================== 修复人搜索联想功能 ====================

// 已修复 - 修复人搜索
let fixedFixerDropdownTimer = null;

function onFixedFixerSearch(keyword) {
    const dropdown = document.getElementById('fixed-fixer-dropdown');
    if (!dropdown) return;
    
    // 如果数据未加载，先加载然后重新执行搜索
    if (!fixedFilterOptions.fixers || fixedFilterOptions.fixers.length === 0) {
        loadFixedFilterOptions();
        return;
    }
    
    const filtered = fixedFilterOptions.fixers.filter(f => f.toLowerCase().includes(keyword.toLowerCase()));
    if (filtered.length === 0) { dropdown.style.display = 'none'; return; }
    dropdown.innerHTML = filtered.map(f => '<div style="padding: 8px 12px; cursor: pointer; border-bottom: 1px solid #eee;" onmousedown="event.preventDefault(); event.stopPropagation(); selectFixedFixer(\'' + escapeHtmlStatic(f) + '\')">' + escapeHtmlStatic(f) + '</div>').join('');
    dropdown.style.display = 'block';
}

function showFixerDropdown() {
    const input = document.getElementById('fixed-fixer-filter');
    const dropdown = document.getElementById('fixed-fixer-dropdown');
    if (!input || !dropdown) return;
    
    // 如果数据未加载，先加载
    if (!fixedFilterOptions.fixers || fixedFilterOptions.fixers.length === 0) {
        loadFixedFilterOptions();
        return;
    }
    
    const keyword = input.value;
    if (keyword) { onFixedFixerSearch(keyword); }
    else { dropdown.innerHTML = fixedFilterOptions.fixers.slice(0, 20).map(f => '<div style="padding: 8px 12px; cursor: pointer;" onmousedown="event.preventDefault(); event.stopPropagation(); selectFixedFixer(\'' + escapeHtmlStatic(f) + '\')">' + escapeHtmlStatic(f) + '</div>').join(''); dropdown.style.display = 'block'; }
}

function hideFixerDropdownDelayed() { fixedFixerDropdownTimer = setTimeout(() => { const d = document.getElementById('fixed-fixer-dropdown'); if (d) d.style.display = 'none'; }, 200); }

function selectFixedFixer(fixer) { const input = document.getElementById('fixed-fixer-filter'); const dropdown = document.getElementById('fixed-fixer-dropdown'); if (input) input.value = fixer; if (dropdown) dropdown.style.display = 'none'; onFixedFilterChange(); }

// 修复中 - 修复人搜索
let fixingFixerDropdownTimer = null;

function onFixingFixerSearch(keyword) {
    const dropdown = document.getElementById('fixing-fixer-dropdown');
    if (!dropdown) return;
    
    // 如果数据未加载，先加载
    if (!fixedFilterOptions.fixers || fixedFilterOptions.fixers.length === 0) {
        loadFixingFilterOptions();
        return;
    }
    
    const filtered = fixedFilterOptions.fixers.filter(f => f.toLowerCase().includes(keyword.toLowerCase()));
    if (filtered.length === 0) { dropdown.style.display = 'none'; return; }
    dropdown.innerHTML = filtered.map(f => '<div style="padding: 8px 12px; cursor: pointer; border-bottom: 1px solid #eee;" onmousedown="event.preventDefault(); event.stopPropagation(); selectFixingFixer(\'' + escapeHtmlStatic(f) + '\')">' + escapeHtmlStatic(f) + '</div>').join('');
    dropdown.style.display = 'block';
}

function showFixingFixerDropdown() {
    const input = document.getElementById('fixing-fixer-filter');
    const dropdown = document.getElementById('fixing-fixer-dropdown');
    if (!input || !dropdown) return;
    
    // 如果数据未加载，先加载
    if (!fixedFilterOptions.fixers || fixedFilterOptions.fixers.length === 0) {
        loadFixingFilterOptions();
        return;
    }
    
    const keyword = input.value;
    if (keyword) { onFixingFixerSearch(keyword); }
    else { dropdown.innerHTML = fixedFilterOptions.fixers.slice(0, 20).map(f => '<div style="padding: 8px 12px; cursor: pointer;" onmousedown="event.preventDefault(); event.stopPropagation(); selectFixingFixer(\'' + escapeHtmlStatic(f) + '\')">' + escapeHtmlStatic(f) + '</div>').join(''); dropdown.style.display = 'block'; }
}

function hideFixingFixerDropdownDelayed() { fixingFixerDropdownTimer = setTimeout(() => { const d = document.getElementById('fixing-fixer-dropdown'); if (d) d.style.display = 'none'; }, 200); }

function selectFixingFixer(fixer) { const input = document.getElementById('fixing-fixer-filter'); const dropdown = document.getElementById('fixing-fixer-dropdown'); if (input) input.value = fixer; if (dropdown) dropdown.style.display = 'none'; onFixingFilterChange(); }

// 加载修复中过滤选项
function loadFixingFilterOptions() {
    fetch('/api/ng-fixed/filter-options?version=' + currentVersion)
        .then(res => res.json())
        .then(data => {
            const typeSelect = document.getElementById('fixing-fix-type-filter');
            if (typeSelect) { const v = typeSelect.value; typeSelect.innerHTML = '<option value="">全部类型</option>' + data.fix_types.map(t => '<option value="' + escapeHtmlStatic(t) + '">' + escapeHtmlStatic(t) + '</option>').join(''); if (v) typeSelect.value = v; }
            const teamSelect = document.getElementById('fixing-team-filter');
            if (teamSelect) { const v = teamSelect.value; teamSelect.innerHTML = '<option value="">全部小组</option>' + data.teams.map(t => '<option value="' + escapeHtmlStatic(t) + '">' + escapeHtmlStatic(t) + '</option>').join(''); if (v) teamSelect.value = v; }
        });
}

// 渲染已分析/已修复行
function renderAnalyzedRow(r) {
    const statusBg = { 'OK': '#c8e6c9', 'NG': '#ffcdd2', 'ERROR': '#ffe0b2', 'NOT TEST': '#e3f2fd' };
    const statusColor = { 'OK': '#2e7d32', 'NG': '#c62828', 'ERROR': '#e65100', 'NOT TEST': '#1565c0' };
    const st = r.script_status || 'N/A';
    const scriptName = r.script_name ? escapeHtmlStatic(r.script_name) : '-';
    const reason = r.analysis_reason ? escapeHtmlStatic(r.analysis_reason).substring(0, 30) + (r.analysis_reason.length > 30 ? '...' : '') : '-';
    const analyzedAt = r.analyzed_at ? r.analyzed_at.split('T')[0] : '-';
    
    let gerritHtml = '-';
    if (r.fixed && r.fixed.gerrit_url) {
        const status = r.fixed.gerrit_status || 'pending';
        const statusMap = { 'pending': '待检查', 'approved': '已通过', 'rejected': '已拒绝' };
        const gerritColor = { 'pending': '#ffc107', 'approved': '#28a745', 'rejected': '#dc3545' };
        const statusText = statusMap[status] || status;
        const color = gerritColor[status] || '#999';
        gerritHtml = `<span style="display:inline-block;padding:2px 5px;border-radius:4px;font-size:0.75em;background:${color};color:#fff;">${statusText}</span>`;
    }

    return `<tr>
        <td><a href="javascript:void(0)" onclick="viewDetail(${r.script_id})" title="${scriptName}">${scriptName}</a></td>
        <td><span style="display:inline-block;padding:2px 6px;border-radius:4px;font-size:0.8em;background:${statusBg[st]||'#eee'};color:${statusColor[st]||'#333'}">${st}</span></td>
        <td>${r.category_name || '-'}</td>
        <td>${r.team_name || '-'}</td>
        <td>${r.script_assignee || '-'}</td>
        <td>${r.assignee || '-'}</td>
        <td>${r.analyst || '-'}</td>
        <td title="${r.analysis_reason ? escapeHtmlStatic(r.analysis_reason) : ''}">${reason}</td>
        <td>${gerritHtml}</td>
        <td>${analyzedAt}</td>
        <td>
            <button class="btn-small" style="background:#17a2b8;padding:2px 5px;font-size:0.7em" onclick="openNGAnalysisModal(${r.script_id}, '${scriptName.replace(/'/g,"\\'")}', '')">分析</button>
            <button class="btn-small" style="background:#28a745;padding:2px 5px;font-size:0.7em" onclick="openNGFixedModal(${r.script_id}, '${scriptName.replace(/'/g,"\\'")}')">修复</button>
        </td>
    </tr>`;
}

// 渲染已修复行
function renderFixedRow(r) {
    const scriptName = r.script_name ? escapeHtmlStatic(r.script_name) : '-';
    const fixTypeMap = { 'script_fix': '脚本修复', 'env_fix': '环境修复', 'case_fix': '用例修复', 'bug_fix': 'BUG修复', 'version_bug': '版本BUG', 'other': '其他', '版本bug': '版本BUG', '环境问题': '环境问题', '环境': '环境修复' };
    const fixType = fixTypeMap[r.fix_type] || r.fix_type || '-';
    const fixer = r.fixer ? escapeHtmlStatic(r.fixer) : '-';
    const teamName = r.team_name ? escapeHtmlStatic(r.team_name) : '-';
    const fixedAt = r.fixed_at ? r.fixed_at.split('T')[0] : '-';
    const description = r.fix_description ? escapeHtmlStatic(r.fix_description).substring(0, 25) + (r.fix_description.length > 25 ? '...' : '') : '-';
    
    const statusBg = { 'OK': '#c8e6c9', 'NG': '#ffcdd2', 'ERROR': '#ffe0b2', 'NOT TEST': '#e3f2fd' };
    const statusColor = { 'OK': '#2e7d32', 'NG': '#c62828', 'ERROR': '#e65100', 'NOT TEST': '#1565c0' };
    const scriptStatus = r.latest_script_status || 'N/A';
    const scriptStatusHtml = `<span style="display:inline-block;padding:2px 6px;border-radius:4px;font-size:0.8em;background:${statusBg[scriptStatus]||'#eee'};color:${statusColor[scriptStatus]||'#333'}">${scriptStatus}</span>`;
    
    let fixTypeDisplay = fixType;
    if ((r.fix_type === 'bug_fix' || r.fix_type === 'BUG修复' || r.fix_type === 'version_bug' || r.fix_type === '版本BUG') && r.bug_ticket) {
        fixTypeDisplay = `${fixType}<span style="font-size:0.7em;color:#666">(#${escapeHtmlStatic(r.bug_ticket).substring(0, 8)})</span>`;
    }
    
    let gerritHtml = '-';
    if (r.gerrit_url) {
        const displayStatus = r.display_gerrit_status || '评审中';
        const statusColorMap = { '评审中': '#ffc107', 'merged': '#17a2b8', 'abandon': '#6c757d', '已通过': '#28a745', 'itc执行失败': '#dc3545', 'itc执行成功': '#28a745' };
        const color = statusColorMap[displayStatus] || '#999';
        gerritHtml = `<span style="display:inline-block;padding:2px 5px;border-radius:4px;font-size:0.75em;background:${color};color:#fff;">${displayStatus}</span>`;
    }
    
    return `<tr>
        <td><a href="javascript:void(0)" onclick="viewDetail(${r.script_id})" title="${scriptName}">${scriptName}</a></td>
        <td>${scriptStatusHtml}</td>
        <td>${fixTypeDisplay}</td>
        <td>${teamName}</td>
        <td>${r.script_assignee || '-'}</td>
        <td>${fixer}</td>
        <td title="${r.fix_description ? escapeHtmlStatic(r.fix_description) : ''}">${description}</td>
        <td>${gerritHtml}</td>
        <td>${fixedAt}</td>
        <td><button class="btn-small" style="background:#17a2b8;padding:2px 5px;font-size:0.7em" onclick="viewDetail(${r.script_id})">详情</button></td>
    </tr>`;
}

// 刷新Gerrit评审状态
async function refreshGerritStatus(fixedId, btn) {
    if (!btn) return;
    const originalText = btn.innerHTML;
    btn.innerHTML = '⏳';
    btn.disabled = true;
    
    try {
        const response = await fetch(`/api/ng-fixed/${fixedId}/check-gerrit`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'}
        });
        const result = await response.json();
        
        if (result.success) {
            alert(`评审状态已更新: ${result.display_status || result.status}`);
            loadFixedRecords(); // 刷新列表
        } else {
            alert('刷新失败: ' + (result.message || '未知错误'));
        }
    } catch (error) {
        console.error('刷新Gerrit状态失败:', error);
        alert('刷新失败: ' + error.message);
    } finally {
        btn.innerHTML = originalText;
        btn.disabled = false;
    }
}

// 渲染分页（已分析/已修复）
function renderRecordPagination(containerId, total, pages, current, fnName) {
    const el = document.getElementById(containerId);
    if (!el) return;
    if (pages <= 1) { el.innerHTML = `<span style="color:#999;">共 ${total} 条</span>`; return; }
    let html = '';
    if (current > 1) html += `<button class="btn-small" onclick="${fnName}(${current - 1})">上一页</button> `;
    html += `<span style="padding:0 10px;">第 ${current} / ${pages} 页（共 ${total} 条）</span>`;
    if (current < pages) html += ` <button class="btn-small" onclick="${fnName}(${current + 1})">下一页</button>`;
    el.innerHTML = html;
}

// 通用分页渲染函数
function renderPagination(containerId, total, pages, current, fnName) {
    const el = document.getElementById(containerId);
    if (!el) return;
    if (pages <= 1) { 
        el.innerHTML = `<div style="text-align: center; padding: 15px; color: #999;">共 ${total} 条</div>`; 
        return; 
    }
    let html = `<div style="display: flex; justify-content: center; align-items: center; gap: 10px; padding: 15px;">`;
    html += `<button class="btn-small" onclick="${fnName}(${current - 1})" ${current <= 1 ? 'disabled' : ''}>上一页</button>`;
    html += `<span>第 ${current} / ${pages} 页（共 ${total} 条）</span>`;
    html += `<button class="btn-small" onclick="${fnName}(${current + 1})" ${current >= pages ? 'disabled' : ''}>下一页</button>`;
    html += `</div>`;
    el.innerHTML = html;
}

// 静态工具函数（不依赖模态框的 HTML 转义 & 日期格式化）
function escapeHtmlStatic(text) {
    if (!text) return '';
    return String(text).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}
function formatDateTimeStatic(dateStr) {
    if (!dateStr) return '-';
    try {
        const d = new Date(dateStr);
        if (isNaN(d.getTime())) return '-';
        return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`;
    } catch(e) { return '-'; }
}



// 日期格式化函数
function formatDateTime(dateStr) {
    if (!dateStr) return '-';
    try {
        const date = new Date(dateStr);
        // 检查是否为有效日期
        if (isNaN(date.getTime()) || date.getFullYear() < 2000) {
            return '-';
        }
        const year = date.getFullYear();
        const month = String(date.getMonth() + 1).padStart(2, '0');
        const day = String(date.getDate()).padStart(2, '0');
        const hours = String(date.getHours()).padStart(2, '0');
        const minutes = String(date.getMinutes()).padStart(2, '0');
        return `${year}-${month}-${day} ${hours}:${minutes}`;
    } catch (e) {
        return '-';
    }
}

// 查看日志
function viewLog(scriptId) {
    // 先获取脚本的执行记录，然后显示最近一个非 NOT TEST 的日志
    fetch(`/api/scripts/${scriptId}/executions`)
        .then(res => res.json())
        .then(executions => {
            console.log('获取到执行记录:', executions);
            if (executions && executions.length > 0) {
                // 过滤掉 NOT TEST 的执行记录，找最近一个有实际结果的
                const validExecution = executions.find(e => e.status && e.status !== 'NOT TEST');
                if (validExecution) {
                    console.log('找到有效执行记录:', validExecution);
                    viewExecutionLog(scriptId, validExecution.id);
                } else {
                    alert('暂无有效执行记录（NOT TEST状态没有日志）');
                }
            } else {
                alert('暂无执行记录');
            }
        })
        .catch(err => {
            console.error('获取执行记录失败:', err);
            alert('获取执行记录失败');
        });
}

// 查看执行日志（复用 script_detail.html 中的函数）
function viewExecutionLog(scriptId, executionId) {
    fetch(`/api/scripts/${scriptId}/executions/${executionId}/log`)
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                // 创建弹窗显示日志
                let logContent = data.log_content || '暂无日志内容';
                
                // 尝试格式化 JSON
                if (data.log_type === 'json') {
                    try {
                        const jsonObj = JSON.parse(logContent);
                        logContent = JSON.stringify(jsonObj, null, 2);
                    } catch (e) {
                        // 保持原样
                    }
                }
                
                // 显示在弹窗中
                const modal = document.getElementById('log-modal');
                const content = document.getElementById('log-content');
                if (modal && content) {
                    content.textContent = logContent;
                    modal.style.display = 'block';
                } else {
                    // 如果没有弹窗，使用 alert 显示前500字符
                    alert(logContent.substring(0, 500) + (logContent.length > 500 ? '...' : ''));
                }
            } else {
                alert('获取日志失败: ' + (data.message || '未知错误'));
            }
        })
        .catch(err => {
            console.error('获取日志失败:', err);
            alert('获取日志失败');
        });
}

// 页面加载时初始化搜索框
document.addEventListener('DOMContentLoaded', function() {
    const searchInput = document.getElementById('script-search');
    if (searchInput) {
        searchInput.addEventListener('input', function(e) {
            if (searchTimeout) {
                clearTimeout(searchTimeout);
            }
            searchTimeout = setTimeout(function() {
                currentSearch = e.target.value.trim();
                loadNGAnalysis();
            }, 500);
        });
    }
    
    // 初始化加载维护人列表
    loadAssigneesForNG();
    
    // 检查URL参数， 如果有script_id则自动打开详情弹窗
    const urlParams = new URLSearchParams(window.location.search);
    const scriptIdParam = urlParams.get('script_id');
    if (scriptIdParam) {
        // 延迟一点时间，确保页面数据加载完成后打开详情弹窗
        setTimeout(function() {
            viewDetail(parseInt(scriptIdParam));
        }, 500);
    }
});

function loadVersions() {
    fetch('/api/versions')
        .then(res => res.json())
        .then(versions => {
            const select = document.getElementById('version-select');
            select.innerHTML = versions.map(v => 
                `<option value="${v}" ${v === currentVersion ? 'selected' : ''}>${v}</option>`
            ).join('');
        });
}

function changeVersion() {
    currentVersion = document.getElementById('version-select').value;
    currentCategory = '';
    currentTeam = '';
    currentMinFailRate = '';
    currentAssignee = '';  // 重置维护人过滤
    currentHasAssignee = '';
    document.getElementById('category-filter').value = '';
    if (document.getElementById('team-filter')) document.getElementById('team-filter').value = '';
    if (document.getElementById('fail-rate-filter')) document.getElementById('fail-rate-filter').value = '';
    if (document.getElementById('assignee-filter')) document.getElementById('assignee-filter').value = '';
    
    // 并行加载多个API，提高页面响应速度
    Promise.all([
        loadCategoryStats(),
        loadTeams(),
        loadAssigneesForNG(),  // 加载维护人列表
        loadNGAnalysis(),
        loadNGStats()
    ]).catch(err => console.error('并行加载失败:', err));
    
    // 单独加载统计图表（不阻塞主列表）
    loadExecutionQualityStats();
    loadStabilityStats();
}

function filterByCategory() {
    currentCategory = document.getElementById('category-filter').value;
    currentPage = 1;
    loadNGAnalysis();
}

function filterByTeam() {
    currentTeam = document.getElementById('team-filter').value;
    currentPage = 1;
    loadNGAnalysis();
}

function filterByFailRate() {
    currentMinFailRate = document.getElementById('fail-rate-filter').value;
    currentPage = 1;
    loadNGAnalysis();
}

// 维护人过滤
function filterByAssignee() {
    const select = document.getElementById('assignee-filter');
    const val = select ? select.value : '';
    if (val === '__unassigned__') {
        currentHasAssignee = 'false';
        currentAssignee = '';
    } else {
        currentHasAssignee = '';
        currentAssignee = val;
    }
    currentPage = 1;
    loadNGAnalysis();
}

// 加载维护人列表（用于待分析列表过滤）
function loadAssigneesForNG() {
    return fetch(`/api/scripts/assignees?version=${currentVersion}`)
        .then(res => res.json())
        .then(assignees => {
            const select = document.getElementById('assignee-filter');
            if (!select) return;
            select.innerHTML = '<option value="">全部</option><option value="__unassigned__">未指派</option>';
            assignees.forEach(name => {
                const option = document.createElement('option');
                option.value = name;
                option.textContent = name;
                select.appendChild(option);
            });
            // 恢复当前选中
            if (currentAssignee) select.value = currentAssignee;
            else if (currentHasAssignee === 'false') select.value = '__unassigned__';
        })
        .catch(err => console.error('加载维护人列表失败:', err));
}

// 加载高优分析维护人列表
function loadHighPriorityAssignees() {
    fetch(`/api/scripts/assignees?version=${currentVersion}`)
        .then(res => res.json())
        .then(assignees => {
            const select = document.getElementById('high-priority-assignee-filter');
            if (!select) return;
            const currentVal = select.value;
            select.innerHTML = '<option value="">全部</option><option value="__unassigned__">未指派</option>';
            assignees.forEach(name => {
                const option = document.createElement('option');
                option.value = name;
                option.textContent = name;
                select.appendChild(option);
            });
            // 恢复当前选中
            if (highPriorityFilters.assignee) select.value = highPriorityFilters.assignee;
            else if (highPriorityFilters.hasAssignee === 'false') select.value = '__unassigned__';
            else if (currentVal) select.value = currentVal;
        })
        .catch(err => console.error('加载高优分析维护人列表失败:', err));
}

// 加载已分析脚本维护人列表
function loadAnalyzedScriptAssignees() {
    fetch(`/api/scripts/assignees?version=${currentVersion}`)
        .then(res => res.json())
        .then(assignees => {
            const select = document.getElementById('analyzed-script-assignee-filter');
            if (!select) return;
            const currentVal = select.value;
            select.innerHTML = '<option value="">全部</option><option value="__unassigned__">未指派</option>';
            assignees.forEach(name => {
                const option = document.createElement('option');
                option.value = name;
                option.textContent = name;
                select.appendChild(option);
            });
            if (currentVal) select.value = currentVal;
        })
        .catch(err => console.error('加载已分析维护人列表失败:', err));
}

// 加载修复中维护人列表
function loadFixingAssignees() {
    fetch(`/api/scripts/assignees?version=${currentVersion}`)
        .then(res => res.json())
        .then(assignees => {
            const select = document.getElementById('fixing-assignee-filter');
            if (!select) return;
            const currentVal = select.value;
            select.innerHTML = '<option value="">全部</option><option value="__unassigned__">未指派</option>';
            assignees.forEach(name => {
                const option = document.createElement('option');
                option.value = name;
                option.textContent = name;
                select.appendChild(option);
            });
            if (currentVal) select.value = currentVal;
        })
        .catch(err => console.error('加载修复中维护人列表失败:', err));
}

// 加载已修复维护人列表
function loadFixedAssignees() {
    fetch(`/api/scripts/assignees?version=${currentVersion}`)
        .then(res => res.json())
        .then(assignees => {
            const select = document.getElementById('fixed-assignee-filter');
            if (!select) return;
            const currentVal = select.value;
            select.innerHTML = '<option value="">全部</option><option value="__unassigned__">未指派</option>';
            assignees.forEach(name => {
                const option = document.createElement('option');
                option.value = name;
                option.textContent = name;
                select.appendChild(option);
            });
            if (currentVal) select.value = currentVal;
        })
        .catch(err => console.error('加载已修复维护人列表失败:', err));
}

// 加载小组列表（返回Promise支持并行调用）
function loadTeams() {
    return fetch(`/api/ng-analysis/teams?version=${currentVersion}`)
        .then(res => res.json())
        .then(teams => {
            const select = document.getElementById('team-filter');
            if (!select) return;
            select.innerHTML = '<option value="">全部小组</option>' +
                teams.map(t => `<option value="${t}">${t}</option>`).join('');
            // 恢复当前选中
            if (currentTeam) select.value = currentTeam;
        })
        .catch(err => console.error('加载小组列表失败:', err));
}

function loadCategoryStats() {
    return fetch(`/api/failure-categories?version=${currentVersion}`)
        .then(res => res.json())
        .then(categories => {
            const container = document.getElementById('category-stats');
            if (categories.length === 0) {
                container.innerHTML = '<p style="color: #28a745;">暂无失败数据</p>';
                return;
            }
            
            // 更新筛选器
            const filter = document.getElementById('category-filter');
            const currentCategoryValue = filter.value; // 保存当前选择
            filter.innerHTML = '<option value="">全部</option>' + 
                categories.map(c => `<option value="${c.code}">${c.name} (${c.count})</option>`).join('');
            // 恢复之前的选择（如果该选项仍然存在）
            if (currentCategoryValue) {
                filter.value = currentCategoryValue;
            }
            
            // 显示分类统计 - 紧凑标签样式
            const total = categories.reduce((sum, c) => sum + c.count, 0);
            container.innerHTML = categories.map(cat => {
                const percentage = ((cat.count / total) * 100).toFixed(0);
                return `
                    <div class="category-item" onclick="filterCategory('${cat.code}')">
                        <div class="category-header">
                            <span class="category-badge category-${cat.code}">
                                ${cat.name}
                            </span>
                            <span class="category-count">${cat.count}</span>
                            <span style="color: #999; font-size: 0.85em;">${percentage}%</span>
                        </div>
                    </div>
                `;
            }).join('');
        });
}

function filterCategory(code) {
    currentCategory = code;
    document.getElementById('category-filter').value = code;
    loadNGAnalysis();
}

// 按钮事件绑定标志
let buttonEventsBound = false;

// 绑定按钮事件（只绑定一次）
function bindButtonEvents() {
    if (buttonEventsBound) {
        console.log('按钮事件已经绑定过，跳过');
        return;
    }
    
    const tbody = document.getElementById('ng-tbody');
    if (!tbody) {
        console.error('ng-tbody not found，无法绑定事件');
        return;
    }
    
    console.log('开始绑定按钮事件到 tbody');
    
    tbody.addEventListener('click', function(e) {
        console.log('tbody 被点击，目标元素:', e.target.tagName, e.target.className);
        
        // 找到最近的按钮
        const btn = e.target.closest('button');
        if (!btn) {
            console.log('点击的不是按钮，忽略');
            return;
        }
        
        console.log('找到按钮:', btn.className, 'data-script-id:', btn.dataset.scriptId);
        
        // 阻止事件冒泡，防止触发行的点击
        e.stopPropagation();
        e.preventDefault();
        
        if (btn.classList.contains('ng-analysis-btn')) {
            const scriptId = parseInt(btn.dataset.scriptId);
            const scriptName = btn.dataset.scriptName;
            const errorMsg = btn.dataset.errorMsg;
            console.log('点击NG分析按钮:', scriptId, scriptName);
            openNGAnalysisModal(scriptId, scriptName, errorMsg);
        } else if (btn.classList.contains('ng-fixed-btn')) {
            const scriptId = parseInt(btn.dataset.scriptId);
            const scriptName = btn.dataset.scriptName;
            console.log('点击修复按钮:', scriptId, scriptName);
            openNGFixedModal(scriptId, scriptName);
        } else if (btn.classList.contains('view-log-btn')) {
            const scriptId = parseInt(btn.dataset.scriptId);
            console.log('点击日志按钮:', scriptId);
            viewLog(scriptId);
        } else if (btn.classList.contains('assign-btn')) {
            const scriptId = parseInt(btn.dataset.scriptId);
            const scriptName = btn.dataset.scriptName;
            console.log('点击指派按钮:', scriptId, scriptName);
            assignTask(scriptId, scriptName);
        } else {
            console.log('按钮没有匹配的class');
        }
    });
    
    buttonEventsBound = true;
    console.log('按钮事件绑定成功');
}

function loadNGAnalysis() {
    // 不再每次加载列表时都调用loadNGStats，统计数据在changeVersion时已并行加载
    
    let url = `/api/ng-analysis?version=${currentVersion}&page=${currentPage}&per_page=30&exclude_analyzed=true`;
    if (currentCategory) {
        url += `&category=${currentCategory}`;
    }
    if (currentSearch) {
        url += `&search=${encodeURIComponent(currentSearch)}`;
    }
    if (currentTeam) {
        url += `&team=${encodeURIComponent(currentTeam)}`;
    }
    if (currentMinFailRate) {
        url += `&min_fail_rate=${currentMinFailRate}`;
    }
    // 维护人过滤
    if (currentAssignee) {
        url += `&assignee=${encodeURIComponent(currentAssignee)}`;
    }
    if (currentHasAssignee) {
        url += `&has_assignee=${encodeURIComponent(currentHasAssignee)}`;
    }
    
    console.log('Loading NG analysis from:', url);
    
    return fetch(url)
        .then(res => res.json())
        .then(response => {
            console.log('NG analysis response:', response);
            
            const data = response.items || response;  // 兼容新旧格式
            totalFailed = response.total || data.length;
            
            // 更新统计
            document.getElementById('total-failed').textContent = totalFailed;
            
            // 更新表格
            const tbody = document.getElementById('ng-tbody');
            if (data.length === 0) {
                tbody.innerHTML = '<tr><td colspan="11" style="text-align: center; color: #999;">暂无待分析的NG脚本</td></tr>';
                return;
            }
            
            const categoryNames = {
                'assertion_error': '断言失败',
                'timeout': '超时',
                'connection_error': '连接错误',
                'environment_error': '环境问题',
                'data_error': '数据问题',
                'script_error': '脚本错误',
                'unknown': '未知错误'
            };
            
            tbody.innerHTML = data.map(item => {
                const scriptId = item.script_id;
                const scriptNameEscaped = item.script_name.replace(/'/g, "\\'").replace(/"/g, '&quot;');
                const scriptName = item.script_name ? escapeHtmlStatic(item.script_name) : '-';
                const st = item.status || 'N/A';
                const statusBg = { 'OK': '#c8e6c9', 'NG': '#ffcdd2', 'ERROR': '#ffe0b2', 'NOT TEST': '#e3f2fd' };
                const statusColor = { 'OK': '#2e7d32', 'NG': '#c62828', 'ERROR': '#e65100', 'NOT TEST': '#1565c0' };
                const aiReason = item.ai_reason || item.analysis_reason || '';
                const reason = aiReason ? escapeHtmlStatic(aiReason).substring(0, 30) + (aiReason.length > 30 ? '...' : '') : '-';
                const analyzedPassRate = item.pass_rate || 0;
                const passRateColor = analyzedPassRate <= 30 ? '#dc3545' : (analyzedPassRate <= 70 ? '#ffc107' : '#28a745');
                const scriptAssignee = item.assignee || '';
                const recentExecs = (item.recent_executions || []).slice(0, 3).map(s => 
                    `<span style="display:inline-block;width:18px;height:18px;line-height:18px;text-align:center;border-radius:3px;font-size:10px;background:${s==='OK'?'#28a745':s==='NG'?'#dc3545':'#fd7e14'};color:#fff;">${s==='OK'?'O':s==='NG'?'N':'E'}</span>`
                ).join('');
                            
                return `<tr onclick="viewDetail(${scriptId})">
                    <td><a href="javascript:void(0)" onclick="event.stopPropagation(); viewDetail(${scriptId})" title="${scriptName}">${scriptName}</a></td>
                    <td><span style="display:inline-block;padding:2px 6px;border-radius:4px;font-size:0.8em;background:${statusBg[st]||'#eee'};color:${statusColor[st]||'#333'}">${st}</span></td>
                    <td>${item.ai_category ? (categoryNames[item.ai_category] || item.ai_category) : (item.category_name || '-')}</td>
                    <td>${item.team_name || '-'}</td>
                    <td>${scriptAssignee || '-'}</td>
                    <td>${item.ng_assignee || '-'}</td>
                    <td>${item.analyst || '-'}</td>
                    <td title="${aiReason ? escapeHtmlStatic(aiReason) : ''}">${reason}</td>
                    <td style="color:${passRateColor};font-weight:bold">${analyzedPassRate}%</td>
                    <td>${recentExecs}</td>
                    <td onclick="event.stopPropagation()">
                        <button class="btn-small" onclick="event.stopPropagation(); openNGAnalysisModal(${scriptId}, '${scriptNameEscaped}', '')" style="background:#17a2b8;padding:2px 5px;font-size:0.7em">分析</button>
                        <button class="btn-small" onclick="event.stopPropagation(); openNGFixedModal(${scriptId}, '${scriptNameEscaped}')" style="background:#28a745;padding:2px 5px;font-size:0.7em">修复</button>
                    </td>
                </tr>`}).join('');
            
            console.log('表格数据已渲染，准备绑定按钮事件');
            // 绑定按钮事件（延迟确保DOM更新完成）
            setTimeout(function() {
                console.log('setTimeout 执行，调用 bindButtonEvents');
                bindButtonEvents();
            }, 0);
            
            // 显示分页信息
            renderPagination('ng-pagination', response.total, response.pages, currentPage, 'loadPage');
        })
        .catch(error => {
            console.error('Error loading NG analysis:', error);
            document.getElementById('ng-tbody').innerHTML = '<tr><td colspan="11" style="text-align: center; color: #dc3545;">加载失败，请检查控制台</td></tr>';
        });
}

function loadPage(page) {
    if (page < 1) return;
    currentPage = page;
    loadNGAnalysis();
}

function viewDetail(scriptId) {
    // 在新标签页打开脚本详情页面
    window.open(`/script/${scriptId}`, '_blank');
}

function viewDetailModal(scriptId) {
    fetch(`/api/scripts/${scriptId}`)
        .then(res => res.json())
        .then(data => {
            const categoryNames = {
                'assertion_error': '断言失败',
                'timeout': '超时',
                'connection_error': '连接错误',
                'environment_error': '环境问题',
                'data_error': '数据问题',
                'script_error': '脚本错误',
                'unknown': '未知错误'
            };

            document.getElementById('modal-title').textContent = data.name;
            document.getElementById('modal-body').innerHTML = `
                <div class="script-info">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px;">
                        <div>
                            <p style="margin: 0;"><strong>状态:</strong> <span class="badge badge-${data.status}">${data.status}</span></p>
                            ${data.team_name ? `<p style="margin: 5px 0 0 0;"><strong>小组:</strong> <span class="badge" style="background-color: #6c757d;">${data.team_name}</span></p>` : ''}
                        </div>
                        <div style="display: flex; gap: 10px;">
                            <button class="btn-small" onclick="closeModal(); assignTask(${data.id}, '${data.name}');" style="background: #ff9800;">📋 指派任务</button>
                            <button class="btn-small" onclick="closeModal(); triggerAIAnalysisFromModal(${data.id}, '${data.name}');" style="background: #9c27b0;">🤖 AI分析</button>
                        </div>
                    </div>
                    ${data.ai_analysis ? `
                        <div style="background: #f8f9fa; padding: 10px; border-radius: 4px; margin: 10px 0; border-left: 3px solid #17a2b8;">
                            <strong>🤖 AI分析结果:</strong>
                            <p style="margin: 5px 0;"><strong>失败类别:</strong>
                                <span class="badge badge-category-${data.ai_analysis.category}">
                                    ${categoryNames[data.ai_analysis.category] || '未知'}
                                </span>
                            </p>
                            <p style="margin: 5px 0;"><strong>失败原因:</strong> ${data.ai_analysis.reason}</p>
                            <p style="margin: 5px 0;"><strong>修复建议:</strong> ${data.ai_analysis.suggestion}</p>
                            ${data.ai_analysis.is_script_related === false ? `
                                <p style="margin: 5px 0; color: #ff9800;"><strong>⚠</strong> 此错误与脚本代码无关</p>
                            ` : ''}
                            ${data.ai_analysis.error_code_location ? `
                                <p style="margin: 5px 0;"><strong>错误位置:</strong></p>
                                <pre style="background: #fff; padding: 8px; border-radius: 3px; margin: 5px 0; font-size: 0.85em; white-space: pre-wrap; word-wrap: break-word;">${data.ai_analysis.error_code_location}</pre>
                            ` : ''}
                            <p style="margin: 5px 0;"><strong>置信度:</strong> ${(data.ai_analysis.confidence * 100).toFixed(0)}%</p>
                        </div>
                    ` : (data.failure_category ? `
                        <p><strong>失败原因:</strong>
                            <span class="badge badge-category-${data.failure_category}">
                                ${categoryNames[data.failure_category] || '未知'}
                            </span>
                        </p>
                    ` : '')}
                    <p><strong>脚本路径:</strong> <code>${data.path || 'N/A'}</code></p>
                    <p><strong>执行时间:</strong> ${data.execution_time || 'N/A'} 秒</p>
                    <p><strong>最后运行:</strong> ${data.last_run ? new Date(data.last_run).toLocaleString('zh-CN') : 'N/A'}</p>
                    ${data.error_message ? `
                        <div class="error-box">
                            <strong>错误信息:</strong>
                            <pre>${data.error_message}</pre>
                        </div>
                    ` : ''}
                    ${data.test_point ? `
                        <p><strong>所属测试点:</strong> ${data.test_point.name}</p>
                        <button class="btn" onclick="viewTestPoint(${data.test_point.id})">查看测试点详情</button>
                    ` : ''}
                </div>

                ${data.assignments && data.assignments.length > 0 ? `
                    <h3 style="margin-top: 20px; margin-bottom: 10px;">任务指派记录</h3>
                    <table class="detail-table">
                        <thead>
                            <tr>
                                <th>处理人</th>
                                <th>优先级</th>
                                <th>状态</th>
                                <th>问题描述</th>
                                <th>指派时间</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${data.assignments.map(a => `
                                <tr>
                                    <td>${a.assignee}</td>
                                    <td>
                                        <span class="badge" style="background: ${
                                            a.priority === 'urgent' ? '#dc3545' :
                                            a.priority === 'high' ? '#ff9800' :
                                            a.priority === 'medium' ? '#ffc107' : '#28a745'
                                        }">${
                                            a.priority === 'urgent' ? '紧急' :
                                            a.priority === 'high' ? '高' :
                                            a.priority === 'medium' ? '中' : '低'
                                        }</span>
                                    </td>
                                    <td>
                                        <span class="badge" style="background: ${
                                            a.status === 'completed' ? '#28a745' :
                                            a.status === 'in_progress' ? '#17a2b8' :
                                            a.status === 'closed' ? '#6c757d' : '#ffc107'
                                        }">${
                                            a.status === 'completed' ? '已完成' :
                                            a.status === 'in_progress' ? '处理中' :
                                            a.status === 'closed' ? '已关闭' : '待处理'
                                        }</span>
                                    </td>
                                    <td style="max-width: 200px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;" title="${a.problem_description}">${a.problem_description}</td>
                                    <td>${new Date(a.assigned_at).toLocaleString('zh-CN')}</td>
                                </tr>
                            `).join('')}
                        </tbody>
                    </table>
                ` : ''}
                
                <h3 style="margin-top: 20px; margin-bottom: 15px;">执行历史</h3>
                <table class="detail-table">
                    <thead>
                        <tr>
                            <th>执行时间</th>
                            <th>状态</th>
                            <th>失败原因</th>
                            <th>耗时(s)</th>
                            <th>任务号</th>
                            <th>操作</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${data.executions && data.executions.length > 0 ? data.executions.map(e => `
                            <tr>
                                <td>${new Date(e.executed_at).toLocaleString('zh-CN')}</td>
                                <td><span class="badge badge-${e.status}">${e.status}</span></td>
                                <td>
                                    ${e.failure_category ? 
                                        `<span class="badge badge-category-${e.failure_category}">${categoryNames[e.failure_category] || '未知'}</span>` 
                                        : '<span style="color: #999;">-</span>'}
                                </td>
                                <td>${e.execution_time || 'N/A'}</td>
                                <td><code>${e.task_id || 'N/A'}</code></td>
                                <td>
                                    ${e.has_log ? 
                                        `<button class="btn-small" onclick="viewExecutionLog(${data.id}, ${e.id})">查看日志</button>
                                         <button class="btn-small" style="background: #ff9800; margin-left: 5px;" onclick="debugScript(${data.id}, ${e.id})">调试</button>
                                         <button class="btn-small" style="background: #17a2b8; margin-left: 5px;" onclick="openLogViewer('${encodeURIComponent(e.itc_feature_name || '')}', '${encodeURIComponent(e.task_id || '')}', '${encodeURIComponent(e.itc_script_id || '')}', '${encodeURIComponent(e.itc_log_file || '')}', ${e.itc_log_file && e.itc_log_file.endsWith('.xml') ? true : false})" title="跳转到日志查看器">跳转</button>
                                         <button class="btn-small" style="background: #007bff; margin-left: 5px;" onclick="openScriptPage('${e.itc_script_id || ''}')" title="跳转脚本">脚本</button>` 
                                        : '<span style="color: #999;">无日志</span>'}
                                </td>
                            </tr>
                        `).join('') : '<tr><td colspan="6" style="text-align: center; color: #999;">暂无执行记录</td></tr>'}
                    </tbody>
                </table>
            `;
            document.getElementById('detail-modal').style.display = 'block';
        });
}

function viewTestPoint(pointId) {
    fetch(`/api/test-points/${pointId}`)
        .then(res => res.json())
        .then(data => {
            document.getElementById('modal-title').textContent = data.name;
            document.getElementById('modal-body').innerHTML = `
                <p><strong>优先级:</strong> <span class="badge badge-${data.priority}">${data.priority || 'N/A'}</span></p>
                <p><strong>自动化状态:</strong> 
                    <span class="badge ${data.is_automated ? 'badge-pass' : 'badge-fail'}">
                        ${data.is_automated ? '已自动化' : '未自动化'}
                    </span>
                </p>
                <p><strong>所属规格点:</strong> ${data.specification.name} (${data.specification.module})</p>
                <h3>关联脚本</h3>
                <table class="detail-table">
                    <thead>
                        <tr>
                            <th>脚本名称</th>
                            <th>状态</th>
                            <th>耗时(s)</th>
                            <th>最后运行</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${data.scripts.map(s => `
                            <tr>
                                <td><a href="javascript:void(0)" onclick="viewDetail(${s.id})">${s.name}</a></td>
                                <td><span class="badge badge-${s.status}">${s.status || 'N/A'}</span></td>
                                <td>${s.execution_time || 'N/A'}</td>
                                <td>${s.last_run ? new Date(s.last_run).toLocaleString('zh-CN') : 'N/A'}</td>
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
            `;
            document.getElementById('detail-modal').style.display = 'block';
        });
}

function closeModal() {
    document.getElementById('detail-modal').style.display = 'none';
}

function viewExecutionLog(scriptId, executionId) {
    // 显示加载提示
    const loadingHtml = `
        <div style="text-align: center; padding: 40px;">
            <p>正在加载日志...</p>
        </div>
    `;
    document.getElementById('modal-title').textContent = '执行日志';
    document.getElementById('modal-body').innerHTML = loadingHtml;
    document.getElementById('detail-modal').style.display = 'block';
    
    // 获取日志
    fetch(`/api/scripts/${scriptId}/executions/${executionId}/log`)
        .then(res => res.json())
        .then(data => {
            console.log('收到日志数据:', data); // 调试信息
            
            if (data.success) {
                let logHtml = '';
                const execInfo = data.execution_info || {};
                
                // 检查是否是TCL结构化日志
                if (data.log_type === 'tcl_structured' && data.log_entries && Array.isArray(data.log_entries)) {
                    // TCL表格展示
                    logHtml = generateTCLLogTable(data.log_entries);
                } else {
                    // 普通文本日志
                    let formattedLog = '';
                    if (data.log_content !== null && data.log_content !== undefined) {
                        formattedLog = String(data.log_content);
                        
                        // 如果是JSON格式，尝试美化
                        if (data.log_type === 'json') {
                            try {
                                const jsonObj = JSON.parse(formattedLog);
                                formattedLog = JSON.stringify(jsonObj, null, 2);
                            } catch (e) {
                                // 保持原样
                            }
                        }
                        
                        // 高亮关键字
                        formattedLog = highlightLog(formattedLog);
                    }
                    
                    logHtml = `
                        <div class="log-container log-text">
                            <pre id="log-content" style="margin: 0; white-space: pre-wrap; word-wrap: break-word; font-size: 0.85em; line-height: 1.5;">${formattedLog}</pre>
                        </div>
                    `;
                }
                
                document.getElementById('modal-body').innerHTML = `
                    <div class="script-info">
                        <p><strong>脚本名称:</strong> ${execInfo.script_name || 'N/A'}</p>
                        <p><strong>执行状态:</strong> <span class="badge badge-${execInfo.status || 'unknown'}">${execInfo.status || 'unknown'}</span></p>
                        <p><strong>执行时间:</strong> ${execInfo.executed_at ? new Date(execInfo.executed_at).toLocaleString('zh-CN') : 'N/A'}</p>
                        <p><strong>耗时:</strong> ${execInfo.execution_time || 'N/A'} 秒</p>
                        <p><strong>执行器:</strong> ${execInfo.executor || 'N/A'} (${execInfo.executor_ip || 'N/A'})</p>
                        ${data.log_file ? `<p><strong>日志文件:</strong> <code>${data.log_file}</code></p>` : ''}
                        ${data.script_type ? `<p><strong>脚本类型:</strong> ${data.script_type.toUpperCase()}</p>` : ''}
                    </div>
                    
                    <div style="display: flex; justify-content: space-between; align-items: center; margin: 20px 0 10px 0;">
                        <h3 style="margin: 0;">日志内容</h3>
                        <button class="btn-small" onclick="copyLog()">复制日志</button>
                    </div>
                    ${logHtml}
                `;
            } else {
                document.getElementById('modal-body').innerHTML = `
                    <div class="error-box">
                        <strong>获取日志失败</strong>
                        <p>${data.error || '未知错误'}</p>
                        ${data.log_file ? `<p>日志文件: <code>${data.log_file}</code></p>` : ''}
                    </div>
                `;
            }
        })
        .catch(error => {
            console.error('获取日志失败:', error);
            document.getElementById('modal-body').innerHTML = `
                <div class="error-box">
                    <strong>获取日志失败</strong>
                    <p>${error.message}</p>
                </div>
            `;
        });
}

// 打开外部日志查看器
function openLogViewer(moduleNameEncoded, taskIdEncoded, scriptIdEncoded, logFileEncoded, isTcl) {
    // 解码参数
    const moduleName = decodeURIComponent(moduleNameEncoded);
    const taskId = decodeURIComponent(taskIdEncoded);
    const scriptId = decodeURIComponent(scriptIdEncoded);
    const logFile = decodeURIComponent(logFileEncoded);
    
    let viewerUrl;
    
    if (isTcl && logFile) {
        // TCL脚本：直接使用日志文件地址
        viewerUrl = logFile;
        // 确保有 http:// 前缀
        if (!viewerUrl.startsWith('http://') && !viewerUrl.startsWith('https://')) {
            viewerUrl = 'http://' + viewerUrl;
        }
    } else {
        // Python脚本：使用API地址
        if (!moduleName || !taskId || !scriptId) {
            alert('缺少必要的日志参数（模块名称、任务ID或脚本ID）');
            return;
        }
        
        const origin = 'https://rdtest.h3c.com';
        const dataRequestUrl = `${origin}/kong/RdTestiTCExecutorService/task/log?module=${moduleName}&taskId=${taskId}&scriptIds=${scriptId}`;
        viewerUrl = `${origin}/pytest-log-view/#/log-view?appType=RESTAPI&url=${encodeURIComponent(dataRequestUrl)}`;
    }
    
    window.open(viewerUrl, '_blank');
}

// 打开脚本页面
function openScriptPage(itcScriptId) {
    if (!itcScriptId) {
        alert('缺少ITC脚本ID');
        return;
    }
    const scriptUrl = `https://rdtest.h3c.com/wrapperview/script/index?scriptId=${itcScriptId}`;
    window.open(scriptUrl, '_blank');
}

function generateTCLLogTable(logEntries) {
    let html = `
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
    
    logEntries.forEach((entry, index) => {
        let levelColor = '#6c757d';
        const level = entry.level || '';
        if (level === 'warning') levelColor = '#ffc107';
        else if (level === 'error') levelColor = '#dc3545';
        else if (level === 'info') levelColor = '#17a2b8';
        
        let content = '';
        if (entry.content !== null && entry.content !== undefined) {
            content = String(entry.content);
            content = highlightLog(content);
        }
        
        html += `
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
    
    html += `
                </tbody>
            </table>
        </div>
    `;
    
    return html;
}

function highlightLog(logText) {
    // 确保logText是字符串
    if (logText === null || logText === undefined) {
        return '';
    }
    
    logText = String(logText);
    
    // 高亮关键词 - 使用更亮的颜色
    try {
        return logText
            // 错误相关 - 更亮的红色加粗
            .replace(/(ERROR|FAIL|FAILED|Exception|Traceback|failed|Error|AssertionError)/gi, '<span style="color: #ff6b6b; font-weight: bold;">$1</span>')
            // 成功相关 - 更亮的绿色加粗
            .replace(/(PASS|PASSED|SUCCESS|OK|Succeeded|success)/gi, '<span style="color: #51cf66; font-weight: bold;">$1</span>')
            // 警告相关 - 更亮的黄色加粗
            .replace(/(WARNING|WARN|Timeout|timeout)/gi, '<span style="color: #ffd43b; font-weight: bold;">$1</span>')
            // 信息相关 - 更亮的蓝色
            .replace(/(INFO|DEBUG|info|debug)/gi, '<span style="color: #74c0fc;">$1</span>')
            // 高亮特殊标记（已解码的base64内容）
            .replace(/\[(HTML|CMD|JSON|LINK)\]/gi, '<span style="color: #a78bfa; font-weight: bold;">[$1]</span>');
    } catch (e) {
        console.error('高亮日志失败:', e);
        return logText;
    }
}

function copyLog() {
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

loadVersions();
loadCategoryStats();
loadTeams();
loadAssigneesForNG();  // 加载维护人列表
loadNGStats();
loadExecutionQualityStats();
loadStabilityStats();
loadUsers(); // 预加载用户列表，用于NG分析弹窗

// 读取 URL 参数，决定初始显示哪个 Tab
(function initFromUrl() {
    const params = new URLSearchParams(window.location.search);
    const urlVersion = params.get('version');
    const urlNgStatus = params.get('ng_status');  // pending / analyzed / fixed / high_priority
    const urlCategory = params.get('category');
    const urlAssignee = params.get('assignee');  // 指派给某人
    const urlHasBugTicket = params.get('has_bug_ticket');  // BUG导致NG过滤

    if (urlVersion) {
        currentVersion = urlVersion;
        const sel = document.getElementById('version-select');
        if (sel) sel.value = urlVersion;
    }
    if (urlCategory) {
        currentCategory = urlCategory;
        analyzedFilters.category = urlCategory;  // 同时设置已分析过滤
    }
    
    // 设置assignee筛选
    if (urlAssignee) {
        analyzedFilters.assignee = urlAssignee;
    }
    
    // BUG导致NG过滤：跳转到已分析页面并应用过滤
    if (urlHasBugTicket === '1') {
        analyzedFilters.has_bug_ticket = '1';  // 设置BUG导致NG过滤
        setTimeout(() => {
            switchTab('analyzed');
            // 延迟设置分类过滤下拉框
            setTimeout(() => {
                const categoryFilter = document.getElementById('analyzed-category-filter');
                if (categoryFilter && urlCategory) {
                    categoryFilter.value = urlCategory;
                    filterAnalyzedByCategory();
                }
            }, 500);
        }, 100);
    } else if (urlNgStatus === 'analyzed' || urlNgStatus === 'fixed' || urlNgStatus === 'high-priority' || urlNgStatus === 'high_priority') {
        // 延迟执行以确保 DOM 已准备好
        // 兼容 underscore 和 hyphen 格式
        const targetTab = urlNgStatus === 'high_priority' ? 'high-priority' : urlNgStatus;
        setTimeout(() => {
            switchTab(targetTab);
            // 如果有assignee参数，设置筛选下拉框
            if (urlAssignee) {
                const assigneeFilter = document.getElementById('analyzed-assignee-filter');
                if (assigneeFilter) {
                    // 等待选项加载完成后设置值
                    setTimeout(() => {
                        assigneeFilter.value = urlAssignee;
                        filterAnalyzedByAssignee();
                    }, 500);
                }
            }
        }, 100);
    } else {
        // 默认加载待分析页面 - 使用 switchTab 统一处理
        setTimeout(() => {
            switchTab('pending');
        }, 100);
    }
})();


// 调试脚本功能已在 debug_helper.js 中定义（全局引入）
// 不需要在这里重复定义

// ==================== 任务指派功能 ====================

// 打开任务指派对话框
function assignTask(scriptId, scriptName) {
    document.getElementById('assign-script-id').value = scriptId;
    document.getElementById('assign-script-name').value = scriptName;
    document.getElementById('assign-assignee').value = '';
    document.getElementById('assign-priority').value = 'medium';
    document.getElementById('assign-problem').value = '';
    document.getElementById('assignment-modal').style.display = 'block';
}

// 关闭任务指派对话框
function closeAssignmentModal() {
    document.getElementById('assignment-modal').style.display = 'none';
}

// 提交任务指派
async function submitAssignment(event) {
    event.preventDefault();
    
    const data = {
        script_id: parseInt(document.getElementById('assign-script-id').value),
        assignee: document.getElementById('assign-assignee').value,
        assigner: 'web_user',  // 可以从登录信息获取
        priority: document.getElementById('assign-priority').value,
        problem_description: document.getElementById('assign-problem').value
    };
    
    try {
        const response = await fetch('/api/assignments/', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (result.success) {
            alert('任务指派成功！');
            closeAssignmentModal();
        } else {
            alert('指派失败: ' + result.error);
        }
    } catch (error) {
        console.error('提交任务指派失败:', error);
        alert('提交失败');
    }
}

// 点击模态框外部关闭 - 已移至文件末尾的统一事件处理

// ==================== AI分析功能 ====================

// 从模态框触发AI分析（关闭详情模态框后打开AI分析模态框）
async function triggerAIAnalysisFromModal(scriptId, scriptName) {
    document.getElementById('ai-analysis-modal').style.display = 'block';
    document.getElementById('ai-analysis-content').innerHTML = `
        <p>正在分析脚本 <strong>${scriptName}</strong> 的失败原因，请稍候...</p>
        <div style="text-align: center; padding: 20px;">
            <div style="border: 4px solid #f3f3f3; border-top: 4px solid #3498db; border-radius: 50%; width: 40px; height: 40px; animation: spin 1s linear infinite; margin: 0 auto;"></div>
        </div>
    `;
    
    try {
        const response = await fetch('/api/task-management/ai-analysis/trigger', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ script_id: scriptId })
        });
        
        const result = await response.json();
        
        if (result.error) {
            document.getElementById('ai-analysis-content').innerHTML = `
                <div class="error-box">
                    <strong>分析失败</strong>
                    <p>${result.error}</p>
                </div>
                <div style="text-align: right; margin-top: 15px;">
                    <button class="btn" onclick="closeAIAnalysisModal()">关闭</button>
                </div>
            `;
        } else {
            // 等待分析完成
            setTimeout(() => checkAnalysisStatus(scriptId, scriptName), 2000);
        }
    } catch (error) {
        console.error('触发AI分析失败:', error);
        document.getElementById('ai-analysis-content').innerHTML = `
            <div class="error-box">
                <strong>触发分析失败</strong>
                <p>${error.message}</p>
            </div>
            <div style="text-align: right; margin-top: 15px;">
                <button class="btn" onclick="closeAIAnalysisModal()">关闭</button>
            </div>
        `;
    }
}

// 检查分析状态
async function checkAnalysisStatus(scriptId, scriptName, attempts = 0) {
    if (attempts > 30) {  // 最多等待60秒
        document.getElementById('ai-analysis-content').innerHTML = `
            <div class="error-box">
                <strong>分析超时</strong>
                <p>AI分析时间过长，请稍后刷新页面查看结果</p>
            </div>
            <div style="text-align: right; margin-top: 15px;">
                <button class="btn" onclick="closeAIAnalysisModal()">关闭</button>
            </div>
        `;
        return;
    }
    
    try {
        const response = await fetch(`/api/scripts/${scriptId}`);
        const data = await response.json();
        
        if (data.ai_analysis) {
            // 分析完成，显示结果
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
            
            document.getElementById('ai-analysis-content').innerHTML = `
                <div style="background: #e3f2fd; padding: 15px; border-radius: 4px; border-left: 4px solid #2196F3;">
                    <h3 style="margin-top: 0;">🤖 AI分析结果</h3>
                    <p><strong>脚本名称:</strong> ${scriptName}</p>
                    <p><strong>失败类别:</strong> 
                        <span class="category-badge category-${data.ai_analysis.category}">
                            ${categoryNames[data.ai_analysis.category] || data.ai_analysis.category}
                        </span>
                    </p>
                    <p><strong>失败原因:</strong> ${data.ai_analysis.reason}</p>
                    <p><strong>修复建议:</strong> ${data.ai_analysis.suggestion}</p>
                    ${data.ai_analysis.is_script_related === false ? `
                        <p style="color: #ff9800;"><strong>⚠ 注意:</strong> 此错误与脚本代码无关，可能是环境、配置或网络问题</p>
                    ` : ''}
                    ${data.ai_analysis.error_code_location ? `
                        <p><strong>错误代码位置:</strong></p>
                        <pre style="background: #f5f5f5; padding: 10px; border-radius: 4px; white-space: pre-wrap; word-wrap: break-word;">${data.ai_analysis.error_code_location}</pre>
                    ` : ''}
                    <p><strong>置信度:</strong> ${(data.ai_analysis.confidence * 100).toFixed(0)}%</p>
                    <p style="font-size: 0.85em; color: #666;"><strong>分析时间:</strong> ${new Date(data.ai_analysis.analyzed_at).toLocaleString('zh-CN')}</p>
                </div>
                <div style="text-align: right; margin-top: 15px;">
                    <button class="btn" onclick="closeAIAnalysisModal(); loadNGAnalysis();">关闭并刷新</button>
                </div>
            `;
        } else {
            // 继续等待
            setTimeout(() => checkAnalysisStatus(scriptId, scriptName, attempts + 1), 2000);
        }
    } catch (error) {
        console.error('检查分析状态失败:', error);
        setTimeout(() => checkAnalysisStatus(scriptId, scriptName, attempts + 1), 2000);
    }
}

// 关闭AI分析对话框
function closeAIAnalysisModal() {
    document.getElementById('ai-analysis-modal').style.display = 'none';
}

// ==================== NG分析功能 ====================

// 加载NG分析统计（返回Promise支持并行调用）
function loadNGStats() {
    console.log('loadNGStats 被调用, currentVersion:', currentVersion);
    return fetch(`/api/ng-analysis/stats?version=${currentVersion}`)
        .then(res => {
            console.log('stats API 响应状态:', res.status);
            return res.json();
        })
        .then(data => {
            console.log('stats API 返回数据:', data);
            const totalEl = document.getElementById('total-failed');
            const pendingEl = document.getElementById('pending-analysis');
            const analyzedEl = document.getElementById('analyzed-count');
            const fixingEl = document.getElementById('fixing-count');
            const fixedEl = document.getElementById('fixed-count');
            const highPriorityEl = document.getElementById('high-priority-count');

            if (totalEl) totalEl.textContent = data.total_ng || 0;
            if (pendingEl) pendingEl.textContent = data.pending || 0;
            if (analyzedEl) analyzedEl.textContent = data.analyzed || 0;
            if (fixingEl) fixingEl.textContent = data.fixing || 0;
            if (fixedEl) fixedEl.textContent = data.fixed || 0;
            if (highPriorityEl) highPriorityEl.textContent = data.high_priority || 0;

            // 同步更新 Tab 徽章
            const tc1 = document.getElementById('tab-pending-count');
            const tc2 = document.getElementById('tab-analyzed-count');
            const tc3 = document.getElementById('tab-fixing-count');
            const tc4 = document.getElementById('tab-fixed-count');
            const tc5 = document.getElementById('tab-high-priority-count');
            if (tc1) tc1.textContent = data.pending || 0;
            if (tc2) tc2.textContent = data.analyzed || 0;
            if (tc3) tc3.textContent = data.fixing || 0;
            if (tc4) tc4.textContent = data.fixed || 0;
            if (tc5) tc5.textContent = data.high_priority || 0;
        })
        .catch(error => console.error('加载NG统计失败:', error));
}

// 加载NG分析原因分类
function loadNGCategories() {
    fetch('/api/ng-analysis/categories')
        .then(res => res.json())
        .then(categories => {
            ngCategories = categories;
            const select = document.getElementById('ng-category');
            if (select) {
                select.innerHTML = '<option value="">请选择分类</option>' +
                    categories.map(c => `<option value="${c.id}" data-name="${c.name}">${c.name}</option>`).join('');
            }
        })
        .catch(error => console.error('加载NG分类失败:', error));
}

// ==================== 用户列表功能 ====================
// ngUsers 变量已在文件开头声明

// 加载用户列表（返回Promise）
function loadUsers() {
    return fetch('/api/users/select-list')
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                ngUsers = data.users || [];
                console.log('加载用户列表成功:', ngUsers.length, '个用户');
                // 渲染下拉列表
                renderUserDropdown('ng-assignee', ngUsers);
                return ngUsers;
            } else {
                console.error('加载用户列表失败:', data.message);
                return [];
            }
        })
        .catch(error => {
            console.error('加载用户列表失败:', error);
            return [];
        });
}

// 渲染用户下拉列表
function renderUserDropdown(fieldId, users) {
    console.log('renderUserDropdown:', fieldId, 'users:', users.length);
    const dropdown = document.getElementById(fieldId + '-dropdown');
    if (!dropdown) return;
    
    if (users.length === 0) {
        dropdown.innerHTML = '<div style="padding: 10px; color: #999; text-align: center;">无匹配用户</div>';
        return;
    }
    
    dropdown.innerHTML = users.map(u => 
        `<div class="user-option" onmousedown="event.preventDefault(); event.stopPropagation(); selectUser('${fieldId}', '${u.username}', '${u.display}')" 
              style="padding: 8px 12px; cursor: pointer; border-bottom: 1px solid #eee;"
              onmouseover="this.style.background='#f5f5f5'" 
              onmouseout="this.style.background='white'">
            ${u.display}
        </div>`
    ).join('');
}

// 显示用户下拉列表
function showUserDropdown(fieldId) {
    console.log('showUserDropdown called:', fieldId, 'ngUsers.length:', ngUsers.length);
    const dropdown = document.getElementById(fieldId + '-dropdown');
    if (dropdown) {
        dropdown.style.display = 'block';
        // 如果用户列表为空，先加载
        if (ngUsers.length === 0) {
            loadUsers().then(() => {
                renderUserDropdown(fieldId, ngUsers);
            });
        } else {
            renderUserDropdown(fieldId, ngUsers);
        }
    }
}

// 隐藏用户下拉列表
function hideUserDropdown(fieldId) {
    const dropdown = document.getElementById(fieldId + '-dropdown');
    if (dropdown) {
        dropdown.style.display = 'none';
    }
}

// 过滤用户列表
function filterUserList(fieldId) {
    console.log('filterUserList called:', fieldId, 'ngUsers.length:', ngUsers.length);
    const searchInput = document.getElementById(fieldId + '-search');
    const dropdown = document.getElementById(fieldId + '-dropdown');
    
    if (!searchInput || !dropdown) return;
    
    // 如果用户列表为空，先加载然后重新执行过滤
    if (ngUsers.length === 0) {
        loadUsers().then(() => {
            filterUserList(fieldId);
        });
        return;
    }
    
    const keyword = searchInput.value.toLowerCase().trim();
    dropdown.style.display = 'block';
    
    if (!keyword) {
        renderUserDropdown(fieldId, ngUsers);
        return;
    }
    
    const filtered = ngUsers.filter(u => 
        u.username.toLowerCase().includes(keyword) || 
        u.real_name.toLowerCase().includes(keyword) ||
        u.display.toLowerCase().includes(keyword)
    );
    
    renderUserDropdown(fieldId, filtered);
}

// 选择用户
function selectUser(fieldId, username, display) {
    const searchInput = document.getElementById(fieldId + '-search');
    const hiddenInput = document.getElementById(fieldId);
    
    if (searchInput) searchInput.value = display;
    if (hiddenInput) hiddenInput.value = username;
    
    hideUserDropdown(fieldId);
}

// 点击其他地方关闭下拉列表
document.addEventListener('click', function(e) {
    if (!e.target.closest('.user-select-container')) {
        document.querySelectorAll('.user-dropdown').forEach(d => d.style.display = 'none');
    }
});

// 打开NG分析弹窗
function openNGAnalysisModal(scriptId, scriptName, errorMessage) {
    console.log('openNGAnalysisModal called:', scriptId, scriptName);
    
    const modal = document.getElementById('ng-analysis-modal');
    if (!modal) {
        console.error('NG分析弹窗元素未找到');
        return;
    }
    
    // 设置基本值
    document.getElementById('ng-script-id').value = scriptId;
    document.getElementById('ng-script-name').value = scriptName || '';
    document.getElementById('ng-team').value = '';
    document.getElementById('ng-assignee').value = '';
    const assigneeSearch = document.getElementById('ng-assignee-search');
    if (assigneeSearch) assigneeSearch.value = '';
    document.getElementById('ng-analyst').value = '';
    document.getElementById('ng-reason').value = '';
    document.getElementById('ng-suggestion').value = '';
    // 重置BUG问题单号
    const bugTicketEl = document.getElementById('ng-bug-ticket');
    if (bugTicketEl) { bugTicketEl.value = ''; bugTicketEl.required = false; }
    const bugTicketContainer = document.getElementById('bug-ticket-container');
    if (bugTicketContainer) bugTicketContainer.style.display = 'none';
    
    // 加载分类
    loadNGCategories();
    
    // 加载用户列表
    loadUsers();
    modal.style.display = 'block';
    console.log('NG分析弹窗已打开');
}

// 关闭NG分析弹窗
function closeNGAnalysisModal() {
    document.getElementById('ng-analysis-modal').style.display = 'none';
}

// 提交NG分析
async function submitNGAnalysis(event) {
    event.preventDefault();
    
    const categorySelect = document.getElementById('ng-category');
    const selectedOption = categorySelect.options[categorySelect.selectedIndex];
    const categoryName = selectedOption ? selectedOption.dataset.name || selectedOption.text : '';
    
    // 检查是否选择了BUG分类，如果是则验证BUG单号
    const isBugCategory = categoryName.toLowerCase().includes('bug');
    const bugTicketInput = document.getElementById('ng-bug-ticket');
    const bugTicket = bugTicketInput ? bugTicketInput.value.trim() : '';
    
    if (isBugCategory && !bugTicket) {
        alert('选择BUG原因分类时必须填写BUG问题单号');
        return;
    }
    
    const data = {
        script_id: parseInt(document.getElementById('ng-script-id').value),
        category_id: categorySelect.value ? parseInt(categorySelect.value) : null,
        category_name: categoryName,
        team_name: document.getElementById('ng-team').value,
        assignee: document.getElementById('ng-assignee').value,
        analyst: document.getElementById('ng-analyst').value,
        analysis_reason: document.getElementById('ng-reason').value,
        suggestion: document.getElementById('ng-suggestion').value,
        bug_ticket: bugTicket
    };
    
    try {
        const response = await fetch('/api/ng-analysis/submit', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(data)
        });
        
        // 检查响应内容类型
        const contentType = response.headers.get('content-type');
        if (!contentType || !contentType.includes('application/json')) {
            // 如果不是JSON，读取文本内容显示错误
            const text = await response.text();
            console.error('服务器返回非JSON响应:', text.substring(0, 500));
            alert('服务器错误，请查看控制台');
            return;
        }
        
        const result = await response.json();
        
        if (result.success) {
            alert('NG分析已保存！');
            closeNGAnalysisModal();
            loadNGAnalysis();  // 刷新列表
        } else {
            alert('保存失败: ' + result.message);
        }
    } catch (error) {
        console.error('提交NG分析失败:', error);
        alert('提交失败: ' + error.message);
    }
}

// ==================== NG修复完成功能 ====================

// 打开修复完成弹窗
function openNGFixedModal(scriptId, scriptName) {
    console.log('openNGFixedModal called:', scriptId, scriptName);
    
    const modal = document.getElementById('ng-fixed-modal');
    if (!modal) {
        console.error('修复完成弹窗元素未找到');
        return;
    }
    
    // 先加载过滤选项（确保下拉框有数据）
    loadFixedFilterOptions();
    
    modal.style.display = 'block';
    
    const scriptIdEl = document.getElementById('fix-script-id');
    const scriptNameEl = document.getElementById('fix-script-name');
    const fixTypeEl = document.getElementById('fix-type');
    const fixerEl = document.getElementById('fix-fixer');
    const teamEl = document.getElementById('fix-team');
    const descEl = document.getElementById('fix-description');
    const bugTicketEl = document.getElementById('fix-bug-ticket');
    
    if (scriptIdEl) scriptIdEl.value = scriptId;
    if (scriptNameEl) scriptNameEl.value = scriptName || '';
    if (fixTypeEl) fixTypeEl.value = 'script_fix';    
    // 默认填充当前用户的修复人和小组
    if (typeof currentUser !== 'undefined' && currentUser) {
        if (fixerEl) fixerEl.value = currentUser.username || currentUser.real_name || '';        if (teamEl) teamEl.value = currentUser.team || '';    } else {
        if (fixerEl) fixerEl.value = '';        if (teamEl) teamEl.value = '';    }
    if (descEl) descEl.value = '';
    if (bugTicketEl) {
        bugTicketEl.value = '';
        bugTicketEl.required = false;
    }
    
    // 隐藏BUG问题单号输入框
    const bugTicketContainer = document.getElementById('bug-ticket-fix-container');
    if (bugTicketContainer) bugTicketContainer.style.display = 'none';
    
    // 重置Gerrit链接显示
    toggleGerritInput();
}

// 关闭修复完成弹窗
function closeNGFixedModal() {
    document.getElementById('ng-fixed-modal').style.display = 'none';
}

// 切换Gerrit链接输入框显示/必填
function toggleGerritInput() {
    const fixType = document.getElementById('fix-type').value;
    const gerritContainer = document.getElementById('gerrit-url-container');
    const gerritInput = document.getElementById('fix-gerrit-url');
    const bugTicketContainer = document.getElementById('bug-ticket-fix-container');
    const bugTicketInput = document.getElementById('fix-bug-ticket');
    
    // 处理BUG修复类型
    if (fixType === 'bug_fix') {
        if (bugTicketContainer) bugTicketContainer.style.display = 'block';
        if (bugTicketInput) bugTicketInput.required = true;
        // BUG修复不需要Gerrit链接
        if (gerritContainer) gerritContainer.style.display = 'none';
        if (gerritInput) gerritInput.required = false;
    } else if (fixType === 'env_fix') {
        // 环境修复不需要Gerrit链接和BUG单号
        if (bugTicketContainer) bugTicketContainer.style.display = 'none';
        if (bugTicketInput) {
            bugTicketInput.required = false;
            bugTicketInput.value = '';
        }
        if (gerritContainer) gerritContainer.style.display = 'none';
        if (gerritInput) gerritInput.required = false;
    } else {
        // 其他修复类型需要Gerrit链接，不需要BUG单号
        if (bugTicketContainer) bugTicketContainer.style.display = 'none';
        if (bugTicketInput) {
            bugTicketInput.required = false;
            bugTicketInput.value = '';
        }
        if (gerritContainer) gerritContainer.style.display = 'block';
        if (gerritInput) gerritInput.required = true;
    }
}

// 提交修复完成
async function submitNGFixed(event) {
    event.preventDefault();
    
    const fixType = document.getElementById('fix-type').value;
    const gerritUrl = document.getElementById('fix-gerrit-url').value.trim();
    const bugTicket = document.getElementById('fix-bug-ticket').value.trim();
    
    // BUG修复必须填写问题单号
    if (fixType === 'bug_fix' && !bugTicket) {
        alert('BUG修复必须填写BUG问题单号！');
        return;
    }
    
    // 非环境问题且非BUG修复必须填写Gerrit链接
    if (fixType !== 'env_fix' && fixType !== 'bug_fix' && !gerritUrl) {
        alert('非环境问题必须填写Gerrit评审链接！');
        return;
    }
    
    // 验证Gerrit链接格式（支持带或不带8080端口号）
    if (gerritUrl && !gerritUrl.match(/^http:\/\/10\.99\.72\.149(:8080)?\/c\/[^\/]+\/\+\/\d+$/)) {
        alert('Gerrit链接格式不正确，应为: http://10.99.72.149/c/项目名/+/数字 或 http://10.99.72.149:8080/c/项目名/+/数字');
        return;
    }
    
    const data = {
        script_id: parseInt(document.getElementById('fix-script-id').value),
        fix_type: fixType,
        fixer: document.getElementById('fix-fixer').value,
        team_name: document.getElementById('fix-team').value,
        fix_description: document.getElementById('fix-description').value,
        gerrit_url: gerritUrl || null,
        bug_ticket: bugTicket || null
    };
    
    try {
        const response = await fetch('/api/ng-fixed/submit', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (result.success) {
            alert('修复记录已保存！');
            closeNGFixedModal();
            loadNGAnalysis();  // 刷新列表
        } else {
            alert('保存失败: ' + result.message);
        }
    } catch (error) {
        console.error('提交修复记录失败:', error);
        alert('提交失败');
    }
}

// 更新模态框关闭事件
window.onclick = function(event) {
    const detailModal = document.getElementById('detail-modal');
    if (event.target === detailModal) {
        closeModal();
    }
    
    const assignmentModal = document.getElementById('assignment-modal');
    if (event.target === assignmentModal) {
        closeAssignmentModal();
    }
    
    const aiModal = document.getElementById('ai-analysis-modal');
    if (event.target === aiModal) {
        closeAIAnalysisModal();
    }
    
    const ngAnalysisModal = document.getElementById('ng-analysis-modal');
    if (event.target === ngAnalysisModal) {
        closeNGAnalysisModal();
    }
    
    const ngFixedModal = document.getElementById('ng-fixed-modal');
    if (event.target === ngFixedModal) {
        closeNGFixedModal();
    }
}

// ==================== 已修复页面过滤功能 ====================

// 加载已修复过滤选项
function loadFixedFilterOptions() {
    fetch(`/api/ng-fixed/filter-options?version=${currentVersion}`)
        .then(res => res.json())
        .then(data => {
            fixedFilterOptions = data;
            
            // 更新修复人下拉框 - 现在是可搜索输入框，不需要填充选项
            // 只需要保存修复人列表供搜索使用
            const fixerInput = document.getElementById('fixed-fixer-filter');
            if (fixerInput && data.fixers) {
                fixedFilterOptions.fixers = data.fixers;
            }
            
            // 更新修复类型下拉框
            const typeSelect = document.getElementById('fixed-fix-type-filter');
            if (typeSelect) {
                const currentFixType = typeSelect.value; // 保存当前选择
                typeSelect.innerHTML = '<option value="">全部类型</option>' +
                    data.fix_types.map(t => `<option value="${escapeHtmlStatic(t)}">${escapeHtmlStatic(t)}</option>`).join('');
                // 恢复之前的选择（如果该选项仍然存在）
                if (currentFixType) {
                    typeSelect.value = currentFixType;
                }
            }
            
            // 更新责任小组下拉框
            const teamSelect = document.getElementById('fixed-team-filter');
            if (teamSelect) {
                const currentTeam = teamSelect.value; // 保存当前选择
                teamSelect.innerHTML = '<option value="">全部小组</option>' +
                    data.teams.map(t => `<option value="${escapeHtmlStatic(t)}">${escapeHtmlStatic(t)}</option>`).join('');
                // 恢复之前的选择（如果该选项仍然存在）
                if (currentTeam) {
                    teamSelect.value = currentTeam;
                }
            }
            
            // 更新评审状态下拉框
            const statusSelect = document.getElementById('fixed-gerrit-status-filter');
            if (statusSelect) {
                const currentStatus = statusSelect.value; // 保存当前选择
                statusSelect.innerHTML = '<option value="">全部状态</option>' +
                    data.gerrit_statuses.map(s => `<option value="${escapeHtmlStatic(s)}">${escapeHtmlStatic(s)}</option>`).join('');
                // 恢复之前的选择（如果该选项仍然存在）
                if (currentStatus) {
                    statusSelect.value = currentStatus;
                }
            }
        });
}

// 已修复过滤变更
function onFixedFilterChange() {
    fixedFilters.fixer = document.getElementById('fixed-fixer-filter')?.value || '';
    fixedFilters.gerrit_status = document.getElementById('fixed-gerrit-status-filter')?.value || '';
    fixedFilters.fix_type = document.getElementById('fixed-fix-type-filter')?.value || '';
    fixedFilters.team = document.getElementById('fixed-team-filter')?.value || '';
    fixedFilters.script_name = document.getElementById('fixed-script-search')?.value || '';
    fixedPage = 1;
    loadFixedRecords();
}

// 批量刷新Gerrit状态
function batchRefreshGerritStatus(statusType) {
    const msg = statusType === 'fixing' ? '确定要批量刷新修复中记录的Gerrit评审状态吗？' : '确定要批量刷新所有未完成的Gerrit评审状态吗？';
    if (!confirm(msg)) {
        return;
    }
    
    const btn = event.target;
    btn.disabled = true;
    btn.textContent = '刷新中...';
    
    fetch('/api/ng-fixed/batch-refresh-gerrit', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({version: currentVersion, status_type: statusType || 'all'})
    })
        .then(res => res.json())
        .then(data => {
            btn.disabled = false;
            btn.textContent = '批量刷新Gerrit状态';
            
            if (data.success) {
                alert(`刷新完成！更新了 ${data.updated} 条记录，失败 ${data.failed} 条`);
                // 根据statusType刷新对应的列表
                if (statusType === 'fixing') {
                    loadFixingRecords();
                } else {
                    loadFixedRecords();
                }
                // 同时更新统计
                loadNGStats();
            } else {
                alert('刷新失败: ' + (data.message || '未知错误'));
            }
        })
        .catch(err => {
            btn.disabled = false;
            btn.textContent = '批量刷新Gerrit状态';
            alert('刷新失败: ' + err.message);
        });
}

// ==================== 已分析页面过滤功能 ====================

// 加载已分析过滤选项
function loadAnalyzedFilterOptions() {
    fetch(`/api/ng-analysis/filter-options?version=${currentVersion}`)
        .then(res => res.json())
        .then(data => {
            analyzedFilterOptions = data;
            
            // 更新修改人下拉框 - 现在是可搜索输入框，不需要填充选项
            const assigneeInput = document.getElementById('analyzed-assignee-filter');
            if (assigneeInput && data.assignees) {
                analyzedFilterOptions.assignees = data.assignees;
            }
            
            // 更新分析人下拉框 - 现在是可搜索输入框，不需要填充选项
            const analystInput = document.getElementById('analyzed-analyst-filter');
            if (analystInput && data.analysts) {
                analyzedFilterOptions.analysts = data.analysts;
            }
            
            // 更新责任小组下拉框
            const teamSelect = document.getElementById('analyzed-team-filter');
            if (teamSelect) {
                const currentTeam = teamSelect.value; // 保存当前选择
                teamSelect.innerHTML = '<option value="">全部小组</option>' +
                    data.teams.map(t => `<option value="${escapeHtmlStatic(t)}">${escapeHtmlStatic(t)}</option>`).join('');
                // 恢复之前的选择（如果该选项仍然存在）
                if (currentTeam) {
                    teamSelect.value = currentTeam;
                }
            }
            
            // 更新原因分类下拉框
            const categorySelect = document.getElementById('analyzed-category-filter');
            if (categorySelect) {
                const currentCategory = categorySelect.value; // 保存当前选择
                categorySelect.innerHTML = '<option value="">全部分类</option>' +
                    data.categories.map(c => `<option value="${escapeHtmlStatic(c)}">${escapeHtmlStatic(c)}</option>`).join('');
                // 恢复之前的选择（如果该选项仍然存在）
                if (currentCategory) {
                    categorySelect.value = currentCategory;
                }
            }
        });
}

// 已分析过滤变更
function onAnalyzedFilterChange() {
    analyzedFilters.assignee = document.getElementById('analyzed-assignee-filter')?.value || '';
    analyzedFilters.analyst = document.getElementById('analyzed-analyst-filter')?.value || '';
    analyzedFilters.team = document.getElementById('analyzed-team-filter')?.value || '';
    analyzedFilters.category = document.getElementById('analyzed-category-filter')?.value || '';
    analyzedFilters.script_name = document.getElementById('analyzed-script-search')?.value || '';
    analyzedPage = 1;
    loadAnalyzedRecordsWithFilters();
}

// 带过滤参数的已分析记录加载
function loadAnalyzedRecordsWithFilters(page) {
    if (page) analyzedPage = page;
    
    // 构建URL，添加过滤参数
    // BUG导致NG过滤时不限制status（包括analyzed和fixing）
    let url = `/api/ng-analysis/records?version=${currentVersion}&page=${analyzedPage}&per_page=50`;
    // 只在非BUG导致NG过滤时传递status=analyzed
    if (!analyzedFilters.has_bug_ticket) {
        url += `&status=analyzed`;
    }
    if (analyzedFilters.assignee) url += `&assignee=${encodeURIComponent(analyzedFilters.assignee)}`;
    if (analyzedFilters.analyst) url += `&analyst=${encodeURIComponent(analyzedFilters.analyst)}`;
    if (analyzedFilters.team) url += `&team=${encodeURIComponent(analyzedFilters.team)}`;
    if (analyzedFilters.category) url += `&category=${encodeURIComponent(analyzedFilters.category)}`;
    if (analyzedFilters.script_name) url += `&script_name=${encodeURIComponent(analyzedFilters.script_name)}`;
    if (analyzedFilters.has_bug_ticket) url += `&has_bug_ticket=${encodeURIComponent(analyzedFilters.has_bug_ticket)}`;
    
    const tbody = document.getElementById('analyzed-tbody');
    tbody.innerHTML = '<tr><td colspan="10" style="text-align:center;color:#999;">正在加载...</td></tr>';

    fetch(url)
        .then(res => res.json())
        .then(data => {
            if (!data.items || data.items.length === 0) {
                tbody.innerHTML = '<tr><td colspan="10" style="text-align:center;color:#999;">暂无已分析记录</td></tr>';
                document.getElementById('analyzed-pagination').innerHTML = '';
                analyzedData = [];
                return;
            }
            analyzedData = data.items;
            renderAnalyzedRecordsFromServer(data.total, data.pages);
        })
        .catch(err => {
            console.error('加载已分析记录失败:', err);
            tbody.innerHTML = '<tr><td colspan="10" style="text-align:center;color:#dc3545;">加载失败</td></tr>';
        });
}

// 脚本列表页面 - 使用原生JavaScript
let currentPage = 1;
let currentFilters = {};
let searchTimeout = null; // 用于防抖

// 页面加载时初始化
document.addEventListener('DOMContentLoaded', function() {
    // 从URL参数获取筛选条件
    const urlParams = new URLSearchParams(window.location.search);
    const version = urlParams.get('version') || 'V9';
    const status = urlParams.get('status') || '';
    const team = urlParams.get('team') || '';
    const executionType = urlParams.get('execution_type') || '';
    const failureCategory = urlParams.get('failure_category') || '';
    const ngAnalysisStatus = urlParams.get('ng_analysis_status') || '';
    const search = urlParams.get('search') || '';
    const assigneeRaw = urlParams.get('assignee') || '';  // 具体维护人
    const hasAssignee = urlParams.get('has_assignee') || '';  // true/false/''
    // select 统一值：__unassigned__ 代表未指派，其他字符串代表具体维护人
    let assigneeSelectVal = '';
    if (hasAssignee === 'false') {
        assigneeSelectVal = '__unassigned__';
    } else if (assigneeRaw) {
        assigneeSelectVal = assigneeRaw;
    }
    
    // 先加载版本列表
    loadVersions(version);
    
    // 设置其他筛选器
    document.getElementById('statusFilter').value = status;
    document.getElementById('executionTypeFilter').value = executionType;
    document.getElementById('failureCategoryFilter').value = failureCategory;
    document.getElementById('ngAnalysisStatusFilter').value = ngAnalysisStatus;
    document.getElementById('scriptSearch').value = search;
    
    // 设置当前筛选条件（assignee / has_assignee 由 select 值推导）
    currentFilters = {
        version: version,
        status: status,
        team: team,
        execution_type: executionType,
        failure_category: failureCategory,
        ng_analysis_status: ngAnalysisStatus,
        search: search
    };
    applyAssigneeFilter(assigneeSelectVal);
    
    // 加载小组列表
    loadTeams(version, team);
    // 加载维护人列表
    loadAssignees(version, assigneeSelectVal);
    
    // 加载脚本列表
    loadScripts(1);
    
    // 绑定搜索框事件（使用防抖）
    document.getElementById('scriptSearch').addEventListener('input', function(e) {
        // 清除之前的定时器
        if (searchTimeout) {
            clearTimeout(searchTimeout);
        }
        
        // 设置新的定时器，500ms后执行搜索
        searchTimeout = setTimeout(function() {
            currentFilters.search = e.target.value.trim();
            loadScripts(1);
        }, 500);
    });
    
    // 绑定筛选器变化事件
    ['versionFilter', 'statusFilter', 'teamFilter', 'executionTypeFilter', 'failureCategoryFilter', 'ngAnalysisStatusFilter', 'assigneeFilter'].forEach(id => {
        document.getElementById(id).addEventListener('change', function() {
            const newVersion = document.getElementById('versionFilter').value;
            const oldVersion = currentFilters.version;
            
            currentFilters = {
                version: newVersion,
                status: document.getElementById('statusFilter').value,
                team: document.getElementById('teamFilter').value,
                execution_type: document.getElementById('executionTypeFilter').value,
                failure_category: document.getElementById('failureCategoryFilter').value,
                ng_analysis_status: document.getElementById('ngAnalysisStatusFilter').value,
                search: document.getElementById('scriptSearch').value.trim()
            };
            // 同步维护人过滤
            applyAssigneeFilter(document.getElementById('assigneeFilter').value);
            
            // 如果版本改变，重新加载小组列表和维护人列表
            if (newVersion !== oldVersion) {
                loadTeams(newVersion, '');
                loadAssignees(newVersion, '');
            }
            
            loadScripts(1);
        });
    });
});

// 根据 select 值设置 currentFilters 中的 assignee / has_assignee
// select value: '' 全部 / '__unassigned__' 未指派 / '<name>' 具体维护人
function applyAssigneeFilter(selectVal) {
    delete currentFilters.assignee;
    delete currentFilters.has_assignee;
    if (selectVal === '__unassigned__') {
        currentFilters.has_assignee = 'false';
    } else if (selectVal) {
        currentFilters.assignee = selectVal;
    }
}

// 加载维护人列表（从 distinct test_scripts.assignee 查询）
function loadAssignees(version, selectedAssignee) {
    fetch(`/api/scripts/assignees?version=${encodeURIComponent(version)}`)
        .then(response => response.json())
        .then(assignees => {
            const assigneeFilter = document.getElementById('assigneeFilter');
            if (!assigneeFilter) return;
            // 保留「全部」和「未指派」两个静态选项
            assigneeFilter.innerHTML = '<option value="">全部</option><option value="__unassigned__">未指派</option>';
            assignees.forEach(name => {
                const option = document.createElement('option');
                option.value = name;
                option.textContent = name;
                if (name === selectedAssignee) {
                    option.selected = true;
                }
                assigneeFilter.appendChild(option);
            });
            // 如果选中的是未指派，手动选中
            if (selectedAssignee === '__unassigned__') {
                assigneeFilter.value = '__unassigned__';
            }
        })
        .catch(error => console.error('加载维护人列表失败:', error));
}

// 加载版本列表
function loadVersions(selectedVersion) {
    fetch('/api/versions')
        .then(response => response.json())
        .then(versions => {
            const versionFilter = document.getElementById('versionFilter');
            versionFilter.innerHTML = '';
            
            versions.forEach(version => {
                const option = document.createElement('option');
                option.value = version;
                option.textContent = version;
                if (version === selectedVersion) {
                    option.selected = true;
                }
                versionFilter.appendChild(option);
            });
            
            // 如果选中的版本不在列表中，使用第一个版本
            if (versions.length > 0 && !versions.includes(selectedVersion)) {
                currentFilters.version = versions[0];
                versionFilter.value = versions[0];
            }
        })
        .catch(error => console.error('加载版本列表失败:', error));
}

// 加载小组列表
function loadTeams(version, selectedTeam) {
    fetch(`/api/dashboard/team-stats?version=${version}`)
        .then(response => response.json())
        .then(data => {
            const teamFilter = document.getElementById('teamFilter');
            teamFilter.innerHTML = '<option value="">全部</option>';
            
            data.forEach(team => {
                const option = document.createElement('option');
                option.value = team.team_name;
                option.textContent = `${team.team_name} (${team.total})`;
                if (team.team_name === selectedTeam) {
                    option.selected = true;
                }
                teamFilter.appendChild(option);
            });
        })
        .catch(error => console.error('加载小组列表失败:', error));
}

// 加载脚本列表
function loadScripts(page) {
    currentPage = page;
    
    const loadingIndicator = document.getElementById('loadingIndicator');
    const errorMessage = document.getElementById('errorMessage');
    const scriptsTable = document.getElementById('scriptsTable');
    const paginationNav = document.getElementById('paginationNav');
    
    loadingIndicator.style.display = 'block';
    errorMessage.style.display = 'none';
    scriptsTable.style.display = 'none';
    paginationNav.style.display = 'none';
    
    const params = new URLSearchParams({
        ...currentFilters,
        page: page,
        per_page: 30
    });
    
    fetch(`/api/scripts/list?${params}`)
        .then(response => {
            if (!response.ok) {
                return response.json().then(err => {
                    throw new Error(err.error || response.statusText);
                });
            }
            return response.json();
        })
        .then(data => {
            loadingIndicator.style.display = 'none';
            
            if (data.items && data.items.length > 0) {
                renderScripts(data.items);
                renderPagination(data);
                scriptsTable.style.display = 'table';
                paginationNav.style.display = 'block';
            } else {
                errorMessage.textContent = '没有找到符合条件的脚本';
                errorMessage.style.display = 'block';
            }
        })
        .catch(error => {
            loadingIndicator.style.display = 'none';
            errorMessage.textContent = '加载失败: ' + error.message;
            errorMessage.style.display = 'block';
            console.error('加载脚本列表失败:', error);
        });
}

// 渲染脚本列表
function renderScripts(scripts) {
    const tbody = document.getElementById('scriptsTableBody');
    tbody.innerHTML = '';
    
    scripts.forEach(script => {
        const statusBadge = getStatusBadge(script.status);
        const failureCategoryBadge = getFailureCategoryBadge(script.failure_category);
        const lastRun = script.last_run 
            ? new Date(script.last_run).toLocaleString('zh-CN')
            : '未执行';
        
        // 重跑结果标记
        const rerunBadge = getRerunResultBadge(script.last_rerun_result, script.last_rerun_at, script.last_rerun_task_id);
        
        // 重跑标志切换按钮
        const needsRerunBtn = createRerunToggle(script.id, script.needs_rerun);
        
        // NG分析状态徽章
        const ngAnalysisBadge = getNGAnalysisStatusBadge(script.ng_analysis_status);
        
        // 首次失败时间格式化
        const firstFailTime = script.first_fail_time 
            ? new Date(script.first_fail_time).toLocaleString('zh-CN')
            : '-';
        
        const row = document.createElement('tr');
        const scriptNameEscaped = (script.script_name || '').replace(/"/g, '&quot;');
        row.innerHTML = `
            <td style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap;" title="${escapeHtml(script.script_name)}"><a href="/script/${script.id}" style="color: inherit;">${escapeHtml(script.script_name)}</a>${rerunBadge}</td>
            <td style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap;" title="${escapeHtml(script.team_name || 'N/A')}">${escapeHtml(script.team_name || 'N/A')}</td>
            <td>${statusBadge}</td>
            <td>${ngAnalysisBadge}</td>
            <td style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap;" title="${escapeHtml(script.ng_assignee || '-')}">${escapeHtml(script.ng_assignee || '-')}</td>
            <td style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap;" title="${escapeHtml(script.fix_type || '-')}">${escapeHtml(script.fix_type || '-')}</td>
            <td style="text-align: center;" id="assignee-cell-${script.id}" title="${script.assignee ? escapeHtml(script.assignee) : '点击设置维护人'}">
                <span class="assignee-display" data-script-id="${script.id}" data-assignee="${escapeHtml(script.assignee || '')}" style="cursor: pointer; color: #1565C0; text-decoration: underline; font-size: 0.85em;">${escapeHtml(script.assignee || '-')}</span>
            </td>
            <td style="overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">${failureCategoryBadge}</td>
            <td style="text-align: center;">${script.execution_count || 0}</td>
            <td id="rerun-cell-${script.id}" style="text-align: center;"></td>
            <td style="white-space: nowrap; font-size: 0.85em;">${lastRun}</td>
            <td style="white-space: nowrap; font-size: 0.85em; color: #dc3545;">${firstFailTime}</td>
            <td style="white-space: normal;">
                <div style="display: flex; gap: 3px; flex-wrap: wrap; justify-content: center;">
                    <a href="/script/${script.id}" class="btn btn-sm btn-primary" style="padding: 2px 5px; font-size: 0.7em;">查看</a>
                    <button class="btn btn-sm btn-info ng-analysis-btn" data-script-id="${script.id}" data-script-name="${scriptNameEscaped}" style="padding: 2px 5px; font-size: 0.7em;">NG</button>
                    <button class="btn btn-sm btn-success ng-fixed-btn" data-script-id="${script.id}" data-script-name="${scriptNameEscaped}" style="padding: 2px 5px; font-size: 0.7em;">修复</button>
                </div>
            </td>
        `;
        
        tbody.appendChild(row);
        
        // 绑定NG分析按钮事件
        const ngBtn = row.querySelector('.ng-analysis-btn');
        if (ngBtn) {
            ngBtn.addEventListener('click', function(e) {
                e.preventDefault();
                e.stopPropagation();
                openNGAnalysisModal(this.dataset.scriptId, this.dataset.scriptName);
            });
        }
        
        // 绑定修复完成按钮事件
        const fixBtn = row.querySelector('.ng-fixed-btn');
        if (fixBtn) {
            fixBtn.addEventListener('click', function(e) {
                e.preventDefault();
                e.stopPropagation();
                openNGFixedModal(this.dataset.scriptId, this.dataset.scriptName);
            });
        }
        
        // 绑定维护人编辑事件（行内编辑）
        const assigneeSpan = row.querySelector('.assignee-display');
        if (assigneeSpan) {
            assigneeSpan.addEventListener('click', function(e) {
                e.preventDefault();
                e.stopPropagation();
                editAssignee(parseInt(this.dataset.scriptId), this.dataset.assignee || '');
            });
        }
        
        // 将切换按钮添加到对应的单元格
        document.getElementById(`rerun-cell-${script.id}`).appendChild(needsRerunBtn);
    });
}

// 创建重跑标志切换按钮
function createRerunToggle(scriptId, needsRerun) {
    const container = document.createElement('div');
    container.className = 'rerun-toggle-container';
    container.style.cssText = 'max-width: 100%; overflow: hidden;';
    
    const toggle = document.createElement('button');
    toggle.className = `rerun-toggle ${needsRerun ? 'active' : ''}`;
    toggle.setAttribute('data-script-id', scriptId);
    toggle.setAttribute('data-needs-rerun', needsRerun);
    // 按钮文字缩短，避免撞大列宽
    toggle.innerHTML = needsRerun 
        ? '<span class="toggle-icon">✓</span>重跑' 
        : '<span class="toggle-icon">✗</span>跳过';
    
    toggle.addEventListener('click', function(e) {
        e.preventDefault();
        toggleNeedsRerun(scriptId, !needsRerun, toggle);
    });
    
    container.appendChild(toggle);
    return container;
}

// 切换重跑标志
function toggleNeedsRerun(scriptId, needsRerun, buttonElement) {
    // 禁用按钮防止重复点击
    buttonElement.disabled = true;
    
    fetch(`/api/scripts/${scriptId}/needs-rerun`, {
        method: 'PUT',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ needs_rerun: needsRerun })
    })
    .then(response => {
        if (!response.ok) {
            return response.json().then(err => {
                throw new Error(err.error || '更新失败');
            });
        }
        return response.json();
    })
    .then(data => {
        // 更新按钮状态
        buttonElement.setAttribute('data-needs-rerun', needsRerun);
        buttonElement.className = `rerun-toggle ${needsRerun ? 'active' : ''}`;
        buttonElement.innerHTML = needsRerun 
            ? '<span class="toggle-icon">✓</span>重跑' 
            : '<span class="toggle-icon">✗</span>跳过';
        
        // 更新点击事件
        buttonElement.onclick = function(e) {
            e.preventDefault();
            toggleNeedsRerun(scriptId, !needsRerun, buttonElement);
        };
        
        // 显示提示消息
        showToast(data.message, 'success');
    })
    .catch(error => {
        console.error('更新重跑标志失败:', error);
        showToast('更新失败: ' + error.message, 'error');
    })
    .finally(() => {
        buttonElement.disabled = false;
    });
}

// 显示提示消息
function showToast(message, type = 'info') {
    // 创建提示元素
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    
    // 添加到页面
    document.body.appendChild(toast);
    
    // 显示动画
    setTimeout(() => toast.classList.add('show'), 10);
    
    // 3秒后移除
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// 渲染分页
function renderPagination(data) {
    const pagination = document.getElementById('pagination');
    pagination.innerHTML = '';
    
    const totalPages = data.pages;
    const currentPageNum = data.page;
    
    // 上一页
    const prevLi = document.createElement('li');
    prevLi.className = 'page-item';
    if (currentPageNum === 1) {
        prevLi.classList.add('disabled');
    }
    const prevLink = document.createElement('a');
    prevLink.className = 'page-link';
    prevLink.href = '#';
    prevLink.textContent = '上一页';
    prevLink.addEventListener('click', function(e) {
        e.preventDefault();
        if (currentPageNum > 1) {
            loadScripts(currentPageNum - 1);
        }
    });
    prevLi.appendChild(prevLink);
    pagination.appendChild(prevLi);
    
    // 页码
    const startPage = Math.max(1, currentPageNum - 2);
    const endPage = Math.min(totalPages, currentPageNum + 2);
    
    for (let i = startPage; i <= endPage; i++) {
        const li = document.createElement('li');
        li.className = 'page-item';
        if (i === currentPageNum) {
            li.classList.add('active');
        }
        const link = document.createElement('a');
        link.className = 'page-link';
        link.href = '#';
        link.textContent = i;
        link.addEventListener('click', function(e) {
            e.preventDefault();
            loadScripts(i);
        });
        li.appendChild(link);
        pagination.appendChild(li);
    }
    
    // 下一页
    const nextLi = document.createElement('li');
    nextLi.className = 'page-item';
    if (currentPageNum === totalPages) {
        nextLi.classList.add('disabled');
    }
    const nextLink = document.createElement('a');
    nextLink.className = 'page-link';
    nextLink.href = '#';
    nextLink.textContent = '下一页';
    nextLink.addEventListener('click', function(e) {
        e.preventDefault();
        if (currentPageNum < totalPages) {
            loadScripts(currentPageNum + 1);
        }
    });
    nextLi.appendChild(nextLink);
    pagination.appendChild(nextLi);
}

// 获取重跑结果标记
function getRerunResultBadge(result, rerunAt, taskId) {
    if (!result) return '';
    const cfg = {
        'pass': { bg: '#28a745', label: '重跑通过' },
        'ng':   { bg: '#dc3545', label: '重跑NG' },
        'error':{ bg: '#dc3545', label: '重跑ERROR' },
        'timeout': { bg: '#ffc107', label: '重跑超时' },
        'unknown': { bg: '#6c757d', label: '重跑未知' }
    };
    const c = cfg[result] || { bg: '#6c757d', label: `重跑${result}` };
    const timeStr = rerunAt ? new Date(rerunAt).toLocaleDateString('zh-CN') : '';
    const link = taskId ? ` onclick="event.preventDefault(); window.open('/rerun_tasks', '_blank');"` : '';
    return ` <span class="rerun-badge" style="display: inline-block; background: ${c.bg}; color: white; padding: 1px 7px; border-radius: 10px; font-size: 0.75em; cursor: ${taskId ? 'pointer' : 'default'}; margin-left: 6px;" title="重跑时间: ${timeStr}"${link}>${c.label}</span>`;
}

// 获取状态徽章 - ITC 5种状态
function getStatusBadge(status) {
    switch(status) {
        case 'OK':
            return '<span class="badge badge-success">OK</span>';
        case 'NG':
        case 'fail':
            return '<span class="badge badge-danger">NG</span>';
        case 'ERROR':
            return '<span class="badge badge-danger" style="background: #c82333;">ERROR</span>';
        case 'NOT TEST':
            return '<span class="badge badge-info">NOT TEST</span>';
        case 'NOT SUPPORT':
            return '<span class="badge badge-secondary">NOT SUPPORT</span>';
        default:
            return '<span class="badge badge-secondary">从未执行</span>';
    }
}

// 获取失败分类徽章 - 带颜色标签
function getFailureCategoryBadge(category) {
    if (!category || category === '-') {
        return '<span class="badge badge-light" style="background: #f8f9fa; color: #6c757d; border: 1px solid #dee2e6;">未分类</span>';
    }
    
    // 定义分类颜色映射
    const categoryColors = {
        // 环境问题 - 蓝色系
        'device_mapping_mismatch': { bg: '#e3f2fd', color: '#1565c0', label: '设备映射不一致' },
        'physical_connection_down': { bg: '#e3f2fd', color: '#1565c0', label: '物理连接问题' },
        'testmaster_api_failed': { bg: '#e3f2fd', color: '#1565c0', label: '测试仪器API失败' },
        'testmaster_port_reservation_failed': { bg: '#e3f2fd', color: '#1565c0', label: '测试仪器端口预留失败' },
        'testmaster_packet_failed': { bg: '#e3f2fd', color: '#1565c0', label: '测试仪器收发包错误' },
        'freeradius_ssh_failed': { bg: '#e3f2fd', color: '#1565c0', label: 'freeradius SSH失败' },
        'freeradius_service_failed': { bg: '#e3f2fd', color: '#1565c0', label: 'freeradius服务失败' },
        'dialout_data_send_failed': { bg: '#e3f2fd', color: '#1565c0', label: 'dialout数据失败' },
        'collector_open_failed': { bg: '#e3f2fd', color: '#1565c0', label: '采集器打开失败' },
        'bfd_routing_neighbor_failed': { bg: '#e3f2fd', color: '#1565c0', label: 'BFD路由邻居失败' },
        'bfd_ce_unreachable': { bg: '#e3f2fd', color: '#1565c0', label: 'BFD CE间不通' },
        'netconf_create_object_failed': { bg: '#e3f2fd', color: '#1565c0', label: 'netconf创建对象失败' },
        'netconf_auth_failed': { bg: '#e3f2fd', color: '#1565c0', label: 'netconf认证失败' },
        'environment_error': { bg: '#e3f2fd', color: '#1565c0', label: '环境问题' },
        'connection_error': { bg: '#e3f2fd', color: '#1565c0', label: '连接错误' },
        'connection_timeout': { bg: '#e3f2fd', color: '#1565c0', label: '连接超时' },
        'timeout': { bg: '#e3f2fd', color: '#1565c0', label: '超时' },
        
        // 测试框架问题 - 紫色系
        'type_error': { bg: '#f3e5f5', color: '#7b1fa2', label: 'TypeError参数错误' },
        'framework_limitation': { bg: '#f3e5f5', color: '#7b1fa2', label: '框架限制' },
        'framework_bug': { bg: '#f3e5f5', color: '#7b1fa2', label: '框架BUG' },
        'framework_exception': { bg: '#f3e5f5', color: '#7b1fa2', label: '框架异常' },
        'runtime_error': { bg: '#f3e5f5', color: '#7b1fa2', label: '运行时错误' },
        
        // 脚本问题 - 橙色系
        'device_call_error': { bg: '#fff3e0', color: '#e65100', label: '设备调用错误' },
        'device_attr_error': { bg: '#fff3e0', color: '#e65100', label: '设备属性错误' },
        'expect_string_design': { bg: '#fff3e0', color: '#e65100', label: 'Expect字符串设计问题' },
        'wait_time_insufficient': { bg: '#fff3e0', color: '#e65100', label: '等待时间不足' },
        'string_format_mismatch': { bg: '#fff3e0', color: '#e65100', label: '字符串格式不匹配' },
        'strict_match_failure': { bg: '#fff3e0', color: '#e65100', label: '严格匹配失败' },
        'command_interface_hardcoded': { bg: '#fff3e0', color: '#e65100', label: '接口名称固化' },
        'command_not_supported': { bg: '#fff3e0', color: '#e65100', label: '命令行不支持' },
        'assertion_error': { bg: '#fff3e0', color: '#e65100', label: '断言失败' },
        'assertion_failed': { bg: '#fff3e0', color: '#e65100', label: '断言失败' },
        'script_error': { bg: '#fff3e0', color: '#e65100', label: '脚本错误' },
        'configuration_error': { bg: '#fff3e0', color: '#e65100', label: '配置错误' },
        'data_error': { bg: '#fff3e0', color: '#e65100', label: '数据问题' },
        'checkcommand_failed': { bg: '#fff3e0', color: '#e65100', label: '命令检查失败' },
        'index_error': { bg: '#fff3e0', color: '#e65100', label: '索引错误' },
        'unbound_local_error': { bg: '#fff3e0', color: '#e65100', label: '未绑定局部变量错误' },
        'value_error': { bg: '#fff3e0', color: '#e65100', label: '值错误' },
        'key_error': { bg: '#fff3e0', color: '#e65100', label: '键错误' },
        'file_not_found': { bg: '#fff3e0', color: '#e65100', label: '文件未找到' },
        
        // 软件BUG - 红色系
        'software_bug': { bg: '#ffebee', color: '#c62828', label: '软件功能缺陷' },
        'resource_error': { bg: '#ffebee', color: '#c62828', label: '资源不足' },
        
        // 未知问题 - 灰色
        'unknown': { bg: '#f5f5f5', color: '#616161', label: '未知错误' }
    };
    
    const config = categoryColors[category] || { bg: '#f5f5f5', color: '#616161', label: category };
    
    return `<span class="badge" style="background: ${config.bg}; color: ${config.color}; border: 1px solid ${config.color}; font-weight: 500; padding: 4px 8px; border-radius: 4px; font-size: 0.85em;">${config.label}</span>`;
}

// HTML转义
function escapeHtml(text) {
    if (!text) return '';const div = document.createElement('div');
    div.textContent = text;return div.innerHTML;
}

// 行内编辑维护人
function editAssignee(scriptId, currentAssignee) {
    const cell = document.getElementById(`assignee-cell-${scriptId}`);
    if (!cell) return;
    // 避免重复创建输入框
    if (cell.querySelector('input.assignee-input')) return;
    
    const originalValue = currentAssignee || '';
    
    // 创建输入框
    const input = document.createElement('input');
    input.type = 'text';
    input.className = 'assignee-input form-control form-control-sm';
    input.value = originalValue;
    input.placeholder = '工号/姓名';
    input.maxLength = 100;
    input.style.cssText = 'width: 100%; font-size: 0.85em; padding: 2px 6px; height: auto;';
    
    cell.innerHTML = '';
    cell.appendChild(input);
    input.focus();
    input.select();
    
    // 恢复为可点击的 span
    function restoreDisplay(value) {
        const display = value || '-';
        cell.title = value ? escapeHtml(value) : '点击设置维护人';
        cell.innerHTML = `<span class="assignee-display" data-script-id="${scriptId}" data-assignee="${escapeHtml(value)}" style="cursor: pointer; color: #1565C0; text-decoration: underline; font-size: 0.85em;">${escapeHtml(display)}</span>`;
        const span = cell.querySelector('.assignee-display');
        if (span) {
            span.addEventListener('click', function(e) {
                e.preventDefault();
                e.stopPropagation();
                editAssignee(scriptId, this.dataset.assignee || '');
            });
        }
    }
    
    // 保存维护人
    function saveAssignee() {
        const newValue = (input.value || '').trim();
        // 没有变化直接恢复
        if (newValue === originalValue) {
            restoreDisplay(originalValue);
            return;
        }
        // 禁用输入框防止重复提交
        input.disabled = true;
        fetch(`/api/scripts/${scriptId}/assignee`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ assignee: newValue })
        })
        .then(response => {
            if (!response.ok) {
                return response.json().then(err => {
                    throw new Error(err.error || '更新失败');
                });
            }
            return response.json();
        })
        .then(data => {
            if (data.success) {
                restoreDisplay(data.assignee || '');
                showToast(data.message, 'success');
            } else {
                throw new Error(data.error || '更新失败');
            }
        })
        .catch(error => {
            console.error('更新维护人失败:', error);
            restoreDisplay(originalValue);
            showToast('更新维护人失败: ' + error.message, 'error');
        });
    }
    
    // 回车保存 / ESC 取消
    input.addEventListener('keydown', function(e) {
        if (e.key === 'Enter') {
            e.preventDefault();
            saveAssignee();
        } else if (e.key === 'Escape') {
            e.preventDefault();
            restoreDisplay(originalValue);
        }
    });
    
    // 失焦保存（延时以避免与回车重复触发）
    input.addEventListener('blur', function() {
        setTimeout(() => {
            if (cell.querySelector('input.assignee-input')) {
                saveAssignee();
            }
        }, 100);
    });
}

// 获取NG分析状态徽章
function getNGAnalysisStatusBadge(status) {
    if (!status || status === '-') {
        return '<span class="badge badge-light" style="background: #f8f9fa; color: #6c757d; border: 1px solid #dee2e6;">-</span>';}
    switch(status) {
        case '待分析':
            return '<span class="badge" style="background: #fff3e0; color: #e65100; border: 1px solid #e65100; font-weight: 500;">待分析</span>';        case '已分析':
            return '<span class="badge" style="background: #e8f5e9; color: #2e7d32; border: 1px solid #2e7d32; font-weight: 500;">已分析</span>';        case '修复中':
            return '<span class="badge" style="background: #fff8e1; color: #f57c00; border: 1px solid #f57c00; font-weight: 500;">修复中</span>';        case '已修复':
            return '<span class="badge" style="background: #e3f2fd; color: #1565c0; border: 1px solid #1565c0; font-weight: 500;">已修复</span>';        default:
            return '<span class="badge badge-light" style="background: #f8f9fa; color: #6c757d;">' + escapeHtml(status) + '</span>';}
}

// ==================== NG分析功能 ====================

// 用户列表缓存
let ngUsers = [];

// 加载用户列表（返回Promise）
function loadUsers() {
    return fetch('/api/users/select-list')
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                ngUsers = data.users || [];
                console.log('加载用户列表成功:', ngUsers.length, '个用户');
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
    const dropdown = document.getElementById(fieldId + '-dropdown');
    if (!dropdown) return;
    
    if (users.length === 0) {
        dropdown.innerHTML = '<div style="padding: 10px; color: #999; text-align: center;">无匹配用户</div>';
        return;
    }
    
    dropdown.innerHTML = users.map(u => 
        `<div class="user-option" onclick="selectUser('${fieldId}', '${u.username}', '${u.display}')" 
              style="padding: 8px 12px; cursor: pointer; border-bottom: 1px solid #eee;"
              onmouseover="this.style.background='#f5f5f5'" 
              onmouseout="this.style.background='white'">
            ${u.display}
        </div>`
    ).join('');
}

// 显示用户下拉列表
function showUserDropdown(fieldId) {
    const dropdown = document.getElementById(fieldId + '-dropdown');
    if (dropdown) {
        dropdown.style.display = 'block';
        renderUserDropdown(fieldId, ngUsers);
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
    const searchInput = document.getElementById(fieldId + '-search');
    const dropdown = document.getElementById(fieldId + '-dropdown');
    
    if (!searchInput || !dropdown) return;
    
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
function openNGAnalysisModal(scriptId, scriptName) {
    document.getElementById('ng-script-id').value = scriptId;
    document.getElementById('ng-script-name').value = scriptName;
    document.getElementById('ng-category').value = '';
    document.getElementById('ng-team').value = '';
    // 清空修改人
    document.getElementById('ng-assignee').value = '';
    const assigneeSearch = document.getElementById('ng-assignee-search');
    if (assigneeSearch) assigneeSearch.value = '';
    // 加载用户列表
    loadUsers();
    document.getElementById('ng-analyst').value = '';
    document.getElementById('ng-reason').value = '';
    document.getElementById('ng-suggestion').value = '';
    document.getElementById('ng-analysis-modal').style.display = 'block';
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
    
    const data = {
        script_id: parseInt(document.getElementById('ng-script-id').value),
        category_id: categorySelect.value ? parseInt(categorySelect.value) : null,
        category_name: selectedOption ? selectedOption.dataset.name : '',
        team_name: document.getElementById('ng-team').value,
        assignee: document.getElementById('ng-assignee').value,
        analyst: document.getElementById('ng-analyst').value,
        analysis_reason: document.getElementById('ng-reason').value,
        suggestion: document.getElementById('ng-suggestion').value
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
            const text = await response.text();
            console.error('服务器返回非JSON响应:', text.substring(0, 500));
            alert('服务器错误，请查看控制台');
            return;
        }
        
        const result = await response.json();
        
        if (result.success) {
            alert('NG分析保存成功！');
            closeNGAnalysisModal();
            loadScripts(currentPage);
        } else {
            alert('保存失败: ' + result.message);
        }
    } catch (error) {
        console.error('提交NG分析失败:', error);
        alert('提交失败: ' + error.message);
    }
}

// ==================== 修复完成功能 ====================

// 打开修复完成弹窗
function openNGFixedModal(scriptId, scriptName) {
    document.getElementById('fix-script-id').value = scriptId;
    document.getElementById('fix-script-name').value = scriptName;
    document.getElementById('fix-type').value = 'script_fix';
    document.getElementById('fix-fixer').value = '';
    document.getElementById('fix-team').value = '';
    document.getElementById('fix-description').value = '';
    document.getElementById('ng-fixed-modal').style.display = 'block';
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
    
    // 环境修复不需要Gerrit链接，其他类型需要
    if (fixType === 'env_fix') {
        gerritContainer.style.display = 'none';
        gerritInput.required = false;
    } else {
        gerritContainer.style.display = 'block';
        gerritInput.required = true;
    }
}

// 提交修复完成
async function submitNGFixed(event) {
    event.preventDefault();
    
    const fixType = document.getElementById('fix-type').value;
    const gerritUrl = document.getElementById('fix-gerrit-url').value.trim();
    
    // 非环境问题必须填写Gerrit链接
    if (fixType !== 'env_fix' && !gerritUrl) {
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
        team: document.getElementById('fix-team').value,
        description: document.getElementById('fix-description').value,
        gerrit_url: gerritUrl || null
    };
    
    try {
        const response = await fetch('/api/ng-fixed/submit', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (result.success) {
            alert('修复完成标记成功！');
            closeNGFixedModal();
            loadScripts(currentPage);
        } else {
            alert('标记失败: ' + (result.message || result.error || '未知错误'));
        }
    } catch (error) {
        console.error('提交修复完成失败:', error);
        alert('提交失败: ' + error.message);
    }
}

// 点击模态框外部关闭
window.onclick = function(event) {
    const ngAnalysisModal = document.getElementById('ng-analysis-modal');
    if (event.target === ngAnalysisModal) {
        closeNGAnalysisModal();
    }
    
    const ngFixedModal = document.getElementById('ng-fixed-modal');
    if (event.target === ngFixedModal) {
        closeNGFixedModal();
    }
};

// ==================== 导出Excel功能 ====================

// 导出Excel
function exportToExcel() {
    const params = new URLSearchParams(currentFilters);
    params.set('export', 'excel');
    
    // 显示加载提示
    const exportBtn = document.getElementById('exportBtn');
    exportBtn.disabled = true;
    exportBtn.innerHTML = '<i class="fa fa-spinner fa-spin" style="margin-right: 5px;"></i>导出中...';
    
    // 直接下载文件
    const downloadUrl = `/api/scripts/export?${params}`;
    
    fetch(downloadUrl)
        .then(response => {
            if (!response.ok) {
                return response.json().then(err => {
                    throw new Error(err.error || '导出失败');
                });
            }
            return response.blob();
        })
        .then(blob => {
            // 创建下载链接
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            const version = currentFilters.version || 'V9';
            const timestamp = new Date().toISOString().slice(0, 10);
            a.download = `scripts_${version}_${timestamp}.xlsx`;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
            
            // 恢复按钮状态
            exportBtn.disabled = false;
            exportBtn.innerHTML = '<i class="fa fa-download" style="margin-right: 5px;"></i>导出Excel';
            showToast('导出成功！', 'success');
        })
        .catch(error => {
            exportBtn.disabled = false;
            exportBtn.innerHTML = '<i class="fa fa-download" style="margin-right: 5px;"></i>导出Excel';
            showToast('导出失败: ' + error.message, 'error');
            console.error('导出失败:', error);
        });
}

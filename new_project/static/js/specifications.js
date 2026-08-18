let currentVersion = 'V9';
let selectedItems = new Set();

// 失败原因分类名称映射
const categoryNames = {
    'assertion_error': '断言失败',
    'timeout': '超时',
    'connection_error': '连接错误',
    'environment_error': '环境问题',
    'data_error': '数据问题',
    'script_error': '脚本错误',
    'unknown': '未知错误'
};

function getCategoryName(code) {
    return categoryNames[code] || '未知';
}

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
    selectedItems.clear();
    updateSelectedCount();
    loadSpecifications();
}

function filterSpecs() {
    loadSpecifications();
}

function loadSpecifications() {
    const module = document.getElementById('module-filter').value;
    let url = `/api/specifications?version=${currentVersion}`;
    if (module) url += `&module=${module}`;
    
    fetch(url)
        .then(res => res.json())
        .then(specs => {
            const container = document.getElementById('specs-container');
            if (specs.length === 0) {
                container.innerHTML = '<p>暂无数据</p>';
                return;
            }
            
            // 更新模块筛选器
            const modules = [...new Set(specs.map(s => s.module).filter(m => m))];
            const moduleFilter = document.getElementById('module-filter');
            const currentValue = moduleFilter.value;
            moduleFilter.innerHTML = '<option value="">全部</option>' + 
                modules.map(m => `<option value="${m}">${m}</option>`).join('');
            moduleFilter.value = currentValue;
            
            container.innerHTML = specs.map(spec => `
                <div class="spec-item">
                    <div class="spec-header">
                        <input type="checkbox" class="spec-checkbox" data-spec-id="${spec.id}" 
                               onchange="toggleSpec(${spec.id})">
                        <h3 onclick="toggleSpecDetail(${spec.id})">${spec.spec_name}</h3>
                        <span class="badge">${spec.module || 'N/A'}</span>
                        <span class="automation-rate">自动化率: ${spec.automation_rate}%</span>
                        <button class="btn-small" onclick="toggleSpecDetail(${spec.id})">展开</button>
                    </div>
                    <div id="spec-detail-${spec.id}" class="spec-detail" style="display: none;">
                        <div class="loading">加载中...</div>
                    </div>
                </div>
            `).join('');
        });
}

function toggleSpecDetail(specId) {
    const detail = document.getElementById(`spec-detail-${specId}`);
    if (detail.style.display === 'none') {
        detail.style.display = 'block';
        loadSpecDetail(specId);
    } else {
        detail.style.display = 'none';
    }
}

function loadSpecDetail(specId) {
    fetch(`/api/specifications/${specId}`)
        .then(res => res.json())
        .then(spec => {
            const detail = document.getElementById(`spec-detail-${specId}`);
            detail.innerHTML = `
                <table class="detail-table">
                    <thead>
                        <tr>
                            <th width="40"></th>
                            <th>测试点</th>
                            <th>优先级</th>
                            <th>自动化状态</th>
                            <th>脚本</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${spec.test_points.map(point => `
                            <tr>
                                <td>
                                    <input type="checkbox" class="point-checkbox" 
                                           data-point-id="${point.id}" 
                                           onchange="togglePoint(${point.id})">
                                </td>
                                <td>${point.name}</td>
                                <td><span class="badge badge-${point.priority}">${point.priority || 'N/A'}</span></td>
                                <td>
                                    <span class="badge ${point.is_automated ? 'badge-pass' : 'badge-fail'}">
                                        ${point.is_automated ? '已自动化' : '未自动化'}
                                    </span>
                                </td>
                                <td>
                                    ${point.scripts.length > 0 ? point.scripts.map(script => `
                                        <div class="script-item">
                                            <input type="checkbox" class="script-checkbox" 
                                                   data-script-id="${script.id}" 
                                                   onchange="toggleScript(${script.id})">
                                            <span class="badge badge-${script.status}">${script.status || 'N/A'}</span>
                                            ${script.status === 'fail' && script.failure_category ? 
                                                `<span class="badge badge-category-${script.failure_category}" title="失败原因">
                                                    ${getCategoryName(script.failure_category)}
                                                </span>` 
                                                : ''}
                                            <a href="javascript:void(0)" onclick="viewScriptHistory(${script.id})">${script.name}</a>
                                            <small>(${script.execution_time || 'N/A'}s)</small>
                                        </div>
                                    `).join('') : '<span style="color: #999;">无脚本</span>'}
                                </td>
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
            `;
        });
}

function toggleSpec(specId) {
    const checkbox = document.querySelector(`.spec-checkbox[data-spec-id="${specId}"]`);
    if (checkbox.checked) {
        selectedItems.add(`spec-${specId}`);
    } else {
        selectedItems.delete(`spec-${specId}`);
    }
    updateSelectedCount();
}

function togglePoint(pointId) {
    const checkbox = document.querySelector(`.point-checkbox[data-point-id="${pointId}"]`);
    if (checkbox.checked) {
        selectedItems.add(`point-${pointId}`);
    } else {
        selectedItems.delete(`point-${pointId}`);
    }
    updateSelectedCount();
}

function toggleScript(scriptId) {
    const checkbox = document.querySelector(`.script-checkbox[data-script-id="${scriptId}"]`);
    if (checkbox.checked) {
        selectedItems.add(`script-${scriptId}`);
    } else {
        selectedItems.delete(`script-${scriptId}`);
    }
    updateSelectedCount();
}

function updateSelectedCount() {
    document.getElementById('selected-count').textContent = selectedItems.size;
    document.getElementById('execute-btn').disabled = selectedItems.size === 0;
}

function executeSelected() {
    if (selectedItems.size === 0) return;
    
    const data = {
        script_ids: [],
        point_ids: [],
        spec_ids: []
    };
    
    selectedItems.forEach(item => {
        const [type, id] = item.split('-');
        if (type === 'script') data.script_ids.push(parseInt(id));
        else if (type === 'point') data.point_ids.push(parseInt(id));
        else if (type === 'spec') data.spec_ids.push(parseInt(id));
    });
    
    if (confirm(`确定要执行选中的 ${selectedItems.size} 项吗？`)) {
        fetch('/api/execute-itc', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(data)
        })
        .then(res => res.json())
        .then(result => {
            if (result.success) {
                alert(`任务已提交！\n任务号: ${result.task_id}\n脚本数: ${result.total_scripts}${result.note ? '\n' + result.note : ''}`);
                selectedItems.clear();
                updateSelectedCount();
            } else {
                alert('执行失败: ' + result.error);
            }
        })
        .catch(err => alert('执行失败: ' + err));
    }
}

function viewScriptHistory(scriptId) {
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
            
            document.getElementById('modal-title').textContent = data.name + ' - 执行历史';
            document.getElementById('modal-body').innerHTML = `
                <div class="script-info">
                    <p><strong>当前状态:</strong> <span class="badge badge-${data.status}">${data.status}</span></p>
                    ${data.failure_category ? `
                        <p><strong>失败原因:</strong> 
                            <span class="badge badge-category-${data.failure_category}">
                                ${categoryNames[data.failure_category] || '未知'}
                            </span>
                        </p>
                    ` : ''}
                    <p><strong>脚本路径:</strong> <code>${data.path || 'N/A'}</code></p>
                    <p><strong>最后运行:</strong> ${data.last_run ? new Date(data.last_run).toLocaleString('zh-CN') : 'N/A'}</p>
                    ${data.error_message ? `
                        <div class="error-box">
                            <strong>错误信息:</strong>
                            <pre>${data.error_message}</pre>
                        </div>
                    ` : ''}
                    ${data.test_point ? `<p><strong>所属测试点:</strong> ${data.test_point.name}</p>` : ''}
                </div>
                
                <h3 style="margin-top: 20px; margin-bottom: 15px;">最近执行记录</h3>
                <table class="detail-table">
                    <thead>
                        <tr>
                            <th>执行时间</th>
                            <th>状态</th>
                            <th>失败原因</th>
                            <th>耗时(s)</th>
                            <th>任务号</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${data.executions.length > 0 ? data.executions.map(e => `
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
                            </tr>
                        `).join('') : '<tr><td colspan="5" style="text-align: center; color: #999;">暂无执行记录</td></tr>'}
                    </tbody>
                </table>
            `;
            document.getElementById('execution-modal').style.display = 'block';
        })
        .catch(err => {
            console.error('加载脚本详情失败:', err);
            alert('加载脚本详情失败，请稍后重试');
        });
}

function closeModal() {
    document.getElementById('execution-modal').style.display = 'none';
}

loadVersions();
loadSpecifications();

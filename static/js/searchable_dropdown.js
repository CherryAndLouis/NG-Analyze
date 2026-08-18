// ==================== 可搜索下拉框功能 ====================

// 修改人搜索下拉框
function onAnalyzedAssigneeSearch(searchValue) {
    const dropdown = document.getElementById('analyzed-assignee-dropdown');
    const filterValue = searchValue.toLowerCase();
    
    // 从过滤选项中筛选
    const filtered = analyzedFilterOptions.assignees.filter(name => 
        name.toLowerCase().includes(filterValue)
    );
    
    // 渲染下拉选项
    if (filtered.length === 0) {
        dropdown.innerHTML = '<div style="padding: 8px 12px; color: #999;">无匹配结果</div>';
    } else {
        dropdown.innerHTML = filtered.map(name => 
            '<div onclick="selectAssignee(this.innerText)" style="padding: 8px 12px; cursor: pointer;" onmouseover="this.style.background=\'#f5f5f5\'" onmouseout="this.style.background=\'white\'">' + name + '</div>'
        ).join('');
    }
    dropdown.style.display = 'block';
    
    // 触发过滤
    analyzedFilters.assignee = searchValue;
    analyzedPage = 1;
    loadAnalyzedRecordsWithFilters();
}

function showAssigneeDropdown() {
    const input = document.getElementById('analyzed-assignee-filter');
    onAnalyzedAssigneeSearch(input.value || '');
}

function hideAssigneeDropdownDelayed() {
    setTimeout(() => {
        const dropdown = document.getElementById('analyzed-assignee-dropdown');
        dropdown.style.display = 'none';
    }, 200);
}

function selectAssignee(value) {
    document.getElementById('analyzed-assignee-filter').value = value;
    analyzedFilters.assignee = value;
    analyzedPage = 1;
    loadAnalyzedRecordsWithFilters();
}

// 分析人搜索下拉框
function onAnalyzedAnalystSearch(searchValue) {
    const dropdown = document.getElementById('analyzed-analyst-dropdown');
    const filterValue = searchValue.toLowerCase();
    
    const filtered = analyzedFilterOptions.analysts.filter(name => 
        name.toLowerCase().includes(filterValue)
    );
    
    if (filtered.length === 0) {
        dropdown.innerHTML = '<div style="padding: 8px 12px; color: #999;">无匹配结果</div>';
    } else {
        dropdown.innerHTML = filtered.map(name => 
            '<div onclick="selectAnalyst(this.innerText)" style="padding: 8px 12px; cursor: pointer;" onmouseover="this.style.background=\'#f5f5f5\'" onmouseout="this.style.background=\'white\'">' + name + '</div>'
        ).join('');
    }
    dropdown.style.display = 'block';
    
    analyzedFilters.analyst = searchValue;
    analyzedPage = 1;
    loadAnalyzedRecordsWithFilters();
}

function showAnalystDropdown() {
    const input = document.getElementById('analyzed-analyst-filter');
    onAnalyzedAnalystSearch(input.value || '');
}

function hideAnalystDropdownDelayed() {
    setTimeout(() => {
        const dropdown = document.getElementById('analyzed-analyst-dropdown');
        dropdown.style.display = 'none';
    }, 200);
}

function selectAnalyst(value) {
    document.getElementById('analyzed-analyst-filter').value = value;
    analyzedFilters.analyst = value;
    analyzedPage = 1;
    loadAnalyzedRecordsWithFilters();
}

// 修复人搜索下拉框（已修复页面）
function onFixedFixerSearch(searchValue) {
    const dropdown = document.getElementById('fixed-fixer-dropdown');
    const filterValue = searchValue.toLowerCase();
    
    const filtered = fixedFilterOptions.fixers.filter(name => 
        name.toLowerCase().includes(filterValue)
    );
    
    if (filtered.length === 0) {
        dropdown.innerHTML = '<div style="padding: 8px 12px; color: #999;">无匹配结果</div>';
    } else {
        dropdown.innerHTML = filtered.map(name => 
            '<div onclick="selectFixer(this.innerText)" style="padding: 8px 12px; cursor: pointer;" onmouseover="this.style.background=\'#f5f5f5\'" onmouseout="this.style.background=\'white\'">' + name + '</div>'
        ).join('');
    }
    dropdown.style.display = 'block';
    
    fixedFilters.fixer = searchValue;
    fixedPage = 1;
    loadFixedRecords();
}

function showFixerDropdown() {
    const input = document.getElementById('fixed-fixer-filter');
    onFixedFixerSearch(input.value || '');
}

function hideFixerDropdownDelayed() {
    setTimeout(() => {
        const dropdown = document.getElementById('fixed-fixer-dropdown');
        dropdown.style.display = 'none';
    }, 200);
}

function selectFixer(value) {
    document.getElementById('fixed-fixer-filter').value = value;
    fixedFilters.fixer = value;
    fixedPage = 1;
    loadFixedRecords();
}

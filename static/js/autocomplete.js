// ==================== 自动补全搜索组件 ====================

/**
 * 创建自动补全搜索框
 * @param {string} inputId - 输入框ID
 * @param {string} listId - 下拉列表ID
 * @param {Function} dataSource - 数据源函数，返回建议列表数组
 * @param {Function} onSelect - 选择回调函数
 * @param {Function} onSearch - 搜索回调函数（输入时触发）
 */
function createAutocomplete(inputId, listId, dataSource, onSelect, onSearch) {
    const input = document.getElementById(inputId);
    const list = document.getElementById(listId);
    
    if (!input || !list) return;
    
    let selectedIndex = -1;
    let suggestions = [];
    
    // 输入事件处理
    input.addEventListener('input', function(e) {
        const value = e.target.value.trim();
        
        // 触发搜索回调
        if (onSearch) {
            onSearch(value);
        }
        
        // 获取建议列表
        if (dataSource) {
            suggestions = dataSource(value);
            renderSuggestions(value, suggestions);
        }
    });
    
    // 键盘事件处理
    input.addEventListener('keydown', function(e) {
        if (!list.classList.contains('active')) return;
        
        const items = list.querySelectorAll('.autocomplete-item');
        
        switch(e.key) {
            case 'ArrowDown':
                e.preventDefault();
                selectedIndex = Math.min(selectedIndex + 1, items.length - 1);
                updateSelection(items);
                break;
            case 'ArrowUp':
                e.preventDefault();
                selectedIndex = Math.max(selectedIndex - 1, -1);
                updateSelection(items);
                break;
            case 'Enter':
                e.preventDefault();
                if (selectedIndex >= 0 && items[selectedIndex]) {
                    selectItem(items[selectedIndex].textContent);
                } else {
                    hideList();
                }
                break;
            case 'Escape':
                hideList();
                break;
        }
    });
    
    // 点击外部关闭
    document.addEventListener('click', function(e) {
        if (!input.contains(e.target) && !list.contains(e.target)) {
            hideList();
        }
    });
    
    // 渲染建议列表
    function renderSuggestions(searchValue, items) {
        selectedIndex = -1;
        
        if (!items || items.length === 0) {
            list.innerHTML = '<div class="autocomplete-no-result">无匹配结果</div>';
            list.classList.add('active');
            return;
        }
        
        // 最多显示10条
        const displayItems = items.slice(0, 10);
        
        list.innerHTML = displayItems.map((item, index) => {
            const highlighted = highlightMatch(item, searchValue);
            return '<div class="autocomplete-item" data-index="' + index + '" data-value="' + escapeHtml(item) + '">' + highlighted + '</div>';
        }).join('');
        
        list.classList.add('active');
        
        // 绑定点击事件
        list.querySelectorAll('.autocomplete-item').forEach(item => {
            item.addEventListener('click', function() {
                selectItem(this.dataset.value);
            });
        });
    }
    
    // 高亮匹配文本
    function highlightMatch(text, searchValue) {
        if (!searchValue) return escapeHtml(text);
        const regex = new RegExp('(' + escapeRegex(searchValue) + ')', 'gi');
        return escapeHtml(text).replace(regex, '<span class="autocomplete-highlight">$1</span>');
    }
    
    // 更新选中状态
    function updateSelection(items) {
        items.forEach((item, index) => {
            item.classList.toggle('selected', index === selectedIndex);
        });
        if (selectedIndex >= 0 && items[selectedIndex]) {
            items[selectedIndex].scrollIntoView({ block: 'nearest' });
        }
    }
    
    // 选择项
    function selectItem(value) {
        input.value = value;
        hideList();
        if (onSelect) {
            onSelect(value);
        }
        if (onSearch) {
            onSearch(value);
        }
    }
    
    // 隐藏列表
    function hideList() {
        list.classList.remove('active');
        selectedIndex = -1;
    }
    
    // 工具函数
    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
    
    function escapeRegex(string) {
        return string.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    }
}

// 全局过滤选项缓存
let autocompleteFilterOptions = {
    assignees: [],
    analysts: [],
    teams: [],
    categories: [],
    fixers: [],
    scripts: []
};

/**
 * 初始化所有自动补全搜索框
 */
function initAutocompleteFilters() {
    // 从全局变量获取过滤选项数据（由 ng_analysis.js 维护）
    if (typeof analyzedFilterOptions !== 'undefined' && analyzedFilterOptions) {
        autocompleteFilterOptions.assignees = analyzedFilterOptions.assignees || [];
        autocompleteFilterOptions.analysts = analyzedFilterOptions.analysts || [];
        autocompleteFilterOptions.teams = analyzedFilterOptions.teams || [];
        autocompleteFilterOptions.categories = analyzedFilterOptions.categories || [];
    }
    if (typeof fixedFilterOptions !== 'undefined' && fixedFilterOptions) {
        autocompleteFilterOptions.fixers = fixedFilterOptions.fixers || [];
        // 合并已分析和已修复的团队数据
        if (fixedFilterOptions.teams) {
            const allTeams = new Set([...autocompleteFilterOptions.teams, ...fixedFilterOptions.teams]);
            autocompleteFilterOptions.teams = Array.from(allTeams);
        }
    }
    
    console.log('自动补全初始化，过滤选项:', autocompleteFilterOptions);
    
    // 创建已分析页面的自动补全
    createAutocomplete('analyzed-script-search', 'analyzed-script-list', 
        function(v) { return []; },
        function(v) { if (typeof onAnalyzedFilterChange === 'function') onAnalyzedFilterChange(); },
        function(v) { if (typeof onAnalyzedFilterChange === 'function') onAnalyzedFilterChange(); }
    );
    
    createAutocomplete('analyzed-assignee-filter', 'analyzed-assignee-list',
        function(v) { 
            if (!v) return autocompleteFilterOptions.assignees.slice(0, 10);
            return autocompleteFilterOptions.assignees.filter(function(item) { 
                return item.toLowerCase().includes(v.toLowerCase()); 
            }).slice(0, 10);
        },
        function(v) { if (typeof onAnalyzedFilterChange === 'function') onAnalyzedFilterChange(); },
        function(v) { if (typeof onAnalyzedFilterChange === 'function') onAnalyzedFilterChange(); }
    );
    
    createAutocomplete('analyzed-analyst-filter', 'analyzed-analyst-list',
        function(v) { 
            if (!v) return autocompleteFilterOptions.analysts.slice(0, 10);
            return autocompleteFilterOptions.analysts.filter(function(item) { 
                return item.toLowerCase().includes(v.toLowerCase()); 
            }).slice(0, 10);
        },
        function(v) { if (typeof onAnalyzedFilterChange === 'function') onAnalyzedFilterChange(); },
        function(v) { if (typeof onAnalyzedFilterChange === 'function') onAnalyzedFilterChange(); }
    );
    
    createAutocomplete('analyzed-team-filter', 'analyzed-team-list',
        function(v) { 
            if (!v) return autocompleteFilterOptions.teams.slice(0, 10);
            return autocompleteFilterOptions.teams.filter(function(item) { 
                return item.toLowerCase().includes(v.toLowerCase()); 
            }).slice(0, 10);
        },
        function(v) { if (typeof onAnalyzedFilterChange === 'function') onAnalyzedFilterChange(); },
        function(v) { if (typeof onAnalyzedFilterChange === 'function') onAnalyzedFilterChange(); }
    );
    
    createAutocomplete('analyzed-category-filter', 'analyzed-category-list',
        function(v) { 
            if (!v) return autocompleteFilterOptions.categories.slice(0, 10);
            return autocompleteFilterOptions.categories.filter(function(item) { 
                return item.toLowerCase().includes(v.toLowerCase()); 
            }).slice(0, 10);
        },
        function(v) { if (typeof onAnalyzedFilterChange === 'function') onAnalyzedFilterChange(); },
        function(v) { if (typeof onAnalyzedFilterChange === 'function') onAnalyzedFilterChange(); }
    );
    
    // 创建已修复页面的自动补全
    createAutocomplete('fixed-script-search', 'fixed-script-list',
        function(v) { return []; },
        function(v) { if (typeof onFixedFilterChange === 'function') onFixedFilterChange(); },
        function(v) { if (typeof onFixedFilterChange === 'function') onFixedFilterChange(); }
    );
    
    createAutocomplete('fixed-fixer-filter', 'fixed-fixer-list',
        function(v) { 
            if (!v) return autocompleteFilterOptions.fixers.slice(0, 10);
            return autocompleteFilterOptions.fixers.filter(function(item) { 
                return item.toLowerCase().includes(v.toLowerCase()); 
            }).slice(0, 10);
        },
        function(v) { if (typeof onFixedFilterChange === 'function') onFixedFilterChange(); },
        function(v) { if (typeof onFixedFilterChange === 'function') onFixedFilterChange(); }
    );
    
    createAutocomplete('fixed-gerrit-status-filter', 'fixed-gerrit-status-list',
        function(v) { 
            var statuses = ['pending', 'approved', 'rejected'];
            if (!v) return statuses;
            return statuses.filter(function(item) { 
                return item.toLowerCase().includes(v.toLowerCase()); 
            });
        },
        function(v) { if (typeof onFixedFilterChange === 'function') onFixedFilterChange(); },
        function(v) { if (typeof onFixedFilterChange === 'function') onFixedFilterChange(); }
    );
    
    createAutocomplete('fixed-fix-type-filter', 'fixed-fix-type-list',
        function(v) { 
            var types = ['script_fix', 'env_fix', 'case_fix', 'bug_fix', 'other'];
            if (!v) return types;
            return types.filter(function(item) { 
                return item.toLowerCase().includes(v.toLowerCase()); 
            });
        },
        function(v) { if (typeof onFixedFilterChange === 'function') onFixedFilterChange(); },
        function(v) { if (typeof onFixedFilterChange === 'function') onFixedFilterChange(); }
    );
    
    createAutocomplete('fixed-team-filter', 'fixed-team-list',
        function(v) { 
            if (!v) return autocompleteFilterOptions.teams.slice(0, 10);
            return autocompleteFilterOptions.teams.filter(function(item) { 
                return item.toLowerCase().includes(v.toLowerCase()); 
            }).slice(0, 10);
        },
        function(v) { if (typeof onFixedFilterChange === 'function') onFixedFilterChange(); },
        function(v) { if (typeof onFixedFilterChange === 'function') onFixedFilterChange(); }
    );
}

// 页面加载完成后初始化自动补全
document.addEventListener('DOMContentLoaded', function() {
    // 延迟初始化，确保过滤选项已加载
    setTimeout(initAutocompleteFilters, 1500);
});

#!/usr/bin/env python3
"""
知识库管理器 (Knowledge Base Manager)

功能：
1. 管理后台KE库和本地KE库
2. 提供统一的检索接口
3. 合并检索结果（优先级：本地 > 后台）
4. 支持缓存
5. 支持用户级私有库

保证：
- 即使本地KE库为空，也能正常使用后台KE库
- 自动降级（Fallback）机制
- 向后兼容现有代码

作者：AI智能体 h16540
日期：2026-03-28

AI_FingerPrint_UUID: 20260328-KE8kR2nL
"""

import os
import json
import yaml
import re
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
import traceback

# 设置日志
logger = logging.getLogger('KEManager')


class KECache:
    """KE库检索缓存"""

    def __init__(self, ttl: int = 3600, max_size: int = 1000):
        """
        初始化缓存

        Args:
            ttl: 缓存过期时间（秒）
            max_size: 最大缓存条目数
        """
        self.cache = {}
        self.ttl = ttl
        self.max_size = max_size

    def get(self, key: str) -> Optional[Any]:
        """获取缓存"""
        if key in self.cache:
            value, timestamp = self.cache[key]

            # 检查是否过期
            if datetime.now().timestamp() - timestamp < self.ttl:
                return value
            else:
                del self.cache[key]

        return None

    def set(self, key: str, value: Any):
        """设置缓存"""
        # 如果缓存已满，删除最旧的条目
        if len(self.cache) >= self.max_size:
            oldest_key = min(self.cache.keys(), key=lambda k: self.cache[k][1])
            del self.cache[oldest_key]

        self.cache[key] = (value, datetime.now().timestamp())

    def clear(self):
        """清空缓存"""
        self.cache.clear()


class LocalKEClient:
    """本地KE库客户端"""

    def __init__(self, base_dir: str, sources: Dict[str, Any]):
        """
        初始化本地KE库客户端

        Args:
            base_dir: 本地KE库根目录
            sources: KE库源配置
        """
        self.base_dir = Path(base_dir)
        self.sources = sources
        logger.info(f"本地KE库初始化: {base_dir}")

    def search(self, ke_type: str, query: str) -> List[Dict[str, Any]]:
        """
        检索本地KE库

        Args:
            ke_type: KE库类型 (cmd, background, example, design)
            query: 检索查询

        Returns:
            结果列表，格式: [{"content": "...", "source": "local", ...}]
        """
        # 检索本地KE库
        # 将 ke_type 转换为内部类型名称
        internal_ke_type = ke_type
        if internal_ke_type in ['cmd_ke', 'background_ke', 'example_ke', 'design_ke']:
            # 去掉 _ke 后缀，与本地源配置匹配
            internal_ke_type = internal_ke_type.replace('_ke', '')

        if internal_ke_type not in self.sources:
            logger.debug(f"本地KE库不支持类型: {ke_type}")
            return []

        source_config = self.sources[internal_ke_type]
        source_path = self.base_dir / source_config['path']

        # 检查路径是否存在
        if not source_path.exists():
            logger.debug(f"本地KE库路径不存在: {source_path}")
            return []

        logger.debug(f"检索本地KE库: {ke_type}, 路径: {source_path}")

        # 根据类型检索
        try:
            if source_config['type'] == 'file':
                results = self._search_file(source_path, query, source_config)
            elif source_config['type'] == 'directory':
                results = self._search_directory(source_path, query, source_config)
            else:
                logger.warning(f"不支持的本地KE库类型: {source_config['type']}")
                results = []
        except Exception as e:
            logger.error(f"本地KE库检索失败: {e}")
            results = []

        # 标记来源
        for result in results:
            result['source'] = 'local'
            result['ke_type'] = ke_type

        logger.debug(f"本地KE库检索完成，返回 {len(results)} 条结果")
        return results

    def _search_file(
        self,
        file_path: Path,
        query: str,
        config: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """检索文件"""
        results = []

        try:
            encoding = config.get('encoding', 'utf-8')
            format_type = config.get('format', 'txt')

            with open(file_path, 'r', encoding=encoding) as f:
                content = f.read()

            if format_type == 'txt':
                results = self._search_txt_file(content, query, file_path)
            elif format_type == 'json':
                results = self._search_json_file(content, query, file_path)
            elif format_type == 'markdown':
                results = self._search_markdown_file(content, query, file_path)

        except Exception as e:
            logger.error(f"检索文件失败 {file_path}: {e}")

        return results

    def _search_directory(
        self,
        dir_path: Path,
        query: str,
        config: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """检索目录"""
        results = []
        recursive = config.get('recursive', True)
        file_patterns = config.get('file_patterns', ['*'])

        # 查找文件
        files = []
        for pattern in file_patterns:
            if recursive:
                files.extend(dir_path.rglob(pattern))
            else:
                files.extend(dir_path.glob(pattern))

        logger.debug(f"在目录中找到 {len(files)} 个文件: {dir_path}")

        # 检索每个文件
        for file_path in files:
            if file_path.is_file():
                file_results = self._search_file(file_path, query, config)
                results.extend(file_results)

        return results

    def _search_txt_file(
        self,
        content: str,
        query: str,
        file_path: Path
    ) -> List[Dict[str, Any]]:
        """检索TXT文件（支持管道符分隔格式）"""
        results = []
        lines = content.split('\n')

        query_lower = query.lower()

        for i, line in enumerate(lines):
            line = line.strip()
            if not line or line.startswith('#'):
                continue

            # 支持管道符格式：命令 | 说明
            if '|' in line:
                parts = line.split('|', 1)
                cmd_part = parts[0].strip()
                desc_part = parts[1].strip() if len(parts) > 1 else ""

                # 检查命令部分是否匹配
                if query_lower in cmd_part.lower():
                    results.append({
                        'content': f"{cmd_part} | {desc_part}",
                        'cmd': cmd_part,
                        'description': desc_part,
                        'line_number': i + 1,
                        'file_path': str(file_path),
                        'confidence': self._calculate_confidence(cmd_part, query)
                    })
            else:
                # 普通文本匹配
                if query_lower in line.lower():
                    results.append({
                        'content': line,
                        'line_number': i + 1,
                        'file_path': str(file_path),
                        'confidence': self._calculate_confidence(line, query)
                    })

        return results

    def _search_json_file(
        self,
        content: str,
        query: str,
        file_path: Path
    ) -> List[Dict[str, Any]]:
        """检索JSON文件"""
        results = []

        try:
            data = json.loads(content)
            results = self._search_json_dict(data, query, str(file_path))

        except Exception as e:
            logger.error(f"解析JSON失败 {file_path}: {e}")

        return results

    def _search_markdown_file(
        self,
        content: str,
        query: str,
        file_path: Path
    ) -> List[Dict[str, Any]]:
        """检索Markdown文件"""
        results = []

        # 按标题分割
        sections = re.split(r'\n#{1,6}\s+', content)

        query_lower = query.lower()

        for section in sections:
            if query_lower in section.lower():
                # 提取第一行作为标题
                lines = section.strip().split('\n')
                title = lines[0] if lines else ""

                results.append({
                    'content': section.strip(),
                    'title': title,
                    'file_path': str(file_path),
                    'confidence': self._calculate_confidence(section, query)
                })

        return results

    def _search_json_dict(
        self,
        data: Any,
        query: str,
        path: str
    ) -> List[Dict[str, Any]]:
        """递归搜索JSON字典"""
        results = []
        query_lower = query.lower()

        if isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, str) and query_lower in value.lower():
                    results.append({
                        'content': value,
                        'key': key,
                        'path': path,
                        'confidence': self._calculate_confidence(value, query)
                    })
                elif isinstance(value, (dict, list)):
                    results.extend(self._search_json_dict(value, query, f"{path}.{key}"))

        elif isinstance(data, list):
            for i, item in enumerate(data):
                results.extend(self._search_json_dict(item, query, f"{path}[{i}]"))

        return results

    def _calculate_confidence(self, content: str, query: str) -> float:
        """计算置信度"""
        content_lower = content.lower()
        query_lower = query.lower()

        # 简单的匹配度计算
        if query_lower in content_lower:
            # 完全匹配：1.0
            if query_lower == content_lower:
                return 1.0
            # 部分匹配：0.5 - 0.9
            return 0.5 + 0.4 * (len(query_lower) / len(content_lower))

        return 0.0


class BackendKEClient:
    """后台KE库客户端"""

    def __init__(self, elasticsearch_hosts: List[str], embedding_api_url: str):
        """
        初始化后台KE库客户端

        Args:
            elasticsearch_hosts: Elasticsearch服务器地址列表
            embedding_api_url: Embedding API地址
        """
        self.es_hosts = elasticsearch_hosts
        self.embedding_api_url = embedding_api_url
        self._search_code_func = None

        logger.info(f"后台KE库初始化: {elasticsearch_hosts}")

    def search(self, ke_type: str, query: str) -> List[Dict[str, Any]]:
        """
        检索后台KE库

        Args:
            ke_type: KE库类型
            query: 检索查询

        Returns:
            结果列表
        """
        try:
            # 延迟导入，避免模块依赖问题
            if self._search_code_func is None:
                self._search_code_func = self._load_search_function()

            if self._search_code_func is None:
                logger.warning("无法加载后台检索函数，使用空结果")
                return []

            # 调用后台检索
            results = self._search_code_func(ke_type, query)

            # 标记来源
            for result in results:
                result['source'] = 'backend'
                result['ke_type'] = ke_type

            logger.debug(f"后台KE库检索完成，返回 {len(results)} 条结果")
            return results

        except Exception as e:
            logger.error(f"后台KE库检索失败: {e}")
            logger.debug(traceback.format_exc())
            return []

    def _load_search_function(self):
        """加载后台检索函数"""
        try:
            # 动态导入data_search_h3c_example.py
            import sys
            script_path = Path(__file__).parent / ".claude" / "skills" / "testcase-to-yaml-converter" / "script" / "data_search_h3c_example.py"

            if not script_path.exists():
                logger.warning(f"后台检索脚本不存在: {script_path}")
                return None

            # 添加到路径
            script_dir = str(script_path.parent)
            if script_dir not in sys.path:
                sys.path.insert(0, script_dir)

            # 导入模块
            import data_search_h3c_example
            return data_search_h3c_example.search_code

        except Exception as e:
            logger.error(f"加载后台检索函数失败: {e}")
            logger.debug(traceback.format_exc())
            return None


class KnowledgeBaseManager:
    """知识库管理器"""

    def __init__(self, config_path: str = None):
        """
        初始化知识库管理器

        Args:
            config_path: 配置文件路径（默认：config/ke_config.yaml）
        """
        # 加载配置
        self.config = self._load_config(config_path)

        # ⭐ 修复：在设置日志之前替换所有 {USER} 占位符
        # 避免 Permission denied 错误（尝试创建 /home/{USER} 目录）
        import getpass
        current_user = getpass.getuser()

        def replace_user_placeholder(obj, user):
            """递归替换字典中的 {USER} 占位符"""
            if isinstance(obj, str):
                return obj.replace('{USER}', user)
            elif isinstance(obj, dict):
                return {k: replace_user_placeholder(v, user) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [replace_user_placeholder(item, user) for item in obj]
            return obj

        self.config = replace_user_placeholder(self.config, current_user)

        # 设置日志
        self._setup_logger()

        logger.info("=" * 80)
        logger.info("知识库管理器初始化")
        logger.info("=" * 80)

        # 初始化本地KE库客户端
        local_base_dir = self.config['local_ke']['base_dir']

        # 支持用户路径占位符（多用户环境）
        if '{USER}' in local_base_dir:
            # 替换为当前用户名
            import getpass
            current_user = getpass.getuser()
            local_base_dir = local_base_dir.replace('{USER}', current_user)
            logger.info(f"检测到用户占位符，使用用户路径: {local_base_dir}")

        elif local_base_dir.startswith('~'):
            # 支持波浪号展开
            local_base_dir = Path(local_base_dir).expanduser()
            local_base_dir = str(local_base_dir)

        elif not Path(local_base_dir).is_absolute():
            # 相对路径，转换为绝对路径（兼容旧逻辑）
            project_root = Path(__file__).parent
            local_base_dir = project_root / local_base_dir
            logger.warning(f"使用相对路径（不推荐）: {local_base_dir}")

        # 确保路径存在，不存在则创建
        local_base_path = Path(local_base_dir)
        if not local_base_path.exists():
            logger.info(f"本地KE库目录不存在，自动创建: {local_base_dir}")
            try:
                local_base_path.mkdir(parents=True, exist_ok=True)
                # 创建子目录结构
                (local_base_path / 'cmd').mkdir(exist_ok=True)
                (local_base_path / 'background').mkdir(exist_ok=True)
                (local_base_path / 'example').mkdir(exist_ok=True)
                (local_base_path / 'design').mkdir(exist_ok=True)
                (local_base_path / 'users').mkdir(exist_ok=True)
                (local_base_path / 'logs').mkdir(exist_ok=True)

                # 创建示例文件
                cmd_file = local_base_path / 'cmd' / 'cmd.txt'
                if not cmd_file.exists():
                    cmd_file.write_text("# 本地命令参考库\n# 格式: 命令 | 说明\n# 例如: display ospf peer | 显示OSPF邻居信息\n")

                logger.info("✅ 本地KE库目录结构已创建")
            except Exception as e:
                logger.error(f"❌ 创建本地KE库目录失败: {e}")

        self.local_client = None
        if self.config['local_ke']['enabled']:
            try:
                self.local_client = LocalKEClient(
                    base_dir=str(local_base_dir),
                    sources=self.config['local_ke']['sources']
                )
                logger.info(f"✅ 本地KE库已启用: {local_base_dir}")
            except Exception as e:
                logger.warning(f"⚠️  本地KE库初始化失败: {e}，将只使用后台KE库")
                self.local_client = None
        else:
            logger.info("❌ 本地KE库已禁用")

        # 初始化后台KE库客户端
        try:
            self.backend_client = BackendKEClient(
                elasticsearch_hosts=self.config['backend_ke']['elasticsearch']['hosts'],
                embedding_api_url=self.config['backend_ke']['embedding']['api_url']
            )
            logger.info(f"✅ 后台KE库已启用: {self.config['backend_ke']['elasticsearch']['hosts']}")
        except Exception as e:
            logger.warning(f"⚠️  后台KE库初始化失败: {e}")
            self.backend_client = None

        # 初始化缓存
        if self.config['cache']['enabled']:
            self.cache = KECache(
                ttl=self.config['cache']['ttl'],
                max_size=self.config['cache']['max_size']
            )
            logger.info("✅ 缓存已启用")
        else:
            self.cache = None
            logger.info("❌ 缓存已禁用")

        logger.info("=" * 80)

    def search(
        self,
        ke_type: str,
        query: str,
        use_local: bool = True,
        use_backend: bool = True
    ) -> List[Dict[str, Any]]:
        """
        统一检索接口

        Args:
            ke_type: KE库类型 (cmd_ke, background_ke, example_ke, design_ke)
            query: 检索查询
            use_local: 是否使用本地KE库
            use_backend: 是否使用后台KE库

        Returns:
            合并后的结果列表
        """
        logger.info(f"检索请求: ke_type={ke_type}, query='{query}'")

        # 检查缓存
        cache_key = f"{ke_type}:{query}"
        if self.cache:
            cached_result = self.cache.get(cache_key)
            if cached_result is not None:
                logger.info(f"✅ 缓存命中: {cache_key}")
                return cached_result

        results = []

        # 并发检索或顺序检索
        if self.config['search_strategy']['concurrent']:
            results = self._concurrent_search(ke_type, query, use_local, use_backend)
        else:
            results = self._sequential_search(ke_type, query, use_local, use_backend)

        # 合并结果（按优先级）
        merged_results = self._merge_results(results, ke_type)

        # 确保有结果（即使本地为空，也要使用后台）
        if self.config['search_strategy']['ensure_results'] and not merged_results:
            logger.warning("⚠️  本地KE库无结果，强制使用后台KE库")
            if use_backend and self.backend_client:
                backend_results = self.backend_client.search(ke_type, query)
                merged_results = backend_results

        # 写入缓存
        if self.cache:
            self.cache.set(cache_key, merged_results)

        logger.info(f"检索完成: 返回 {len(merged_results)} 条结果")
        return merged_results

    def _concurrent_search(
        self,
        ke_type: str,
        query: str,
        use_local: bool,
        use_backend: bool
    ) -> List[Dict[str, Any]]:
        """并发检索"""
        import concurrent.futures

        results = []
        futures = []

        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
            # 本地KE库检索
            if use_local and self.local_client:
                future = executor.submit(self.local_client.search, ke_type, query)
                futures.append(('local', future))

            # 后台KE库检索
            if use_backend and self.backend_client:
                future = executor.submit(self.backend_client.search, ke_type, query)
                futures.append(('backend', future))

            # 等待所有检索完成
            for source, future in futures:
                try:
                    source_results = future.result(timeout=30)
                    results.extend(source_results)
                    logger.debug(f"{source}检索完成: {len(source_results)} 条结果")
                except Exception as e:
                    logger.error(f"{source}检索失败: {e}")

        return results

    def _sequential_search(
        self,
        ke_type: str,
        query: str,
        use_local: bool,
        use_backend: bool
    ) -> List[Dict[str, Any]]:
        """顺序检索（按优先级）"""
        results = []

        # 按优先级检索
        for priority in self.config['local_ke']['priority']:
            if priority == "local" and use_local and self.local_client:
                local_results = self.local_client.search(ke_type, query)
                results.extend(local_results)
                logger.debug(f"本地检索完成: {len(local_results)} 条结果")

                # 如果本地有高质量结果，可以提前返回
                if self._has_high_confidence_results(local_results):
                    logger.info("本地KE库已有高质量结果，跳过后台检索")
                    break

            elif priority == "backend" and use_backend and self.backend_client:
                backend_results = self.backend_client.search(ke_type, query)
                results.extend(backend_results)
                logger.debug(f"后台检索完成: {len(backend_results)} 条结果")

        return results

    def _merge_results(
        self,
        results: List[Dict[str, Any]],
        ke_type: str
    ) -> List[Dict[str, Any]]:
        """合并检索结果"""
        merge_strategy = self.config['search_strategy']['merge_strategy']

        if merge_strategy == "priority":
            return self._merge_by_priority(results, ke_type)
        elif merge_strategy == "weighted":
            return self._merge_by_weight(results)
        else:  # all
            return results[:self.config['search_strategy']['max_results']]

    def _merge_by_priority(
        self,
        results: List[Dict[str, Any]],
        ke_type: str
    ) -> List[Dict[str, Any]]:
        """按优先级合并（本地优先）"""
        # 标记结果来源
        for result in results:
            if 'source' not in result:
                result['source'] = 'unknown'

        # 按来源分组
        local_results = [r for r in results if r.get('source') == 'local']
        backend_results = [r for r in results if r.get('source') == 'backend']

        logger.debug(f"合并结果: 本地={len(local_results)}, 后台={len(backend_results)}")

        # 去重
        if self.config['search_strategy']['deduplicate']:
            backend_results = self._deduplicate(backend_results, local_results)

        # 本地优先
        merged = local_results + backend_results

        # 限制最大返回结果数
        max_results = self.config['search_strategy']['max_results']
        return merged[:max_results]

    def _merge_by_weight(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """按权重合并"""
        # 按置信度排序
        sorted_results = sorted(
            results,
            key=lambda x: x.get('confidence', 0),
            reverse=True
        )

        max_results = self.config['search_strategy']['max_results']
        return sorted_results[:max_results]

    def _deduplicate(
        self,
        backend_results: List[Dict[str, Any]],
        local_results: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """去重（基于内容相似度）"""
        # 简单去重：如果本地已有相同内容，则从后台结果中删除
        local_contents = set()
        for r in local_results:
            content = r.get('content', '')
            if content:
                local_contents.add(content.lower())

        deduplicated = []
        for r in backend_results:
            content = r.get('content', '')
            if content and content.lower() not in local_contents:
                deduplicated.append(r)

        return deduplicated

    def _has_high_confidence_results(
        self,
        results: List[Dict[str, Any]]
    ) -> bool:
        """检查是否有高置信度结果"""
        threshold = self.config['search_strategy']['confidence_threshold']
        return any(r.get('confidence', 0) >= threshold for r in results)

    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """加载配置文件"""
        if config_path is None:
            # 默认配置文件路径
            project_root = Path(__file__).parent
            config_path = project_root / "config" / "ke_config.yaml"

        config_file = Path(config_path)

        if not config_file.exists():
            logger.warning(f"配置文件不存在: {config_file}，使用默认配置")
            return self._get_default_config()

        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            return config
        except Exception as e:
            logger.error(f"加载配置文件失败: {e}，使用默认配置")
            return self._get_default_config()

    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            'backend_ke': {
                'elasticsearch': {'hosts': ['http://10.144.41.149:9200']},
                'embedding': {'api_url': 'http://10.144.41.149:4000/v1/embeddings'}
            },
            'local_ke': {
                'enabled': True,
                'base_dir': 'Local KE',
                'priority': ['local', 'backend'],
                'sources': {}
            },
            'search_strategy': {
                'concurrent': True,
                'merge_strategy': 'priority',
                'max_results': 20,
                'confidence_threshold': 0.3,
                'ensure_results': True
            },
            'cache': {
                'enabled': True,
                'ttl': 3600,
                'max_size': 1000
            },
            'logging': {
                'level': 'INFO',
                'log_file': '/home/h16540/project/h16540/logs/ke_manager.log'
            }
        }

    def _setup_logger(self):
        """设置日志"""
        global logger

        log_level = self.config['logging'].get('level', 'INFO')
        log_file = self.config['logging'].get('log_file', '/home/h16540/project/h16540/logs/ke_manager.log')

        # 创建日志目录
        Path(log_file).parent.mkdir(parents=True, exist_ok=True)

        # 配置日志
        logger.setLevel(getattr(logging, log_level))

        # 清除现有处理器
        logger.handlers.clear()

        # 文件处理器
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.DEBUG)

        # 控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)

        # 格式化器
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)


# =====================================================================
# 便捷函数
# =====================================================================

def search_ke(ke_type: str, query: str, use_local: bool = True) -> List[Dict[str, Any]]:
    """
    便捷检索函数

    Args:
        ke_type: KE库类型
        query: 检索查询
        use_local: 是否使用本地KE库

    Returns:
        检索结果列表
    """
    manager = KnowledgeBaseManager()
    return manager.search(ke_type, query, use_local=use_local, use_backend=True)


# =====================================================================
# 测试代码
# =====================================================================

if __name__ == '__main__':
    # 测试本地KE库检索
    print("=" * 80)
    print("测试本地KE库检索")
    print("=" * 80)

    manager = KnowledgeBaseManager()

    # 测试检索
    query = "display ospf peer"
    results = manager.search('cmd_ke', query)

    print(f"\n检索查询: {query}")
    print(f"返回结果: {len(results)} 条")

    for i, result in enumerate(results, 1):
        print(f"\n结果 {i}:")
        print(f"  来源: {result.get('source', 'unknown')}")
        print(f"  置信度: {result.get('confidence', 0):.2f}")
        print(f"  内容: {result.get('content', '')[:100]}")

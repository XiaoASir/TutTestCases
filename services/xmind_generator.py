# -*- coding: utf-8 -*-
"""
XMind 测试点文件生成器 - 修复版
使用 zipfile 手动构建 XMind 8+ 格式，确保文件可正常打开
"""

import os
import json
import zipfile
import logging
import time

logger = logging.getLogger(__name__)


class XMindGenerator:

    @staticmethod
    def generate(test_points: list, project_name: str, output_path: str) -> str:
        """生成 XMind 文件（兼容 XMind 8+）"""
        try:
            os.makedirs(output_path, exist_ok=True)
            file_path = os.path.join(output_path, "test_points.xmind")

            if os.path.exists(file_path):
                os.remove(file_path)

            # 按模块分组
            modules = {}
            for tp in test_points:
                module = tp.get('module', '未分类')
                if module not in modules:
                    modules[module] = []
                modules[module].append(tp)

            # 构建内容 JSON
            topic_id_counter = [1]

            def make_topic(title, children=None):
                topic_id_counter[0] += 1
                topic = {
                    "id": f"topic_{topic_id_counter[0]:06d}",
                    "class": "topic",
                    "title": title
                }
                if children:
                    topic["children"] = {"attached": children}
                return topic

            # 构建模块和测试点树
            module_topics = []
            for module_name, points in modules.items():
                # 按分类分组
                categories = {}
                for point in points:
                    cat = point.get('category', '其他')
                    if cat not in categories:
                        categories[cat] = []
                    categories[cat].append(point)

                cat_topics = []
                for cat_name, cat_points in categories.items():
                    point_topics = []
                    for point in cat_points:
                        point_id = point.get('point_id', '')
                        description = point.get('description', '')
                        priority = point.get('priority', 'P2')

                        title = f"[{point_id}] {description}"
                        if len(title) > 120:
                            title = title[:117] + "..."

                        pt = make_topic(title)
                        # 添加优先级标记
                        marker_map = {
                            'P0': 'priority-1',
                            'P1': 'priority-2',
                            'P2': 'priority-3',
                            'P3': 'priority-4'
                        }
                        if priority in marker_map:
                            pt["markers"] = [{"markerId": marker_map[priority]}]
                        point_topics.append(pt)

                    cat_topic = make_topic(cat_name, point_topics)
                    cat_topics.append(cat_topic)

                module_topic = make_topic(module_name, cat_topics)
                module_topics.append(module_topic)

            # 根主题
            root_topic = make_topic(project_name, module_topics)

            # content.json 内容
            content = [
                {
                    "id": f"sheet_{int(time.time())}",
                    "class": "sheet",
                    "title": project_name,
                    "rootTopic": root_topic
                }
            ]

            # metadata.json
            metadata = {
                "creator": {
                    "name": "XMind",
                    "version": "13.0.0"
                }
            }

            # manifest.json
            manifest = {
                "file-entries": {
                    "content.json": {},
                    "metadata.json": {}
                }
            }

            # 写入 ZIP 文件
            with zipfile.ZipFile(file_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("content.json", json.dumps(content, ensure_ascii=False, indent=2))
                zf.writestr("metadata.json", json.dumps(metadata, ensure_ascii=False, indent=2))
                zf.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))

            logger.info(f"XMind 已生成: {file_path}")
            return file_path

        except Exception as e:
            logger.error(f"生成 XMind 失败: {e}")
            raise RuntimeError(f"生成 XMind 失败: {e}")

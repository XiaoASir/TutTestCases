# -*- coding: utf-8 -*-
"""
MiMo 大模型客户端 - 批量生成测试点和用例
"""

import json
import re
import time
import logging
import requests

logger = logging.getLogger(__name__)


class MiMoClient:

    def __init__(self, api_key: str, base_url: str, model: str, timeout: int = 3000, max_retries: int = 3):
        self.api_key = api_key
        self.base_url = base_url.rstrip('/')
        self.model = model
        self.timeout = timeout
        self.max_retries = max_retries
        self.messages_url = f"{self.base_url}/v1/messages"

    def _call_api(self, messages: list, system_prompt: str = "", max_tokens: int = 8000) -> str:
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        }
        payload = {
            "model": self.model,
            "max_tokens": max_tokens,
            "messages": messages
        }
        if system_prompt:
            payload["system"] = system_prompt

        last_error = None
        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info(f"调用 API (第 {attempt} 次)...")
                start_time = time.time()
                response = requests.post(
                    self.messages_url, headers=headers, json=payload,
                    timeout=(30, self.timeout)
                )
                elapsed = time.time() - start_time
                logger.info(f"API 完成，耗时: {elapsed:.1f}秒")

                if response.status_code == 200:
                    result = response.json()
                    content_blocks = result.get("content", [])
                    return "".join(b.get("text", "") for b in content_blocks if b.get("type") == "text")
                else:
                    last_error = f"状态码 {response.status_code}: {response.text}"
                    logger.error(last_error)
            except requests.exceptions.Timeout:
                last_error = f"请求超时 ({self.timeout}秒)"
                logger.warning(last_error)
            except requests.exceptions.ConnectionError:
                last_error = "无法连接 API 服务"
                logger.error(last_error)
            except Exception as e:
                last_error = str(e)
                logger.error(last_error)

            if attempt < self.max_retries:
                time.sleep(attempt * 5)

        raise RuntimeError(f"API 调用失败 ({self.max_retries} 次): {last_error}")

    @staticmethod
    def _extract_json(text: str):
        if not text or not text.strip():
            raise ValueError("返回内容为空")
        text = text.strip()

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

        json_pattern = r'```(?:json)?\s*\n?([\s\S]*?)\n?```'
        for match in re.findall(json_pattern, text):
            try:
                return json.loads(match.strip())
            except json.JSONDecodeError:
                continue

        for start_char, end_char in [('[', ']'), ('{', '}')]:
            start_idx = text.find(start_char)
            if start_idx == -1:
                continue
            content = text[start_idx:]
            try:
                return json.loads(content)
            except json.JSONDecodeError:
                pass

            if start_char == '[':
                objects = []
                obj_start = -1
                depth = 0
                in_str = False
                esc_next = False
                for i, c in enumerate(content):
                    if esc_next:
                        esc_next = False
                        continue
                    if c == '\\':
                        esc_next = True
                        continue
                    if c == '"' and not esc_next:
                        in_str = not in_str
                        continue
                    if in_str:
                        continue
                    if c == '{':
                        if depth == 0:
                            obj_start = i
                        depth += 1
                    elif c == '}':
                        if depth > 0:
                            depth -= 1
                            if depth == 0 and obj_start >= 0:
                                try:
                                    objects.append(json.loads(content[obj_start:i+1]))
                                except json.JSONDecodeError:
                                    pass
                                obj_start = -1
                if objects:
                    return objects

        raise ValueError("无法提取有效 JSON")

    def generate_test_points(self, prd_content: str) -> list:
        """生成全面的测试点"""
        system_prompt = """你是资深测试专家，负责从PRD文档中提炼最全面、最详细的测试点。

输出格式（严格JSON数组）：
[{"point_id":"TP-001","module":"模块名","description":"测试点描述","priority":"P0","category":"分类"}]

测试维度（必须全部覆盖）：

1. 功能测试（正常流程）
   - 核心业务流程的正常操作
   - 各功能模块的正常输入输出
   - 业务规则和逻辑验证
   - 数据流转和状态变更

2. 异常测试（异常流程）
   - 无效输入（空值、超长、特殊字符、SQL注入、XSS）
   - 网络异常（断网、超时、弱网）
   - 服务异常（服务不可用、返回错误）
   - 并发冲突（重复提交、竞态条件）
   - 权限不足场景

3. 边界测试
   - 输入框最大/最小长度
   - 数值上下限、0值、负数
   - 日期边界（跨年、跨月、闰年）
   - 列表为空、单条、满载
   - 文件大小边界、格式边界

4. 兼容性测试
   - 主流浏览器（Chrome、Firefox、Safari、Edge）
   - 移动端（iOS、Android）
   - 不同分辨率/屏幕尺寸
   - 横竖屏切换

5. 性能测试
   - 大数据量加载
   - 接口响应时间
   - 并发用户压力
   - 内存/CPU占用

6. 安全测试
   - SQL注入防护
   - XSS攻击防护
   - CSRF防护
   - 越权访问
   - 敏感数据加密
   - 文件上传安全

7. 稳定性测试
   - 长时间运行
   - 重复操作同一功能
   - 频繁切换页面
   - 资源释放验证

8. 用户体验测试
   - 操作反馈（loading、成功、失败提示）
   - 错误信息可读性
   - 快捷键支持
   - 操作可撤销

9. 数据完整性
   - 必填字段校验
   - 数据格式校验（邮箱、手机、身份证）
   - 数据精度（金额、百分比）
   - 数据一致性

要求：
- 按功能模块分组
- 每个模块必须覆盖上述所有维度（如适用）
- 测试点描述要具体，不要笼统
- 优先级: P0=阻塞级 P1=严重 P2=一般 P3=轻微
- 只输出JSON数组，不要其他内容
- 确保JSON格式完整可解析"""

        max_len = 8000
        if len(prd_content) > max_len:
            prd_content = prd_content[:max_len] + "\n[内容已截断]"

        user_prompt = f"""请分析以下PRD文档，生成最全面、最详细的测试点。

要求：
- 覆盖所有测试维度：功能、异常、边界、兼容性、性能、安全、稳定性、用户体验、数据完整性
- 每个功能模块至少生成10-15个测试点
- 测试点描述要具体可执行
- 按模块分组，确保无遗漏

PRD文档内容：
{prd_content}

只输出JSON数组，确保格式完整。"""

        messages = [{"role": "user", "content": user_prompt}]
        response_text = self._call_api(messages, system_prompt, max_tokens=16000)

        try:
            test_points = self._extract_json(response_text)
            if isinstance(test_points, dict):
                for key in ['test_points', 'points', 'data', 'items']:
                    if key in test_points and isinstance(test_points[key], list):
                        test_points = test_points[key]
                        break
            if not isinstance(test_points, list):
                raise ValueError("返回结果不是数组")
            logger.info(f"生成 {len(test_points)} 个测试点")
            return test_points
        except Exception as e:
            logger.error(f"解析测试点失败: {e}")
            logger.error(f"原始返回: {response_text[:2000]}")
            raise RuntimeError(f"解析测试点失败: {e}")

    def generate_test_cases_batch(self, prd_content: str, test_points: list, batch_size: int = 20) -> tuple:
        """分批生成测试用例，返回 (all_cases, progress_events)"""
        all_cases = []
        progress_events = []
        total = len(test_points)
        batches = [test_points[i:i+batch_size] for i in range(0, total, batch_size)]
        total_batches = len(batches)

        logger.info(f"共 {total} 个测试点，分 {total_batches} 批生成用例，每批 {batch_size} 个")

        for batch_idx, batch_points in enumerate(batches):
            logger.info(f"生成第 {batch_idx+1}/{total_batches} 批用例")

            batch_cases = self._generate_batch_cases(prd_content, batch_points, batch_idx+1, total_batches)
            all_cases.extend(batch_cases)

            # 计算进度 (35% - 85%)
            percent = 35 + int(50 * (batch_idx + 1) / total_batches)
            progress_events.append({
                'percent': percent,
                'step': 'test_cases_batch',
                'message': f'用例生成中: 第{batch_idx+1}/{total_batches}批完成，已生成{len(all_cases)}条'
            })

        logger.info(f"用例生成完成，共 {len(all_cases)} 条")
        return all_cases, progress_events

    def _generate_batch_cases(self, prd_content: str, batch_points: list, batch_num: int, total_batches: int) -> list:
        """生成单批测试用例"""
        system_prompt = """你是测试工程师，根据测试点生成详细的测试用例。

输出格式（严格JSON数组）：
[{"case_id":"TC-模块-001","case_name":"用例名称","precondition":"预置条件","test_data":"测试数据","steps":["步骤1","步骤2"],"expected_result":"预期结果","priority":"P0","module":"模块/功能点","related_tp":"关联测试点ID"}]

字段说明：
1. case_id: 格式为 TC-模块缩写-序号，如 TC-LOGIN-001
2. case_name: 一句话描述测试场景，简洁明了
3. precondition: 环境、账号、初始数据、页面状态等前置条件
4. test_data: 账号、密码、入参、特殊值等测试数据（单独拎出）
5. steps: 操作步骤，1、2、3 简写，关键步骤
6. expected_result: 页面表现、弹窗提示、数据库变化、接口返回等
7. priority: P0冒烟/P1重要/P2普通/P3次要
8. module: 归属哪个页面/功能点

要求：
1. 每个测试点必须生成3-5条用例，不要遗漏任何测试点
2. 覆盖正常流程、异常流程、边界场景
3. 测试步骤具体可执行，预期结果明确可验证
4. test_data 单独列出，不要散在步骤中
5. 只输出JSON数组，不要其他内容
6. 确保JSON格式完整可解析"""

        points_desc = json.dumps(batch_points, ensure_ascii=False)
        if len(points_desc) > 15000:
            points_desc = points_desc[:15000] + '...]'

        user_prompt = f"""当前批次 {batch_num}/{total_batches}。

PRD摘要（参考）：
{prd_content[:2000]}

本批测试点（共{len(batch_points)}个，每个必须生成3-5条用例）：
{points_desc}

请为本批每个测试点生成3-5条详细测试用例。
case_id 格式: TC-模块缩写-序号（如 TC-LOGIN-001）。
只输出JSON数组，确保格式完整。"""

        messages = [{"role": "user", "content": user_prompt}]
        max_tokens = max(16000, len(batch_points) * 500)
        response_text = self._call_api(messages, system_prompt, max_tokens=max_tokens)

        try:
            test_cases = self._extract_json(response_text)
            if isinstance(test_cases, dict):
                for key in ['test_cases', 'cases', 'data', 'items']:
                    if key in test_cases and isinstance(test_cases[key], list):
                        test_cases = test_cases[key]
                        break
            if not isinstance(test_cases, list):
                raise ValueError("返回结果不是数组")
            logger.info(f"第 {batch_num} 批生成 {len(test_cases)} 条用例")
            return test_cases
        except Exception as e:
            logger.error(f"第 {batch_num} 批解析用例失败: {e}")
            logger.error(f"原始返回: {response_text[:1000]}")
            # 单批失败不中断整个流程，返回空列表
            return []

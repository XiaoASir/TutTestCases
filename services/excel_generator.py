# -*- coding: utf-8 -*-
"""
Excel 测试用例文件生成器 - 新版字段格式
"""

import os
import logging

logger = logging.getLogger(__name__)


class ExcelGenerator:

    # 新版表头
    HEADERS = [
        "用例ID", "用例名称", "预置条件", "测试数据",
        "操作步骤", "预期结果", "优先级", "模块/功能点",
        "实际结果", "测试状态"
    ]

    # 列宽配置
    COLUMN_WIDTHS = [16, 30, 25, 25, 45, 40, 10, 15, 20, 12]

    @staticmethod
    def generate(test_cases: list, project_name: str, output_path: str) -> str:
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.utils import get_column_letter

            os.makedirs(output_path, exist_ok=True)
            file_path = os.path.join(output_path, "test_cases.xlsx")

            wb = Workbook()
            ws = wb.active
            ws.title = "测试用例"

            # ==================== 表头样式 ====================
            header_font = Font(name='Microsoft YaHei', size=11, bold=True, color='FFFFFF')
            header_fill = PatternFill(start_color='1F3864', end_color='1F3864', fill_type='solid')
            header_align = Alignment(horizontal='center', vertical='center', wrap_text=True)
            thin_border = Border(
                left=Side(style='thin', color='D9D9D9'),
                right=Side(style='thin', color='D9D9D9'),
                top=Side(style='thin', color='D9D9D9'),
                bottom=Side(style='thin', color='D9D9D9')
            )

            # 写入表头
            for col_idx, header in enumerate(ExcelGenerator.HEADERS, 1):
                cell = ws.cell(row=1, column=col_idx, value=header)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_align
                cell.border = thin_border

            # 设置列宽
            for col_idx, width in enumerate(ExcelGenerator.COLUMN_WIDTHS, 1):
                ws.column_dimensions[get_column_letter(col_idx)].width = width

            # ==================== 冻结表头行 + 前两列 ====================
            # 冻结点设在 C2，即前两列(A,B)和第一行都被冻结
            ws.freeze_panes = 'C2'

            # ==================== 数据样式 ====================
            light_fill = PatternFill(start_color='F2F7FB', end_color='F2F7FB', fill_type='solid')
            white_fill = PatternFill(start_color='FFFFFF', end_color='FFFFFF', fill_type='solid')
            data_font = Font(name='Microsoft YaHei', size=10)
            data_align = Alignment(vertical='center', wrap_text=True)
            center_align = Alignment(horizontal='center', vertical='center', wrap_text=True)

            # 优先级颜色
            priority_fills = {
                'P0': PatternFill(start_color='FEE2E2', end_color='FEE2E2', fill_type='solid'),
                'P1': PatternFill(start_color='FEF3C7', end_color='FEF3C7', fill_type='solid'),
                'P2': PatternFill(start_color='DBEAFE', end_color='DBEAFE', fill_type='solid'),
                'P3': PatternFill(start_color='F0FDF4', end_color='F0FDF4', fill_type='solid'),
            }

            # 排序
            sorted_cases = sorted(test_cases, key=lambda x: (x.get('module', ''), x.get('case_id', '')))
            current_module = None
            color_idx = 0

            for row_idx, case in enumerate(sorted_cases, 2):
                module = case.get('module', '')
                if module != current_module:
                    current_module = module
                    color_idx = (color_idx + 1) % 2

                row_fill = light_fill if color_idx == 0 else white_fill

                # 操作步骤
                steps = case.get('steps', [])
                if isinstance(steps, list):
                    steps_text = "\n".join([f"{i+1}. {s}" for i, s in enumerate(steps)])
                else:
                    steps_text = str(steps)

                # 数据行
                row_data = [
                    case.get('case_id', ''),
                    case.get('case_name', case.get('title', '')),
                    case.get('precondition', ''),
                    case.get('test_data', ''),
                    steps_text,
                    case.get('expected_result', ''),
                    case.get('priority', ''),
                    case.get('module', ''),
                    case.get('actual_result', ''),
                    case.get('test_status', '未测')
                ]

                for col_idx, value in enumerate(row_data, 1):
                    cell = ws.cell(row=row_idx, column=col_idx, value=value)
                    cell.font = data_font
                    cell.border = thin_border

                    # 优先级列居中并着色
                    if col_idx == 7:  # 优先级
                        cell.alignment = center_align
                        p = str(value).strip()
                        if p in priority_fills:
                            cell.fill = priority_fills[p]
                            if p == 'P0':
                                cell.font = Font(name='Microsoft YaHei', size=10, bold=True, color='DC2626')
                            elif p == 'P1':
                                cell.font = Font(name='Microsoft YaHei', size=10, bold=True, color='D97706')
                    elif col_idx in (1, 10):  # 用例ID、测试状态居中
                        cell.alignment = center_align
                        cell.fill = row_fill
                    elif col_idx == 9:  # 实际结果（空，留给测试人员填写）
                        cell.fill = PatternFill(start_color='FFF9E6', end_color='FFF9E6', fill_type='solid')
                    else:
                        cell.alignment = data_align
                        cell.fill = row_fill

            # ==================== 自动筛选 ====================
            last_row = len(sorted_cases) + 1
            last_col = get_column_letter(len(ExcelGenerator.HEADERS))
            ws.auto_filter.ref = f"A1:{last_col}{last_row}"

            # 行高
            ws.row_dimensions[1].height = 30
            for row_idx in range(2, last_row + 1):
                ws.row_dimensions[row_idx].height = 45

            # ==================== 添加说明sheet ====================
            ws2 = wb.create_sheet("填写说明")
            instructions = [
                ["字段", "说明", "示例"],
                ["用例ID", "TC-模块缩写-序号", "TC-LOGIN-001"],
                ["用例名称", "一句话描述测试场景", "验证正确账号密码登录成功"],
                ["预置条件", "环境、账号、初始数据、页面状态", "1.测试环境已部署 2.已有注册账号"],
                ["测试数据", "账号、密码、入参、特殊值", "账号:admin 密码:123456"],
                ["操作步骤", "关键步骤1、2、3简写", "1.打开登录页 2.输入账号密码 3.点击登录"],
                ["预期结果", "页面、弹窗、数据库、接口返回", "1.跳转首页 2.显示欢迎信息"],
                ["优先级", "P0冒烟/P1重要/P2普通/P3次要", "P0"],
                ["模块/功能点", "归属哪个页面功能", "登录模块"],
                ["实际结果", "测试执行后填写", ""],
                ["测试状态", "未测/通过/不通过/阻塞", "未测"],
            ]
            for row_idx, row_data in enumerate(instructions, 1):
                for col_idx, value in enumerate(row_data, 1):
                    cell = ws2.cell(row=row_idx, column=col_idx, value=value)
                    if row_idx == 1:
                        cell.font = Font(name='Microsoft YaHei', size=11, bold=True, color='FFFFFF')
                        cell.fill = PatternFill(start_color='1F3864', end_color='1F3864', fill_type='solid')
                    else:
                        cell.font = Font(name='Microsoft YaHei', size=10)
                    cell.alignment = Alignment(vertical='center', wrap_text=True)

            ws2.column_dimensions['A'].width = 15
            ws2.column_dimensions['B'].width = 40
            ws2.column_dimensions['C'].width = 30

            # 保存
            wb.save(file_path)
            logger.info(f"Excel 已生成: {file_path}")
            return file_path

        except ImportError:
            raise ImportError("请安装 openpyxl: pip install openpyxl")
        except Exception as e:
            logger.error(f"生成 Excel 失败: {e}")
            raise RuntimeError(f"生成 Excel 失败: {e}")

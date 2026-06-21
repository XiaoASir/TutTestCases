# -*- coding: utf-8 -*-
"""
文档解析服务 - 支持 docx, doc, pdf, txt
"""

import os
import logging

logger = logging.getLogger(__name__)


class DocumentParser:

    @staticmethod
    def parse(file_path: str) -> dict:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")

        file_size = os.path.getsize(file_path)
        file_ext = os.path.splitext(file_path)[1].lower().strip('.')
        filename = os.path.basename(file_path)

        content = ""
        if file_ext == 'docx':
            content = DocumentParser._parse_docx(file_path)
        elif file_ext == 'doc':
            content = DocumentParser._parse_doc(file_path)
        elif file_ext == 'pdf':
            content = DocumentParser._parse_pdf(file_path)
        elif file_ext == 'txt':
            content = DocumentParser._parse_txt(file_path)
        else:
            raise ValueError(f"不支持的文件格式: .{file_ext}")

        preview = content[:500] + "..." if len(content) > 500 else content

        return {
            "filename": filename,
            "content": content,
            "file_type": file_ext,
            "file_size": file_size,
            "preview": preview,
            "content_length": len(content)
        }

    @staticmethod
    def _parse_docx(file_path: str) -> str:
        try:
            from docx import Document
            doc = Document(file_path)
            content_parts = []

            for element in doc.element.body:
                tag = element.tag.split('}')[-1] if '}' in element.tag else element.tag
                if tag == 'p':
                    text = element.text
                    if text and text.strip():
                        content_parts.append(text.strip())
                elif tag == 'tbl':
                    for row in element.findall('.//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tr'):
                        cells = []
                        for cell in row.findall('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}tc'):
                            cell_text = ""
                            for p in cell.findall('.//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t'):
                                if p.text:
                                    cell_text += p.text
                            cells.append(cell_text.strip())
                        if any(cells):
                            content_parts.append(" | ".join(cells))

            return "\n".join(content_parts)
        except ImportError:
            raise ImportError("请安装 python-docx: pip install python-docx")

    @staticmethod
    def _parse_doc(file_path: str) -> str:
        raise RuntimeError(
            "无法解析 .doc 格式。请将文件转换为 .docx 或 .txt 格式后重新上传。"
        )

    @staticmethod
    def _parse_pdf(file_path: str) -> str:
        try:
            from PyPDF2 import PdfReader
            reader = PdfReader(file_path)
            content_parts = []
            for i, page in enumerate(reader.pages):
                text = page.extract_text()
                if text and text.strip():
                    content_parts.append(f"--- 第 {i + 1} 页 ---")
                    content_parts.append(text.strip())
            if not content_parts:
                raise RuntimeError("PDF 无法提取文本，可能是扫描版")
            return "\n\n".join(content_parts)
        except ImportError:
            raise ImportError("请安装 PyPDF2: pip install PyPDF2")

    @staticmethod
    def _parse_txt(file_path: str) -> str:
        for encoding in ['utf-8', 'utf-8-sig', 'gbk', 'gb2312', 'latin-1']:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    return f.read()
            except UnicodeDecodeError:
                continue
        raise RuntimeError("无法读取 TXT 文件，编码格式不支持")

    @staticmethod
    def get_file_size_str(size_bytes: int) -> str:
        if size_bytes < 1024:
            return f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            return f"{size_bytes / 1024:.1f} KB"
        else:
            return f"{size_bytes / (1024 * 1024):.1f} MB"

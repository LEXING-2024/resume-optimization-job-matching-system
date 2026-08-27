import io
import json
import asyncio
import re
import traceback
from docx import Document
from fastapi.responses import StreamingResponse
import markdown
import numpy as np
import pandas as pd
from fastapi import FastAPI, UploadFile, File, Form, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from database import engine, Base, get_db
from pydantic import BaseModel
from sqlalchemy.orm import Session
from docx import Document
from htmldocx import HtmlToDocx

from models import MatchRecord
from agent import (
    build_job_vectorstore,
    extract_text_from_pdf_bytes,
    extract_text_from_docx_bytes,
    analyze_resume_agent,
    analyze_resume_match_detailed,
    generate_markdown_resume,
    generate_markdown_resume_with_suggestions,
    match_resume_with_jobs_fast,
    match_resume_with_jobs_detailed,
    rough_match,
)

Base.metadata.create_all(bind=engine)
app = FastAPI(title="AI 简历匹配系统 API")

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== 全局变量：岗位库缓存 ====================
CSV_FILE_PATH = "./data/boss_python_job.csv"
jobs_cache = []
is_cache_loaded = False

def load_jobs_from_csv():
    global jobs_cache, is_cache_loaded
    try:
        df = pd.read_csv(CSV_FILE_PATH, dtype=str, keep_default_na=False).fillna('')
        jobs_cache = df.to_dict(orient='records')
        is_cache_loaded = True
        print(f"✅ 已加载 {len(jobs_cache)} 条岗位信息")
    except Exception as e:
        print(f"❌ 加载 CSV 失败: {e}")
        jobs_cache = []
        is_cache_loaded = False

# ==================== 接口：简历深度分析（单岗位） ====================
@app.post("/api/match")
async def match_resume(
    job_title: str = Form(...),
    resume_file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    # 1. 解析简历
    file_bytes = await resume_file.read()
    filename = resume_file.filename.lower()
    
    if filename.endswith('.pdf'):
        resume_text = extract_text_from_pdf_bytes(file_bytes)
    elif filename.endswith('.docx') or filename.endswith('.doc'):
        resume_text = extract_text_from_docx_bytes(file_bytes)
    else:
        raise HTTPException(status_code=400, detail="目前仅支持 PDF 或 Word 格式简历")
    
    if len(resume_text.strip()) < 50:
        raise HTTPException(status_code=400, detail="简历解析失败或内容过少")

    # 2. AI 分析（放入线程池执行）
    try:
        analysis_result = await asyncio.to_thread(
            analyze_resume_agent, resume_text, job_title
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI分析异常: {str(e)}")

    if not analysis_result:
        raise HTTPException(status_code=500, detail="AI分析异常，请重试")

    # 3. 结果入库（补充 analysis_type 和 recommended_position）
    new_record = MatchRecord(
        analysis_type='single',
        job_title=job_title,
        resume_text=resume_text,
        match_score=analysis_result.get("match_score", 0),
        core_strengths=json.dumps(analysis_result.get("core_strengths", []), ensure_ascii=False),
        missing_skills=json.dumps(analysis_result.get("missing_skills", []), ensure_ascii=False),
        optimization_suggestions=json.dumps(analysis_result.get("optimization_suggestions", []), ensure_ascii=False),
        recommended_position=analysis_result.get("recommended_position"),
        project_methods=json.dumps(analysis_result.get("project_methods", []), ensure_ascii=False),
        project_suggestions=json.dumps(analysis_result.get("project_suggestions", []), ensure_ascii=False),
    )
    await asyncio.to_thread(db.add, new_record)
    await asyncio.to_thread(db.commit)

    analysis_result["resume_text"] = resume_text
    try:
        # 生成优化后的 Markdown 简历（已融合优化建议）
        optimized_markdown = await asyncio.to_thread(
            generate_markdown_resume_with_suggestions,
            resume_text,
            job_title,
            analysis_result.get("optimization_suggestions", [])
        )
        analysis_result["optimized_markdown"] = optimized_markdown
    except Exception as e:
            # 即使生成失败也不影响主流程，仅记录日志
        print(f"生成优化Markdown失败: {e}")
    analysis_result["optimized_markdown"] = ""

    return {"code": 200, "message": "分析成功", "data": analysis_result}


# ==================== 新增接口：导出排版好的 Word 简历 ====================
class ExportRequest(BaseModel):
    html_content: str

@app.post("/api/export_resume")
async def export_resume(req: ExportRequest):
    """
    接收前端修改后的富文本 HTML，保留格式并导出为 Word 文档
    """
    try:
        clean_html = req.html_content
        
        # 【新增】：移除所有图片 <img> 标签
        # 解决 htmldocx 无法解析 base64 图片导致 OSError 的问题
        clean_html = re.sub(r'<img[^>]*>', '', clean_html)
        
        # 将浏览器的 <div> 换行替换为标准的 <p> 段落
        clean_html = re.sub(r'<div[^>]*>', '<p>', clean_html)
        clean_html = re.sub(r'</div>', '</p>', clean_html)
        
        # 移除 span 标签（保留文字），去除前端的一键应用高亮背景
        clean_html = re.sub(r'<span[^>]*>', '', clean_html)
        clean_html = re.sub(r'</span>', '', clean_html)
        
        # 处理 <br> 换行标签
        clean_html = re.sub(r'<br\s*/?>', '<p></p>', clean_html)

        # 2. 转换为 Word
        document = Document()
        new_parser = HtmlToDocx()
        
        # 将清理后的 HTML 内容写入到 Word 文档中
        new_parser.add_html_to_document(clean_html, document)
        
        # 3. 保存到内存中并返回文件流
        f = io.BytesIO()
        document.save(f)
        f.seek(0)
        
        return StreamingResponse(
            f, 
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": "attachment; filename=Optimized_Resume.docx"}
        )
    except Exception as e:
        print("=== 导出 Word 失败，详细报错如下 ===")
        traceback.print_exc()  
        raise HTTPException(status_code=500, detail=f"导出Word失败: {str(e)}")
    

# ==================== 接口：获取历史记录 ====================
@app.get("/api/history")
def get_history(db: Session = Depends(get_db)):
    records = db.query(MatchRecord).order_by(MatchRecord.id.desc()).all()
    return {"code": 200, "data": records}

# ==================== 接口：删除历史记录 ====================
@app.delete("/api/history/{record_id}")
def delete_history(record_id: int, db: Session = Depends(get_db)):
    record = db.query(MatchRecord).filter(MatchRecord.id == record_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="记录不存在")
    db.delete(record)
    db.commit()
    return {"code": 200, "message": "删除成功"}

# ==================== 接口：分页获取岗位列表 ====================
@app.get("/api/jobs")
def get_jobs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100)
):
    load_jobs_from_csv()
    if not is_cache_loaded:
        raise HTTPException(status_code=503, detail="数据加载中，请稍后")
    total = len(jobs_cache)
    start = (page - 1) * page_size
    end = start + page_size
    data = jobs_cache[start:end]
    return {
        "code": 200,
        "data": {
            "list": data,
            "total": total,
            "page": page,
            "page_size": page_size
        }
    }

# ==================== 接口：获取所有岗位（不分页） ====================
@app.get("/api/jobs/all")
def get_all_jobs():
    if not is_cache_loaded:
        raise HTTPException(status_code=503, detail="数据加载中，请稍后")
    return {"code": 200, "data": jobs_cache}

# ==================== 接口：从岗位库匹配（详细对比分析） ====================

@app.post("/api/match_jobs")
async def match_jobs(
    resume_file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    上传简历，从岗位库中匹配最合适的岗位（粗筛 + 详细对比分析），并保存结果。
    """
    # 解析简历
    file_bytes = await resume_file.read()
    filename = resume_file.filename.lower()
    
    if filename.endswith('.pdf'):
        resume_text = extract_text_from_pdf_bytes(file_bytes)
    elif filename.endswith('.docx') or filename.endswith('.doc'):
        resume_text = extract_text_from_docx_bytes(file_bytes)
    else:
        raise HTTPException(status_code=400, detail="目前仅支持 PDF 或 Word 格式简历")
    
    if len(resume_text.strip()) < 50:
        raise HTTPException(status_code=400, detail="简历解析失败或内容过少")

    # 调用详细对比分析匹配函数（同步，放入线程池）
    try:
        matched_jobs = await asyncio.to_thread(
            match_resume_with_jobs_detailed,
            resume_text,
            CSV_FILE_PATH,
            None,  # vectorstore
            10,    # top_k_rough
            5      # top_k_final
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"匹配过程出错: {str(e)}")

    # ========== 修复：递归转换 numpy 类型为 Python 原生类型 ==========
    def convert_numpy_types(obj):
        if isinstance(obj, (np.integer, np.int64, np.int32)):
            return int(obj)
        elif isinstance(obj, (np.floating, np.float32, np.float64)):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, dict):
            return {k: convert_numpy_types(v) for k, v in obj.items()}
        elif isinstance(obj, (list, tuple)):
            return [convert_numpy_types(v) for v in obj]
        else:
            return obj

    matched_jobs = convert_numpy_types(matched_jobs)
    # ================================================================

    # 保存每个匹配岗位到数据库
    saved_count = 0
    for job in matched_jobs:
        try:
            new_record = MatchRecord(
                analysis_type='batch_item',
                resume_text=resume_text,
                match_score=job.get("match_score"),
                matched_requirements=json.dumps(job.get("matched_requirements", []), ensure_ascii=False),
                unmatched_requirements=json.dumps(job.get("unmatched_requirements", []), ensure_ascii=False),
                conclusion=job.get("conclusion"),
                job_name=job.get("job_name"),
                company=job.get("company"),
                url=job.get("url"),
                location=job.get("location"),
                salary=job.get("salary"),
                similarity_score=str(job.get("similarity_score")) if job.get("similarity_score") else None
            )
            db.add(new_record)
            saved_count += 1
        except Exception as e:
            print(f"保存岗位 {job.get('job_name')} 时出错: {e}")
            continue
    db.commit()
    print(f"已保存 {saved_count} 条匹配岗位到数据库")

    return {"code": 200, "message": "匹配成功", "data": matched_jobs}

# ==================== 接口：从岗位库快速匹配（仅向量相似度） ====================
@app.post("/api/match_jobs_fast")
async def match_jobs_fast(
    resume_file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    上传简历，快速匹配岗位（仅基于向量相似度，无深度分析）。
    """
    file_bytes = await resume_file.read()
    filename = resume_file.filename.lower()
    
    if filename.endswith('.pdf'):
        resume_text = extract_text_from_pdf_bytes(file_bytes)
    elif filename.endswith('.docx') or filename.endswith('.doc'):
        resume_text = extract_text_from_docx_bytes(file_bytes)
    else:
        raise HTTPException(status_code=400, detail="目前仅支持 PDF 或 Word 格式简历")
    
    if len(resume_text.strip()) < 50:
        raise HTTPException(status_code=400, detail="简历解析失败或内容过少")

    try:
        fast_results = match_resume_with_jobs_fast(
            resume_text=resume_text,
            csv_path=CSV_FILE_PATH,
            top_k=5
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"快速匹配过程出错: {str(e)}")

    return {"code": 200, "message": "快速匹配成功", "data": fast_results}





class GenerateMarkdownRequest(BaseModel):
    resume_text: str
    job_title: str = ""

@app.post("/api/generate_markdown_resume")
async def generate_markdown_resume_endpoint(req: GenerateMarkdownRequest):
    """
    接收简历纯文本，返回 AI 生成的 Markdown 简历模板
    """
    try:
        markdown_content = await asyncio.to_thread(
            generate_markdown_resume, 
            req.resume_text, 
            req.job_title
        )
        return {"code": 200, "markdown": markdown_content}
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except RuntimeError as re:
        raise HTTPException(status_code=500, detail=str(re))
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"服务器内部错误: {str(e)}")
    

# ---------- 请求模型 ----------
class ExportV2Request(BaseModel):
    content: str   # Markdown 文本
    format: str    # 目前只支持 "docx"

import markdown
from bs4 import BeautifulSoup
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

@app.post("/api/export_resume_v2")
async def export_resume_v2(req: ExportV2Request):
    """
    将 Markdown 内容转换为 DOCX 文件并下载（纯 python-docx 构建，Word 兼容性完美）
    """
    if req.format.lower() != "docx":
        raise HTTPException(status_code=400, detail="仅支持 docx 格式")

    try:
        # 1. Markdown → HTML
        md = markdown.Markdown(extensions=['extra', 'tables'])
        html_body = md.convert(req.content)

        # 2. 解析 HTML
        soup = BeautifulSoup(html_body, 'html.parser')

        # 3. 创建 Word 文档，设置默认字体
        doc = Document()
        style = doc.styles['Normal']
        style.font.name = '微软雅黑'
        style._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
        style.font.size = Pt(11)

        def add_styled_run(paragraph, text, bold=False, italic=False, code=False):
            """向段落添加带样式的文本片段"""
            if not text:
                return
            run = paragraph.add_run(text)
            run.bold = bold
            run.italic = italic
            if code:
                run.font.name = 'Consolas'
                run.font.size = Pt(10)
                run.font.color.rgb = RGBColor(0x2E, 0x2E, 0x2E)
            return run

        def process_element(element, parent_para=None):
            """递归遍历 HTML 元素，逐个添加到 Word 文档"""
            if element.name is None:
                # 纯文本节点
                if parent_para is not None and element.string:
                    parent_para.add_run(str(element.string))
                return

            # 标题（自定义样式，无下划线）
            if element.name in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
                level = int(element.name[1])
                p = doc.add_paragraph()
                text = element.get_text().strip()
                if not text:
                    return
                run = p.add_run(text)
                # 设置字号和加粗
                if level == 1:
                    run.font.size = Pt(18)
                elif level == 2:
                    run.font.size = Pt(14)
                elif level == 3:
                    run.font.size = Pt(12)
                else:
                    run.font.size = Pt(11)
                run.bold = True
                run.font.name = '微软雅黑'
                run._element.rPr.rFonts.set(qn('w:eastAsia'), '微软雅黑')
                # 设置段前段后间距
                p.paragraph_format.space_after = Pt(6)
                p.paragraph_format.space_before = Pt(12) if level <= 2 else Pt(6)
                return

            # 段落（处理内联格式）
            if element.name == 'p':
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(4)
                for child in element.children:
                    if child.name in ['strong', 'b']:
                        add_styled_run(p, child.get_text(), bold=True)
                    elif child.name in ['em', 'i']:
                        add_styled_run(p, child.get_text(), italic=True)
                    elif child.name == 'code':
                        add_styled_run(p, child.get_text(), code=True)
                    elif child.name is None:
                        add_styled_run(p, child.string)
                    else:
                        process_element(child, p)
                return

            # 无序列表
            if element.name == 'ul':
                for li in element.find_all('li', recursive=False):
                    p = doc.add_paragraph(style='List Bullet')
                    p.paragraph_format.left_indent = Inches(0.25)
                    p.paragraph_format.space_after = Pt(2)
                    p.add_run(li.get_text().strip())
                    # 处理嵌套子列表
                    for sublist in li.find_all(['ul', 'ol'], recursive=False):
                        process_element(sublist)
                return

            # 有序列表
            if element.name == 'ol':
                for li in element.find_all('li', recursive=False):
                    p = doc.add_paragraph(style='List Number')
                    p.paragraph_format.left_indent = Inches(0.25)
                    p.paragraph_format.space_after = Pt(2)
                    p.add_run(li.get_text().strip())
                    for sublist in li.find_all(['ul', 'ol'], recursive=False):
                        process_element(sublist)
                return

            # 代码块（使用等宽字体，左缩进）
            if element.name == 'pre':
                code_text = element.get_text()
                if code_text.strip():
                    p = doc.add_paragraph()
                    p.paragraph_format.left_indent = Inches(0.3)
                    p.paragraph_format.space_after = Pt(6)
                    run = p.add_run(code_text)
                    run.font.name = 'Consolas'
                    run.font.size = Pt(9)
                return

            # 表格（简单转换）
            if element.name == 'table':
                rows = element.find_all('tr')
                if rows:
                    # 确定列数（取第一行的 th 或 td 数量）
                    first_row_cells = rows[0].find_all(['th', 'td'])
                    cols = len(first_row_cells) if first_row_cells else 1
                    table = doc.add_table(rows=len(rows), cols=cols)
                    table.style = 'Light Grid Accent 1'
                    for i, row in enumerate(rows):
                        cells = row.find_all(['th', 'td'])
                        for j, cell in enumerate(cells):
                            if j < cols:
                                table.cell(i, j).text = cell.get_text().strip()
                return

            # 块级容器（div, section, body）
            if element.name in ['div', 'section', 'body']:
                for child in element.children:
                    process_element(child)
                return

        # 开始处理
        body = soup.find('body') if soup.find('body') else soup
        for child in body.children:
            process_element(child)

        # 4. 保存到内存流
        f = io.BytesIO()
        doc.save(f)
        f.seek(0)

        return StreamingResponse(
            f,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": "attachment; filename=AI_Resume.docx"}
        )

    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"导出失败: {str(e)}")
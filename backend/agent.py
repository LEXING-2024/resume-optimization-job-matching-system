import os
import json
import re
import io
import time
import traceback
import pandas as pd
import pdfplumber
from concurrent.futures import ThreadPoolExecutor, as_completed
import docx

from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain_community.embeddings import DashScopeEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.tools import tool

from langchain.agents import create_agent

# ===================== 配置 =====================
from pathlib import Path
from dotenv import load_dotenv

# 从项目根目录加载 .env（API Key 等敏感信息统一存放于 .env，由 .gitignore 忽略）
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
if not API_KEY:
    print("⚠️ 未配置 DEEPSEEK_API_KEY，请检查项目根目录 .env")

API_BASE = "https://api.deepseek.com"

llm = ChatOpenAI(
    model_name="deepseek-v4-flash",
    temperature=0.1,
    api_key=API_KEY,
    base_url=API_BASE,
    max_tokens=4096
)

DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
if not DASHSCOPE_API_KEY:
    print("⚠️ 未配置 DASHSCOPE_API_KEY，请检查项目根目录 .env")
embeddings = DashScopeEmbeddings(
    model="text-embedding-v4",
    dashscope_api_key=DASHSCOPE_API_KEY
)

# ====== 文件解析 ======
def extract_text_from_docx_bytes(file_bytes: bytes) -> str:
    text_list = []
    try:
        doc = docx.Document(io.BytesIO(file_bytes))
        for node in doc.element.iter():
            if node.tag.endswith('}t') and node.text:
                text_list.append(node.text)
        text = "\n".join(text_list)
        if len(text.strip()) == 0:
            print("警告：底层XML解析未提取到任何文本")
        return text
    except Exception as e:
        print(f"Word解析失败: {e}")
        return ""


import io
import os
import base64
import pdfplumber
from openai import OpenAI

import io
import os
import base64
import pdfplumber
import fitz  # PyMuPDF，无需Poppler
from openai import OpenAI

def extract_text_from_pdf_bytes(file_bytes: bytes) -> str:
    """
    混合方案：优先用pdfplumber本地提取，失败则用PyMuPDF转PNG调用doubao-seed-2-0-pro-260215
    入参/出参完全兼容原函数，无需修改业务代码
    修正：替换pdf2image为PyMuPDF，无需安装Poppler，零环境配置
    """
    text = ""
    try:
        # -------------------------- 第一步：优先用pdfplumber本地提取（原生文本PDF） --------------------------
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        
        # 若提取到有效文本，直接返回（无需调用API，高效免费）
        if text.strip():
            return text

        # -------------------------- 第二步：pdfplumber提取失败，用PyMuPDF转PNG调用模型 --------------------------
        print("检测到扫描版/图片型PDF，切换至doubao-seed-2-0-pro-260215模型提取...")
        
        # 1. 初始化OpenAI客户端（完全对齐官方兼容格式）
        api_key = os.getenv('ARK_API_KEY', "")
        if not api_key:
            raise Exception("未配置API Key，请参考https://www.volcengine.com/docs/82379/1399008配置")
        
        client = OpenAI(
            base_url="https://ark.cn-beijing.volces.com/api/v3",
            api_key=api_key,
        )

        # 2. 用PyMuPDF将PDF字节流转为PNG图片列表（无需Poppler，零环境配置）
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        images = []
        for page in doc:
            # 渲染为高分辨率PNG（zoom=2提升清晰度，可按需调整）
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
            img_bytes = pix.tobytes("png")
            images.append(img_bytes)
        doc.close()

        # 3. 构造多模态请求内容（标准OpenAI格式）
        content = [{
            "type": "text",
            "text": "请提取这些图片中的所有完整文字，严格按照原文的顺序、换行和分段输出，不要遗漏任何内容，不要添加额外解释和说明。"
        }]

        # 4. 逐页转Base64并加入请求
        for img_bytes in images:
            img_base64 = base64.b64encode(img_bytes).decode("utf-8")
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{img_base64}"}
            })

        # 5. 调用doubao-seed-2-0-pro-260215模型
        response = client.chat.completions.create(
            model="doubao-seed-2-0-pro-260215",
            messages=[{"role": "user", "content": content}]
        )

        # 6. 提取模型返回的文本结果
        text = response.choices[0].message.content

    except Exception as e:
        print(f"PDF解析失败: {e}")
    
    return text
# ====== JSON 解析 ======
def parse_json_from_text(text: str) -> dict:
    if not text:
        return {}
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    brace_match = re.search(r'(\{.*\})', text, re.DOTALL)
    if not brace_match:
        print("未找到 JSON 大括号内容")
        return {}
    json_str = brace_match.group(1)
    json_str = re.sub(r'//.*?(\n|$)', '', json_str)
    json_str = re.sub(r'/\*.*?\*/', '', json_str, flags=re.DOTALL)
    json_str = re.sub(r',\s*([}\]])', r'\1', json_str)
    json_str = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', json_str)
    try:
        return json.loads(json_str)
    except json.JSONDecodeError as e:
        print(f"JSON解析异常: {e}")
        return {}

# ====== 深度分析核心 ======
def analyze_resume_agent(resume_text: str, job_description: str) -> dict:
    prompt_template = """
你现在是一位资深的AI招聘专家(HR Agent)。
请根据以下求职者的【简历内容】和【目标岗位描述】，进行深度的语义匹配和分析。

【目标岗位描述】: {job_description}
【求职者简历内容】: {resume_text}

请完成以下任务，**尽可能多地列出有价值的信息**（每个列表项的数量不限，但必须保证每条都有具体依据和针对性）：

1. **综合匹配度**：评估简历与目标岗位的综合匹配度（0-100分）,请根据实际匹配情况给出精确的分数，可以是非整十数，如 63、78、92 等，以体现差异化。
2. **核心亮点**：识别简历中的核心亮点（契合点）。每条亮点需包含具体的技能/经验和在简历中的体现（如项目、成果），让招聘方清楚看到优势。
3. **技能缺口与不足**：识别简历中相对于目标岗位的缺失或不足的技能/经验。每条缺失需说明为什么该技能对于目标岗位重要，以及简历中缺乏的具体体现。
4. **优化建议**：针对简历内容，提供具体的优化建议。每条建议应包括简历原文摘要（如果没有直接对应的原文，用'无体现'）和详细的修改建议，如果简历上面没有也可以根据简历的内容，进行补充完善。优化的建议尽可能的多和全，能够提升简历整体质量和匹配度。
5. **软技能与文化匹配评估**：基于简历描述，推断求职者的软技能（如沟通、团队协作、抗压能力等）以及与目标岗位所在组织文化的潜在匹配度。
6. **潜在风险/顾虑**：指出简历中可能引起招聘方疑虑的地方（如职业空窗期、频繁跳槽、技能过时等），并提供解释或弥补建议。
7. **推荐岗位**：基于简历内容，推荐一个最合适的岗位名称（可能与目标岗位相同或不同），请给出具体的岗位名称。
8. **项目实践经验的方法**：针对求职者简历中已有的项目，提供如何改进项目描述、增强技术深度的具体方法建议。例如，如何优化项目描述的结构（背景、技术栈、职责、实现细节、成果量化），如何突出前后端交互、数据库设计、性能优化等。建议以列表形式输出，每条方法都应有针对性和可操作性。
9. **推荐提升项目**：基于目标岗位的要求和求职者当前的技能缺口，推荐3-5个具体的项目方向或项目名称，这些项目可以帮助求职者弥补技能不足，增强简历竞争力。每个推荐应说明项目类型、涉及的技术栈以及预期的学习收获。

请严格按照以下JSON格式输出，不要包含Markdown格式，只输出合法JSON：
{{
    "match_score": <匹配分数>,
    "core_strengths": ["亮点1：具体的解释和证据", "亮点2：具体的解释和证据", ...],
    "missing_skills": ["缺失技能1：为什么重要以及简历中缺乏", "缺失技能2：为什么重要以及简历中缺乏", ...],
    "optimization_suggestions": [
        {{
            "original_text": "简历中的原话摘要",
            "suggestion": "详细具体的修改建议,直接写出修改后的内容，不写出有关，描述"
        }}
    ],
    "recommended_position": "推荐的岗位名称",
    "project_methods": ["方法1：如何改进项目描述", "方法2：如何突出技术深度", ...],
    "project_suggestions": ["推荐项目1：名称及简要说明", "推荐项目2：名称及简要说明", ...]
}}
"""
    prompt = PromptTemplate(
        input_variables=["job_description", "resume_text"],
        template=prompt_template
    )
    chain = prompt | llm
    try:
        response = chain.invoke({
            "job_description": job_description,
            "resume_text": resume_text
        })
        result = parse_json_from_text(response.content)
    except Exception as e:
        print(f"DeepSeek API调用失败: {e}")
        traceback.print_exc()
        result = {}
    default_fields = {
        "match_score": 0,
        "core_strengths": [],
        "missing_skills": [],
        "optimization_suggestions": [],
        "recommended_position": "",
        "project_methods": [],
        "project_suggestions": []
    }
    default_fields.update(result)
    return default_fields

# ====== 向量库 ======
def build_job_vectorstore(csv_path: str, persist_path: str = "job_faiss"):
    if os.path.exists(persist_path):
        print(f"加载已有向量库: {persist_path}")
        return FAISS.load_local(persist_path, embeddings, allow_dangerous_deserialization=True)
    print("首次构建向量库，正在读取 CSV...")
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"CSV文件不存在: {csv_path}")
    df = pd.read_csv(csv_path, dtype=str, keep_default_na=False).fillna('')
    df['full_text'] = df['job_name'] + ' ' + df['description'] + ' ' + df['job_type']
    documents = []
    for _, row in df.iterrows():
        doc = Document(
            page_content=row['full_text'],
            metadata={
                "job_name": row['job_name'],
                "company": row['company'],
                "url": row['url'],
                "location": row.get('location', ''),
                "salary": row.get('salary', ''),
                "job_type": row.get('job_type', '')
            }
        )
        documents.append(doc)
    print(f"共加载 {len(documents)} 条岗位")
    texts = [doc.page_content for doc in documents]
    metadatas = [doc.metadata for doc in documents]
    batch_size = 50
    all_embeddings = []
    for i in range(0, len(texts), batch_size):
        batch_texts = texts[i:i+batch_size]
        batch_num = i // batch_size + 1
        print(f"正在处理第 {batch_num} 批...")
        start_time = time.time()
        try:
            batch_emb = embeddings.embed_documents(batch_texts)
            all_embeddings.extend(batch_emb)
            elapsed = time.time() - start_time
            print(f"  完成，耗时 {elapsed:.2f} 秒")
        except Exception as e:
            print(f"  第 {batch_num} 批处理失败: {e}")
            raise
    vectorstore = FAISS.from_embeddings(
        text_embeddings=list(zip(texts, all_embeddings)),
        embedding=embeddings,
        metadatas=metadatas
    )
    vectorstore.save_local(persist_path)
    return vectorstore

def rough_match(vectorstore, resume_text: str, top_k: int = 20):
    docs_with_scores = vectorstore.similarity_search_with_score(resume_text, k=top_k)
    candidates = []
    for doc, distance in docs_with_scores:
        similarity = 1 - distance / 2.0
        candidate = doc.metadata.copy()
        candidate['full_text'] = doc.page_content
        candidate['similarity_score'] = similarity
        candidates.append(candidate)
    return candidates

# ====== 原有匹配函数（完全保留） ======
def match_resume_with_jobs(
    resume_text: str,
    csv_path: str = "boss_python_job.csv",
    vectorstore=None,
    top_k_rough: int = 6,
    top_k_final: int = 5
):
    try:
        if vectorstore is None:
            vectorstore = build_job_vectorstore(csv_path)
        candidates = rough_match(vectorstore, resume_text, top_k_rough)
        results = []
        failed = 0
        def analyze_one(cand):
            analysis = analyze_resume_agent(resume_text, cand['full_text'])
            analysis.update({
                "job_name": cand['job_name'],
                "company": cand['company'],
                "url": cand['url'],
                "location": cand.get('location', ''),
                "salary": cand.get('salary', ''),
                "similarity_score": cand['similarity_score']
            })
            return analysis
        with ThreadPoolExecutor(max_workers=5) as executor:
            future_to_cand = {executor.submit(analyze_one, cand): cand for cand in candidates}
            for future in as_completed(future_to_cand):
                cand = future_to_cand[future]
                try:
                    analysis = future.result()
                    results.append(analysis)
                    print(f"完成分析: {cand['job_name']}")
                except Exception as e:
                    print(f"分析岗位 {cand['job_name']} 时出错: {e}")
                    traceback.print_exc()
                    failed += 1
        print(f"分析完成，成功 {len(results)} 条，失败 {failed} 条")
        results.sort(key=lambda x: x['match_score'], reverse=True)
        return results[:top_k_final]
    except Exception as e:
        print("匹配过程中发生严重错误:")
        traceback.print_exc()
        return []

def match_resume_with_jobs_detailed(
    resume_text: str,
    csv_path: str = "boss_python_job.csv",
    vectorstore=None,
    top_k_rough: int = 6,
    top_k_final: int = 5
):
    try:
        if vectorstore is None:
            vectorstore = build_job_vectorstore(csv_path)
        candidates = rough_match(vectorstore, resume_text, top_k_rough)
        results = []
        failed = 0
        def analyze_one(cand):
            analysis = analyze_resume_match_detailed(resume_text, cand['full_text'])
            analysis.update({
                "job_name": cand['job_name'],
                "company": cand['company'],
                "url": cand['url'],
                "location": cand.get('location', ''),
                "salary": cand.get('salary', ''),
                "similarity_score": cand['similarity_score']
            })
            return analysis
        with ThreadPoolExecutor(max_workers=5) as executor:
            future_to_cand = {executor.submit(analyze_one, cand): cand for cand in candidates}
            for future in as_completed(future_to_cand):
                cand = future_to_cand[future]
                try:
                    analysis = future.result()
                    results.append(analysis)
                    print(f"完成详细分析: {cand['job_name']}")
                except Exception as e:
                    print(f"分析岗位 {cand['job_name']} 时出错: {e}")
                    traceback.print_exc()
                    failed += 1
        print(f"分析完成，成功 {len(results)} 条，失败 {failed} 条")
        results.sort(key=lambda x: x['match_score'], reverse=True)
        return results[:top_k_final]
    except Exception as e:
        print("匹配过程中发生严重错误:")
        traceback.print_exc()
        return []

def match_resume_with_jobs_fast(
    resume_text: str,
    csv_path: str = "boss_python_job.csv",
    vectorstore=None,
    top_k: int = 5
):
    try:
        if vectorstore is None:
            vectorstore = build_job_vectorstore(csv_path)
        docs_with_scores = vectorstore.similarity_search_with_score(resume_text, k=top_k)
        results = []
        for doc, distance in docs_with_scores:
            similarity = 1 - distance / 2.0
            results.append({
                "job_name": doc.metadata.get("job_name", ""),
                "company": doc.metadata.get("company", ""),
                "url": doc.metadata.get("url", ""),
                "location": doc.metadata.get("location", ""),
                "salary": doc.metadata.get("salary", ""),
                "similarity_score": round(similarity, 3)
            })
        return results
    except Exception as e:
        print("快速匹配错误:", e)
        traceback.print_exc()
        return []

def analyze_resume_match_simple(resume_text: str, job_description: str) -> dict:
    prompt_template = """
你现在是一位资深的AI招聘专家(HR Agent)。
请根据以下求职者的【简历内容】和【目标岗位描述】，进行简洁的对比分析。

【目标岗位描述】: {job_description}
【求职者简历内容】: {resume_text}

请完成以下任务，输出JSON格式结果：
1. 综合匹配度（0-100分）,可以是非整十数，如 63、78、92 等，以体现差异化。
2. 列出简历中匹配上的核心技能/经验（至少3条，如果有更多可增加）
3. 列出简历中缺失或不足的关键技能/经验（至少3条，如果有更多可增加）
4. 一句简短结论：是否适合该岗位（适合/基本适合/不适合）

请严格按照以下JSON格式输出，不要包含Markdown格式，只输出合法JSON：
{{
    "match_score": 85,
    "matched_skills": ["熟练使用Python，有3年开发经验", "掌握Django框架", "有数据库设计和优化经验"],
    "missing_skills": ["缺乏微服务架构经验", "没有Docker/K8s容器化部署经验", "未提及TypeScript"],
    "conclusion": "基本适合，建议补充微服务和容器化相关经验"
}}
"""
    prompt = PromptTemplate(
        input_variables=["job_description", "resume_text"],
        template=prompt_template
    )
    chain = prompt | llm
    try:
        response = chain.invoke({
            "job_description": job_description,
            "resume_text": resume_text
        })
        result = parse_json_from_text(response.content)
        return result if result else {}
    except Exception as e:
        print(f"简单对比分析调用失败: {e}")
        traceback.print_exc()
        return {}

def analyze_resume_match_detailed(resume_text: str, job_description: str) -> dict:
    prompt_template = """
你现在是一位资深的AI招聘专家(HR Agent)。
请根据以下求职者的【简历内容】和【目标岗位描述】，进行详细的逐项对比分析。

【目标岗位描述】: {job_description}
【求职者简历内容】: {resume_text}

请完成以下任务：
1. 综合评估匹配度（0-100分）,可以是非整十数，如 63、78、92 等，以体现差异化。
2. 从岗位描述中提取出最重要的5-8条关键要求（可以是技术栈、经验年限、项目经历等）。
3. 对于每条要求，判断简历中是否匹配：
   - 如果匹配，请简要说明依据（引用简历中的具体描述）。
   - 如果不匹配，请说明原因，并给出具体的改进建议（如“建议学习xx技术，并通过xx项目实践”）。
4. 给出简短结论：是否适合该岗位，以及总体建议。

请严格按照以下JSON格式输出，不要包含Markdown格式，只输出合法JSON：
{{
    "match_score": 整数,
    "matched_requirements": [
        {{"requirement": "要求1", "evidence": "简历中的相关描述"}},
        {{"requirement": "要求2", "evidence": "简历中的相关描述"}}
    ],
    "unmatched_requirements": [
        {{"requirement": "要求3", "reason": "未匹配的原因", "suggestion": "具体的改进建议"}},
        {{"requirement": "要求4", "reason": "未匹配的原因", "suggestion": "具体的改进建议"}}
    ],
    "conclusion": "简短结论"
}}
"""
    prompt = PromptTemplate(
        input_variables=["job_description", "resume_text"],
        template=prompt_template
    )
    chain = prompt | llm
    try:
        response = chain.invoke({
            "job_description": job_description,
            "resume_text": resume_text
        })
        result = parse_json_from_text(response.content)
        return result if result else {}
    except Exception as e:
        print(f"详细对比分析调用失败: {e}")
        traceback.print_exc()
        return {}

def generate_markdown_resume(resume_text: str, suggestions: str, job_title: str = "") -> str:
    prompt = f"""
你是一位资深简历优化专家。请根据以下原始简历内容，生成一份结构清晰、排版专业的 Markdown 格式简历。

【目标岗位】：{job_title if job_title else '未指定'}
【原始简历内容】：
{resume_text}

要求：
1. 保留所有真实信息（姓名、联系方式、教育背景、工作经历、项目等），不得捏造。
2. 使用清晰的 Markdown 标题层级（# 姓名/个人信息，## 教育背景，## 工作经历，## 项目经验，## 技能等）。
3. 工作经历和项目经验采用要点列表，突出成果与量化数据。
4. 技能部分可按熟练程度分类（如“熟练掌握”、“熟悉”、“了解”）。
5. 整体风格专业、简洁、适合技术岗位。

【优化建议】（请务必逐条采纳以下修改建议）：
{suggestions}

**特别注意**：必须采纳上述每一条建议，智能匹配并修改简历中对应的内容。

请直接输出完整的 Markdown 内容，不要包含任何额外解释。
"""
    response = llm.invoke(prompt)
    return response.content.strip()

def generate_markdown_resume_with_suggestions(resume_text: str, job_title: str, suggestions: list) -> str:
    return generate_markdown_resume(resume_text, str(suggestions), job_title)

# ===================== 工具定义（供 Agent 调用） =====================
@tool
def parse_resume(file_path: str) -> str:
    """解析简历文件（docx 或 pdf），返回纯文本内容。"""
    ext = os.path.splitext(file_path)[1].lower()
    with open(file_path, 'rb') as f:
        data = f.read()
    if ext == '.docx':
        return extract_text_from_docx_bytes(data)
    elif ext == '.pdf':
        return extract_text_from_pdf_bytes(data)
    else:
        return "不支持的文件格式"

@tool
def build_vectorstore(csv_path: str = "boss_python_job.csv", persist_path: str = "job_faiss") -> str:
    """加载或构建岗位向量库，返回状态信息。"""
    try:
        vs = build_job_vectorstore(csv_path, persist_path)
        return f"向量库就绪，包含 {vs.index.ntotal} 个岗位向量。"
    except Exception as e:
        return f"构建失败: {e}"

@tool
def retrieve_jobs(resume_text: str, top_k: int = 6) -> list:
    """从向量库中检索与简历最相似的岗位，返回岗位列表。"""
    vs = build_job_vectorstore("boss_python_job.csv")
    candidates = rough_match(vs, resume_text, top_k)
    simplified = []
    for c in candidates:
        simplified.append({
            "job_name": c["job_name"],
            "company": c["company"],
            "similarity_score": round(c["similarity_score"], 3),
            "description_snippet": c["full_text"][:200] + "..."
        })
    return simplified

@tool
def simple_analysis(resume_text: str, job_description: str) -> dict:
    """对简历和岗位进行简单对比分析，返回匹配度、匹配技能、缺失技能和结论。"""
    return analyze_resume_match_simple(resume_text, job_description)

@tool
def detailed_analysis(resume_text: str, job_description: str) -> dict:
    """对简历和岗位进行详细逐项分析，逐条判断匹配情况并提供改进建议。"""
    return analyze_resume_match_detailed(resume_text, job_description)

@tool
def generate_final_markdown(resume_text: str, job_title: str, suggestions: list) -> str:
    """根据原始简历和优化建议生成最终的 Markdown 简历。"""
    return generate_markdown_resume_with_suggestions(resume_text, job_title, suggestions)

tools = [
    parse_resume,
    build_vectorstore,
    retrieve_jobs,
    simple_analysis,
    detailed_analysis,
    generate_final_markdown
]

# ===================== 构建 LangGraph 的 React Agent =====================
# 系统提示词
system_message = """你是专业的简历分析助手，可以调用工具来完成用户的请求。
你拥有以下能力：
- parse_resume：解析简历文件
- build_vectorstore：准备岗位库
- retrieve_jobs：检索相似岗位
- simple_analysis：简单匹配分析
- detailed_analysis：详细逐项分析
- generate_final_markdown：生成优化后的 Markdown 简历

请根据用户输入，合理地组合这些工具，完成简历分析、岗位匹配和简历优化任务。"""

agent = create_agent(
    model=llm,
    tools=tools,
    system_prompt=system_message
)

# ===================== 对外统一接口 =====================
def agent_analyze(user_query: str) -> str:
    """
    使用 Agent 处理用户的简历匹配需求。
    user_query 为自然语言指令，例如：
    "解析 my_resume.pdf，找出最匹配的3个Python后端岗位，对每个岗位做详细分析，并生成优化后的Markdown简历"
    """
    # langgraph 的 create_react_agent 返回的是一个 graph，invoke 时需要传递 messages
    result = agent.invoke({"messages": [("user", user_query)]})
    # 提取最后一条消息内容作为最终结果
    messages = result["messages"]
    final_message = messages[-1].content
    return final_message


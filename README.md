# 简历优化与岗位匹配系统

基于 AI 大模型的简历深度分析、岗位智能匹配与简历优化导出一体化平台。

用户上传个人简历（PDF / Word），系统借助大模型对简历进行深度语义分析，给出与目标岗位（或岗位库中数百条真实岗位）的匹配度评分、核心亮点、技能缺口与优化建议，并支持一键生成排版好的 Word 简历。系统内置 BOSS 直聘岗位数据采集器，可持续扩充岗位库。

---

## 一、功能特性

- **单岗位深度分析**：输入目标岗位 + 上传简历，AI 输出匹配分数、核心亮点、技能缺口、逐条优化建议、软技能评估、潜在风险、推荐岗位、项目改进方法与推荐提升项目。
- **岗位库智能匹配**：简历与岗位库做向量相似度粗筛，再对 Top N 岗位并发执行逐项详细对比分析（关键要求 + 匹配依据 + 缺失原因 + 改进建议），输出最终的匹配岗位列表。
- **快速匹配**：仅基于向量相似度的秒级匹配（不做 LLM 深度分析）。
- **简历解析兜底方案**：原生文本 PDF 用 pdfplumber 本地提取；扫描版/图片型 PDF 自动切换为 PyMuPDF 渲染 + 豆包多模态大模型 OCR 提取；Word 直接解析。
- **简历优化与导出**：AI 生成优化后的 Markdown 简历；支持在线富文本编辑后导出 Word（htmldocx），以及 Markdown → Word 排版导出（纯 python-docx 构建，微软雅黑字体，格式兼容性好）。
- **历史记录**：每次分析结果自动入库，可查看、筛选、删除。
- **岗位信息管理**：分页浏览岗位库、查看岗位详情、跳转招聘页面。

---

## 二、技术栈

| 模块 | 技术 | 用途 |
| --- | --- | --- |
| 前端 | Vue 3.5 + TypeScript | 界面开发（`<script setup>` 组合式 API） |
| 前端 | Vite 7 | 构建工具（dev 端口 5173，自动打开） |
| 前端 | Element Plus | UI 组件库（导航、表单、表格、弹窗等） |
| 前端 | Vue Router 4 | 页面路由（`/`、`/history`、`/jobs`） |
| 前端 | Axios | 与后端 API 通信 |
| 前端 | marked + highlight.js | Markdown 渲染（简历预览） |
| 前端 | vue-office / pdfjs-dist / docx-preview / mammoth | PDF / Word / TXT 在线预览与可编辑转换 |
| 前端 | xlsx | Excel 表格处理 |
| 后端 | Python + FastAPI + Uvicorn | REST API 服务（含 CORS） |
| 后端 | SQLAlchemy 2.0 + PyMySQL + MySQL | 分析记录持久化 |
| 后端 | LangChain + langchain-openai + LangGraph（`create_agent`） | 提示工程、LLM 调用与 Agent 编排 |
| 后端 | 阿里云 DashScope（text-embedding-v4） | 文本向量化 |
| 后端 | FAISS | 向量检索（岗位库索引持久化于 `job_faiss/`） |
| 后端 | DeepSeek（deepseek-v4-flash，OpenAI 兼容接口） | 简历分析与简历生成 |
| 后端 | 火山引擎豆包（doubao-seed-2-0-pro） | 扫描版 PDF 视觉 OCR |
| 后端 | pdfplumber / PyMuPDF | PDF 文本提取与页面渲染 |
| 后端 | python-docx / htmldocx | Word 读取与导出 |
| 后端 | pandas | CSV 岗位库加载与处理 |
| 爬虫 | DrissionPage + Edge（Chromium） | 浏览器自动化采集 BOSS 直聘岗位 |

---

## 三、项目结构

```
System/
├── .env                      # 敏感配置（API Key / 数据库，被 .gitignore 忽略，不入库）
├── .env.example              # 环境变量模板（复制为 .env 并填入真实密钥）
├── backend/                  # 后端服务（FastAPI）
│   ├── main.py               # 全部 API 接口定义（匹配、导出、历史、岗位列表）
│   ├── agent.py              # LLM 配置、简历解析、向量库、匹配分析、Agent 工具
│   ├── database.py           # MySQL 连接（SQLAlchemy）
│   ├── models.py             # MatchRecord 表模型
│   ├── requirements.txt      # Python 依赖
│   ├── data/
│   │   └── boss_python_job.csv   # 岗位库数据（后端加载）
│   └── job_faiss/            # FAISS 向量索引持久化（index.faiss / index.pkl）
│
├── crawler/                  # BOSS 直聘岗位采集器
│   ├── boss直聘.py           # 主爬虫脚本（DrissionPage 驱动 Edge）
│   ├── test.py               # 豆包多模态 Embedding 接口测试
│   ├── boss_python_jobs.csv          # 原始抓取结果
│   └── boss_python_jobs_converted.csv # 清洗转换后的数据
│
├── frontend/                 # 前端（Vue 3 + Vite）
│   ├── src/
│   │   ├── main.ts           # 入口（挂载 Element Plus 与路由）
│   │   ├── App.vue           # 顶部导航（单岗位匹配 / 历史记录 / 岗位信息）
│   │   ├── router/index.ts   # 路由定义
│   │   ├── views/            # Home.vue（简历智能匹配）
│   │   │                     # History.vue（历史分析记录）
│   │   │                     # JobList.vue（岗位信息列表）
│   │   └── components/       # MarkdownRenderer、AmisOfficeViewer 等
│   └── vite.config.ts        # Vite 配置（别名 @ → src）
│
└── 简历/                     # 样例简历文件
```

---

## 四、程序运行流程

### 1. 数据准备：岗位库构建（一次或定期执行）

```
BOSS直聘 → 爬虫(boss直聘.py) → boss_python_jobs.csv → (清洗) 后端 data/boss_python_job.csv
```

- 爬虫用 DrissionPage 复用本地 Edge 用户数据（保留登录态），按「城市 × 关键词」「循环：点击职位卡片 → 右侧详情提取（职位名、薪资、标签、描述、公司、地址、链接、职位类型）→ 追加写入 CSV」，遇到重复岗位自动跳过，页码滚动到底即结束。
- 后端启动后首次调用匹配接口时，会读取 CSV 岗位库并构建 FAISS 向量库（DashScope 向量化，分批嵌入，持久化到 `job_faiss/`），已存在索引时直接加载。

### 2. 启动服务

```
后端: uvicorn main:app --host 0.0.0.0 --port 8000
前端: npm run dev   (http://localhost:5173)
```

### 3. 用户使用流程（对应三个页面）

**① 简历智能匹配（`/`，首页）**

```
上传简历(PDF/Word) + 输入目标岗位
   ↓
POST /api/match
   ↓
① 解析简历: docx → python-docx；pdf → pdfplumber 文本提取，
   无文本(扫描版) → PyMuPDF 渲染成图 → 豆包 OCR 提取
   ↓
② DeepSeek 深度分析（HR Agent 提示词，输出 JSON）:
   匹配分 / 核心亮点 / 技能缺口 / 逐条优化建议 / 软技能评估 /
   潜在风险 / 推荐岗位 / 项目改进方法 / 推荐提升项目
   ↓
③ 结果入库（match_records, analysis_type='single'）
   ↓
④ 依据优化建议生成优化版 Markdown 简历
   ↓
⑤ 前端展示分析结果;支持“AI 生成专业模板”、在线编辑、
   导出 Word（Markdown → HTML → python-docx 排版 或 富文本 → htmldocx）
```

**② 岗位库匹配（深度 / 快速模式）**

```
上传简历
   ├─ POST /api/match_jobs（深度）:
   │     简历向量化 → FAISS 粗筛 Top10(相似度)
   │     → 对候选岗位并发(5线程)执行逐项详细对比分析
   │     → 按匹配分排序取 Top5 → 历史入库(analysis_type='batch_item')
   └─ POST /api/match_jobs_fast（快速）:
         简历向量化 → FAISS 检索 Top5 → 仅返回相似度结果（不调用 LLM）
```

**③ 历史记录与岗位列表（`/history`、`/jobs`）**

- `/api/history` 分页查看所有分析记录（单岗位分析与深度匹配项统一展示），`/api/history/{id}` 删除记录。
- `/api/jobs` 分页 + `/api/jobs/all` 全量读取岗位库 CSV，支持查看详情与跳转 BOSS 直聘链接。

---

## 五、接口一览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/match` | 单岗位深度分析（简历文件 + 目标岗位名） |
| POST | `/api/match_jobs` | 岗位库深度匹配（向量粗筛 + 逐项详细分析） |
| POST | `/api/match_jobs_fast` | 岗位库快速匹配（仅向量相似度） |
| GET | `/api/history` | 查询历史分析记录 |
| DELETE | `/api/history/{id}` | 删除历史记录 |
| GET | `/api/jobs` | 分页获取岗位列表 |
| GET | `/api/jobs/all` | 获取全部岗位 |
| POST | `/api/generate_markdown_resume` | AI 生成 Markdown 简历模板 |
| POST | `/api/export_resume` | 富文本 HTML 导出 Word（htmldocx） |
| POST | `/api/export_resume_v2` | Markdown 导出 Word（python-docx 排版） |

---

## 六、环境要求与快速开始

### 后端

```bash
# 1. 环境：Python 3.9+ / MySQL 8
# 2. 创建数据库
mysql -uroot -p -e "CREATE DATABASE smart_resume DEFAULT CHARSET utf8mb4;"
# 3. 安装依赖
cd backend
pip install -r requirements.txt
# 4. 配置敏感信息（统一存于项目根目录 .env，已被 .gitignore 忽略）
copy .env.example .env
#    填入真实的 DEEPSEEK_API_KEY / DASHSCOPE_API_KEY / ARK_API_KEY / DATABASE_URL
uvicorn main:app --host 0.0.0.0 --port 8000
```

> 可选：`agent.py` 中的 `agent_analyze()` 提供了 LangGraph React Agent 级联能力
> （解析简历 → 构建向量库 → 检索岗位 → 简单/详细分析 → 生成 Markdown），
> 供扩展自然语言指令式入口使用。

### 前端

```bash
cd frontend
npm install
npm run dev       # http://localhost:5173
```

### 爬虫（可选，用于扩充岗位库）

```bash
pip install -r requirements.txt   # DrissionPage / python-dotenv / volcenginesdkarkruntime
# 修改 boss直聘.py 中的 CITIES / KEYWORDS / JOB_TYPE 后运行
python boss直聘.py
# 抓取结果默认写入 boss_python_jobs.csv，清洗后放入 backend/data/
```

---

## 七、数据说明

- 岗位库 CSV 字段：`job_name / salary / tags / description / company / location / address / url / job_type`。
- 数据库主表 `match_records` 通过 `analysis_type` 区分两类记录：
  - `single`：单岗位分析（含评分、亮点、缺口、优化建议、推荐岗位等）；
  - `batch_item`：岗位库深度匹配项（含逐项匹配/未匹配要求、结论、公司/薪资/链接等岗位信息）。

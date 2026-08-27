<template>
  <div class="home-container">
    <!-- 顶部：目标岗位与简历 -->
    <el-row :gutter="24" class="top-section-row">
      <el-col :span="24">
        <el-card class="input-card" shadow="sm" body-style="padding: 24px;">
          <template #header>
            <div class="card-header">
              <el-icon><Document /></el-icon>
              <span>目标岗位与简历</span>
            </div>
          </template>

          <el-form label-position="top" class="simple-form">
            <el-form-item label="目标岗位">
              <el-input
                v-model="jobTitle"
                placeholder="例如：前端开发、产品经理、数据分析师"
                clearable
              />
            </el-form-item>

            <el-form-item label="上传个人简历 (PDF / Word)">
              <el-upload
                class="upload-area"
                drag
                action="#"
                :auto-upload="false"
                :on-change="handleFileChange"
                :limit="1"
                accept=".pdf,.doc,.docx,.txt"
              >
                <el-icon class="el-icon--upload"><upload-filled /></el-icon>
                <div class="el-upload__text">拖拽或点击上传</div>
                <template #tip>
                  <div class="upload-tip"></div>
                </template>
              </el-upload>
              <div v-if="resumeFile" class="file-status">
                <el-icon><Select /></el-icon> {{ resumeFile.name }}
              </div>
            </el-form-item>

            <!-- 编辑器区域 - 支持两种模式 -->
            <div v-show="showEditor" class="editor-area">
              <!-- PDF 原生预览模式（使用 Chrome PDF 插件） -->
              <div v-if="fileType === 'pdf'">
                <div class="editor-header">
                  <h4><el-icon><Document /></el-icon> PDF 原版预览</h4>
                  <div class="editor-actions">
                    <el-dropdown @command="handleDownloadCommand">
                      <el-button type="success">
                        <el-icon><Download /></el-icon> 下载简历
                        <el-icon class="el-icon--right"><arrow-down /></el-icon>
                      </el-button>
                      <template #dropdown>
                        <el-dropdown-menu>
                          <el-dropdown-item command="docx">Word 文档 (.docx)</el-dropdown-item>
                          <el-dropdown-item command="pdf">PDF 文档 (.pdf)</el-dropdown-item>
                        </el-dropdown-menu>
                      </template>
                    </el-dropdown>
                  </div>
                </div>
                <div class="pdf-preview-container">
                  <embed 
                    :src="pdfPreviewUrl" 
                    type="application/pdf"
                    class="pdf-embed"
                    :style="{ width: '100%', height: pdfHeight + 'px' }"
                  />
                </div>
                <div class="pdf-tip">
                  <el-alert 
                    title="提示" 
                    type="info" 
                    description="使用浏览器原生 PDF 查看器，完美保留图片、表格和排版。如需编辑简历，请点击「提取为可编辑文本」按钮。"
                    :closable="false"
                  />
                </div>
              </div>

              <!-- 可编辑模式（Word/TXT/提取后的PDF文本） -->
              <div v-else-if="fileType === 'editable'">
                <div class="editor-header">
                  <h4><el-icon><Edit /></el-icon> 在线编辑简历</h4>
                  <div class="editor-actions">
                    <el-button type="success" @click="downloadResume" :loading="downloading">
                      <el-icon><Download /></el-icon> 下载排版好的 Word
                    </el-button>
                    <!-- 新增：AI 生成模板按钮 -->
                    <el-button type="primary" @click="generateAITemplate" :loading="generatingTemplate">
                      <el-icon><MagicStick /></el-icon> AI 生成专业模板
                    </el-button>
                  </div>
                </div>
                <div class="a4-container">
                  <div 
                    class="a4-paper" 
                    contenteditable="true" 
                    ref="editorRef"
                  ></div>
                </div>

                <!-- <div v-if="aiTemplateMarkdown" class="ai-template-card">
                  <div class="card-header">
                    <el-icon><MagicStick /></el-icon>
                    <span>AI 专业简历模板</span>
                    <div class="template-actions">
                      <el-button type="success" size="small" @click="downloadAITemplate" :loading="downloadingTemplate">
                        <el-icon><Download /></el-icon> 下载 DOCX
                      </el-button>
                      <el-button type="info" size="small" @click="applyAITemplateToEditor">
                        <el-icon><Check /></el-icon> 应用到编辑器
                      </el-button>
                    </div>
                  </div>
                  <div class="markdown-preview">
                    <div class="markdown-body" v-html="renderedMarkdown"></div>
                  </div>
                </div> -->
              </div>
            </div>

            <div style="display: flex; gap: 12px; flex-wrap: wrap; margin-top: 20px;">
              <el-button
                type="primary"
                size="large"
                class="combined-btn"
                @click="runCombinedAnalysis"
                :loading="combinedLoading"
                :disabled="combinedLoading"
              >
                {{ combinedLoading ? '全面分析中...' : '开始全面分析' }}
              </el-button>
            </div>
          </el-form>
        </el-card>
      </el-col>
    </el-row>

    <!-- 智能诊断报告区域 -->
    <el-row :gutter="24" class="main-content" style="margin-top: 24px;">
      <el-col :span="24">
        <el-card class="result-card" shadow="sm" body-style="padding: 24px;" v-loading="loading" element-loading-text="AI Agent 深度分析中，请稍候...">
          <template #header>
            <div class="card-header">
              <el-icon><DataAnalysis /></el-icon>
              <span>智能诊断报告</span>
            </div>
          </template>

          <div v-if="result" class="result-content">
            <!-- 顶部推荐岗位 + 得分 -->
            <div class="top-section">
              <div class="recommend-box">
                <el-tag type="success" effect="light" size="large" class="recommend-tag">
                  <el-icon><StarFilled /></el-icon> 推荐岗位：{{ result.recommended_position }}
                </el-tag>
              </div>
              <div class="score-panel">
                <div class="score-label">综合匹配度</div>
                <el-progress
                  type="dashboard"
                  :percentage="result.match_score"
                  :color="scoreColors"
                  :width="140"
                  :stroke-width="10"
                >
                  <template #default="{ percentage }">
                    <span class="score-value" :style="{ color: getScoreColor(percentage) }">
                      {{ percentage }}<span class="score-unit">分</span>
                    </span>
                  </template>
                </el-progress>
              </div>
            </div>

            <el-divider border-style="solid" />

            <!-- 能力诊断：核心亮点 + 待提升项 -->
            <el-row :gutter="20" class="diagnosis-row">
              <el-col :span="12">
                <div class="trait-card strength-card">
                  <h4><el-icon><Select /></el-icon> 核心亮点</h4>
                  <ul class="trait-list">
                    <li v-for="(item, index) in result.core_strengths" :key="index" class="trait-item strength-item">
                      <div class="trait-content">
                        <span class="trait-badge">✨ 亮点 {{ index + 1 }}</span>
                        <p class="trait-description">{{ item }}</p>
                      </div>
                    </li>
                    <li v-if="!result.core_strengths.length" class="empty-trait">未发现明显亮点</li>
                  </ul>
                </div>
              </el-col>
              <el-col :span="12">
                <div class="trait-card weakness-card">
                  <h4><el-icon><CloseBold /></el-icon> 待提升项</h4>
                  <ul class="trait-list">
                    <li v-for="(item, index) in result.missing_skills" :key="index" class="trait-item weakness-item">
                      <div class="trait-content">
                        <span class="trait-badge">⚠️ 待提升 {{ index + 1 }}</span>
                        <p class="trait-description">{{ item }}</p>
                      </div>
                    </li>
                    <li v-if="!result.missing_skills.length" class="empty-trait">无明显短板</li>
                  </ul>
                </div>
              </el-col>
            </el-row>

            <!-- 优化建议区块 -->
            <div class="suggestions-block">
              <h3><el-icon><MagicStick /></el-icon> 简历优化建议</h3>
              <el-timeline v-if="result.optimization_suggestions.length" class="custom-timeline">
                <el-timeline-item
                  v-for="(sug, index) in result.optimization_suggestions"
                  :key="index"
                  color="#409EFF"
                  size="small"
                >
                  <div class="suggestion-pair">
                    <div class="text-content">
                      <div class="original-text">
                        <el-tag size="small" type="info" effect="plain" class="tag">原文</el-tag>
                        <span>{{ sug.original_text }}</span>
                      </div>
                      <div class="suggest-text">
                        <el-tag size="small" type="primary" effect="plain" class="tag">建议</el-tag>
                        <span class="highlight">{{ sug.suggestion }}</span>
                      </div>
                    </div>
                    <!-- 一键应用按钮 -->
                    <div class="action-content">
                      <el-button 
                        type="primary" 
                        plain 
                        size="small" 
                        @click="applySuggestion(sug.original_text, sug.suggestion)"
                        :disabled="fileType !== 'editable'"
                      >
                        <el-icon><Check /></el-icon> 一键应用到上方简历
                      </el-button>
                    </div>
                  </div>
                </el-timeline-item>
              </el-timeline>
              <div v-else class="no-suggestions">你的简历已高度契合，暂无修改建议</div>
            </div>

            <!-- 项目实践经验的方法 -->
            <div class="methods-block" v-if="result.project_methods && result.project_methods.length">
              <h3><el-icon><Tools /></el-icon> 项目实践经验的方法</h3>
              <el-timeline class="custom-timeline">
                <el-timeline-item
                  v-for="(method, index) in result.project_methods"
                  :key="index"
                  color="#67C23A"
                  size="small"
                >
                  <div class="method-item">{{ method }}</div>
                </el-timeline-item>
              </el-timeline>
            </div>

            <!-- 推荐提升项目 -->
            <div class="projects-block" v-if="result.project_suggestions && result.project_suggestions.length">
              <h3><el-icon><Star /></el-icon> 推荐提升项目</h3>
              <el-row :gutter="16">
                <el-col :span="12" v-for="(proj, index) in result.project_suggestions" :key="index">
                  <el-card class="project-card" shadow="hover">
                    {{ proj }}
                  </el-card>
                </el-col>
              </el-row>
            </div>
          </div>

          <div v-else class="empty-state">
            <el-empty description="输入目标岗位并上传简历，即可获得深度诊断" />
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 深度匹配岗位推荐区域 -->
    <el-row :gutter="24" class="jobs-result-row" style="margin-top: 24px;" v-loading="jobMatching">
      <el-col :span="24">
        <el-card class="jobs-card" shadow="sm" body-style="padding: 24px;">
          <template #header>
            <div class="card-header">
              <el-icon><Briefcase /></el-icon>
              <span>深度匹配岗位推荐（含详细分析）</span>
            </div>
          </template>

          <div v-if="!jobMatching && matchedJobs.length === 0" class="empty-table">
            <el-empty description="暂无匹配结果，请尝试其他简历" />
          </div>

          <div v-if="matchedJobs.length > 0" style="margin-bottom: 12px; color: #409EFF;">
            共找到 {{ matchedJobs.length }} 个匹配岗位
          </div>

          <el-table
            v-if="matchedJobs.length > 0"
            :data="matchedJobs"
            stripe
            border
            style="width: 100%"
            :key="matchedJobs.length"
          >
            <el-table-column prop="match_score" label="匹配分数" width="100" align="center">
              <template #default="scope">
                <el-tag :type="getScoreType(scope.row.match_score)" effect="dark">
                  {{ scope.row.match_score }} 分
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="job_name" label="岗位名称" min-width="180" show-overflow-tooltip />
            <el-table-column prop="company" label="公司" min-width="150" show-overflow-tooltip />
            <el-table-column prop="location" label="地点" width="120" />
            <el-table-column prop="salary" label="薪资" width="120" />
            <el-table-column label="操作" width="120" align="center">
              <template #default="scope">
                <el-button type="primary" link @click="viewJobDetail(scope.row)">详情</el-button>
                <el-button type="primary" link @click="openUrl(scope.row.url)">查看</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>

    <!-- 深度匹配岗位详情弹窗 -->
    <el-dialog v-model="jobDetailVisible" title="岗位详情" width="70%" top="5vh">
      <div v-if="currentJob">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="岗位名称">{{ currentJob.job_name }}</el-descriptions-item>
          <el-descriptions-item label="公司">{{ currentJob.company }}</el-descriptions-item>
          <el-descriptions-item label="地点">{{ currentJob.location }}</el-descriptions-item>
          <el-descriptions-item label="薪资">{{ currentJob.salary }}</el-descriptions-item>
          <el-descriptions-item label="匹配分数">
            <el-tag :type="getScoreType(currentJob.match_score)">{{ currentJob.match_score }} 分</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="相似度">{{ (currentJob.similarity_score * 100).toFixed(1) }}%</el-descriptions-item>
        </el-descriptions>

        <div v-if="currentJob.matched_requirements?.length" style="margin-top: 20px;">
          <h4 style="color: #67C23A;">✅ 匹配项（{{ currentJob.matched_requirements.length }}条）</h4>
          <el-table :data="currentJob.matched_requirements" stripe border style="width: 100%">
            <el-table-column prop="requirement" label="岗位要求" min-width="200" />
            <el-table-column prop="evidence" label="简历中的依据" min-width="200" />
          </el-table>
        </div>

        <div v-if="currentJob.unmatched_requirements?.length" style="margin-top: 20px;">
          <h4 style="color: #F56C6C;">❌ 待提升项（{{ currentJob.unmatched_requirements.length }}条）</h4>
          <el-table :data="currentJob.unmatched_requirements" stripe border style="width: 100%">
            <el-table-column prop="requirement" label="岗位要求" min-width="200" />
            <el-table-column prop="reason" label="原因" min-width="150" />
            <el-table-column prop="suggestion" label="改进建议" min-width="200" />
          </el-table>
        </div>

        <div v-if="currentJob.conclusion" style="margin-top: 20px; background-color: #f0f9eb; padding: 12px; border-radius: 8px;">
          <el-icon><InfoFilled /></el-icon> 结论：{{ currentJob.conclusion }}
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, onMounted, onUnmounted, computed } from 'vue'
import { ElMessage } from 'element-plus'
import type { UploadFile } from 'element-plus'
import {
  UploadFilled, Document, DataAnalysis, Select, CloseBold,
  MagicStick, StarFilled, Tools, Star, Briefcase, InfoFilled,
  Edit, Download, Check, ArrowDown
} from '@element-plus/icons-vue'
import axios from 'axios'
import * as mammoth from 'mammoth'
import * as pdfjsLib from 'pdfjs-dist'
import { marked } from 'marked'

// 设置 PDF.js worker
pdfjsLib.GlobalWorkerOptions.workerSrc = `https://cdnjs.cloudflare.com/ajax/libs/pdf.js/${pdfjsLib.version}/pdf.worker.min.js`

// ==================== 类型定义 ====================
interface OptimizationDetail {
  original_text: string;
  suggestion: string;
}

interface MatchResult {
  match_score: number;
  core_strengths: string[];
  missing_skills: string[];
  optimization_suggestions: OptimizationDetail[];
  recommended_position: string;
  project_methods: string[];
  project_suggestions: string[];
  resume_text?: string;
  optimized_markdown?: string;
}

interface MatchedJob {
  match_score: number;
  matched_requirements: any[];
  unmatched_requirements: any[];
  conclusion: string;
  job_name: string;
  company: string;
  url: string;
  location: string;
  salary: string;
  similarity_score: number;
}

// ==================== 状态变量 ====================
const jobTitle = ref<string>('')
const resumeFile = ref<File | null>(null)

const loading = ref<boolean>(false)
const result = ref<MatchResult | null>(null)

const jobMatching = ref<boolean>(false)
const matchedJobs = ref<MatchedJob[]>([])

const combinedLoading = ref<boolean>(false)

const jobDetailVisible = ref<boolean>(false)
const currentJob = ref<MatchedJob | null>(null)

const showEditor = ref<boolean>(false)
const editorRef = ref<HTMLElement | null>(null)
const downloading = ref<boolean>(false)

const fileType = ref<'pdf' | 'editable' | null>(null)
const pdfPreviewUrl = ref<string>('')
const extractingText = ref(false)
const pdfHeight = ref(800)

// ===== 新增状态：AI 模板相关 =====
const generatingTemplate = ref(false)
const downloadingTemplate = ref(false)
const aiTemplateMarkdown = ref('')

// 渲染 Markdown 为 HTML
const renderedMarkdown = computed(() => {
  if (!aiTemplateMarkdown.value) return ''
  return marked.parse(aiTemplateMarkdown.value) as string
})

// ==================== 工具函数 ====================
const scoreColors =[
  { color: '#f56c6c', percentage: 40 },
  { color: '#e6a23c', percentage: 60 },
  { color: '#5cb87a', percentage: 80 },
  { color: '#409EFF', percentage: 100 },
]

const getScoreColor = (score: number) => {
  if (score >= 80) return '#409EFF'
  if (score >= 60) return '#5cb87a'
  if (score >= 40) return '#e6a23c'
  return '#f56c6c'
}

const getScoreType = (score: number): 'success' | 'warning' | 'danger' => {
  if (score >= 80) return 'success'
  if (score >= 60) return 'warning'
  return 'danger'
}

const calculatePdfHeight = () => {
  const container = document.querySelector('.pdf-preview-container')
  if (container) {
    const width = container.clientWidth
    pdfHeight.value = Math.min(width * 1.414, window.innerHeight * 0.7)
  }
}

const displayResumeContent = async (file: File) => {
  const fileName = file.name.toLowerCase()
  showEditor.value = true

  if (fileName.endsWith('.pdf')) {
    fileType.value = 'pdf'
    if (pdfPreviewUrl.value) URL.revokeObjectURL(pdfPreviewUrl.value)
    pdfPreviewUrl.value = URL.createObjectURL(file)
    await nextTick()
    calculatePdfHeight()
    ElMessage.success('PDF 已加载，使用原生查看器保持完美排版')
  } else if (fileName.endsWith('.docx')) {
    fileType.value = 'editable'
    const loadingMessage = ElMessage.info({ message: '正在解析 Word 文档...', duration: 0 })
    try {
      const htmlContent = await parseDocx(file)
      if (editorRef.value) editorRef.value.innerHTML = htmlContent
      ElMessage.success('Word 文档解析成功，可在线编辑')
    } catch (e) {
      ElMessage.error('解析失败：' + (e as Error).message)
    } finally {
      loadingMessage.close()
    }
  } else if (fileName.endsWith('.txt')) {
    fileType.value = 'editable'
    try {
      const htmlContent = await parseTxt(file)
      if (editorRef.value) editorRef.value.innerHTML = htmlContent
      ElMessage.success('文本文件加载成功，可在线编辑')
    } catch (e) {
      ElMessage.error('加载失败：' + (e as Error).message)
    }
  } else if (fileName.endsWith('.doc')) {
    ElMessage.warning('旧的 .doc 格式不支持在线预览，请转换为 .docx 格式')
    showEditor.value = false
  } else {
    ElMessage.warning('不支持的文件格式')
    showEditor.value = false
  }
}

const parseDocx = async (file: File): Promise<string> => {
  const arrayBuffer = await file.arrayBuffer()
  const result = await mammoth.convertToHtml({ arrayBuffer })
  return result.value
}

const parseTxt = (file: File): Promise<string> => {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = (e) => {
      const text = e.target?.result as string
      const html = text.split('\n').map(line => `<p>${line || '&nbsp;'}</p>`).join('')
      resolve(html)
    }
    reader.onerror = () => reject(new Error('读取文件失败'))
    reader.readAsText(file, 'utf-8')
  })
}

const parsePdf = async (file: File): Promise<string> => {
  const arrayBuffer = await file.arrayBuffer()
  const pdf = await pdfjsLib.getDocument({ data: arrayBuffer }).promise
  const numPages = pdf.numPages
  let fullText = ''
  for (let i = 1; i <= numPages; i++) {
    const page = await pdf.getPage(i)
    const textContent = await page.getTextContent()
    const pageText = textContent.items.map((item: any) => item.str).join(' ')
    if (numPages > 1) {
      fullText += `【第 ${i} 页】\n${pageText}\n\n`
    } else {
      fullText += pageText
    }
  }
  return fullText || '未能提取到文本内容'
}

const extractTextFromPdf = async () => {
  if (!resumeFile.value || !resumeFile.value.name.toLowerCase().endsWith('.pdf')) return
  extractingText.value = true
  const loadingMessage = ElMessage.info({ message: '正在提取 PDF 文本...', duration: 0 })
  try {
    const text = await parsePdf(resumeFile.value)
    const htmlContent = text.split('\n').map(line => {
      if (line.trim()) return `<p>${escapeHtml(line)}</p>`
      return '<p><br></p>'
    }).join('')
    const styledHtml = `
      <style>
        .pdf-extracted-text { white-space: pre-wrap; line-height: 1.6; font-family: 'Microsoft YaHei', 'SimSun', sans-serif; }
        .pdf-extracted-text p { margin: 0 0 8px 0; }
      </style>
      <div class="pdf-extracted-text">${htmlContent}</div>
    `
    if (editorRef.value) editorRef.value.innerHTML = styledHtml
    fileType.value = 'editable'
    ElMessage.success('文本提取成功，现在可以编辑简历了')
  } catch (e) {
    ElMessage.error('提取失败：' + (e as Error).message)
  } finally {
    loadingMessage.close()
    extractingText.value = false
  }
}

const escapeHtml = (text: string) => {
  const div = document.createElement('div')
  div.textContent = text
  return div.innerHTML
}

const applySuggestion = (original: string, suggestion: string) => {
  if (fileType.value !== 'editable') {
    ElMessage.warning('请先将 PDF 提取为可编辑文本，或使用 Word/TXT 格式');
    return; 
  }
  if (!editorRef.value) {
    ElMessage.warning('编辑器未就绪');
    return;
  }

  const editor = editorRef.value;

  // 获取编辑器的纯文本内容
  const getTextAndMap = (element: HTMLElement) => {
    const textParts: string[] = [];
    const nodeMap: Array<{ node: Node; start: number; end: number }> = [];
    
    const traverse = (node: Node) => {
      if (node.nodeType === Node.TEXT_NODE) {
        const text = node.textContent || '';
        const start = textParts.join('').length;
        textParts.push(text);
        const end = start + text.length;
        nodeMap.push({ node, start, end });
      } else if (node.nodeType === Node.ELEMENT_NODE) {
        for (const child of node.childNodes) {
          traverse(child);
        }
      }
    };
    
    traverse(element);
    return { plainText: textParts.join(''), nodeMap };
  };

  const { plainText, nodeMap } = getTextAndMap(editor);
  
  // 查找原文在纯文本中的位置
  const index = plainText.indexOf(original);
  if (index === -1) {
    ElMessage.warning('⚠️ 原文在编辑器中未找到，请手动查找并修改');
    return;
  }

  // 找到覆盖该位置的文本节点
  const startIndex = index;
  const endIndex = index + original.length;
  
  let startNodeInfo: { node: Text; offset: number } | null = null;
  let endNodeInfo: { node: Text; offset: number } | null = null;
  
  for (const info of nodeMap) {
    if (startNodeInfo === null && startIndex >= info.start && startIndex < info.end) {
      const textNode = info.node as Text;
      const offset = startIndex - info.start;
      startNodeInfo = { node: textNode, offset };
    }
    if (endNodeInfo === null && endIndex > info.start && endIndex <= info.end) {
      const textNode = info.node as Text;
      const offset = endIndex - info.start;
      endNodeInfo = { node: textNode, offset };
    }
    if (startNodeInfo && endNodeInfo) break;
  }

  if (!startNodeInfo || !endNodeInfo) {
    ElMessage.warning('⚠️ 无法定位原文位置，请手动修改');
    return;
  }

  // 执行替换
  const startNode = startNodeInfo.node;
  const endNode = endNodeInfo.node;
  const startOffset = startNodeInfo.offset;
  const endOffset = endNodeInfo.offset;

  if (startNode === endNode) {
    // 原文在同一个文本节点内
    const text = startNode.textContent || '';
    const newText = text.slice(0, startOffset) + suggestion + text.slice(endOffset);
    startNode.textContent = newText;
  } else {
    // 原文跨多个文本节点
    // 1. 处理起始节点：保留前半部分 + 替换文本
    const startText = startNode.textContent || '';
    startNode.textContent = startText.slice(0, startOffset) + suggestion;
    
    // 2. 删除起始节点和结束节点之间的所有节点
    let currentNode: Node | null = startNode.nextSibling;
    while (currentNode && currentNode !== endNode) {
      const next = currentNode.nextSibling;
      currentNode.parentNode?.removeChild(currentNode);
      currentNode = next;
    }
    
    // 3. 处理结束节点：删除从开头到 endOffset 的部分
    if (endNode !== startNode) {
      const endText = endNode.textContent || '';
      endNode.textContent = endText.slice(endOffset);
    }
  }

  // 可选：为替换后的文本添加高亮样式（这里简化处理，不加高亮，直接替换）
  // 如果需要高亮，可以用 span 包裹，但会破坏原有标签结构，建议保持简洁。
  
  ElMessage.success('✅ 已成功应用修改到上方简历中');
  editor.scrollIntoView({ behavior: 'smooth', block: 'center' });
};

const downloadResume = async () => {
  if (fileType.value === 'pdf') {
    if (resumeFile.value) {
      const url = URL.createObjectURL(resumeFile.value)
      const link = document.createElement('a')
      link.href = url
      link.download = resumeFile.value.name
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      URL.revokeObjectURL(url)
      ElMessage.success('PDF 下载成功')
    }
    return
  }
  if (!editorRef.value || !editorRef.value.innerHTML) {
    ElMessage.warning('简历内容为空')
    return
  }
  downloading.value = true
  try {
    const response = await axios.post('http://localhost:8000/api/export_resume', {
      html_content: editorRef.value.innerHTML
    }, { responseType: 'blob' })
    const url = window.URL.createObjectURL(new Blob([response.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', '优化后的简历.docx')
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
    ElMessage.success('简历下载成功')
  } catch (e) {
    ElMessage.error('下载失败：' + (e as Error).message)
  } finally {
    downloading.value = false
  }
}

const handleFileChange = (uploadFile: UploadFile) => {
  if (uploadFile.raw) {
    const fileName = uploadFile.raw.name.toLowerCase()
    const validExtensions = ['.pdf', '.doc', '.docx', '.txt']
    const isValid = validExtensions.some(ext => fileName.endsWith(ext))
    if (!isValid) {
      ElMessage.warning('请上传 PDF、Word 或文本格式的简历')
      return
    }
    resumeFile.value = uploadFile.raw as File
    showEditor.value = false
    fileType.value = null
    if (editorRef.value) editorRef.value.innerHTML = ''
    if (pdfPreviewUrl.value) {
      URL.revokeObjectURL(pdfPreviewUrl.value)
      pdfPreviewUrl.value = ''
    }
    aiTemplateMarkdown.value = '' // 清空旧模板
    displayResumeContent(resumeFile.value)
  }
}

// ==================== 新增：AI 生成 Markdown 模板 ====================
const generateAITemplate = async () => {
  // 获取简历文本：优先从 result.resume_text 获取（分析后后端已返回文本）
  let resumeText = result.value?.resume_text || ''
  if (!resumeText && editorRef.value) {
    resumeText = editorRef.value.innerText || editorRef.value.textContent || ''
  }
  if (!resumeText.trim()) {
    ElMessage.warning('无法获取简历文本，请先上传或分析')
    return
  }
  generatingTemplate.value = true
  try {
    const response = await axios.post('http://localhost:8000/api/generate_markdown_resume', {
      resume_text: resumeText,
      job_title: jobTitle.value
    })
    if (response.data.code === 200) {
      aiTemplateMarkdown.value = response.data.markdown
      ElMessage.success('AI 模板生成成功')
    } else {
      throw new Error(response.data.detail || '生成失败')
    }
  } catch (e: any) {
    ElMessage.error('生成失败：' + e.message)
  } finally {
    generatingTemplate.value = false
  }
}

const downloadAITemplate = async () => {
  if (!aiTemplateMarkdown.value) {
    ElMessage.warning('请先生成模板')
    return
  }
  downloadingTemplate.value = true
  try {
    const response = await axios.post('http://localhost:8000/api/export_resume_v2', {
      content: aiTemplateMarkdown.value,
      format: 'docx'
    }, { responseType: 'blob' })
    const url = window.URL.createObjectURL(new Blob([response.data]))
    const link = document.createElement('a')
    link.href = url
    link.download = `AI_优化简历_${jobTitle.value || '未命名'}.docx`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
    ElMessage.success('简历下载成功')
  } catch (e: any) {
    ElMessage.error('下载失败：' + e.message)
  } finally {
    downloadingTemplate.value = false
  }
}

const applyAITemplateToEditor = () => {
  if (!aiTemplateMarkdown.value) {
    ElMessage.warning('没有可用的 AI 模板')
    return
  }
  if (fileType.value !== 'editable') {
    ElMessage.warning('请先切换到可编辑模式')
    return
  }
  // 使用 marked 将 Markdown 转为完整 HTML
  const html = marked.parse(aiTemplateMarkdown.value) as string
  if (editorRef.value) {
    editorRef.value.innerHTML = html
    ElMessage.success('已将 AI 模板应用到编辑器')
  }
}

// ==================== API 调用 ====================
const submitAnalysis = async (): Promise<void> => {
  const formData = new FormData()
  formData.append('job_title', jobTitle.value)
  formData.append('resume_file', resumeFile.value as File)

  const response = await axios.post('http://localhost:8000/api/match', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 3600000
  })
  if (response.data.code === 200) {
    result.value = response.data.data as MatchResult
    if (resumeFile.value?.name.toLowerCase().endsWith('.pdf') && result.value.resume_text) {
      fileType.value = 'editable'
      showEditor.value = true
      nextTick(() => {
        if (editorRef.value) {
          editorRef.value.innerHTML = result.value!.resume_text!.split('\n').map((line: string) => `<p>${escapeHtml(line)}</p>`).join('')
        }
      })
    }
  } else {
    throw new Error(response.data.detail || '分析失败')
  }
}

const autoGenerateAndApplyTemplate = async () => {
  // 如果后端已返回优化后的 Markdown，直接使用
  if (result.value?.optimized_markdown) {
    aiTemplateMarkdown.value = result.value.optimized_markdown;
    applyAITemplateToEditor();
    ElMessage.success('✨ 已加载后端生成的优化简历模板');
    return;
  }

  // 否则降级：前端自行替换并调用生成接口（原逻辑保留）
  let resumeText = result.value?.resume_text || '';
  if (!resumeText && editorRef.value) {
    resumeText = editorRef.value.innerText || editorRef.value.textContent || '';
  }
  if (!resumeText.trim()) {
    console.warn('无法获取简历文本，跳过模板生成');
    return;
  }

  // 应用优化建议...
  let optimizedText = resumeText;
  const suggestions = result.value?.optimization_suggestions || [];
  if (suggestions.length > 0) {
    const sorted = [...suggestions].sort((a, b) => b.original_text.length - a.original_text.length);
    for (const item of sorted) {
      const pattern = item.original_text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/\s+/g, '\\s+');
      const regex = new RegExp(pattern, 'g');
      optimizedText = optimizedText.replace(regex, item.suggestion);
    }
    ElMessage.success(`已自动应用 ${suggestions.length} 条优化建议`);
  }

  try {
    const response = await axios.post('http://localhost:8000/api/generate_markdown_resume', {
      resume_text: optimizedText,
      job_title: jobTitle.value
    });
    if (response.data.code === 200) {
      aiTemplateMarkdown.value = response.data.markdown;
      applyAITemplateToEditor();
      ElMessage.success('✨ AI 优化模板已生成并应用');
    }
  } catch (e: any) {
    console.error('生成优化模板失败', e);
  }
};

const matchJobs = async (): Promise<void> => {
  const formData = new FormData()
  formData.append('resume_file', resumeFile.value as File)

  const response = await axios.post('http://localhost:8000/api/match_jobs', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 120000
  })
  if (response.data.code === 200) {
    const data = response.data.data
    if (Array.isArray(data)) {
      matchedJobs.value = [...data]
    } else {
      matchedJobs.value = []
      throw new Error('数据格式错误')
    }
  } else {
    throw new Error(response.data.message || '匹配失败')
  }
}

const convertHtmlToMarkdown = (html: string): string => {
  let md = html
    .replace(/<p[^>]*>/gi, '\n')
    .replace(/<\/p>/gi, '\n')
    .replace(/<br\s*\/?>/gi, '\n')
    .replace(/<div[^>]*>/gi, '\n')
    .replace(/<\/div>/gi, '\n')
    .replace(/<h1[^>]*>/gi, '\n# ')
    .replace(/<\/h1>/gi, '\n')
    .replace(/<h2[^>]*>/gi, '\n## ')
    .replace(/<\/h2>/gi, '\n')
    .replace(/<h3[^>]*>/gi, '\n### ')
    .replace(/<\/h3>/gi, '\n')
    .replace(/<strong[^>]*>/gi, '**')
    .replace(/<\/strong>/gi, '**')
    .replace(/<b[^>]*>/gi, '**')
    .replace(/<\/b>/gi, '**')
    .replace(/<em[^>]*>/gi, '*')
    .replace(/<\/em>/gi, '*')
    .replace(/<i[^>]*>/gi, '*')
    .replace(/<\/i>/gi, '*')
    .replace(/<ul[^>]*>/gi, '\n')
    .replace(/<\/ul>/gi, '\n')
    .replace(/<li[^>]*>/gi, '\n- ')
    .replace(/<\/li>/gi, '')
    .replace(/<[^>]+>/g, '')
    .replace(/&nbsp;/g, ' ')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&amp;/g, '&')
    .replace(/\n\s*\n/g, '\n\n')
    .trim()
  return md
}

const handleDownloadCommand = async (format: 'docx' | 'pdf') => {
  if (!editorRef.value || !editorRef.value.innerHTML) {
    ElMessage.warning('简历内容为空')
    return
  }
  if (fileType.value === 'pdf') {
    ElMessage.warning('请先点击「提取为可编辑文本」后再下载')
    return
  }
  downloading.value = true
  try {
    const html = editorRef.value.innerHTML
    const markdown = convertHtmlToMarkdown(html)
    const response = await axios.post('http://localhost:8000/api/export_resume_v2', {
      content: markdown,
      format: format
    }, { responseType: 'blob' })
    const url = window.URL.createObjectURL(new Blob([response.data]))
    const link = document.createElement('a')
    link.href = url
    link.download = `简历.${format}`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
    ElMessage.success(`简历已导出为 ${format.toUpperCase()} 格式`)
  } catch (e) {
    ElMessage.error('导出失败：' + (e as Error).message)
  } finally {
    downloading.value = false
  }
}

const runCombinedAnalysis = async () => {
  if (!jobTitle.value.trim()) {
    ElMessage.warning('请输入目标岗位名称')
    return
  }
  if (!resumeFile.value) {
    ElMessage.warning('请上传简历文件')
    return
  }
  combinedLoading.value = true
  result.value = null
  matchedJobs.value = []
  loading.value = true
  jobMatching.value = true

  const analysisPromise = submitAnalysis().catch(error => {
    ElMessage.error('单岗位分析失败：' + (error.message || '未知错误'))
  }).finally(() => {
    loading.value = false
  })

  const matchPromise = matchJobs().catch(error => {
    ElMessage.error('深度匹配失败：' + (error.message || '未知错误'))
  }).finally(() => {
    jobMatching.value = false
  })

  await Promise.allSettled([analysisPromise, matchPromise])
  combinedLoading.value = false

  await autoGenerateAndApplyTemplate()

}

const viewJobDetail = (job: MatchedJob) => {
  currentJob.value = job
  jobDetailVisible.value = true
}

const openUrl = (url: string) => {
  window.open(url, '_blank')
}

const handleResize = () => {
  if (fileType.value === 'pdf') calculatePdfHeight()
}

onMounted(() => {
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  if (pdfPreviewUrl.value) URL.revokeObjectURL(pdfPreviewUrl.value)
  window.removeEventListener('resize', handleResize)
})
</script>

<style scoped>
/* 整体背景 */
.home-container {
  background-color: #f8fafc;
  min-height: 100vh;
  padding: 24px;
  font-family: system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
}

.top-section-row, .main-content, .jobs-result-row {
  max-width: 1600px;
  margin: 0 auto;
}

/* 卡片通用样式 */
.input-card, .result-card, .jobs-card {
  border-radius: 20px;
  border: none;
  background-color: #ffffff;
  transition: box-shadow 0.2s ease;
}

.input-card:hover, .result-card:hover, .jobs-card:hover {
  box-shadow: 0 12px 24px -8px rgba(0, 0, 0, 0.08);
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 500;
  font-size: 1.1rem;
  color: #1e293b;
  padding: 4px 0;
}

/* 左侧表单 */
.simple-form :deep(.el-form-item__label) {
  font-weight: 500;
  color: #334155;
  padding-bottom: 6px;
}

.upload-area {
  width: 100%;
}
.upload-area :deep(.el-upload-dragger) {
  border-radius: 16px;
  border: 1px dashed #cbd5e1;
  background-color: #f9f9fc;
  padding: 24px 0;
}
.upload-area :deep(.el-upload-dragger:hover) {
  border-color: #409EFF;
  background-color: #f0f7ff;
}
.upload-tip {
  font-size: 0.8rem;
  color: #64748b;
  margin-top: 4px;
}
.file-status {
  margin-top: 12px;
  font-size: 0.9rem;
  color: #2d6a4f;
  background: #e8f5e9;
  padding: 8px 12px;
  border-radius: 30px;
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

/* ==================== 编辑器区域样式 ==================== */
.editor-area {
  margin-top: 24px;
  padding: 20px;
  background-color: #f1f5f9;
  border-radius: 12px;
  border: 1px solid #cbd5e1;
}

.editor-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  flex-wrap: wrap;
  gap: 12px;
}

.editor-header h4 {
  margin: 0;
  display: flex;
  align-items: center;
  gap: 8px;
  color: #334155;
}

/* PDF 预览容器样式 */
.pdf-preview-container {
  width: 100%;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  overflow: auto;
  background-color: #525659;
  display: flex;
  justify-content: center;
}

.pdf-embed {
  display: block;
  border: none;
  min-height: 500px;
}

.pdf-tip {
  margin-top: 16px;
}

/* A4 纸张编辑器样式 */
.a4-container {
  display: flex;
  justify-content: center;
  padding: 20px 0;
  overflow-x: auto;   /* 仅处理水平溢出，垂直方向自然伸展 */
}

/* 修改点：白色背景高度根据内容自动调整，而非固定最小高度 */
.a4-paper {
  width: 210mm;
  min-height: auto;
  height: auto;
  background-color: white;
  box-shadow: 0 4px 12px rgba(0,0,0,0.1);
  padding: 20mm;
  box-sizing: border-box;
  outline: none;
  font-family: 'Microsoft YaHei', 'SimSun', sans-serif;
  font-size: 14px;
  line-height: 1.6;
  color: #000;
}

/* 编辑器内部的 HTML 元素样式重置 */
.a4-paper :deep(p) {
  margin-top: 0;
  margin-bottom: 8px;
}
.a4-paper :deep(h1), .a4-paper :deep(h2), .a4-paper :deep(h3) {
  margin-top: 16px;
  margin-bottom: 8px;
  color: #000;
}
.a4-paper :deep(table) {
  width: 100%;
  border-collapse: collapse;
  margin-bottom: 12px;
}
.a4-paper :deep(td), .a4-paper :deep(th) {
  border: 1px solid #000;
  padding: 4px 8px;
}
.a4-paper :deep(img) {
  max-width: 100%;
  height: auto;
}

/* 按钮样式 */
.combined-btn {
  border-radius: 40px;
  height: 48px;
  font-weight: 500;
  font-size: 1rem;
  letter-spacing: 0.5px;
  border: none;
  flex: 1;
  min-width: 200px;
  background: linear-gradient(145deg, #409EFF, #337ecc);
  box-shadow: 0 8px 18px -6px #409eff80;
}
.combined-btn:hover {
  transform: scale(1.01);
  box-shadow: 0 12px 24px -6px #409effb0;
}

/* 诊断报告区域 */
.result-card {
  min-height: 680px;
}
.result-content {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

/* 顶部推荐岗位 + 得分 */
.top-section {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 20px;
  margin-bottom: 8px;
}
.recommend-box {
  flex: 1;
  min-width: 200px;
}
.recommend-tag {
  font-size: 1.1rem;
  padding: 8px 18px;
  border-radius: 40px;
  background-color: #ecfdf5;
  color: #047857;
  border: none;
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.score-panel {
  display: flex;
  flex-direction: column;
  align-items: center;
}
.score-label {
  font-size: 0.95rem;
  color: #64748b;
  margin-bottom: 8px;
}
.score-value {
  font-size: 2.4rem;
  font-weight: 700;
  line-height: 1;
}
.score-unit {
  font-size: 1rem;
  font-weight: 400;
  color: #94a3b8;
  margin-left: 2px;
}

/* 能力诊断卡片 */
.diagnosis-row {
  margin-top: 8px;
}

.trait-card {
  background-color: #ffffff;
  border-radius: 18px;
  padding: 20px 18px;
  border: 1px solid #f0f2f5;
  box-shadow: 0 4px 12px -4px rgba(0, 0, 0, 0.02);
  transition: box-shadow 0.2s ease;
}

.trait-card:hover {
  box-shadow: 0 8px 20px -8px rgba(0, 0, 0, 0.08);
}

.trait-card h4 {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 0 0 20px 0;
  font-size: 1.1rem;
  font-weight: 600;
  border-bottom: 2px solid;
  padding-bottom: 8px;
}

.strength-card h4 {
  color: #2d6a4f;
  border-bottom-color: #a5d6a5;
}

.weakness-card h4 {
  color: #b45309;
  border-bottom-color: #f9c2a0;
}

.trait-list {
  margin: 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.trait-item {
  background-color: #f9fafc;
  border-radius: 14px;
  padding: 16px;
  border-left: 4px solid;
  transition: all 0.2s ease;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.02);
}

.strength-item {
  border-left-color: #67C23A;
  background-color: #f6fdf6;
}

.weakness-item {
  border-left-color: #E6A23C;
  background-color: #fefaf2;
}

.trait-item:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.05);
}

.trait-badge {
  display: inline-block;
  font-size: 0.8rem;
  font-weight: 600;
  padding: 2px 10px;
  border-radius: 30px;
  margin-bottom: 8px;
  background-color: #e9ecef;
  color: #495057;
}

.strength-item .trait-badge {
  background-color: #d9f0d9;
  color: #2d6a4f;
}

.weakness-item .trait-badge {
  background-color: #fae6cf;
  color: #b45309;
}

.trait-description {
  margin: 8px 0 0 0;
  color: #334155;
  font-size: 0.95rem;
  line-height: 1.7;
  white-space: pre-wrap;
  word-break: break-word;
}

.empty-trait {
  list-style: none;
  color: #94a3b8;
  font-style: italic;
  padding: 24px 0;
  text-align: center;
  background-color: #f8f9fa;
  border-radius: 14px;
}

/* 优化建议区块 */
.suggestions-block {
  background-color: #f9f9fe;
  border-radius: 22px;
  padding: 22px 24px;
  border: 1px solid #e9eef3;
}
.suggestions-block h3 {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0 0 16px 0;
  font-size: 1.2rem;
  font-weight: 600;
  color: #1e293b;
}
.custom-timeline {
  margin-left: -8px;
}
.custom-timeline :deep(.el-timeline-item__wrapper) {
  padding-left: 20px;
}
.custom-timeline :deep(.el-timeline-item__node--normal) {
  left: -2px;
}
.suggestion-pair {
  background: #ffffff;
  border-radius: 16px;
  padding: 16px;
  border: 1px solid #eef2f6;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.text-content {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.original-text,
.suggest-text {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  font-size: 0.95rem;
  line-height: 1.5;
}
.original-text {
  padding-bottom: 12px;
  border-bottom: 1px dashed #dde3e9;
  color: #475569;
}
.suggest-text {
  color: #0f172a;
}
.highlight {
  color: #2563eb;
  font-weight: 500;
}
.tag {
  flex-shrink: 0;
  width: 44px;
  text-align: center;
  font-weight: 500;
  border-radius: 30px;
}
.action-content {
  display: flex;
  justify-content: flex-end;
  margin-top: 4px;
}
.no-suggestions {
  text-align: center;
  color: #64748b;
  padding: 24px 0 8px;
  font-style: italic;
}

/* 项目实践经验的方法和推荐项目 */
.methods-block,
.projects-block {
  background-color: #f9f9fe;
  border-radius: 22px;
  padding: 22px 24px;
  border: 1px solid #e9eef3;
  margin-top: 24px;
}
.methods-block h3,
.projects-block h3 {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0 0 16px 0;
  font-size: 1.2rem;
  font-weight: 600;
  color: #1e293b;
}
.method-item {
  background: #ffffff;
  border-radius: 16px;
  padding: 16px;
  border: 1px solid #eef2f6;
  color: #334155;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
}
.project-card {
  border-radius: 16px;
  border: none;
  background-color: #ffffff;
  color: #2563eb;
  font-weight: 500;
  margin-bottom: 16px;
  padding: 12px;
  white-space: pre-wrap;
  word-break: break-word;
}

/* 空状态和表格 */
.empty-table {
  padding: 30px 0;
  text-align: center;
}

/* 空状态 */
.empty-state {
  margin: 100px 0;
  color: #94a3b8;
}

/* 响应式 */
@media (max-width: 768px) {
  .home-container {
    padding: 16px;
  }
  .trait-card {
    margin-bottom: 16px;
  }
  .top-section {
    flex-direction: column;
    align-items: flex-start;
  }
  .projects-block .el-col {
    width: 100%;
  }
  .combined-btn {
    min-width: 100%;
  }
  .pdf-preview-container {
    min-height: 400px;
  }
  .pdf-embed {
    min-height: 400px;
  }
}

.ai-template-card {
  margin-top: 24px;
  background: #f8fafc;
  border-radius: 16px;
  padding: 20px;
  border: 1px solid #e2e8f0;
}
.ai-template-card .card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 16px;
  font-weight: 500;
  color: #1e293b;
}
.template-actions {
  margin-left: auto;
  display: flex;
  gap: 8px;
}
.markdown-preview {
  background: white;
  border-radius: 12px;
  padding: 20px;
  border: 1px solid #e9eef3;
  max-height: 500px;
  overflow-y: auto;
}
.markdown-body {
  font-family: 'Segoe UI', system-ui, sans-serif;
  line-height: 1.6;
}
.markdown-body :deep(h1) { font-size: 1.8rem; border-bottom: 2px solid #409EFF; padding-bottom: 8px; }
.markdown-body :deep(h2) { font-size: 1.4rem; border-bottom: 1px solid #cbd5e1; padding-bottom: 6px; margin-top: 24px; }
.markdown-body :deep(h3) { font-size: 1.2rem; margin-top: 20px; }
.markdown-body :deep(ul) { padding-left: 24px; }
.markdown-body :deep(li) { margin-bottom: 6px; }
.markdown-body :deep(p) { margin: 0 0 12px 0; }
.markdown-body :deep(blockquote) { border-left: 4px solid #409EFF; padding-left: 16px; color: #64748b; margin: 12px 0; }
</style>


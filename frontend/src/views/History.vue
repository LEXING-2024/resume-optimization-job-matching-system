<template>
  <div class="history-container">
    <el-card class="history-card" shadow="hover">
      <template #header>
        <div class="card-header" style="display: flex; justify-content: space-between; align-items: center;">
          <div style="display: flex; align-items: center; gap: 8px;">
            <el-icon><Calendar /></el-icon>
            <h2 style="margin: 0; font-size: 18px;">历史分析记录</h2>
          </div>
          <el-button type="primary" plain @click="handleRefresh" :loading="loading">
            <el-icon><RefreshRight /></el-icon> 刷新数据
          </el-button>
        </div>
      </template>

      <!-- 表格区域 -->
      <el-table
        :data="paginatedData"
        v-loading="loading"
        stripe
        border
        style="width: 100%"
        height="calc(100vh - 280px)"
        :header-cell-style="{ background: '#f5f7fa', color: '#333' }"
      >
        <el-table-column prop="id" label="ID" width="80" align="center" />
        <el-table-column prop="created_at" label="分析时间" width="180" align="center">
          <template #default="scope">
            {{ formatDate(scope.row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column prop="match_score" label="匹配分数" width="120" align="center">
          <template #default="scope">
            <el-tag :type="getScoreType(scope.row.match_score)" effect="dark">
              {{ scope.row.match_score }} 分
            </el-tag>
          </template>
        </el-table-column>
        <!-- 分析类型列 -->
        <el-table-column prop="analysis_type" label="分析类型" width="120" align="center">
          <template #default="scope">
            <el-tag v-if="scope.row.analysis_type === 'single'" type="primary">单岗位分析</el-tag>
            <el-tag v-else-if="scope.row.analysis_type === 'batch_item'" type="success">深度匹配项</el-tag>
            <span v-else>—</span>
          </template>
        </el-table-column>
        <!-- 岗位名称列（单岗位分析显示 job_title，深度匹配显示 job_name） -->
        <el-table-column prop="display_title" label="岗位" min-width="150" show-overflow-tooltip>
          <template #default="scope">
            {{ scope.row.analysis_type === 'single' ? scope.row.job_title : scope.row.job_name || '—' }}
          </template>
        </el-table-column>
        <!-- 公司列（深度匹配时显示） -->
        <el-table-column prop="company" label="公司" min-width="150" show-overflow-tooltip>
          <template #default="scope">
            {{ scope.row.analysis_type === 'batch_item' ? scope.row.company : '—' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" align="center" fixed="right">
          <template #default="scope">
            <el-button size="small" type="primary" @click="viewDetail(scope.row)">查看详情</el-button>
            <el-popconfirm
              title="确定要永久删除这条记录吗？"
              @confirm="deleteRecord(scope.row.id)"
              confirm-button-text="删除"
              cancel-button-text="取消"
            >
              <template #reference>
                <el-button size="small" type="danger">删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>

        <!-- 空数据提示 -->
        <template #empty>
          <el-empty description="暂无历史记录" :image-size="100" />
        </template>
      </el-table>

      <!-- 分页组件 -->
      <div class="pagination-container" v-if="total > 0">
        <el-pagination
          background
          layout="total, prev, pager, next, sizes"
          :total="total"
          v-model:page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 30, 50]"
          @current-change="handlePageChange"
          @size-change="handleSizeChange"
        />
      </div>
    </el-card>

    <!-- 详情弹窗 -->
    <el-dialog v-model="dialogVisible" title="📄 AI 分析报告详情" width="85%" top="5vh" class="optimized-dialog">
      <div v-if="currentDetail" class="dialog-content">
        <el-descriptions title="基础信息" :column="2" border>
          <el-descriptions-item label="分析分数">
            <el-tag size="large" :type="getScoreType(currentDetail.match_score)" effect="dark">
              {{ currentDetail.match_score }} 分
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="分析时间">
            {{ formatDate(currentDetail.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item label="分析类型">
            <el-tag v-if="currentDetail.analysis_type === 'single'" type="primary">单岗位分析</el-tag>
            <el-tag v-else-if="currentDetail.analysis_type === 'batch_item'" type="success">深度匹配项</el-tag>
            <span v-else>未知</span>
          </el-descriptions-item>
          <el-descriptions-item label="岗位名称" :span="1">
            {{ currentDetail.analysis_type === 'single' ? currentDetail.job_title : currentDetail.job_name || '—' }}
          </el-descriptions-item>
          <el-descriptions-item label="公司" v-if="currentDetail.analysis_type === 'batch_item'">
            {{ currentDetail.company || '—' }}
          </el-descriptions-item>
          <el-descriptions-item label="相似度" v-if="currentDetail.analysis_type === 'batch_item'">
            {{ currentDetail.similarity_score ? (parseFloat(currentDetail.similarity_score) * 100).toFixed(1) + '%' : '—' }}
          </el-descriptions-item>
          <el-descriptions-item label="岗位描述" :span="2" v-if="currentDetail.analysis_type === 'single'">
            <div class="scrollable-text">
              {{ currentDetail.job_description || '无描述' }}
            </div>
          </el-descriptions-item>
        </el-descriptions>

        <!-- 单岗位分析内容 -->
        <template v-if="currentDetail.analysis_type === 'single'">
          <!-- 核心亮点 -->
          <div class="detail-section">
            <h3 class="section-title success-title">
              <el-icon><Select /></el-icon> 核心亮点
            </h3>
            <div v-if="currentDetail.parsed_strengths?.length" class="list-card">
              <div v-for="(item, i) in currentDetail.parsed_strengths" :key="i" class="list-item">
                <span class="item-badge">✨ 亮点 {{ i + 1 }}</span>
                <span class="item-text">{{ item }}</span>
              </div>
            </div>
            <span v-else style="color: #999;">无相关记录</span>
          </div>

          <!-- 缺失技能 -->
          <div class="detail-section">
            <h3 class="section-title warning-title">
              <el-icon><CloseBold /></el-icon> 缺失技能
            </h3>
            <div v-if="currentDetail.parsed_missing?.length" class="list-card">
              <div v-for="(item, i) in currentDetail.parsed_missing" :key="i" class="list-item">
                <span class="item-badge">⚠️ 待提升 {{ i + 1 }}</span>
                <span class="item-text">{{ item }}</span>
              </div>
            </div>
            <span v-else style="color: #999;">无相关记录</span>
          </div>

          <!-- 优化建议 -->
          <div class="detail-section">
            <h3 class="section-title primary-title">
              <el-icon><MagicStick /></el-icon> 优化建议
            </h3>
            <el-timeline v-if="currentDetail.parsed_suggestions?.length" style="padding-top: 5px;">
              <el-timeline-item v-for="(item, i) in currentDetail.parsed_suggestions" :key="i" type="primary" hollow>
                <div class="suggestion-card">
                  <p><strong>建议：</strong> <span class="suggestion-text">{{ item.suggestion }}</span></p>
                  <p v-if="item.original_text" style="margin-top: 8px;"><strong>原文：</strong> <span class="original-text">{{ item.original_text }}</span></p>
                </div>
              </el-timeline-item>
            </el-timeline>
            <span v-else style="color: #999;">无相关记录</span>
          </div>

          <!-- 项目实践经验的方法 -->
          <div class="detail-section" v-if="currentDetail.parsed_project_methods?.length">
            <h3 class="section-title success-title">
              <el-icon><Tools /></el-icon> 项目实践经验的方法
            </h3>
            <div class="list-card">
              <div v-for="(method, i) in currentDetail.parsed_project_methods" :key="i" class="list-item">
                <span class="item-badge">🔧 方法 {{ i + 1 }}</span>
                <span class="item-text">{{ method }}</span>
              </div>
            </div>
          </div>

          <!-- 推荐提升项目 -->
          <div class="detail-section" v-if="currentDetail.parsed_project_suggestions?.length">
            <h3 class="section-title primary-title">
              <el-icon><Star /></el-icon> 推荐提升项目
            </h3>
            <div class="list-card">
              <div v-for="(proj, i) in currentDetail.parsed_project_suggestions" :key="i" class="list-item">
                <span class="item-badge">🚀 项目 {{ i + 1 }}</span>
                <span class="item-text">{{ proj }}</span>
              </div>
            </div>
          </div>
        </template>

        <!-- 深度匹配项内容 -->
        <template v-else-if="currentDetail.analysis_type === 'batch_item'">
          <!-- 匹配项表格 -->
          <div class="detail-section" v-if="currentDetail.parsed_matched_requirements?.length">
            <h3 style="color: #67C23A; display: flex; align-items: center; gap: 8px; margin-bottom: 16px;">
              <el-icon><Select /></el-icon> ✅ 匹配项（{{ currentDetail.parsed_matched_requirements.length }}条）
            </h3>
            <el-table :data="currentDetail.parsed_matched_requirements" stripe border style="width: 100%">
              <el-table-column prop="requirement" label="岗位要求" min-width="200" />
              <el-table-column prop="evidence" label="简历中的依据" min-width="200" />
            </el-table>
          </div>

          <!-- 未匹配项表格 -->
          <div class="detail-section" v-if="currentDetail.parsed_unmatched_requirements?.length">
            <h3 style="color: #F56C6C; display: flex; align-items: center; gap: 8px; margin-bottom: 16px;">
              <el-icon><CloseBold /></el-icon> ❌ 待提升项（{{ currentDetail.parsed_unmatched_requirements.length }}条）
            </h3>
            <el-table :data="currentDetail.parsed_unmatched_requirements" stripe border style="width: 100%">
              <el-table-column prop="requirement" label="岗位要求" min-width="200" />
              <el-table-column prop="reason" label="原因" min-width="150" />
              <el-table-column prop="suggestion" label="改进建议" min-width="200" />
            </el-table>
          </div>

          <!-- 结论 -->
          <div class="detail-section" v-if="currentDetail.conclusion">
            <h3 style="color: #409EFF; display: flex; align-items: center; gap: 8px; margin-bottom: 16px;">
              <el-icon><InfoFilled /></el-icon> 📌 结论
            </h3>
            <el-alert :title="currentDetail.conclusion" type="info" :closable="false" />
          </div>
        </template>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'
import { RefreshRight, Calendar, Select, CloseBold, MagicStick, Tools, Star, InfoFilled } from '@element-plus/icons-vue'

// 接口定义
interface SuggestionItem {
  original_text?: string;
  suggestion: string;
}

interface HistoryRecord {
  id: number;
  created_at: string;
  analysis_type?: string;           // 新增
  job_description: string | null;
  match_score: number;
  core_strengths: string;
  missing_skills: string;
  optimization_suggestions: string;
  job_title?: string;
  project_methods?: string;
  project_suggestions?: string;
  // 深度匹配新增字段
  matched_requirements?: string;
  unmatched_requirements?: string;
  conclusion?: string;
  job_name?: string;
  company?: string;
  url?: string;
  location?: string;
  salary?: string;
  similarity_score?: string;

  // 解析后的字段
  parsed_strengths?: string[];
  parsed_missing?: string[];
  parsed_suggestions?: SuggestionItem[];
  parsed_project_methods?: string[];
  parsed_project_suggestions?: string[];
  parsed_matched_requirements?: Array<{requirement: string; evidence: string}>;
  parsed_unmatched_requirements?: Array<{requirement: string; reason: string; suggestion: string}>;
}

const historyList = ref<HistoryRecord[]>([])
const loading = ref<boolean>(false)

// 分页参数
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)

// 弹窗控制
const dialogVisible = ref<boolean>(false)
const currentDetail = ref<HistoryRecord | null>(null)

// 计算当前页显示的数据
const paginatedData = computed(() => {
  const start = (currentPage.value - 1) * pageSize.value
  const end = start + pageSize.value
  return historyList.value.slice(start, end)
})

// 格式化日期
const formatDate = (dateStr: string) => {
  if (!dateStr) return ''
  try {
    return new Date(dateStr).toLocaleString('zh-CN', {
      year: 'numeric',
      month: '2-digit',
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
      hour12: false
    }).replace(/\//g, '-')
  } catch {
    return dateStr
  }
}

// 分数颜色映射
const getScoreType = (score: number): 'success' | 'warning' | 'danger' => {
  if (score >= 80) return 'success'
  if (score >= 60) return 'warning'
  return 'danger'
}

// 获取历史记录
const fetchHistory = async () => {
  loading.value = true
  try {
    const response = await axios.get('http://localhost:8000/api/history')
    if (response.data.code === 200) {
      historyList.value = response.data.data || []
      total.value = historyList.value.length
    } else {
      ElMessage.error(response.data.message || '获取历史记录失败')
    }
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '服务器请求失败')
  } finally {
    loading.value = false
  }
}

// 刷新（重置到第一页）
const handleRefresh = () => {
  currentPage.value = 1
  fetchHistory()
}

// 页码变化
const handlePageChange = (page: number) => {
  currentPage.value = page
}

// 每页条数变化
const handleSizeChange = (size: number) => {
  pageSize.value = size
  currentPage.value = 1
}

// 查看详情（解析 JSON，包括新增字段）
const viewDetail = (row: HistoryRecord) => {
  try {
    const detail: HistoryRecord = { ...row }
    // 原有解析
    detail.parsed_strengths = JSON.parse(detail.core_strengths || '[]')
    detail.parsed_missing = JSON.parse(detail.missing_skills || '[]')
    detail.parsed_suggestions = JSON.parse(detail.optimization_suggestions || '[]')
    detail.parsed_project_methods = JSON.parse(detail.project_methods || '[]')
    detail.parsed_project_suggestions = JSON.parse(detail.project_suggestions || '[]')
    // 新增解析
    detail.parsed_matched_requirements = JSON.parse(detail.matched_requirements || '[]')
    detail.parsed_unmatched_requirements = JSON.parse(detail.unmatched_requirements || '[]')
    currentDetail.value = detail
    dialogVisible.value = true
  } catch (e) {
    ElMessage.error('解析详情数据失败')
    console.error(e)
  }
}

// 删除记录
const deleteRecord = async (id: number) => {
  try {
    const response = await axios.delete(`http://localhost:8000/api/history/${id}`)
    if (response.data.code === 200) {
      ElMessage.success('删除成功')
      historyList.value = historyList.value.filter(item => item.id !== id)
      total.value = historyList.value.length
    } else {
      ElMessage.error(response.data.message || '删除失败')
    }
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '服务器请求失败')
  }
}

// 初始化加载
onMounted(() => {
  fetchHistory()
})
</script>

<style scoped>
/* 样式保持不变（与之前相同） */
.history-container {
  padding: 20px;
  background-color: #f8fafc;
  min-height: 100vh;
}
.history-card {
  border-radius: 20px;
  border: none;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.03);
}
.pagination-container {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}

/* 弹窗优化样式 */
.optimized-dialog :deep(.el-dialog__body) {
  padding-top: 10px;
  max-height: 80vh;
  overflow-y: auto;
}

.dialog-content {
  padding: 0 10px;
}

.scrollable-text {
  max-height: 150px;
  overflow-y: auto;
  white-space: pre-wrap;
  word-break: break-word;
  background-color: #f8f8f8;
  padding: 8px 12px;
  border-radius: 8px;
  font-size: 14px;
  line-height: 1.6;
}

/* 详情板块通用样式 */
.detail-section {
  margin-top: 30px;
}
.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 1.2rem;
  font-weight: 600;
  margin-bottom: 16px;
  padding-bottom: 8px;
  border-bottom: 2px solid;
}
.success-title {
  color: #2d6a4f;
  border-bottom-color: #a5d6a5;
}
.warning-title {
  color: #b45309;
  border-bottom-color: #f9c2a0;
}
.primary-title {
  color: #2563eb;
  border-bottom-color: #b3d0ff;
}

/* 列表卡片 */
.list-card {
  background-color: #ffffff;
  border-radius: 16px;
  padding: 16px;
  border: 1px solid #eef2f6;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.02);
}
.list-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px dashed #e9eef3;
}
.list-item:last-child {
  border-bottom: none;
}
.item-badge {
  flex-shrink: 0;
  background-color: #e9ecef;
  color: #495057;
  font-size: 0.8rem;
  font-weight: 600;
  padding: 2px 10px;
  border-radius: 30px;
}
.item-text {
  color: #334155;
  font-size: 0.95rem;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
}

/* 优化建议卡片 */
.suggestion-card {
  background-color: #f9f9fc;
  border-radius: 12px;
  padding: 16px;
  border: 1px solid #e4e7ed;
  margin-top: 8px;
}
.suggestion-text, .original-text {
  word-break: break-word;
  white-space: pre-wrap;
  line-height: 1.6;
}
.original-text {
  color: #7f8c8d;
  font-size: 0.95em;
}

/* 响应式 */
@media (max-width: 768px) {
  .history-container {
    padding: 10px;
  }
}
</style>
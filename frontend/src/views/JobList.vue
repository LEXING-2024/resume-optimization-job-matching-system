<template>
  <div class="job-list-container">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>Python 招聘信息</span>
          <el-switch
            v-model="viewAllMode"
            active-text="查看所有"
            inactive-text="分页查看"
            @change="handleViewModeChange"
          />
        </div>
      </template>

      <div v-loading="loading" class="table-wrapper">
        <el-table :data="displayList" stripe style="width: 100%">
          <el-table-column prop="job_name" label="职位名称" min-width="200" show-overflow-tooltip />
          <el-table-column prop="salary" label="薪资" width="120" />
          <el-table-column prop="company" label="公司" min-width="180" show-overflow-tooltip />
          <el-table-column prop="address" label="地址" min-width="200" show-overflow-tooltip />
          <el-table-column prop="job_type" label="类型" width="100" />
          <el-table-column label="操作" width="180" fixed="right">
            <template #default="{ row }">
              <el-button link type="primary" @click="openLink(row.url)">招聘链接</el-button>
              <el-button link type="primary" @click="viewDetail(row)">详细</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <!-- 分页组件 -->
      <el-pagination
        v-if="!viewAllMode"
        background
        layout="prev, pager, next, sizes, total"
        :total="total"
        :page-sizes="[10, 20, 50, 100]"
        :current-page="page"
        :page-size="pageSize"
        @current-change="handleCurrentChange"
        @size-change="handleSizeChange"
        class="pagination"
      />
    </el-card>

    <!-- 招聘信息详情弹窗 -->
    <el-dialog v-model="detailDialogVisible" title="📋 招聘信息详情" width="700px" top="5vh" class="job-detail-dialog">
      <div v-if="currentJob" class="detail-container">
        <!-- 头部：职位 + 薪资 + 类型 -->
        <div class="detail-header">
          <h2 class="job-title">{{ currentJob.job_name || '—' }}</h2>
          <div class="job-meta">
            <el-tag size="large" effect="dark" color="#409EFF" class="salary-tag">{{ currentJob.salary || '薪资面议' }}</el-tag>
            <el-tag size="large" effect="plain" type="info">{{ currentJob.job_type || '类型未知' }}</el-tag>
          </div>
        </div>

        <!-- 公司 + 地址 -->
        <div class="company-address">
          <div class="info-item">
            <el-icon><OfficeBuilding /></el-icon>
            <span>{{ currentJob.company || '—' }}</span>
          </div>
          <div class="info-item">
            <el-icon><Location /></el-icon>
            <span>{{ currentJob.address || '—' }}</span>
          </div>
        </div>

        <el-divider />

        <!-- 职位描述 -->
        <div class="description-section">
          <h3>📝 职位描述</h3>
          <div class="description-content">
            {{ currentJob.description || '暂无描述' }}
          </div>
        </div>

        <!-- 原始链接按钮（修复跳转） -->
        <div class="footer-link">
          <el-button type="primary" @click="openLink(currentJob.url)" link>
            <el-icon><Link /></el-icon> 查看原始招聘页面
          </el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import axios from 'axios'
import { ElMessage } from 'element-plus'
import { OfficeBuilding, Location, Link } from '@element-plus/icons-vue'

const API_BASE = 'http://localhost:8000/api'

const loading = ref(false)
const viewAllMode = ref(false)
const allJobs = ref<any[]>([])
const displayList = ref<any[]>([])
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

// 弹窗相关
const detailDialogVisible = ref(false)
const currentJob = ref<any>(null)

// 获取分页数据
const fetchPage = async () => {
  loading.value = true
  try {
    const res = await axios.get(`${API_BASE}/jobs`, {
      params: { page: page.value, page_size: pageSize.value }
    })
    if (res.data.code === 200) {
      displayList.value = res.data.data.list
      total.value = res.data.data.total
    } else {
      ElMessage.error(res.data.error || '加载失败')
    }
  } catch (err) {
    ElMessage.error('网络错误')
    console.error(err)
  } finally {
    loading.value = false
  }
}

// 获取所有数据
const fetchAll = async () => {
  loading.value = true
  try {
    const res = await axios.get(`${API_BASE}/jobs/all`)
    if (res.data.code === 200) {
      allJobs.value = res.data.data
      displayList.value = allJobs.value
      total.value = allJobs.value.length
    } else {
      ElMessage.error(res.data.error || '加载失败')
    }
  } catch (err) {
    ElMessage.error('网络错误')
    console.error(err)
  } finally {
    loading.value = false
  }
}

// 切换模式
const handleViewModeChange = (val: boolean) => {
  if (val) {
    // 查看所有模式
    if (allJobs.value.length === 0) {
      fetchAll()
    } else {
      displayList.value = allJobs.value
    }
  } else {
    // 分页模式，重置到第一页
    page.value = 1
    fetchPage()
  }
}

// 手动处理页码变化
const handleCurrentChange = (val: number) => {
  page.value = val
  fetchPage()
}

// 手动处理每页条数变化
const handleSizeChange = (val: number) => {
  pageSize.value = val
  page.value = 1 // 重置到第一页
  fetchPage()
}

// 打开链接
const openLink = (url: string) => {
  if (url) {
    window.open(url, '_blank')
  } else {
    ElMessage.warning('链接不存在')
  }
}

// 查看详细
const viewDetail = (row: any) => {
  currentJob.value = row
  detailDialogVisible.value = true
}

onMounted(() => {
  fetchPage()
})
</script>

<style scoped>
.job-list-container {
  background-color: #f5f7fa;
  min-height: 100%;
}
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 18px;
  font-weight: 500;
}
.table-wrapper {
  margin-top: 16px;
}
.pagination {
  margin-top: 24px;
  display: flex;
  justify-content: flex-end;
}

/* 弹窗自定义样式 */
.job-detail-dialog :deep(.el-dialog__body) {
  padding: 20px 24px;
  background-color: #fafafa;
  border-radius: 0 0 8px 8px;
}

.detail-container {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 8px;
}

.job-title {
  margin: 0;
  font-size: 24px;
  font-weight: 600;
  color: #1e293b;
}

.job-meta {
  display: flex;
  gap: 10px;
}

.salary-tag {
  font-weight: 600;
  letter-spacing: 0.5px;
}

.company-address {
  display: flex;
  flex-wrap: wrap;
  gap: 24px;
  background-color: #ffffff;
  padding: 16px 20px;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.03);
}

.info-item {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #475569;
  font-size: 15px;
}

.info-item .el-icon {
  color: #409EFF;
  font-size: 18px;
}

.description-section h3 {
  margin: 0 0 12px 0;
  font-size: 18px;
  font-weight: 600;
  color: #1e293b;
  display: flex;
  align-items: center;
  gap: 6px;
}

.description-content {
  background-color: #ffffff;
  padding: 16px 20px;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.02);
  white-space: pre-wrap;
  word-break: break-word;
  line-height: 1.7;
  color: #334155;
  max-height: 300px;
  overflow-y: auto;
}

.footer-link {
  text-align: right;
  margin-top: 8px;
}

.footer-link .el-button {
  font-size: 14px;
  color: #409EFF;
}
</style>
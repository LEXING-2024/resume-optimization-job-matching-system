<template>
  <div class="amis-office-viewer" ref="wrapperRef">
    <div v-if="loading" class="viewer-loading">
      <el-icon class="is-loading"><Loading /></el-icon>
      <span>{{ loadingText }}</span>
    </div>
    <iframe
      v-show="!loading || iframeLoaded"
      ref="iframeRef"
      :src="iframeSrc"
      class="amis-iframe"
      @load="onIframeLoad"
    ></iframe>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Loading } from '@element-plus/icons-vue'

interface Props {
  // 文件对象
  file?: File | null
  // 文件 Base64 数据（优先使用）
  fileBase64?: string
  // 文件类型：word 或 excel
  fileType?: 'word' | 'excel'
  // 文件名
  fileName?: string
  // 自定义 AMIS 配置
  schema?: any
  // 加载提示文字
  loadingText?: string
}

const props = withDefaults(defineProps<Props>(), {
  file: null,
  fileBase64: '',
  fileType: 'word',
  fileName: '',
  loadingText: '正在加载文档...',
  schema: null
})

const emit = defineEmits<{
  (e: 'ready'): void
  (e: 'loadError', error: string): void
  (e: 'loaded'): void
  (e: 'formData', data: any): void
}>()

const iframeSrc = ref('')
const iframeRef = ref<HTMLIFrameElement | null>(null)
const wrapperRef = ref<HTMLElement | null>(null)
const isIframeReady = ref(false)
const loading = ref(false)
const iframeLoaded = ref(false)

// 将 File 转换为 Base64
const fileToBase64 = (file: File): Promise<string> => {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => {
      const result = reader.result as string
      // 移除 data:application/...;base64, 前缀，只保留 base64 数据
      const base64 = result.split(',')[1] || result
      resolve(base64)
    }
    reader.onerror = () => reject(new Error('文件读取失败'))
    reader.readAsDataURL(file)
  })
}

// 发送消息到 iframe
const sendMessage = (type: string, data?: any) => {
  if (!iframeRef.value?.contentWindow) {
    console.warn('iframe 未就绪')
    return false
  }
  
  try {
    iframeRef.value.contentWindow.postMessage({ type, data }, '*')
    return true
  } catch (error) {
    console.error('发送消息失败:', error)
    return false
  }
}

// iframe 加载完成
const onIframeLoad = () => {
  iframeLoaded.value = true
}

// 预览文件
const previewFile = async () => {
  if (!isIframeReady.value) {
    // 等待 iframe 就绪
    setTimeout(() => previewFile(), 100)
    return
  }
  
  loading.value = true
  
  try {
    let base64Data = props.fileBase64
    
    // 如果没有传入 base64，从 File 对象转换
    if (!base64Data && props.file) {
      base64Data = await fileToBase64(props.file)
    }
    
    if (!base64Data) {
      throw new Error('没有可预览的文件数据')
    }
    
    // 发送预览指令到 iframe
    const success = sendMessage('preview', {
      base64Data,
      fileType: props.fileType,
      fileName: props.fileName
    })
    
    if (!success) {
      throw new Error('无法与预览窗口通信')
    }
    
  } catch (error) {
    const errorMsg = (error as Error).message
    ElMessage.error('预览失败：' + errorMsg)
    emit('loadError', errorMsg)
    loading.value = false
  }
}

// 监听 iframe 消息
const handleMessage = (event: MessageEvent) => {
  // 安全检查：确保消息来自 iframe
  if (!iframeRef.value || event.source !== iframeRef.value.contentWindow) {
    return
  }
  
  const { type, data } = event.data || {}
  
  if (type === 'iframeReady') {
    console.log('iframe 已就绪')
    isIframeReady.value = true
    emit('ready')
    
    // 如果有文件，自动预览
    if (props.file || props.fileBase64) {
      previewFile()
    }
  }
  
  if (type === 'ready') {
    loading.value = false
    emit('loaded')
  }
  
  if (type === 'formData') {
    emit('formData', data)
  }
}

// 监听文件变化
watch(() => props.file, (newFile) => {
  if (newFile && isIframeReady.value) {
    previewFile()
  }
}, { deep: true })

watch(() => props.fileBase64, (newBase64) => {
  if (newBase64 && isIframeReady.value) {
    previewFile()
  }
})

// 暴露方法：重新加载
const reload = () => {
  if (props.file || props.fileBase64) {
    previewFile()
  }
}

// 暴露方法：获取表单数据
const getFormData = () => {
  sendMessage('getData')
}

defineExpose({
  reload,
  getFormData
})

onMounted(() => {
  // 设置 iframe 源
  iframeSrc.value = '/amis-iframe.html'
  
  // 监听消息
  window.addEventListener('message', handleMessage)
})

onUnmounted(() => {
  window.removeEventListener('message', handleMessage)
})
</script>

<style scoped>
.amis-office-viewer {
  width: 100%;
  height: 100%;
  min-height: 500px;
  position: relative;
  background-color: #f5f5f5;
  border-radius: 8px;
  overflow: hidden;
}

.viewer-loading {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  background-color: rgba(255, 255, 255, 0.9);
  z-index: 10;
  font-size: 14px;
  color: #409EFF;
}

.viewer-loading .is-loading {
  animation: rotating 1s linear infinite;
}

@keyframes rotating {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

.amis-iframe {
  width: 100%;
  height: 100%;
  border: none;
  background-color: #fff;
}
</style>
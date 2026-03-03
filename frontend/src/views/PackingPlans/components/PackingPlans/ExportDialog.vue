<template>
  <el-dialog
    v-model="visible"
    title="导出装箱方案"
    width="580px"
    :close-on-click-modal="false"
    @close="handleClose"
    class="export-dialog"
  >
    <div class="export-content">
      <!-- 方案信息 - 紧凑布局 -->
      <div class="plan-info">
        <h4>方案信息</h4>
        <div class="info-grid">
          <div class="info-item">
            <span class="label">方案名称：</span>
            <span class="value">{{ plan?.plan_name }}</span>
          </div>
          <div class="info-item">
            <span class="label">项目名称：</span>
            <span class="value">{{ projectName }}</span>
          </div>
          <div class="info-item">
            <span class="label">版本：</span>
            <span class="value">v{{ plan?.version || '00' }}</span>
          </div>
          <div class="info-item">
            <span class="label">状态：</span>
            <span class="value" :class="getStatusClass(plan?.status)">{{ getStatusText(plan?.status) }}</span>
          </div>
        </div>
      </div>

      <!-- 导出类型选择 - 水平布局 -->
      <div class="export-options">
        <h4>选择导出类型</h4>
        <div class="option-grid">
          <!-- 装箱清单 -->
          <div
            class="option-card"
            :class="{ active: selectedType === 'packing' }"
            @click="selectedType = 'packing'"
          >
            <el-icon class="option-icon"><Document /></el-icon>
            <div class="option-text">
              <div class="option-title">装箱清单</div>
              <div class="option-desc">按物料分组的装箱明细</div>
            </div>
          </div>

          <!-- 箱件清单 -->
          <div
            class="option-card"
            :class="{ active: selectedType === 'container' }"
            @click="selectedType = 'container'"
          >
            <el-icon class="option-icon"><Box /></el-icon>
            <div class="option-text">
              <div class="option-title">箱件清单</div>
              <div class="option-desc">按箱件分组的统计信息</div>
            </div>
          </div>
        </div>

        <!-- 两者都导出 - 独立按钮 -->
        <div
          class="option-card both-option"
          :class="{ active: selectedType === 'both' }"
          @click="selectedType = 'both'"
        >
          <span class="both-title">两者都导出</span>
          <span class="both-desc">同时导出装箱清单和箱件清单</span>
        </div>
      </div>

      <!-- 导出进度 -->
      <div v-if="exportProgress.show" class="export-progress">
        <el-progress
          :percentage="exportProgress.percentage"
          :status="exportProgress.status"
          :stroke-width="8"
        />
        <p class="progress-text">{{ exportProgress.text }}</p>
      </div>
    </div>

    <template #footer>
      <div class="dialog-footer">
        <el-button @click="handleClose">取消</el-button>
        <el-button
          type="primary"
          :loading="exporting"
          :disabled="!selectedType || exporting"
          @click="handleExport"
        >
          {{ exporting ? '导出中...' : '开始导出' }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Document, Box, FolderOpened } from '@element-plus/icons-vue'
import { packingPlanApi } from '@/services/packing-plans'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  plan: {
    type: Object,
    default: null
  },
  projectName: {
    type: String,
    default: '未知项目'
  }
})

const emit = defineEmits(['update:modelValue', 'success'])

// Reactive state
const selectedType = ref('both') // 默认选择两者都导出
const exporting = ref(false)
const exportProgress = ref({
  show: false,
  percentage: 0,
  status: '',
  text: ''
})

const visible = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value)
})

// Methods
const getStatusClass = (status) => {
  const statusMap = {
    'draft': 'status-draft',
    'published': 'status-published',
    'archived': 'status-archived'
  }
  return statusMap[status] || 'status-unknown'
}

const getStatusText = (status) => {
  const statusTextMap = {
    'draft': '草稿',
    'published': '已发布',
    'archived': '已归档'
  }
  return statusTextMap[status] || '未知状态'
}

const getFileName = (type) => {
  if (!props.plan) return ''
  
  const projectName = props.projectName || '未知项目'
  const planName = props.plan.plan_name || '未命名方案'
  const version = `v${props.plan.version || 1}`
  const listType = type === 'packing' ? '装箱清单' : '箱件清单'
  
  // 清理文件名中的非法字符
  const cleanName = (name) => name.replace(/[<>:"/\\|?*]/g, '_')
  
  return `${cleanName(projectName)}_${cleanName(planName)}_${version}_${listType}.xlsx`
}

const resetDialog = () => {
  selectedType.value = 'both'
  exporting.value = false
  exportProgress.value = {
    show: false,
    percentage: 0,
    status: '',
    text: ''
  }
}

const handleClose = () => {
  visible.value = false
  resetDialog()
}

const handleExport = async () => {
  if (!props.plan) {
    ElMessage.error('方案信息不存在')
    return
  }
  
  // 检查方案是否已发布
  if (props.plan.status !== 'published') {
    ElMessage.warning('只能导出已发布的装箱方案')
    return
  }
  
  exporting.value = true
  exportProgress.value = {
    show: true,
    percentage: 0,
    status: '',
    text: '正在准备导出...'
  }
  
  try {
    if (selectedType.value === 'both') {
      // 导出两者
      exportProgress.value.text = '正在生成装箱清单和箱件清单...'
      
      const [packingResponse, containerResponse] = await Promise.all([
        packingPlanApi.exportPackingList(props.plan.id),
        packingPlanApi.exportContainerList(props.plan.id)
      ])
      
      exportProgress.value.percentage = 70
      exportProgress.value.text = '正在下载文件...'
      
      // 下载装箱清单
      const packingBlob = new Blob([packingResponse.data], { 
        type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' 
      })
      const packingUrl = window.URL.createObjectURL(packingBlob)
      const packingLink = document.createElement('a')
      packingLink.href = packingUrl
      packingLink.download = getFileName('packing')
      document.body.appendChild(packingLink)
      packingLink.click()
      document.body.removeChild(packingLink)
      window.URL.revokeObjectURL(packingUrl)
      
      // 延迟一下再下载箱件清单
      setTimeout(() => {
        const containerBlob = new Blob([containerResponse.data], { 
          type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' 
        })
        const containerUrl = window.URL.createObjectURL(containerBlob)
        const containerLink = document.createElement('a')
        containerLink.href = containerUrl
        containerLink.download = getFileName('container')
        document.body.appendChild(containerLink)
        containerLink.click()
        document.body.removeChild(containerLink)
        window.URL.revokeObjectURL(containerUrl)
      }, 1000)
      
      exportProgress.value.percentage = 100
      exportProgress.value.status = 'success'
      exportProgress.value.text = '导出完成！'
      
      ElMessage.success('装箱清单和箱件清单导出成功')
      
    } else {
      // 导出单个类型
      exportProgress.value.text = `正在生成${selectedType.value === 'packing' ? '装箱清单' : '箱件清单'}...`
      
      let response
      if (selectedType.value === 'packing') {
        response = await packingPlanApi.exportPackingList(props.plan.id)
      } else {
        response = await packingPlanApi.exportContainerList(props.plan.id)
      }
      
      exportProgress.value.percentage = 70
      exportProgress.value.text = '正在下载文件...'
      
      const blob = new Blob([response.data], { 
        type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' 
      })
      const url = window.URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = getFileName(selectedType.value)
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      window.URL.revokeObjectURL(url)
      
      exportProgress.value.percentage = 100
      exportProgress.value.status = 'success'
      exportProgress.value.text = '导出完成！'
      
      ElMessage.success(`${selectedType.value === 'packing' ? '装箱清单' : '箱件清单'}导出成功`)
    }
    
    // 延迟关闭对话框
    setTimeout(() => {
      emit('success')
      handleClose()
    }, 2000)
    
  } catch (error) {
    console.error('导出失败:', error)
    
    exportProgress.value.percentage = 100
    exportProgress.value.status = 'exception'
    exportProgress.value.text = '导出失败'
    
    let errorMessage = '导出失败'
    if (error.response?.status === 404) {
      errorMessage = '方案数据不存在或已被删除'
    } else if (error.response?.status === 400) {
      errorMessage = '方案数据不完整，无法导出'
    } else if (error.response?.status === 500) {
      errorMessage = '服务器内部错误，请稍后重试'
    } else {
      errorMessage = error.response?.data?.detail || error.message || '未知错误'
    }
    
    ElMessage.error(errorMessage)
    
  } finally {
    exporting.value = false
  }
}

// Watch for dialog visibility changes
watch(() => props.modelValue, (newValue) => {
  if (!newValue) {
    resetDialog()
  } else {
    // 重置为默认选择
    selectedType.value = 'both'
  }
})
</script>

<style scoped>
/* 对话框整体样式 */
.export-dialog :deep(.el-dialog__body) {
  padding: 16px 20px;
}

.export-content {
  padding: 0;
}

/* 方案信息区域 - 紧凑布局 */
.plan-info {
  margin-bottom: 20px;
  padding: 14px 16px;
  background: #f8f9fa;
  border-radius: 8px;
}

.plan-info h4 {
  margin: 0 0 12px 0;
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}

.info-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px 20px;
}

.info-item {
  display: flex;
  align-items: center;
}

.label {
  flex-shrink: 0;
  color: #909399;
  font-size: 13px;
}

.value {
  color: #303133;
  font-size: 13px;
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.status-published {
  color: #67c23a;
}

.status-draft {
  color: #e6a23c;
}

.status-archived {
  color: #909399;
}

/* 导出选项区域 */
.export-options {
  margin-bottom: 16px;
}

.export-options h4 {
  margin: 0 0 12px 0;
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}

/* 两列选项卡 */
.option-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  margin-bottom: 12px;
}

.option-card {
  display: flex;
  align-items: center;
  padding: 16px;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  background: #fff;
}

.option-card:hover {
  border-color: #c0c4cc;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.option-card.active {
  border-color: #409eff;
  background: #ecf5ff;
}

.option-icon {
  font-size: 28px;
  color: #409eff;
  margin-right: 12px;
  flex-shrink: 0;
}

.option-text {
  flex: 1;
  min-width: 0;
}

.option-title {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.option-desc {
  font-size: 12px;
  color: #909399;
  line-height: 1.4;
}

/* 两者都导出按钮 - 全宽样式 */
.both-option {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 14px 20px;
  background: linear-gradient(135deg, #409eff 0%, #53a8ff 100%);
  border: none;
  color: #fff;
}

.both-option:hover {
  background: linear-gradient(135deg, #337ecc 0%, #409eff 100%);
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.3);
}

.both-option.active {
  background: linear-gradient(135deg, #337ecc 0%, #409eff 100%);
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.4);
}

.both-title {
  font-size: 15px;
  font-weight: 600;
  color: #fff;
}

.both-desc {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.85);
  margin-top: 2px;
}

/* 导出进度 */
.export-progress {
  margin-top: 16px;
  padding: 12px 0;
}

.progress-text {
  text-align: center;
  margin-top: 8px;
  font-size: 13px;
  color: #606266;
}

/* 对话框底部按钮 */
.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}
</style>
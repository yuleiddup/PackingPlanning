<template>
  <el-dialog
    v-model="dialogVisible"
    title="导入物料"
    width="500px"
    @close="handleClose"
  >
    <div class="import-content">
      <!-- 导入说明按钮 -->
      <div class="help-button-area">
        <el-button
          type="info"
          text
          @click="showInstructions = true"
        >
          <el-icon><QuestionFilled /></el-icon>
          导入说明
        </el-button>
      </div>

      <!-- 导入说明弹窗 -->
      <el-dialog
        v-model="showInstructions"
        title="导入说明"
        width="550px"
        :append-to-body="true"
      >
        <div class="instructions-content">
          <el-alert
            type="info"
            :closable="false"
            show-icon
          >
            <template #default>
              <p><strong>1. 下载模板并填写数据</strong></p>
              <p style="margin-left: 16px;">请先下载导入模板，按照模板格式填写数据</p>

              <p style="margin-top: 12px;"><strong>2. 文件格式要求</strong></p>
              <p style="margin-left: 16px;">支持 .xlsx 和 .xls 格式文件</p>

              <p style="margin-top: 12px;"><strong>3. 必填字段</strong></p>
              <p style="margin-left: 16px;">物料号为必填字段，不能重复</p>

              <p style="margin-top: 12px;"><strong>4. 项目关联方式</strong></p>
              <p style="margin-left: 16px;">方式一：在下方下拉框选择项目（优先级最高）</p>
              <p style="margin-left: 16px;">方式二：在Excel中填写"制造令"和"项目名称"列，系统将自动创建或关联项目</p>
              <p style="margin-left: 16px;">如果两者都未指定，物料将不关联任何项目</p>
            </template>
          </el-alert>
        </div>
        <template #footer>
          <el-button type="primary" @click="showInstructions = false">知道了</el-button>
        </template>
      </el-dialog>

      <!-- 项目选择器 -->
      <div class="project-selector">
        <el-form-item label="关联项目（可选）">
          <el-select
            v-model="selectedProjectId"
            placeholder="请选择项目（选择后将覆盖Excel中的制造令）"
            clearable
            filterable
            style="width: 100%"
          >
            <el-option
              v-for="project in filteredProjects"
              :key="project.id"
              :label="project.displayCode"
              :value="project.id"
            />
          </el-select>
          <div class="help-text">
            选择项目后，本次导入的所有物料都会自动关联到该项目，并覆盖Excel中的"制造令"信息
          </div>
        </el-form-item>
      </div>

      <div class="upload-area">
        <el-upload
          ref="uploadRef"
          :auto-upload="false"
          :show-file-list="true"
          :limit="1"
          accept=".xlsx,.xls"
          @change="handleFileChange"
          @exceed="handleExceed"
        >
          <el-button type="primary" icon="Upload">选择文件</el-button>
          <template #tip>
            <div class="el-upload__tip">
              只能上传 xlsx/xls 文件，且不超过 10MB
            </div>
          </template>
        </el-upload>
      </div>
      
      <!-- 导入结果 -->
      <div v-if="importResult" class="import-result">
        <el-alert
          :title="`导入完成：成功 ${importResult.success} 条，失败 ${importResult.failed} 条`"
          :type="importResult.failed > 0 ? 'warning' : 'success'"
          :closable="false"
          show-icon
        />
        
        <div v-if="importResult.errors && importResult.errors.length > 0" class="error-list">
          <h4>错误详情：</h4>
          <ul>
            <li v-for="(error, index) in importResult.errors" :key="index">
              {{ error }}
            </li>
          </ul>
        </div>
      </div>
    </div>
    
    <template #footer>
      <div class="form-actions">
        <el-button @click="handleClose">取消</el-button>
        <el-button 
          type="primary" 
          :loading="loading" 
          :disabled="!selectedFile"
          @click="handleImport"
        >
          {{ loading ? '导入中...' : '开始导入' }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { QuestionFilled } from '@element-plus/icons-vue'
import { materialApi } from '@/services/materials'
import { uploadApi } from '@/services/upload'
import { projectApi } from '@/services/projects'
import { formatProjectCodeForDisplay } from '@/utils/projectUtils'

const props = defineProps({
  visible: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:visible', 'success'])

const uploadRef = ref()
const loading = ref(false)
const selectedFile = ref(null)
const importResult = ref(null)
const projects = ref([])
const selectedProjectId = ref(null)
const showInstructions = ref(false) // 控制导入说明的显示

const dialogVisible = computed({
  get: () => props.visible,
  set: (value) => emit('update:visible', value)
})

// 处理项目列表，格式化为 "项目名称-项目编码"
const filteredProjects = computed(() => {
  return projects.value.map(project => {
    const formattedCode = formatProjectCodeForDisplay(project.project_code)
    return {
      ...project,
      displayCode: `${project.project_name}-${formattedCode}`
    }
  })
})

// 加载项目列表
const loadProjects = async () => {
  try {
    const response = await projectApi.getProjects()
    projects.value = response.data.items || []
  } catch (error) {
    console.error('加载项目列表失败:', error)
    ElMessage.error('加载项目列表失败')
  }
}

// 监听对话框打开，加载项目列表
watch(() => props.visible, (newVal) => {
  if (newVal) {
    loadProjects()
  }
})

const handleFileChange = (file) => {
  selectedFile.value = file.raw
  importResult.value = null
}

const handleExceed = () => {
  ElMessage.warning('只能选择一个文件')
}

const handleImport = async () => {
  if (!selectedFile.value) {
    ElMessage.warning('请先选择文件')
    return
  }
  
  // 验证文件大小
  if (selectedFile.value.size > 10 * 1024 * 1024) {
    ElMessage.error('文件大小不能超过 10MB')
    return
  }
  
  try {
    loading.value = true
    
    try {
      // 首先检测项目信息
      console.log('开始检测Excel文件中的项目信息...')
      const detectResponse = await detectProjectsFromExcel(selectedFile.value)
      console.log('项目检测响应:', detectResponse.data)
      
      if (detectResponse.data.success && detectResponse.data.new_projects > 0) {
        // 有新项目需要创建，显示项目创建对话框
        await showProjectCreationDialog(detectResponse.data.detected_projects)
      }
      
    } catch (detectError) {
      console.warn('项目检测失败，但继续执行导入:', detectError)
      // 项目检测失败不应该阻止导入，只是警告用户
      ElMessage.warning('项目检测失败，将直接执行导入。如果Excel中包含新项目，可能需要手动创建。')
    }
    
    // 执行导入
    console.log('开始执行物料导入...')
    if (selectedProjectId.value) {
      console.log('使用指定项目ID:', selectedProjectId.value)
    }
    const response = await materialApi.importMaterials(selectedFile.value, selectedProjectId.value)
    
    importResult.value = response.data
    
    if (response.data.failed === 0) {
      ElMessage.success('导入成功')
      setTimeout(() => {
        emit('success')
      }, 2000)
    } else {
      ElMessage.warning('导入完成，但有部分数据失败')
    }
  } catch (error) {
    console.error('Import failed:', error)
    
    let errorMessage = '导入失败'
    
    // 解析具体的错误信息
    if (error.response) {
      console.error('错误响应:', error.response.data)
      console.error('错误状态:', error.response.status)
      
      if (error.response.status === 500) {
        errorMessage = '服务器内部错误，导入失败'
        
        if (error.response.data?.detail) {
          errorMessage = `导入失败: ${error.response.data.detail}`
        } else if (error.response.data?.message) {
          errorMessage = `导入失败: ${error.response.data.message}`
        }
        
        // 为500错误提供更多提示
        errorMessage += '\n\n常见原因：'
        errorMessage += '\n• Excel文件格式不正确'
        errorMessage += '\n• 文件包含无效的数据'
        errorMessage += '\n• 数据库连接问题'
        errorMessage += '\n• 服务器处理超时'
        errorMessage += '\n\n请检查Excel文件格式和数据的完整性。'
        
      } else if (error.response.status === 400) {
        errorMessage = error.response.data?.detail || error.response.data?.message || '请求参数错误'
      } else if (error.response.status === 413) {
        errorMessage = '文件太大，请选择小于10MB的文件'
      } else {
        errorMessage = `导入失败 (HTTP ${error.response.status}): ${error.response.data?.detail || error.response.statusText || '未知错误'}`
      }
    } else if (error.request) {
      errorMessage = '网络请求失败，请检查网络连接'
    } else {
      errorMessage = error.message || '导入失败'
    }
    
    // 显示错误消息
    ElMessage.error({
      message: errorMessage,
      duration: 0,
      showClose: true
    })
    
    // 详细错误信息用alert显示（方便复制）
    setTimeout(() => {
      alert(`物料导入失败详细信息：\n\n${errorMessage}\n\n如果问题持续存在，请联系技术支持并提供此错误信息。`)
    }, 500)
    
  } finally {
    loading.value = false
  }
}

// 检测Excel文件中的项目信息
const detectProjectsFromExcel = async (file) => {
  const formData = new FormData()
  formData.append('file', file)
  return await uploadApi.detectProjects(formData)
}

// 显示项目创建对话框
const showProjectCreationDialog = async (detectedProjects) => {
  const newProjects = detectedProjects.filter(p => !p.existing)
  
  if (newProjects.length === 0) return
  
  const projectsHtml = newProjects.map(project => `
    <div style="margin: 10px 0; padding: 10px; border: 1px solid #e4e7ed; border-radius: 4px;">
      <p><strong>制造令:</strong> ${project.project_code}</p>
      <p><strong>项目名称:</strong> ${project.project_name}</p>
      <p><strong>工厂:</strong> ${project.factory}</p>
      <p><strong>物料数量:</strong> ${project.material_count}</p>
    </div>
  `).join('')
  
  try {
    await ElMessageBox.confirm(
      `检测到 ${newProjects.length} 个新项目需要创建：${projectsHtml}`,
      '项目创建确认',
      {
        confirmButtonText: '确定创建',
        cancelButtonText: '取消',
        type: 'info',
        dangerouslyUseHTMLString: true
      }
    )
    
    // 创建项目
    for (const project of newProjects) {
      await projectApi.createProject({
        project_code: project.project_code,
        project_name: project.project_name,
        factory: project.factory,
        description: `通过Excel导入自动创建 - 制造令: ${project.project_code}`
      })
    }
    
    ElMessage.success(`成功创建 ${newProjects.length} 个项目`)
  } catch (error) {
    if (error === 'cancel') {
      throw new Error('用户取消了项目创建')
    }
    throw error
  }
}

const handleClose = () => {
  dialogVisible.value = false
  selectedFile.value = null
  importResult.value = null
  selectedProjectId.value = null
  showInstructions.value = false
  if (uploadRef.value) {
    uploadRef.value.clearFiles()
  }
}
</script>

<style scoped>
.import-content {
  .help-button-area {
    margin-bottom: 16px;
    text-align: left;
  }

  .instructions-content {
    line-height: 1.6;

    p {
      margin: 6px 0;
    }
  }

  .project-selector {
    margin: 20px 0;
    padding: 16px;
    background-color: #f5f7fa;
    border-radius: 4px;

    .help-text {
      margin-top: 8px;
      font-size: 12px;
      color: #909399;
      line-height: 1.5;
    }
  }

  .upload-area {
    margin: 20px 0;
    text-align: center;
  }
  
  .import-result {
    margin-top: 20px;
    
    .error-list {
      margin-top: 16px;
      padding: 12px;
      background-color: #fef0f0;
      border-radius: 4px;
      
      h4 {
        margin: 0 0 8px 0;
        color: #f56c6c;
        font-size: 14px;
      }
      
      ul {
        margin: 0;
        padding-left: 20px;
        
        li {
          color: #f56c6c;
          font-size: 12px;
          line-height: 1.5;
          margin-bottom: 4px;
        }
      }
    }
  }
}

.form-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}
</style>
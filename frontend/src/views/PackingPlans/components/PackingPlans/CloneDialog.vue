<template>
  <el-dialog
    v-model="dialogVisible"
    title="克隆装箱方案"
    width="600px"
    :close-on-click-modal="false"
    @close="handleClose"
  >
    <div v-loading="loading" :element-loading-text="loadingText">
      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-width="120px"
      >
        <el-form-item label="源方案" prop="sourcePlanName">
          <el-input v-model="sourcePlanInfo" disabled />
        </el-form-item>

        <el-form-item label="新方案名称" prop="new_plan_name">
          <el-input
            v-model="form.new_plan_name"
            placeholder="请输入新方案名称"
            clearable
          />
        </el-form-item>

        <el-form-item label="目标项目" prop="target_project_id">
          <el-select
            v-model="form.target_project_id"
            placeholder="请选择目标项目"
            filterable
            style="width: 100%"
          >
            <el-option
              v-for="project in projects"
              :key="project.id"
              :label="`${project.project_code} - ${project.project_name}`"
              :value="project.id"
            />
          </el-select>
        </el-form-item>

        <el-alert
          title="说明"
          type="info"
          :closable="false"
          style="margin-bottom: 16px"
        >
          <template #default>
            <div>克隆操作将复制以下内容：</div>
            <ul style="margin: 8px 0; padding-left: 20px">
              <li>所有箱件信息</li>
              <li>所有物料分配记录</li>
              <li>如果目标项目中不存在相应物料，将自动创建</li>
            </ul>
            <div>新方案状态将设置为"草稿"</div>
          </template>
        </el-alert>
      </el-form>
    </div>

    <template #footer>
      <span class="dialog-footer">
        <el-button @click="handleClose">取消</el-button>
        <el-button
          type="primary"
          :loading="loading"
          @click="handleConfirm"
        >
          确认克隆
        </el-button>
      </span>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { packingPlanApi } from '@/services/packing-plans'

const props = defineProps({
  visible: {
    type: Boolean,
    default: false
  },
  plan: {
    type: Object,
    default: null
  }
})

const emit = defineEmits(['update:visible', 'success'])

const dialogVisible = computed({
  get: () => props.visible,
  set: (val) => emit('update:visible', val)
})

const formRef = ref(null)
const loading = ref(false)
const loadingText = ref('')
const projects = ref([])

const form = ref({
  new_plan_name: '',
  target_project_id: null
})

const sourcePlanInfo = computed(() => {
  if (!props.plan) return ''
  return `${props.plan.plan_code} - ${props.plan.plan_name || ''}`
})

const rules = {
  new_plan_name: [
    { required: true, message: '请输入新方案名称', trigger: 'blur' },
    { min: 1, max: 200, message: '名称长度在1到200个字符', trigger: 'blur' }
  ],
  target_project_id: [
    { required: true, message: '请选择目标项目', trigger: 'change' }
  ]
}

// Watch for dialog open
watch(() => props.visible, async (newVal) => {
  if (newVal) {
    // Load projects
    await loadProjects()

    // Initialize form with source plan info
    if (props.plan) {
      form.value.new_plan_name = `${props.plan.plan_name} - 副本`
      form.value.target_project_id = props.plan.project_id
    }
  }
})

const loadProjects = async () => {
  try {
    const response = await packingPlanApi.getProjects()
    projects.value = response.data.items || response.data || []
  } catch (error) {
    console.error('Failed to load projects:', error)
    ElMessage.error('加载项目列表失败')
  }
}

const handleConfirm = async () => {
  if (!formRef.value) return

  try {
    await formRef.value.validate()
  } catch (error) {
    return
  }

  loading.value = true
  loadingText.value = '正在克隆方案，这可能需要几分钟...'

  try {
    const response = await packingPlanApi.clonePlan(props.plan.id, {
      new_plan_name: form.value.new_plan_name,
      target_project_id: form.value.target_project_id
    })

    // Close the clone dialog first
    handleClose()

    // Show modal success dialog with statistics
    const cloneData = response.data

    // Format the success message with proper HTML line breaks
    const messageContent = `
      <div style="text-align: left;">
        <p><strong>克隆成功！</strong></p>
        <p>新方案名称: ${cloneData.plan_name}</p>
        <p>目标项目: ${projects.value.find(p => p.id === cloneData.project_id)?.project_name || '未知'}</p>
        <p>版本号: v${cloneData.version || '00'}</p>
        <br>
        <p><strong>克隆统计:</strong></p>
        <p style="margin-left: 20px;">- 箱件数量: ${cloneData.container_count || 0}</p>
        <p style="margin-left: 20px;">- 物料数量: ${cloneData.material_count || 0}</p>
        <p style="margin-left: 20px;">- 分配记录数: ${cloneData.assignment_count || 0}</p>
      </div>
    `

    await ElMessageBox.alert(messageContent, '克隆完成', {
      confirmButtonText: '确定',
      type: 'success',
      dangerouslyUseHTMLString: true
    })

    // After user acknowledges the dialog, emit success and refresh
    emit('success', cloneData)
  } catch (error) {
    console.error('Clone failed:', error)

    let errorMessage = '克隆失败'

    if (error.response?.data?.detail) {
      if (Array.isArray(error.response.data.detail)) {
        // FastAPI validation errors
        const validationErrors = error.response.data.detail.map(err => {
          const field = err.loc ? err.loc.join('.') : '未知字段'
          return `${field}: ${err.msg}`
        }).join('\n')
        errorMessage = `参数验证失败:\n${validationErrors}`
      } else {
        errorMessage = error.response.data.detail
      }
    } else if (error.message) {
      errorMessage = error.message
    }

    ElMessage.error({
      message: errorMessage,
      duration: 5000,
      showClose: true
    })
  } finally {
    loading.value = false
    loadingText.value = ''
  }
}

const handleClose = () => {
  dialogVisible.value = false
  formRef.value?.resetFields()
  form.value = {
    new_plan_name: '',
    target_project_id: null
  }
  loading.value = false
  loadingText.value = ''
}
</script>

<style scoped>
.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}
</style>

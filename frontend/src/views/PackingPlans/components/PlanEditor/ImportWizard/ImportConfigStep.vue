<template>
  <div class="import-config-step">
    <!-- 导入模式选择 -->
    <el-form label-width="120px">
      <el-form-item label="导入模式">
        <el-radio-group v-model="importMode" @change="handleModeChange">
          <el-radio value="create_new">
            <div class="radio-option">
              <div class="option-title">创建新方案</div>
              <div class="option-desc">基于导入数据创建全新的装箱方案</div>
            </div>
          </el-radio>
          <el-radio value="append" :disabled="!canAppend">
            <div class="radio-option">
              <div class="option-title">追加到现有方案</div>
              <div class="option-desc">将数据添加到已有的装箱方案中</div>
            </div>
          </el-radio>
        </el-radio-group>
      </el-form-item>

      <!-- 创建新方案配置 -->
      <template v-if="importMode === 'create_new'">
        <el-divider content-position="left">方案配置</el-divider>

        <el-form-item label="所属项目" required>
          <el-select
            v-model="config.project_id"
            placeholder="请选择项目"
            filterable
            style="width: 100%"
          >
            <el-option
              v-for="project in projects"
              :key="project.id"
              :label="project.project_name"
              :value="project.id"
            >
              <span>{{ project.project_code }} - {{ project.project_name }}</span>
            </el-option>
          </el-select>
        </el-form-item>

        <el-form-item label="方案编号" required>
          <el-input
            v-model="config.plan_code"
            placeholder="请输入方案编号（留空自动生成）"
            clearable
          >
            <template #append>
              <el-button @click="generatePlanCode">
                <el-icon><Refresh /></el-icon>
                自动生成
              </el-button>
            </template>
          </el-input>
        </el-form-item>

        <el-form-item label="方案名称" required>
          <el-input
            v-model="config.plan_name"
            placeholder="请输入方案名称"
            clearable
          />
        </el-form-item>

        <el-form-item label="方案描述">
          <el-input
            v-model="config.description"
            type="textarea"
            :rows="3"
            placeholder="请输入方案描述"
          />
        </el-form-item>

        <el-form-item label="初始版本">
          <el-input
            v-model="config.version"
            placeholder="默认: v00"
            disabled
          />
        </el-form-item>
      </template>

      <!-- 追加到现有方案配置 -->
      <template v-if="importMode === 'append'">
        <el-divider content-position="left">追加配置</el-divider>

        <el-form-item label="目标方案" required>
          <el-select
            v-model="config.target_plan_id"
            placeholder="请选择要追加的方案"
            filterable
            style="width: 100%"
          >
            <el-option
              v-for="plan in packingPlans"
              :key="plan.id"
              :label="plan.plan_name"
              :value="plan.id"
            >
              <div class="plan-option">
                <span class="plan-code">{{ plan.plan_code }}</span>
                <span class="plan-name">{{ plan.plan_name }}</span>
                <el-tag size="small" type="info">{{ plan.version }}</el-tag>
              </div>
            </el-option>
          </el-select>
        </el-form-item>

        <el-form-item label="冲突策略">
          <el-radio-group v-model="config.conflict_strategy">
            <el-radio value="skip">
              <div class="radio-option">
                <div class="option-title">跳过重复</div>
                <div class="option-desc">遇到重复数据时跳过，保留原数据</div>
              </div>
            </el-radio>
            <el-radio value="replace">
              <div class="radio-option">
                <div class="option-title">替换重复</div>
                <div class="option-desc">遇到重复数据时替换为新数据</div>
              </div>
            </el-radio>
            <el-radio value="merge">
              <div class="radio-option">
                <div class="option-title">合并数量</div>
                <div class="option-desc">遇到重复物料时累加数量</div>
              </div>
            </el-radio>
          </el-radio-group>
        </el-form-item>

        <el-form-item label="创建新版本">
          <el-switch
            v-model="config.create_version"
            active-text="是"
            inactive-text="否"
          />
          <div class="form-help">
            开启后将基于当前版本创建新版本进行追加
          </div>
        </el-form-item>
      </template>

      <el-divider content-position="left">导入选项</el-divider>

      <el-form-item label="数据处理">
        <el-checkbox-group v-model="config.options">
          <el-checkbox value="auto_create_materials">
            自动创建不存在的物料
          </el-checkbox>
          <el-checkbox value="auto_create_containers">
            自动创建不存在的容器
          </el-checkbox>
          <el-checkbox value="validate_quantity">
            验证物料数量合理性
          </el-checkbox>
          <el-checkbox value="create_assignments">
            创建物料分配关系
          </el-checkbox>
        </el-checkbox-group>
      </el-form-item>

      <el-form-item label="错误处理">
        <el-radio-group v-model="config.error_handling">
          <el-radio value="stop">遇到错误立即停止</el-radio>
          <el-radio value="skip">跳过错误数据继续导入</el-radio>
          <el-radio value="rollback">导入失败全部回滚</el-radio>
        </el-radio-group>
      </el-form-item>
    </el-form>

    <!-- 导入预览 -->
    <el-divider content-position="left">导入预览</el-divider>

    <el-descriptions :column="2" border class="import-summary">
      <el-descriptions-item label="导入模式">
        <el-tag :type="importMode === 'create_new' ? 'success' : 'primary'">
          {{ importMode === 'create_new' ? '创建新方案' : '追加到现有方案' }}
        </el-tag>
      </el-descriptions-item>
      <el-descriptions-item label="导入类型">
        {{ importTypeLabel }}
      </el-descriptions-item>
      <el-descriptions-item label="数据行数">
        {{ dataCount }} 行
      </el-descriptions-item>
      <el-descriptions-item label="错误处理">
        {{ errorHandlingLabel }}
      </el-descriptions-item>
      <el-descriptions-item v-if="importMode === 'create_new'" label="方案编号">
        {{ config.plan_code || '（自动生成）' }}
      </el-descriptions-item>
      <el-descriptions-item v-if="importMode === 'create_new'" label="方案名称">
        {{ config.plan_name || '（未填写）' }}
      </el-descriptions-item>
      <el-descriptions-item v-if="importMode === 'append'" label="目标方案">
        {{ targetPlanName }}
      </el-descriptions-item>
      <el-descriptions-item v-if="importMode === 'append'" label="冲突策略">
        {{ conflictStrategyLabel }}
      </el-descriptions-item>
    </el-descriptions>

    <!-- 确认提示 -->
    <el-alert
      v-if="!isConfigValid"
      type="warning"
      :closable="false"
      show-icon
      class="config-warning"
    >
      <template #default>
        请完成必填配置项后才能开始导入
      </template>
    </el-alert>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { Refresh } from '@element-plus/icons-vue'
import { getProjects } from '@/services/projects'
import { getPackingPlans } from '@/services/packing-plans'

const props = defineProps({
  importType: {
    type: String,
    required: true
  },
  dataCount: {
    type: Number,
    default: 0
  }
})

const emit = defineEmits(['update:config', 'update:is-valid'])

// 导入模式
const importMode = ref('create_new')

// 配置对象
const config = ref({
  // 创建新方案
  project_id: null,
  plan_code: '',
  plan_name: '',
  description: '',
  version: 'v00',

  // 追加到现有方案
  target_plan_id: null,
  conflict_strategy: 'skip',
  create_version: false,

  // 导入选项
  options: ['auto_create_materials', 'auto_create_containers', 'validate_quantity', 'create_assignments'],
  error_handling: 'rollback'
})

// 项目列表
const projects = ref([])

// 装箱方案列表
const packingPlans = ref([])

// 是否可以追加
const canAppend = computed(() => {
  return ['packing_list', 'materials_only'].includes(props.importType)
})

// 导入类型标签
const importTypeLabel = computed(() => {
  const labels = {
    packing_list: '装箱清单',
    container_list: '箱件清单',
    materials_only: '物料清单',
    full_import: '完整导入'
  }
  return labels[props.importType] || props.importType
})

// 错误处理标签
const errorHandlingLabel = computed(() => {
  const labels = {
    stop: '遇到错误立即停止',
    skip: '跳过错误数据继续',
    rollback: '失败全部回滚'
  }
  return labels[config.value.error_handling]
})

// 冲突策略标签
const conflictStrategyLabel = computed(() => {
  const labels = {
    skip: '跳过重复',
    replace: '替换重复',
    merge: '合并数量'
  }
  return labels[config.value.conflict_strategy]
})

// 目标方案名称
const targetPlanName = computed(() => {
  if (!config.value.target_plan_id) return '（未选择）'
  const plan = packingPlans.value.find(p => p.id === config.value.target_plan_id)
  return plan ? `${plan.plan_code} - ${plan.plan_name}` : '（未找到）'
})

// 配置是否有效
const isConfigValid = computed(() => {
  if (importMode.value === 'create_new') {
    return !!(config.value.project_id && config.value.plan_code && config.value.plan_name)
  } else {
    return !!(config.value.target_plan_id)
  }
})

// 监听配置变化，通知父组件
watch(config, (newConfig) => {
  emit('update:config', {
    ...newConfig,
    import_mode: importMode.value
  })
}, { deep: true })

// 监听配置有效性，通知父组件
watch(isConfigValid, (valid) => {
  emit('update:is-valid', valid)
}, { immediate: true })

// 处理模式切换
const handleModeChange = () => {
  if (importMode.value === 'append' && !canAppend.value) {
    importMode.value = 'create_new'
  }
}

// 生成方案编号
const generatePlanCode = () => {
  const timestamp = Date.now().toString(36).toUpperCase()
  config.value.plan_code = `PLAN-${timestamp}`
}

// 加载项目列表
const loadProjects = async () => {
  try {
    const response = await getProjects()
    projects.value = response.data || []
  } catch (error) {
    console.error('加载项目列表失败:', error)
  }
}

// 加载装箱方案列表
const loadPackingPlans = async () => {
  try {
    const response = await getPackingPlans()
    packingPlans.value = response.data || []
  } catch (error) {
    console.error('加载方案列表失败:', error)
  }
}

onMounted(() => {
  loadProjects()
  loadPackingPlans()
})
</script>

<style scoped>
.import-config-step {
  padding: 20px 0;
}

.radio-option {
  margin-left: 8px;
}

.option-title {
  font-weight: 500;
  color: #303133;
}

.option-desc {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.form-help {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.plan-option {
  display: flex;
  align-items: center;
  gap: 8px;
}

.plan-code {
  font-weight: 500;
  color: #409eff;
}

.plan-name {
  flex: 1;
  color: #606266;
}

.import-summary {
  margin-top: 20px;
}

.config-warning {
  margin-top: 20px;
}
</style>

<template>
  <el-dialog
    v-model="dialogVisible"
    :title="isEdit ? '编辑物料' : '新建物料'"
    width="1000px"
    @close="handleClose"
  >
    <el-form
      ref="formRef"
      :model="form"
      :rules="rules"
      label-width="110px"
    >
      <!-- 第一行：基本编号信息 -->
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="物料号" prop="material_code">
            <el-input v-model="form.material_code" placeholder="请输入物料号" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="组件图号" prop="component_drawing">
            <el-input v-model="form.component_drawing" placeholder="请输入组件图号" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="零件序号" prop="part_sequence">
            <el-input v-model="form.part_sequence" placeholder="请输入零件序号" />
          </el-form-item>
        </el-col>
      </el-row>

      <!-- 第二行：物料描述 -->
      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="物料描述" prop="description">
            <el-input
              v-model="form.description"
              type="textarea"
              :rows="2"
              placeholder="请输入物料描述"
            />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="物料英文描述" prop="english_description">
            <el-input
              v-model="form.english_description"
              type="textarea"
              :rows="2"
              placeholder="请输入物料英文描述"
            />
          </el-form-item>
        </el-col>
      </el-row>

      <!-- 第三行：项目和规格信息 -->
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="所属项目" prop="project_id">
            <el-select v-model="form.project_id" placeholder="请选择项目" style="width: 100%">
              <el-option
                v-for="project in filteredProjects"
                :key="project.id"
                :label="project.displayCode"
                :value="project.id"
              />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="规格" prop="specification">
            <el-input v-model="form.specification" placeholder="请输入规格" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="部套" prop="category">
            <el-input v-model="form.category" placeholder="请输入部套" />
          </el-form-item>
        </el-col>
      </el-row>

      <!-- 第四行：数量和重量信息 -->
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="单位" prop="unit">
            <el-select
              v-model="selectedUnitMapping"
              placeholder="请选择单位"
              style="width: 100%"
              filterable
              @change="handleUnitMappingChange"
            >
              <el-option
                v-for="mapping in unitMappings"
                :key="mapping.id"
                :label="`${mapping.english} - ${mapping.chinese}`"
                :value="mapping.id"
              />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="总数量" prop="total_quantity">
            <el-input
              v-model.number="form.total_quantity"
              type="number"
              min="0"
              placeholder="请输入总数量"
            />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="单重(kg)" prop="weight">
            <el-input
              v-model.number="form.weight"
              type="number"
              min="0"
              step="0.001"
              placeholder="请输入重量"
            />
          </el-form-item>
        </el-col>
      </el-row>

      <!-- 第五行：尺寸和工厂信息 -->
      <el-row :gutter="20">
        <el-col :span="8">
          <el-form-item label="尺寸" prop="dimensions">
            <el-input v-model="form.dimensions" placeholder="如: 100x50x30" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="工厂" prop="factory">
            <el-input v-model="form.factory" placeholder="请输入工厂代码" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="SAP参考" prop="sap_reference">
            <el-input v-model="form.sap_reference" placeholder="请输入SAP参考" />
          </el-form-item>
        </el-col>
      </el-row>

      <!-- 第六行：备注 -->
      <el-form-item label="备注" prop="notes">
        <el-input
          v-model="form.notes"
          type="textarea"
          :rows="2"
          placeholder="请输入物料备注信息"
        />
      </el-form-item>
    </el-form>
    
    <template #footer>
      <div class="form-actions">
        <el-button @click="handleClose">取消</el-button>
        <el-button type="primary" :loading="loading" @click="handleSubmit">
          {{ loading ? '保存中...' : '保存' }}
        </el-button>
      </div>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { materialApi } from '@/services/materials'
import { projectApi } from '@/services/projects'
import { formatProjectCodeForDisplay } from '@/utils/projectUtils'
import api from '@/services/api'

const props = defineProps({
  visible: {
    type: Boolean,
    default: false
  },
  material: {
    type: Object,
    default: null
  }
})

const emit = defineEmits(['update:visible', 'success'])

const formRef = ref()
const loading = ref(false)
const projects = ref([])
const unitMappings = ref([])
const selectedUnitMapping = ref(null)

const dialogVisible = computed({
  get: () => props.visible,
  set: (value) => emit('update:visible', value)
})

const isEdit = computed(() => !!props.material)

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

const form = reactive({
  material_code: '',
  part_drawing: '',
  component_drawing: '',
  part_sequence: '',
  description: '',
  english_description: '',
  project_id: null,
  specification: '',
  unit: '',
  chinese_unit: '',
  category: '',
  weight: null,
  dimensions: '',
  sap_reference: '',
  factory: '',
  total_quantity: null,
  notes: ''
})

const rules = {
  material_code: [
    { required: true, message: '请输入物料号', trigger: 'blur' }
  ],
  description: [
    { required: true, message: '请输入物料描述', trigger: 'blur' }
  ]
}

// 监听物料变化，更新表单
watch(() => props.material, (material) => {
  if (material) {
    // 处理 material_code：如果包含 || 分隔符，只取第一部分（实际的物料号）
    const materialCode = material.material_code || ''
    const cleanMaterialCode = materialCode.includes('||') ? materialCode.split('||')[0] : materialCode

    Object.assign(form, {
      material_code: cleanMaterialCode,
      part_drawing: material.part_drawing || '',
      component_drawing: material.component_drawing || '',
      part_sequence: material.part_sequence || '',
      description: material.description || '',
      english_description: material.english_description || '',
      project_id: material.project_id || null,
      specification: material.specification || '',
      unit: material.unit || '',
      chinese_unit: material.chinese_unit || '',
      category: material.category || '',
      weight: material.weight || null,
      dimensions: material.dimensions || '',
      sap_reference: material.sap_reference || '',
      factory: material.factory || '',
      total_quantity: material.total_quantity || null
    })

    // 根据现有的 unit 和 chinese_unit 找到对应的单位对照
    if (material.unit && material.chinese_unit) {
      const matching = unitMappings.value.find(
        m => m.english === material.unit && m.chinese === material.chinese_unit
      )
      selectedUnitMapping.value = matching ? matching.id : null
    } else {
      selectedUnitMapping.value = null
    }
  } else {
    resetForm()
  }
})

const resetForm = () => {
  Object.assign(form, {
    material_code: '',
    part_drawing: '',
    component_drawing: '',
    part_sequence: '',
    description: '',
    english_description: '',
    project_id: null,
    specification: '',
    unit: '',
    chinese_unit: '',
    category: '',
    weight: null,
    dimensions: '',
    sap_reference: '',
    factory: '',
    total_quantity: null
  })
  selectedUnitMapping.value = null
  if (formRef.value) {
    formRef.value.clearValidate()
  }
}

const handleClose = () => {
  dialogVisible.value = false
  resetForm()
}

const handleSubmit = async () => {
  if (!formRef.value) return
  
  try {
    await formRef.value.validate()
    loading.value = true
    
    // 处理空字符串为null
    const submitData = { ...form }
    Object.keys(submitData).forEach(key => {
      if (submitData[key] === '') {
        submitData[key] = null
      }
    })
    
    if (isEdit.value) {
      await materialApi.updateMaterial(props.material.id, submitData)
      ElMessage.success('更新成功')
    } else {
      await materialApi.createMaterial(submitData)
      ElMessage.success('创建成功')
    }
    
    emit('success')
  } catch (error) {
    console.error('Submit failed:', error)
  } finally {
    loading.value = false
  }
}

// 加载项目列表
const loadProjects = async () => {
  try {
    const response = await projectApi.getProjects()
    projects.value = response.data.items || response.data
  } catch (error) {
    console.error('加载项目失败:', error)
  }
}

// 加载单位对照列表
const loadUnitMappings = async () => {
  try {
    const response = await api.get('/settings', {
      params: { setting_type: 'unit_mapping' }
    })
    console.log('单位对照数据:', response.data)

    // 解析 value 字段中的 JSON 数据
    unitMappings.value = response.data.map(item => {
      try {
        const mapping = JSON.parse(item.value)
        return {
          id: item.id,
          english: mapping.english,
          chinese: mapping.chinese,
          description: item.description
        }
      } catch (e) {
        console.error('解析单位对照数据失败:', e, item)
        return {
          id: item.id,
          english: '',
          chinese: '',
          description: item.description
        }
      }
    })
  } catch (error) {
    console.error('加载单位对照失败:', error)
  }
}

// 处理单位对照选择变化
const handleUnitMappingChange = (mappingId) => {
  const selectedMapping = unitMappings.value.find(m => m.id === mappingId)
  if (selectedMapping) {
    form.unit = selectedMapping.english
    form.chinese_unit = selectedMapping.chinese
  } else {
    form.unit = ''
    form.chinese_unit = ''
  }
}

// 初始化
onMounted(() => {
  loadProjects()
  loadUnitMappings()
})
</script>

<style scoped>
.form-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}
</style>
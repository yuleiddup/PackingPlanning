<template>
  <div class="change-history">
    <!-- 筛选栏 -->
    <el-card class="filter-card" shadow="never">
      <el-form :inline="true" :model="filters" size="default">
        <el-form-item label="类型">
          <el-select
            v-model="filters.entity_type"
            clearable
            placeholder="全部"
            style="width: 140px"
            @change="handleEntityTypeChange"
          >
            <el-option label="物料" value="material" />
            <el-option label="箱件" value="container" />
            <el-option label="分配关系" value="assignment" />
          </el-select>
        </el-form-item>

        <el-form-item label="操作">
          <el-select
            v-model="filters.operation"
            clearable
            placeholder="全部"
            style="width: 140px"
            @change="loadChanges"
          >
            <el-option label="新增" value="created" />
            <el-option label="更新" value="updated" />
            <el-option label="删除" value="deleted" />
            <!-- 只有分配关系才有移动操作 -->
            <el-option
              v-if="!filters.entity_type || filters.entity_type === 'assignment'"
              label="移动"
              value="moved"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="时间范围">
          <el-date-picker
            v-model="dateRange"
            type="datetimerange"
            range-separator="至"
            start-placeholder="开始时间"
            end-placeholder="结束时间"
            value-format="YYYY-MM-DD HH:mm:ss"
            style="width: 360px"
            @change="handleDateRangeChange"
          />
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="loadChanges">
            <el-icon><Search /></el-icon>
            查询
          </el-button>
          <el-button @click="resetFilters">
            <el-icon><Refresh /></el-icon>
            重置
          </el-button>
          <!-- 清空历史按钮（只有管理员可见） -->
          <el-button
            v-if="isAdmin"
            type="danger"
            plain
            @click="handleClearHistory"
          >
            <el-icon><Delete /></el-icon>
            清空历史
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 变更列表 -->
    <el-card class="table-card" shadow="never">
      <el-table
        v-loading="loading"
        :data="changes"
        stripe
        style="width: 100%"
        @row-click="handleRowClick"
      >
        <el-table-column prop="id" label="ID" width="80" />

        <el-table-column label="变更类型" width="140">
          <template #default="{ row }">
            <el-tag :type="getChangeTypeTagType(row.change_type)" size="small">
              {{ getChangeTypeLabel(row.change_type) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="entity_type" label="实体类型" width="120">
          <template #default="{ row }">
            <span>{{ getEntityTypeLabel(row.entity_type) }}</span>
          </template>
        </el-table-column>

        <el-table-column prop="entity_id" label="实体ID" width="100" />

        <el-table-column prop="description" label="变更描述" min-width="300">
          <template #default="{ row }">
            <el-tooltip
              :content="row.description"
              placement="top"
              :show-after="500"
              raw-content
            >
              <div class="description-cell">{{ row.description }}</div>
            </el-tooltip>
          </template>
        </el-table-column>

        <el-table-column label="操作人" width="120">
          <template #default="{ row }">
            <span>{{ row.created_by_name || row.created_by || '-' }}</span>
          </template>
        </el-table-column>

        <el-table-column prop="created_at" label="变更时间" width="180">
          <template #default="{ row }">
            {{ formatDateTime(row.created_at) }}
          </template>
        </el-table-column>

        <el-table-column label="保存状态" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.is_saved" type="success" size="small">已保存</el-tag>
            <el-tag v-else type="warning" size="small">未保存</el-tag>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button
              type="primary"
              link
              size="small"
              @click.stop="viewDetail(row)"
            >
              查看详情
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination-container">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.page_size"
          :page-sizes="[20, 50, 100, 200]"
          :total="pagination.total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="loadChanges"
          @current-change="loadChanges"
        />
      </div>
    </el-card>

    <!-- 变更详情对话框 -->
    <change-detail-dialog
      v-model="detailDialogVisible"
      :change-id="selectedChangeId"
      :change-data="selectedChangeData"
    />
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, watch, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Delete } from '@element-plus/icons-vue'
import draftChangesApi from '@/services/draft-changes'
import ChangeDetailDialog from './ChangeDetailDialog.vue'
import dayjs from 'dayjs'
import { useAuthStore } from '@/store/auth'

// Props
const props = defineProps({
  planId: {
    type: Number,
    required: true
  },
  pendingChanges: {
    type: Object,
    default: () => ({
      containers: { created: [], updated: [], deleted: [] },
      materialAssignments: { created: [], updated: [], deleted: [] }
    })
  },
  containers: {
    type: Array,
    default: () => []
  },
  materials: {
    type: Array,
    default: () => []
  }
})

// Auth store for current user
const authStore = useAuthStore()
const currentUsername = computed(() => authStore.userName || '当前用户')
const isAdmin = computed(() => authStore.userRole === 'admin')

// 数据
const loading = ref(false)
const savedChanges = ref([])  // 已保存的变更（来自数据库）
const unsavedChanges = ref([]) // 未保存的变更（来自 pendingChanges）
const changes = ref([])  // 合并后的所有变更
const dateRange = ref([])
const detailDialogVisible = ref(false)
const selectedChangeId = ref(null)
const selectedChangeData = ref(null)  // 存储选中的变更数据，用于未保存变更

// 筛选条件
const filters = reactive({
  entity_type: null,  // 类型：material, container, assignment
  operation: null,    // 操作：created, updated, deleted, moved
  start_date: null,
  end_date: null,
  is_archived: 0  // 默认只查询未归档的变更
})

// 分页
const pagination = reactive({
  page: 1,
  page_size: 50,
  total: 0
})

// 方法
const loadChanges = async () => {
  try {
    loading.value = true

    // 构建查询参数
    const params = {
      page: pagination.page,
      page_size: pagination.page_size,
      start_date: filters.start_date,
      end_date: filters.end_date,
      is_archived: filters.is_archived
    }

    // 将 entity_type + operation 转换为 change_type（后端API格式）
    if (filters.entity_type && filters.operation) {
      // 两个筛选器都有值，组合成 change_type
      params.change_type = `${filters.entity_type}_${filters.operation}`
    } else if (filters.entity_type) {
      // 只有实体类型，查询该类型的所有操作
      // 后端需要支持 entity_type 参数，或者我们在前端过滤
      params.entity_type = filters.entity_type
    } else if (filters.operation) {
      // 只有操作类型，查询所有实体的该操作
      // 后端需要支持 operation 参数，或者我们在前端过滤
      params.operation = filters.operation
    }

    // 移除空值
    Object.keys(params).forEach(key => {
      if (params[key] === null || params[key] === '' || params[key] === undefined) {
        delete params[key]
      }
    })

    const response = await draftChangesApi.getChanges(props.planId, params)
    savedChanges.value = (response.data.items || []).map(item => ({
      ...item,
      is_saved: true  // 标记为已保存
    }))
    pagination.total = response.data.total || 0

    // 调试日志：显示从后端加载的变更记录
    console.log('[ChangeHistory] 从后端加载了', savedChanges.value.length, '条变更记录')
    if (savedChanges.value.length > 0) {
      console.log('[ChangeHistory] 变更记录详情:', savedChanges.value.map(c => ({
        id: c.id,
        change_type: c.change_type,
        entity_type: c.entity_type,
        entity_id: c.entity_id,
        old_data: c.old_data,
        new_data: c.new_data
      })))
    }

    // 合并已保存和未保存的变更
    mergeChanges()
  } catch (error) {
    console.error('Failed to load changes:', error)
    ElMessage.error('加载变更历史失败: ' + (error.response?.data?.detail || error.message))
  } finally {
    loading.value = false
  }
}

/**
 * 将 pendingChanges 转换为变更记录格式
 * 智能识别物料移动：当同一物料被删除后又创建到另一个箱件时，识别为移动操作
 */
const convertPendingChangesToRecords = () => {
  const records = []

  // 转换容器变更
  // 容器创建
  props.pendingChanges.containers.created.forEach(container => {
    records.push({
      id: null, // 稍后统一分配ID
      change_type: 'container_created',
      entity_type: 'container',
      entity_id: container.id,
      description: `新增箱件: ${container.container_code || '未命名'}`,
      created_by_name: currentUsername.value,
      created_at: container.created_at || new Date().toISOString(), // 使用对象自身时间或当前时间
      is_saved: false,
      // 保存完整的变更数据，用于详情展示
      new_data: container
    })
  })

  // 容器更新 - 合并同一箱件的多次修改
  // 使用Map按container.id分组，相同箱件的多次修改会被合并
  const containerUpdatesMap = new Map()

  props.pendingChanges.containers.updated.forEach(container => {
    const containerId = container.id

    // 过滤掉系统更新（自动排序），不在变更历史UI中显示
    // 但后台仍会保存这些更新用于数据持久化
    if (container.is_system_update) {
      console.log(`跳过系统更新: 箱件 ${container.container_code || container.id}`)
      return  // 跳过系统更新
    }

    if (!containerUpdatesMap.has(containerId)) {
      // 第一次遇到此箱件，直接保存
      containerUpdatesMap.set(containerId, container)
    } else {
      // 已存在此箱件的修改记录，需要合并
      const existing = containerUpdatesMap.get(containerId)

      // 如果existing没有old_data但新的container有，使用新的container的old_data
      if (!existing.old_data && container.old_data) {
        existing.old_data = container.old_data
      }

      // 合并新数据（后面的修改会覆盖前面的）
      Object.assign(existing, container)

      // 保留最新的时间戳
      if (container.timestamp && (!existing.timestamp || container.timestamp > existing.timestamp)) {
        existing.timestamp = container.timestamp
      }
    }
  })

  // 处理合并后的容器更新记录
  containerUpdatesMap.forEach(container => {
    // 生成详细的变更描述
    let description = `修改箱件 ${container.container_code || container.id}`
    const changes = []

    if (container.old_data) {
      // 对比新旧数据，找出变更的字段
      if (container.old_data.container_code !== container.container_code) {
        changes.push(`编号: ${container.old_data.container_code} → ${container.container_code}`)
      }
      if (container.old_data.container_name !== container.container_name) {
        changes.push(`名称: ${container.old_data.container_name || '无'} → ${container.container_name || '无'}`)
      }
      // 移除序号显示
      // if (container.old_data.sequence_number !== container.sequence_number) {
      //   changes.push(`序号: ${container.old_data.sequence_number} → ${container.sequence_number}`)
      // }
      if (container.old_data.packaging_method !== container.packaging_method) {
        changes.push(`装箱方式: ${container.old_data.packaging_method || '无'} → ${container.packaging_method || '无'}`)
      }
      if (container.old_data.packaging_supplier !== container.packaging_supplier) {
        changes.push(`供方: ${container.old_data.packaging_supplier || '无'} → ${container.packaging_supplier || '无'}`)
      }
      if (container.old_data.packing_drawing !== container.packing_drawing) {
        changes.push(`装箱图号: ${container.old_data.packing_drawing || '无'} → ${container.packing_drawing || '无'}`)
      }
      // 尺寸单位变更检测
      const oldDimensionUnit = container.old_data.dimension_unit || 'mm'
      const newDimensionUnit = container.dimension_unit || 'mm'
      const dimensionUnitChanged = oldDimensionUnit !== newDimensionUnit

      if (container.old_data.length !== container.length || dimensionUnitChanged) {
        const oldValue = `${container.old_data.length || 0}${oldDimensionUnit}`
        const newValue = `${container.length || 0}${newDimensionUnit}`
        changes.push(`长: ${oldValue} → ${newValue}`)
      }
      if (container.old_data.width !== container.width || dimensionUnitChanged) {
        const oldValue = `${container.old_data.width || 0}${oldDimensionUnit}`
        const newValue = `${container.width || 0}${newDimensionUnit}`
        changes.push(`宽: ${oldValue} → ${newValue}`)
      }
      if (container.old_data.height !== container.height || dimensionUnitChanged) {
        const oldValue = `${container.old_data.height || 0}${oldDimensionUnit}`
        const newValue = `${container.height || 0}${newDimensionUnit}`
        changes.push(`高: ${oldValue} → ${newValue}`)
      }

      // 重量单位变更检测
      const oldWeightUnit = container.old_data.weight_unit || 'kg'
      const newWeightUnit = container.weight_unit || 'kg'
      const weightUnitChanged = oldWeightUnit !== newWeightUnit

      if (container.old_data.net_weight !== container.net_weight || weightUnitChanged) {
        const oldValue = `${container.old_data.net_weight || 0}${oldWeightUnit}`
        const newValue = `${container.net_weight || 0}${newWeightUnit}`
        changes.push(`净重: ${oldValue} → ${newValue}`)
      }
      if (container.old_data.gross_weight !== container.gross_weight || weightUnitChanged) {
        const oldValue = `${container.old_data.gross_weight || 0}${oldWeightUnit}`
        const newValue = `${container.gross_weight || 0}${newWeightUnit}`
        changes.push(`毛重: ${oldValue} → ${newValue}`)
      }
      if (container.old_data.notes !== container.notes) {
        changes.push(`备注: ${container.old_data.notes || '无'} → ${container.notes || '无'}`)
      }

      // 如果有具体变更，添加到描述中，使用换行分隔
      if (changes.length > 0) {
        description += '\n' + changes.join('\n')
      }
    }

    records.push({
      id: null,
      change_type: 'container_updated',
      entity_type: 'container',
      entity_id: container.id,
      description: description,
      created_by_name: currentUsername.value,
      created_at: container.timestamp || container.updated_at || new Date().toISOString(),
      is_saved: false,
      old_data: container.old_data,
      new_data: container
    })
  })

  // 容器删除
  props.pendingChanges.containers.deleted.forEach(container => {
    records.push({
      id: null,
      change_type: 'container_deleted',
      entity_type: 'container',
      entity_id: container.id,
      description: `删除箱件: ${container.container_code || container.id}`,
      created_by_name: currentUsername.value,
      created_at: container.timestamp || new Date().toISOString(), // 使用操作发生时的时间戳
      is_saved: false,
      old_data: container
    })
  })

  // 转换物料分配变更 - 智能识别移动操作
  // 第一步：识别物料移动（删除+创建同一物料 = 移动）
  const deletedMap = new Map() // material_id -> [deleted assignments]
  const createdMap = new Map() // material_id -> [created assignments]
  const processedDeletes = new Set() // 已处理的删除记录ID
  const processedCreates = new Set() // 已处理的创建记录ID

  // 构建删除映射 - 使用数组支持一对多关系
  props.pendingChanges.materialAssignments.deleted.forEach(assignment => {
    if (assignment.material_id) {
      if (!deletedMap.has(assignment.material_id)) {
        deletedMap.set(assignment.material_id, [])
      }
      deletedMap.get(assignment.material_id).push(assignment)
    }
  })

  // 构建创建映射 - 使用数组支持一对多关系
  props.pendingChanges.materialAssignments.created.forEach(assignment => {
    if (assignment.material_id) {
      if (!createdMap.has(assignment.material_id)) {
        createdMap.set(assignment.material_id, [])
      }
      createdMap.get(assignment.material_id).push(assignment)
    }
  })

  // 识别移动操作（同时存在删除和创建的物料）
  // 重要：只有数量完全匹配时才识别为移动，否则是删除+创建
  deletedMap.forEach((deletedAssignments, materialId) => {
    const createdAssignments = createdMap.get(materialId)

    if (!createdAssignments || createdAssignments.length === 0) {
      // 没有对应的创建，所有删除都是纯删除
      return
    }

    // 对每个删除记录，尝试找到数量完全匹配的创建记录
    deletedAssignments.forEach(deletedAssignment => {
      const assignmentId = deletedAssignment.assignment_id || deletedAssignment.id

      if (processedDeletes.has(assignmentId)) {
        return // 已经处理过了
      }

      // 查找数量匹配的创建记录
      const matchingCreateIndex = createdAssignments.findIndex(
        created => !processedCreates.has(created.id) &&
                  created.packed_quantity === deletedAssignment.packed_quantity
      )

      if (matchingCreateIndex >= 0) {
        // 找到完全匹配的，生成移动操作
        const createdAssignment = createdAssignments[matchingCreateIndex]

        // 找到移动操作
        const material = props.materials.find(m => m.id === materialId)
        const fromContainer = props.containers.find(c => c.id === deletedAssignment.container_id)
        const toContainer = props.containers.find(c => c.id === createdAssignment.container_id)

        // 优先使用已保存的code，然后是查找到的，最后是ID
        const materialCode = deletedAssignment.material_code || createdAssignment.material_code || material?.material_code || materialId
        const fromContainerCode = deletedAssignment.container_code || fromContainer?.container_code || deletedAssignment.container_id
        const toContainerCode = createdAssignment.container_code || toContainer?.container_code || createdAssignment.container_id

        records.push({
          id: null,
          change_type: 'assignment_moved',
          entity_type: 'assignment',
          entity_id: materialId, // 使用material_id作为实体ID
          description: `物料 ${materialCode} 从箱件 ${fromContainerCode} 移动到箱件 ${toContainerCode}，数量: ${createdAssignment.packed_quantity || 0}`,
          created_by_name: currentUsername.value,
          created_at: createdAssignment.timestamp || deletedAssignment.timestamp || new Date().toISOString(), // 使用操作时间戳
          is_saved: false,
          // 保存old_data和new_data用于详情展示
          old_data: {
            material_code: materialCode,
            container_code: fromContainerCode,
            container_id: deletedAssignment.container_id,
            packed_quantity: deletedAssignment.packed_quantity
          },
          new_data: {
            material_code: materialCode,
            container_code: toContainerCode,
            container_id: createdAssignment.container_id,
            packed_quantity: createdAssignment.packed_quantity
          }
        })

        // 标记为已处理
        processedDeletes.add(assignmentId)
        processedCreates.add(createdAssignment.id)

        console.log(`[ChangeHistory] 完全匹配移动: material_id=${materialId}, 数量=${createdAssignment.packed_quantity}`)
        console.log(`  从容器 ${fromContainer?.container_code} -> ${toContainer?.container_code}`)
      }
      // 如果没有匹配的创建记录，这个删除会在后面的"纯删除"部分处理
    })
  })

  // 处理纯删除操作（未被识别为移动的删除）
  props.pendingChanges.materialAssignments.deleted.forEach(assignment => {
    const assignmentId = assignment.assignment_id || assignment.id
    if (!processedDeletes.has(assignmentId)) {
      const material = props.materials.find(m => m.id === assignment.material_id)
      const container = props.containers.find(c => c.id === assignment.container_id)
      // 优先使用已保存在assignment中的material_code，然后是查找到的material，最后才是ID
      const materialCode = assignment.material_code || material?.material_code || assignment.material_id
      // 优先使用 assignment.container_code（从删除时保存的），然后是查找到的 container，最后才是 ID
      const containerCode = assignment.container_code || container?.container_code || assignment.container_id

      records.push({
        id: null,
        change_type: 'assignment_deleted',
        entity_type: 'assignment',
        entity_id: assignment.material_id || assignmentId, // 优先使用material_id
        description: `删除物料 ${materialCode} 在箱件 ${containerCode} 的分配，数量: ${assignment.packed_quantity || 0}`,
        created_by_name: currentUsername.value,
        created_at: assignment.timestamp || new Date().toISOString(), // 使用操作时间戳
        is_saved: false,
        old_data: {
          material_code: materialCode,
          container_code: containerCode,
          container_id: assignment.container_id,
          packed_quantity: assignment.packed_quantity
        }
      })
    }
  })

  // 处理纯创建操作（未被识别为移动的创建）
  props.pendingChanges.materialAssignments.created.forEach(assignment => {
    if (!processedCreates.has(assignment.id)) {
      const material = props.materials.find(m => m.id === assignment.material_id)
      const container = props.containers.find(c => c.id === assignment.container_id)

      records.push({
        id: null,
        change_type: 'assignment_created',
        entity_type: 'assignment',
        entity_id: assignment.material_id || assignment.id, // 优先使用material_id
        description: `将物料 ${material?.material_code || assignment.material_id} 分配到箱件 ${container?.container_code || assignment.container_id}，数量: ${assignment.packed_quantity || 0}`,
        created_by_name: currentUsername.value,
        created_at: assignment.timestamp || new Date().toISOString(), // 使用操作时间戳
        is_saved: false,
        new_data: {
          material_code: material?.material_code,
          container_code: container?.container_code,
          container_id: assignment.container_id,
          packed_quantity: assignment.packed_quantity
        }
      })
    }
  })

  // 分配更新
  props.pendingChanges.materialAssignments.updated.forEach(assignment => {
    const material = props.materials.find(m => m.id === assignment.material_id)
    const container = props.containers.find(c => c.id === assignment.container_id)

    // 构建描述 - 包含数量变更详情
    let description = `修改物料 ${material?.material_code || assignment.material_id} 在箱件 ${container?.container_code || assignment.container_id} 的分配`

    // 如果有 old_data，显示数量变更
    if (assignment.old_data && assignment.old_data.packed_quantity !== undefined) {
      const oldQty = assignment.old_data.packed_quantity
      const newQty = assignment.packed_quantity
      if (oldQty !== newQty) {
        description += `，数量: ${oldQty} -> ${newQty}`
      }
    } else {
      // 没有 old_data，只显示当前数量
      description += `，数量: ${assignment.packed_quantity || 0}`
    }

    records.push({
      id: null,
      change_type: 'assignment_updated',
      entity_type: 'assignment',
      entity_id: assignment.material_id || assignment.assignment_id || assignment.id, // 优先使用material_id
      description: description,
      created_by_name: currentUsername.value,
      created_at: assignment.timestamp || new Date().toISOString(), // 使用操作时间戳
      is_saved: false,
      old_data: assignment.old_data || {
        material_code: material?.material_code,
        container_code: container?.container_code,
        container_id: assignment.container_id,
        packed_quantity: assignment.old_data?.packed_quantity
      },
      new_data: {
        material_code: material?.material_code,
        container_code: container?.container_code,
        container_id: assignment.container_id,
        packed_quantity: assignment.packed_quantity
      }
    })
  })

  // 先按时间戳排序（从旧到新），然后反转为从新到旧，最后分配ID
  // 最新的操作得到最大的ID号
  records.sort((a, b) => {
    const timeA = new Date(a.created_at).getTime()
    const timeB = new Date(b.created_at).getTime()
    return timeA - timeB  // 从旧到新排序
  })

  const reversedRecords = records.reverse()  // 反转为从新到旧
  const totalCount = reversedRecords.length
  reversedRecords.forEach((record, index) => {
    record.id = `NEW_${totalCount - index}` // 最新的得到最大的ID号
  })

  unsavedChanges.value = reversedRecords
}

/**
 * 智能过滤和合并变更记录（以物料为单位）
 *
 * 业务逻辑：
 * 1. 未分配 -> 多次操作 -> 未分配 = 抵消，不显示
 * 2. A(20)+B(80) -> 多次操作 -> A(20)+B(80) = 抵消，不显示
 * 3. 未分配 -> C(40)+D(60) = 显示1条"新增分配"
 * 4. A(20)+B(80) -> 未分配 = 显示1条"删除分配"
 * 5. A(20)+B(80) -> C(40)+D(60) = 显示1条"重新分配"
 *
 * 关键：中间状态要内部抵消！
 * 例如：A -> B -> C，B 同时出现在删除和创建中，应该抵消，净变化是 A -> C
 *
 * @param {Array} changes - 变更记录数组
 * @returns {Array} 过滤和合并后的变更记录数组
 */
const filterCancelledChanges = (changes) => {
  // 只处理分配关系的变更（assignment）
  const assignmentChanges = changes.filter(c => c.entity_type === 'assignment')
  const otherChanges = changes.filter(c => c.entity_type !== 'assignment')

  // 按 entity_id（material_id）分组
  const grouped = new Map()
  assignmentChanges.forEach(change => {
    const materialId = change.entity_id
    if (!grouped.has(materialId)) {
      grouped.set(materialId, [])
    }
    grouped.get(materialId).push(change)
  })

  // 存储最终要保留的分配变更记录
  const mergedAssignmentChanges = []

  // 对每个物料，分析净变更
  grouped.forEach((materialChanges, materialId) => {
    // 按时间排序（从旧到新）
    materialChanges.sort((a, b) => {
      const timeA = new Date(a.created_at).getTime()
      const timeB = new Date(b.created_at).getTime()
      return timeA - timeB
    })

    // 收集所有删除操作
    const deletedList = []
    // 收集所有创建操作
    const createdList = []
    // 收集所有更新操作（保留）
    const updatedChanges = []

    let materialCode = null
    let latestChange = null

    materialChanges.forEach(change => {
      const operation = change.change_type ? change.change_type.split('_').pop() : null
      latestChange = change

      if (operation === 'created') {
        materialCode = materialCode || change.new_data?.material_code
        createdList.push({
          container_id: change.new_data?.container_id,
          container_code: change.new_data?.container_code,
          quantity: Number(change.new_data?.packed_quantity) || 0
        })
      } else if (operation === 'deleted') {
        materialCode = materialCode || change.old_data?.material_code
        deletedList.push({
          container_id: change.old_data?.container_id,
          container_code: change.old_data?.container_code,
          quantity: Number(change.old_data?.packed_quantity) || 0
        })
      } else if (operation === 'updated') {
        materialCode = materialCode || change.new_data?.material_code
        updatedChanges.push(change)
      } else if (operation === 'moved') {
        // 移动操作：相当于从旧位置删除 + 到新位置创建
        materialCode = materialCode || change.old_data?.material_code || change.new_data?.material_code
        if (change.old_data) {
          deletedList.push({
            container_id: change.old_data?.container_id,
            container_code: change.old_data?.container_code,
            quantity: Number(change.old_data?.packed_quantity) || 0
          })
        }
        if (change.new_data) {
          createdList.push({
            container_id: change.new_data?.container_id,
            container_code: change.new_data?.container_code,
            quantity: Number(change.new_data?.packed_quantity) || 0
          })
        }
      }
    })

    // 关键：内部抵消！找出同时出现在删除和创建中的分配（中间状态）
    const { netDeleted, netCreated } = cancelInternalTransitions(deletedList, createdList)

    console.log(`[合并分析] 物料 ${materialCode}:`)
    console.log(`  原始删除: ${deletedList.map(d => `${d.container_code}(${d.quantity})`).join(', ') || '无'}`)
    console.log(`  原始创建: ${createdList.map(c => `${c.container_code}(${c.quantity})`).join(', ') || '无'}`)
    console.log(`  净删除: ${netDeleted.map(d => `${d.container_code}(${d.quantity})`).join(', ') || '无'}`)
    console.log(`  净创建: ${netCreated.map(c => `${c.container_code}(${c.quantity})`).join(', ') || '无'}`)

    // 比较净变化
    if (netDeleted.length === 0 && netCreated.length === 0) {
      // 净效果为零，抵消所有创建和删除记录
      console.log(`  结果: 完全抵消`)
      // 但保留更新操作
      mergedAssignmentChanges.push(...updatedChanges)
    } else {
      // 净效果不为零，生成合并后的变更记录
      const mergedChange = createMergedAssignmentChange(
        materialId,
        materialCode,
        netDeleted,
        netCreated,
        latestChange
      )
      if (mergedChange) {
        console.log(`  结果: ${mergedChange.description}`)
        mergedAssignmentChanges.push(mergedChange)
      } else {
        console.log(`  结果: 仅有未分配记录变动，已过滤`)
      }
      // 保留更新操作
      mergedAssignmentChanges.push(...updatedChanges)
    }
  })

  // 合并结果：其他变更 + 合并后的分配变更
  const result = [...otherChanges, ...mergedAssignmentChanges]

  // 按时间排序（最新的在前）
  result.sort((a, b) => {
    const timeA = new Date(a.created_at).getTime()
    const timeB = new Date(b.created_at).getTime()
    return timeB - timeA
  })

  return result
}

/**
 * 内部抵消：移除同时出现在删除和创建列表中的分配（中间状态）
 * 例如：A -> B -> C，B 同时被删除和创建，应该抵消，净变化是 A -> C
 *
 * 匹配规则：
 * 1. 优先匹配 container_id + quantity
 * 2. 如果 container_id 不可用，使用 container_code + quantity
 * 3. 类型转换：确保 container_id 和 quantity 的类型一致
 */
const cancelInternalTransitions = (deletedList, createdList) => {
  const netDeleted = [...deletedList]
  const netCreated = [...createdList]

  // 用于标记已匹配的索引
  const matchedDeletedIndices = new Set()
  const matchedCreatedIndices = new Set()

  // 查找匹配项（container_id/container_code + quantity 相同）
  for (let i = 0; i < netDeleted.length; i++) {
    if (matchedDeletedIndices.has(i)) continue

    const del = netDeleted[i]
    // 标准化删除项的值 - 使用特殊标记处理 null/undefined
    const delContainerId = del.container_id == null ? '__UNASSIGNED__' : String(del.container_id)
    const delContainerCode = del.container_code == null ? '__UNASSIGNED__' : String(del.container_code)
    const delQuantity = Number(del.quantity) || 0

    for (let j = 0; j < netCreated.length; j++) {
      if (matchedCreatedIndices.has(j)) continue

      const cre = netCreated[j]
      // 标准化创建项的值 - 使用特殊标记处理 null/undefined
      const creContainerId = cre.container_id == null ? '__UNASSIGNED__' : String(cre.container_id)
      const creContainerCode = cre.container_code == null ? '__UNASSIGNED__' : String(cre.container_code)
      const creQuantity = Number(cre.quantity) || 0

      // 匹配条件：container_id 或 container_code 必须有效且相同
      // 修复：不能仅因为两者都是 '__UNASSIGNED__' 就匹配，必须是真正相同的容器
      const idMatch = delContainerId !== '__UNASSIGNED__' &&
                      creContainerId !== '__UNASSIGNED__' &&
                      delContainerId === creContainerId
      const codeMatch = delContainerCode !== '__UNASSIGNED__' &&
                        creContainerCode !== '__UNASSIGNED__' &&
                        delContainerCode === creContainerCode
      // 只有真正相同容器（至少一个有效匹配）才认为是同一容器
      const containerMatch = idMatch || codeMatch
      const quantityMatch = delQuantity === creQuantity

      if (containerMatch && quantityMatch) {
        // 找到匹配，标记为已匹配
        matchedDeletedIndices.add(i)
        matchedCreatedIndices.add(j)
        const displayContainer = delContainerCode === '__UNASSIGNED__' ? '未分配' : (delContainerCode || delContainerId)
        console.log(`[内部抵消] 匹配成功: container=${displayContainer}, quantity=${delQuantity}`)
        break
      }
    }
  }

  // 过滤掉已匹配的项
  return {
    netDeleted: netDeleted.filter((_, i) => !matchedDeletedIndices.has(i)),
    netCreated: netCreated.filter((_, j) => !matchedCreatedIndices.has(j))
  }
}

/**
 * 比较两个分配状态是否相同
 */
const compareAssignmentStates = (deleted, created) => {
  // 如果都为空，状态相同（未分配 -> 未分配）
  if (deleted.length === 0 && created.length === 0) {
    return true
  }

  // 如果长度不同，状态不同
  if (deleted.length !== created.length) {
    return false
  }

  // 创建标准化的状态字符串用于比较
  const normalize = (assignments) => {
    return assignments
      .map(a => `${a.container_id}:${a.quantity}`)
      .sort()
      .join('|')
  }

  return normalize(deleted) === normalize(created)
}

/**
 * 创建合并后的分配变更记录
 */
const createMergedAssignmentChange = (materialId, materialCode, deleted, created, latestChange) => {
  // 确定变更类型和描述
  let changeType, description

  // 过滤掉"未分配"记录
  // 判断条件：container_id 为 null/undefined 且 container_code 也为空或为 'null'
  // 注意：后端保存的变更记录可能没有 container_id，但有 container_code
  const filterUnassigned = (assignments) => {
    return assignments.filter(a => {
      // 如果有有效的 container_code，认为是已分配状态
      if (a.container_code && a.container_code !== 'null' && a.container_code !== 'undefined') {
        return true
      }
      // 如果有有效的 container_id，认为是已分配状态
      if (a.container_id != null) {
        return true
      }
      // 否则是未分配状态，过滤掉
      return false
    })
  }

  const filteredDeleted = filterUnassigned(deleted)
  const filteredCreated = filterUnassigned(created)

  // 格式化分配列表：箱件编号，数量X
  const formatAssignments = (assignments) => {
    if (assignments.length === 0) return '无'
    return assignments.map(a => {
      const containerDisplay = a.container_code || `箱件#${a.container_id}`
      return `${containerDisplay}，数量${a.quantity}`
    }).join('；')
  }

  // 如果过滤后两边都为空，说明只有"未分配"记录的变动，不需要显示
  if (filteredDeleted.length === 0 && filteredCreated.length === 0) {
    return null // 返回null表示不需要显示这条变更
  }

  if (filteredDeleted.length === 0 && filteredCreated.length > 0) {
    // 新增分配（未分配 -> 有分配）
    changeType = 'assignment_created'
    description = `物料 ${materialCode} 新增分配：${formatAssignments(filteredCreated)}`
  } else if (filteredDeleted.length > 0 && filteredCreated.length === 0) {
    // 删除分配（有分配 -> 未分配）
    changeType = 'assignment_deleted'
    description = `物料 ${materialCode} 删除分配：${formatAssignments(filteredDeleted)}`
  } else {
    // 重新分配（A -> B）
    changeType = 'assignment_moved'
    description = `物料 ${materialCode} 重新分配：\n原分配：${formatAssignments(filteredDeleted)}\n新分配：${formatAssignments(filteredCreated)}`
  }

  return {
    id: latestChange?.id || `merged_${materialId}_${Date.now()}`,
    change_type: changeType,
    entity_type: 'assignment',
    entity_id: materialId,
    description: description,
    old_data: filteredDeleted.length > 0 ? { assignments: filteredDeleted } : null,
    new_data: filteredCreated.length > 0 ? { assignments: filteredCreated } : null,
    created_at: latestChange?.created_at || new Date().toISOString(),
    created_by_name: latestChange?.created_by_name || '',
    is_saved: latestChange?.is_saved ?? true,
    is_merged: true // 标记为合并后的记录
  }
}

/**
 * 合并已保存和未保存的变更，并应用前端筛选
 */
const mergeChanges = () => {
  // 转换未保存的变更
  convertPendingChangesToRecords()

  console.log('[mergeChanges] 未保存变更数量:', unsavedChanges.value.length)
  console.log('[mergeChanges] 已保存变更数量:', savedChanges.value.length)

  // ========================================
  // 对未保存和已保存的变更分别应用智能合并/抵消
  // ========================================
  const filteredUnsaved = filterCancelledChanges(unsavedChanges.value)
  const filteredSaved = filterCancelledChanges(savedChanges.value)

  console.log('[mergeChanges] 过滤后未保存变更数量:', filteredUnsaved.length)
  console.log('[mergeChanges] 过滤后已保存变更数量:', filteredSaved.length)

  // 合并两个列表，过滤后的未保存变更在前面
  let allChanges = [...filteredUnsaved, ...filteredSaved]

  // 应用前端筛选（对未保存的变更进行筛选）
  if (filters.entity_type || filters.operation) {
    allChanges = allChanges.filter(change => {
      // 提取 entity_type 和 operation
      const changeEntityType = change.entity_type
      const changeOperation = change.change_type ? change.change_type.split('_').pop() : null

      // 检查 entity_type 筛选
      if (filters.entity_type && changeEntityType !== filters.entity_type) {
        return false
      }

      // 检查 operation 筛选
      if (filters.operation && changeOperation !== filters.operation) {
        return false
      }

      return true
    })
  }

  console.log('[mergeChanges] 最终显示变更数量:', allChanges.length)
  changes.value = allChanges
}

/**
 * 处理实体类型变更
 * 当选择物料或箱件时，清除"移动"操作（因为只有分配关系才有移动）
 */
const handleEntityTypeChange = () => {
  // 如果选择了物料或箱件，且当前操作是"移动"，则清除操作筛选
  if ((filters.entity_type === 'material' || filters.entity_type === 'container') &&
      filters.operation === 'moved') {
    filters.operation = null
  }
  loadChanges()
}

const handleDateRangeChange = (value) => {
  if (value && value.length === 2) {
    filters.start_date = value[0]
    filters.end_date = value[1]
  } else {
    filters.start_date = null
    filters.end_date = null
  }
  loadChanges()
}

const resetFilters = () => {
  filters.entity_type = null
  filters.operation = null
  filters.start_date = null
  filters.end_date = null
  filters.is_archived = 0  // 重置为默认值：只显示当前版本的变更
  dateRange.value = []
  pagination.page = 1
  loadChanges()
}

/**
 * 清空变更历史（仅管理员）
 */
const handleClearHistory = async () => {
  try {
    // 显示确认对话框
    await ElMessageBox.confirm(
      '确定要清空此方案的所有变更历史记录吗？此操作不可撤销！',
      '警告',
      {
        confirmButtonText: '确定清空',
        cancelButtonText: '取消',
        type: 'warning',
        distinguishCancelAndClose: true
      }
    )

    // 用户确认后，调用删除 API
    loading.value = true
    try {
      console.log('[清空历史] 传递的 planId:', props.planId, '类型:', typeof props.planId)
      const response = await draftChangesApi.deleteAllChanges(props.planId)

      // axios 响应数据在 response.data 中
      const deletedCount = response.data?.deleted_count || response.deleted_count || 0
      ElMessage.success(`成功清空 ${deletedCount} 条变更历史记录`)

      // 重新加载变更列表
      await loadChanges()
    } catch (error) {
      console.error('[清空历史] 删除失败:', error)
      if (error.response?.status === 403) {
        ElMessage.error('权限不足：只有管理员可以清空变更历史')
      } else {
        ElMessage.error('清空变更历史失败: ' + (error.response?.data?.detail || error.message))
      }
    } finally {
      loading.value = false
    }
  } catch (action) {
    // 用户取消操作
    if (action === 'cancel' || action === 'close') {
      console.log('[清空历史] 用户取消操作')
    }
  }
}

const handleRowClick = (row) => {
  viewDetail(row)
}

const viewDetail = (row) => {
  selectedChangeId.value = row.id
  // 如果是未保存的变更（ID以NEW_开头）或合并后的记录（is_merged=true），传递完整数据
  // 合并后的记录包含合并后的描述和数据，不能从API获取（API只有原始单条记录）
  if ((row.id && String(row.id).startsWith('NEW_')) || row.is_merged) {
    selectedChangeData.value = row
  } else {
    selectedChangeData.value = null
  }
  detailDialogVisible.value = true
}

// 格式化方法
const formatDateTime = (datetime) => {
  return datetime ? dayjs(datetime).format('YYYY-MM-DD HH:mm:ss') : '-'
}

const getChangeTypeLabel = (type) => {
  const labels = {
    material_created: '物料-新增',
    material_updated: '物料-更新',
    material_deleted: '物料-删除',
    assignment_created: '分配-创建',
    assignment_updated: '分配-更新',
    assignment_deleted: '分配-删除',
    assignment_moved: '分配-移动',
    container_created: '箱件-创建',
    container_updated: '箱件-更新',
    container_deleted: '箱件-删除',
    batch_import: '批量导入'
  }
  return labels[type] || type
}

const getChangeTypeTagType = (type) => {
  if (type.includes('created')) return 'success'
  if (type.includes('updated') || type.includes('moved')) return 'warning'
  if (type.includes('deleted')) return 'danger'
  return 'info'
}

const getEntityTypeLabel = (type) => {
  const labels = {
    material: '物料',
    assignment: '分配关系',
    container: '箱件',
    batch: '批量操作'
  }
  return labels[type] || type
}

// 生命周期
onMounted(() => {
  loadChanges()
})

// 监听 pendingChanges 变化，自动刷新未保存变更列表
watch(() => props.pendingChanges, () => {
  mergeChanges()
}, { deep: true })

// 暴露方法供父组件调用
defineExpose({
  loadChanges
})
</script>

<style scoped lang="scss">
.change-history {
  .filter-card {
    margin-bottom: 16px;
  }

  .table-card {
    :deep(.el-card__body) {
      padding: 0;
    }

    .el-table {
      :deep(.el-table__row) {
        cursor: pointer;

        &:hover {
          background-color: var(--el-fill-color-light);
        }
      }
    }
  }

  .pagination-container {
    padding: 16px;
    display: flex;
    justify-content: flex-end;
    border-top: 1px solid var(--el-border-color-lighter);
  }

  // 描述单元格样式：单行显示，省略号，hover显示完整内容
  .description-cell {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    max-width: 100%;
  }
}

// Tooltip支持多行显示
:deep(.el-tooltip__popper) {
  max-width: 600px;
  white-space: pre-line;
  line-height: 1.6;
}
</style>

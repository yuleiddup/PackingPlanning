<template>
  <div class="packing-plan-detail">
    <div class="page-header">
      <div class="header-left">
        <button class="btn btn-secondary" @click="goBack">
          ← 返回
        </button>
        <h1>{{ plan.plan_name || plan.name }}</h1>
      </div>
      <div class="header-right">
        <button class="btn btn-success" @click="refreshData" :disabled="refreshing">
          {{ refreshing ? '刷新中...' : '刷新' }}
        </button>
        <button class="btn btn-primary" @click="openPackingEditor">
          装箱编辑
        </button>
      </div>
    </div>

    <div class="plan-info">
      <div class="info-card">
        <div class="info-header">
          <h3>方案信息</h3>
          <button class="btn btn-primary btn-sm" @click="openEditPlanDialog">
            编辑方案信息
          </button>
        </div>
        <div class="info-grid">
          <div class="info-item">
            <label>方案名称:</label>
            <span>{{ plan.plan_name || plan.name }}</span>
          </div>
          <div class="info-item">
            <label>项目编号:</label>
            <span>{{ plan.project?.project_code || '未设置' }}</span>
          </div>
          <div class="info-item">
            <label>项目名称:</label>
            <span>{{ plan.project?.project_name || '未设置项目' }}</span>
          </div>
          <div class="info-item">
            <label>状态:</label>
            <span :class="getStatusClass(plan.status)">
              {{ getStatusText(plan.status) }}
            </span>
          </div>
          <div class="info-item">
            <label>编制:</label>
            <span>{{ plan.preparer || '未设置' }}</span>
          </div>
          <div class="info-item">
            <label>校对:</label>
            <span>{{ plan.checker || '未设置' }}</span>
          </div>
          <div class="info-item">
            <label>审核:</label>
            <span>{{ plan.reviewer || '未设置' }}</span>
          </div>
          <div class="info-item">
            <label>批准:</label>
            <span>{{ plan.approver_name || '未设置' }}</span>
          </div>
          <div class="info-item">
            <label>创建时间:</label>
            <span>{{ formatDate(plan.created_at) }}</span>
          </div>
        </div>
        <div class="info-notes">
          <label>备注:</label>
          <p>{{ plan.notes || '无备注' }}</p>
        </div>
      </div>
    </div>

    <div class="containers-section">
      <h3>箱件清单</h3>
      <div class="containers-table">
        <table>
          <thead>
            <tr>
              <th>编号</th>
              <th>名称</th>
              <th>包装方式</th>
              <th>包装供应商</th>
              <th>装箱图图号</th>
              <th>尺寸(长×宽×高)</th>
              <th>净重(kg)</th>
              <th>毛重(kg)</th>
              <th>物料数量</th>
              <th>备注</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="container in containers"
              :key="container.id"
              @click="selectContainer(container)"
              :class="{ active: selectedContainer?.id === container.id }"
            >
              <td>{{ container.container_code }}</td>
              <td>{{ getContainerDisplayName(container) }}</td>
              <td>{{ container.packaging_method || '-' }}</td>
              <td>{{ container.packaging_supplier || '-' }}</td>
              <td>{{ container.packing_drawing || '-' }}</td>
              <td>
                <span v-if="container.length && container.width && container.height">
                  {{ container.length }}×{{ container.width }}×{{ container.height }}
                </span>
                <span v-else>-</span>
              </td>
              <td>{{ container.net_weight || '-' }}</td>
              <td>{{ container.gross_weight || '-' }}</td>
              <td>{{ container.material_count || 0 }}</td>
              <td>{{ container.notes || '-' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 物料分配对话框 -->
    <el-dialog
      v-model="showMaterialsDialog"
      :title="`${selectedContainer?.container_name || ''} - 物料分配`"
      width="800px"
      @closed="clearMaterialAssignments"
    >
      <div class="materials-table">
        <table>
          <thead>
            <tr>
              <th>物料编号</th>
              <th>组件图号</th>
              <th>描述</th>
              <th>规格</th>
              <th>数量</th>
              <th>重量</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="assignment in materialAssignments" :key="assignment.id">
              <td>{{ assignment.material?.part_drawing || '-' }}</td>
              <td>{{ assignment.material?.component_drawing || '-' }}</td>
              <td>{{ assignment.material?.description || '-' }}</td>
              <td>{{ assignment.material?.specification || '-' }}</td>
              <td>{{ assignment.planned_quantity || 0 }}</td>
              <td>{{ assignment.material?.weight || '-' }} kg</td>
            </tr>
          </tbody>
        </table>
      </div>
    </el-dialog>

    <!-- 添加/编辑箱件对话框 -->
    <div v-if="showAddContainerDialog" class="modal">
      <div class="modal-content">
        <h3>{{ editingContainer ? '编辑箱件' : '添加箱件' }}</h3>
        <form @submit.prevent="saveContainer">
          <div class="form-group">
            <label>箱件名称 *</label>
            <input v-model="containerForm.container_name" type="text" required />
          </div>
          <div v-if="!editingContainer" class="form-group">
            <label>箱件编号生成 *</label>
            <BoxCodeSelector
              v-model="containerForm.container_code"
              :plan-id="route.params.id"
              @prefix-changed="onBoxCodePrefixChanged"
            />
          </div>
          <div v-else class="form-group">
            <label>箱件编号</label>
            <input v-model="containerForm.container_code" type="text" readonly />
          </div>
          <div class="form-row">
            <div class="form-group">
              <label>包装方式</label>
              <input v-model="containerForm.packaging_method" type="text" placeholder="例如：木箱、纸箱" />
            </div>
            <div class="form-group">
              <label>包装供应商</label>
              <input v-model="containerForm.packaging_supplier" type="text" placeholder="供应商名称" />
            </div>
          </div>
          <div class="form-group">
            <label>装箱图图号</label>
            <input v-model="containerForm.packing_drawing" type="text" placeholder="图纸编号" />
          </div>
          <div class="form-row">
            <div class="form-group">
              <label>长度 (cm)</label>
              <input v-model="containerForm.length" type="number" step="0.01" placeholder="0.00" />
            </div>
            <div class="form-group">
              <label>宽度 (cm)</label>
              <input v-model="containerForm.width" type="number" step="0.01" placeholder="0.00" />
            </div>
            <div class="form-group">
              <label>高度 (cm)</label>
              <input v-model="containerForm.height" type="number" step="0.01" placeholder="0.00" />
            </div>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label>净重 (kg)</label>
              <input v-model="containerForm.net_weight" type="number" step="0.001" placeholder="0.000" />
            </div>
            <div class="form-group">
              <label>毛重 (kg)</label>
              <input v-model="containerForm.gross_weight" type="number" step="0.001" placeholder="0.000" />
            </div>
          </div>
          <div class="form-group">
            <label>备注</label>
            <textarea v-model="containerForm.notes" rows="3" placeholder="请输入备注信息"></textarea>
          </div>
          <div class="form-actions">
            <button type="button" class="btn btn-secondary" @click="closeContainerDialog">
              取消
            </button>
            <button type="submit" class="btn btn-primary">
              保存
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- 添加物料对话框 -->
    <div v-if="showAddMaterialDialog" class="modal">
      <div class="modal-content">
        <h3>添加物料到箱件</h3>
        <form @submit.prevent="saveMaterialAssignment">
          <div class="form-group">
            <label>物料</label>
            <select v-model="materialForm.material_id" required>
              <option value="">请选择物料</option>
              <option v-for="material in materials" :key="material.id" :value="material.id">
                {{ material.part_drawing || '-' }} - {{ material.description }}
              </option>
            </select>
          </div>
          <div class="form-group">
            <label>数量</label>
            <input v-model="materialForm.quantity" type="number" required />
          </div>
          <div class="form-group">
            <label>重量 (kg)</label>
            <input v-model="materialForm.weight" type="number" step="0.01" />
          </div>
          <div class="form-actions">
            <button type="button" class="btn btn-secondary" @click="closeMaterialDialog">
              取消
            </button>
            <button type="submit" class="btn btn-primary">
              保存
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- 编辑方案信息对话框 -->
    <div v-if="showEditPlanDialog" class="modal">
      <div class="modal-content">
        <h3>编辑方案信息</h3>
        <form @submit.prevent="savePlanInfo">
          <div class="form-group">
            <label>方案名称 *</label>
            <input v-model="planForm.plan_name" type="text" required />
          </div>
          <div class="form-group">
            <label>所属项目 *</label>
            <select v-model="planForm.project_id" required>
              <option value="">请选择项目</option>
              <option v-for="project in projects" :key="project.id" :value="project.id">
                {{ project.project_code }} - {{ project.project_name }}
              </option>
            </select>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label>编制</label>
              <select v-model="planForm.preparer">
                <option value="">请选择编制人员</option>
                <option v-for="user in users" :key="user.id" :value="user.full_name || user.username">
                  {{ user.full_name || user.username }}
                </option>
              </select>
            </div>
            <div class="form-group">
              <label>校对</label>
              <select v-model="planForm.checker">
                <option value="">请选择校对人员</option>
                <option v-for="user in users" :key="user.id" :value="user.full_name || user.username">
                  {{ user.full_name || user.username }}
                </option>
              </select>
            </div>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label>审核</label>
              <select v-model="planForm.reviewer">
                <option value="">请选择审核人员</option>
                <option v-for="user in users" :key="user.id" :value="user.full_name || user.username">
                  {{ user.full_name || user.username }}
                </option>
              </select>
            </div>
            <div class="form-group">
              <label>批准</label>
              <select v-model="planForm.approver_name">
                <option value="">请选择批准人员</option>
                <option v-for="user in users" :key="user.id" :value="user.full_name || user.username">
                  {{ user.full_name || user.username }}
                </option>
              </select>
            </div>
          </div>
          <div class="form-group">
            <label>备注</label>
            <textarea v-model="planForm.notes" rows="4" placeholder="请输入方案备注信息"></textarea>
          </div>
          <div class="form-actions">
            <button type="button" class="btn btn-secondary" @click="closePlanDialog">
              取消
            </button>
            <button type="submit" class="btn btn-primary">
              保存
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- 回到顶部按钮 -->
    <transition name="fade">
      <div v-show="showBackToTop" class="back-to-top" @click="scrollToTop" title="回到顶部">
        <span>↑</span>
      </div>
    </transition>
  </div>
</template>

<script>
import { ref, reactive, onMounted, onBeforeUnmount, toRaw } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { packingPlanApi } from '@/services/packing-plans'
import { materialApi } from '@/services/materials'
import { containerApi } from '@/services/containers'
import { projectApi } from '@/services/projects'
import { userApi } from '@/services/users'
import { ElMessage, ElMessageBox } from 'element-plus'
import BoxCodeSelector from '@/components/BoxCodeSelector.vue'
import { useAuthStore } from '@/store/auth'

export default {
  name: 'PackingPlanDetail',
  components: {
    BoxCodeSelector
  },
  setup() {
    const route = useRoute()
    const router = useRouter()
    const authStore = useAuthStore()

    const plan = ref({})
    const containers = ref([])
    const materials = ref([])
    const projects = ref([])
    const users = ref([])  // 用户列表（用于工作流人员选择）
    const materialAssignments = ref([])
    const selectedContainer = ref(null)
    const refreshing = ref(false)
    const showBackToTop = ref(false)

    const showAddContainerDialog = ref(false)
    const showAddMaterialDialog = ref(false)
    const showEditPlanDialog = ref(false)
    const showBoxCodeDialog = ref(false)
    const showMaterialsDialog = ref(false)
    const editingContainer = ref(null)

    const containerForm = reactive({
      container_name: '',
      container_code: '',
      packaging_method: '',
      packaging_supplier: '',
      packing_drawing: '',
      length: '',
      width: '',
      height: '',
      net_weight: '',
      gross_weight: '',
      notes: ''
    })

    const materialForm = reactive({
      material_id: '',
      quantity: '',
      weight: ''
    })

    const planForm = reactive({
      plan_name: '',
      project_id: null,
      notes: '',
      preparer: '',      // 编制人员
      checker: '',       // 校对人员
      reviewer: '',      // 审核人员
      approver_name: ''  // 批准人员
    })

    const loadPlanDetail = async () => {
      try {
        console.log('加载方案详情，ID:', route.params.id)
        const response = await packingPlanApi.getPlanDetail(route.params.id)
        console.log('方案详情响应:', response)
        plan.value = response.data || {}
        
        // 加载该方案的所有容器
        await loadContainers()
      } catch (error) {
        console.error('加载方案详情失败:', error)
      }
    }
    
    const loadContainers = async () => {
      try {
        console.log('开始加载容器数据, 方案ID:', route.params.id)

        // 优化：使用后端提供的包含物料数量的 API
        const response = await containerApi.getContainers({
          plan_id: route.params.id,
          include_material_count: true  // 请求后端返回物料数量
        })
        console.log('容器API响应:', response)

        let containerList = []
        if (response.data) {
          if (Array.isArray(response.data)) {
            containerList = response.data
          } else if (response.data.items && Array.isArray(response.data.items)) {
            containerList = response.data.items
          } else if (response.data.data && Array.isArray(response.data.data)) {
            containerList = response.data.data
          }
        }

        // 如果后端没有返回物料数量，则批量加载（一次请求获取所有）
        if (containerList.length > 0 && containerList[0].material_count === undefined) {
          console.log('后端未返回物料数量，批量加载...')
          await loadAllMaterialCounts(containerList)
        }

        containers.value = containerList
        console.log('容器数据加载完成，数量:', containerList.length)
      } catch (error) {
        console.error('加载容器失败:', error)
        containers.value = []
      }
    }

    // 优化：批量加载所有容器的物料数量
    const loadAllMaterialCounts = async (containerList) => {
      try {
        const { materialAssignmentApi } = await import('@/services/material-assignments')

        // 一次请求获取该方案的所有物料分配
        const response = await materialAssignmentApi.getMaterialAssignments({
          plan_id: route.params.id
        })

        let allAssignments = []
        if (response.data) {
          if (Array.isArray(response.data)) {
            allAssignments = response.data
          } else if (response.data.items) {
            allAssignments = response.data.items
          } else if (response.data.data) {
            allAssignments = response.data.data
          }
        }

        // 统计每个容器的物料数量
        const countMap = {}
        allAssignments.forEach(assignment => {
          const containerId = assignment.container_id
          countMap[containerId] = (countMap[containerId] || 0) + 1
        })

        // 设置每个容器的物料数量
        containerList.forEach(container => {
          container.material_count = countMap[container.id] || 0
        })

        console.log('批量加载物料数量完成')
      } catch (error) {
        console.error('批量加载物料数量失败:', error)
        // 失败时设置为0
        containerList.forEach(container => {
          container.material_count = 0
        })
      }
    }

    // 加载项目列表
    const loadProjects = async () => {
      try {
        const response = await projectApi.getProjects()
        projects.value = response.data.items || response.data || []
      } catch (error) {
        console.error('加载项目列表失败:', error)
        ElMessage.error('加载项目列表失败')
      }
    }

    // 加载用户列表（用于工作流人员选择）
    const loadUsers = async () => {
      try {
        const response = await userApi.getUsers({ status: 'active' })
        users.value = response.data.items || response.data || []
      } catch (error) {
        console.error('加载用户列表失败:', error)
      }
    }

    // 保存方案信息
    const savePlanInfo = async () => {
      try {
        console.log('保存方案信息:', planForm)

        const formData = toRaw(planForm)
        const response = await packingPlanApi.updatePlan(route.params.id, formData)

        ElMessage.success('方案信息更新成功')

        // 只更新方案信息，不重新加载容器数据
        if (response.data) {
          plan.value = { ...plan.value, ...response.data }
        }

        closePlanDialog()
      } catch (error) {
        console.error('保存方案信息失败:', error)

        let errorMessage = '保存失败'
        if (error.response?.data?.detail) {
          if (Array.isArray(error.response.data.detail)) {
            const validationErrors = error.response.data.detail.map(err => {
              const field = err.loc ? err.loc.join('.') : '未知字段'
              return `${field}: ${err.msg}`
            }).join('\n')
            errorMessage = `参数验证失败:\n${validationErrors}`
          } else {
            errorMessage = error.response.data.detail
          }
        }

        ElMessage.error({
          message: errorMessage,
          duration: 5000,
          showClose: true
        })
      }
    }

    // 关闭方案编辑对话框
    const closePlanDialog = () => {
      showEditPlanDialog.value = false
      Object.assign(planForm, {
        plan_name: '',
        project_id: null,
        notes: '',
        preparer: '',
        checker: '',
        reviewer: '',
        approver_name: ''
      })
    }

    // 打开方案编辑对话框时填充当前数据
    const openEditPlanDialog = () => {
      // 如果方案没有设置编制人员，默认为当前用户
      const defaultPreparer = plan.value.preparer || authStore.userName || ''

      Object.assign(planForm, {
        plan_name: plan.value.plan_name || '',
        project_id: plan.value.project_id || null,
        notes: plan.value.notes || '',
        preparer: defaultPreparer,
        checker: plan.value.checker || '',
        reviewer: plan.value.reviewer || '',
        approver_name: plan.value.approver_name || ''
      })
      showEditPlanDialog.value = true
    }

    const loadMaterials = async () => {
      try {
        const response = await materialApi.getMaterials()
        materials.value = response.data.items || []
      } catch (error) {
        console.error('加载物料失败:', error)
      }
    }

    const loadMaterialAssignments = async (containerId) => {
      try {
        const response = await packingPlanApi.getMaterialAssignments(containerId)
        materialAssignments.value = response.data || []
      } catch (error) {
        console.error('加载物料分配失败:', error)
      }
    }

    const selectContainer = (container) => {
      selectedContainer.value = container
      loadMaterialAssignments(container.id)
      showMaterialsDialog.value = true
    }

    const clearMaterialAssignments = () => {
      materialAssignments.value = []
      selectedContainer.value = null
    }

    const saveContainer = async () => {
      try {
        const data = {
          ...containerForm,
          plan_id: route.params.id
        }
        
        if (editingContainer.value) {
          await containerApi.updateContainer(editingContainer.value.id, data)
        } else {
          await containerApi.createContainer(data)
        }
        
        // Refresh both plan detail and notify other components
        await loadPlanDetail()
        
        // Notify other components that container data has changed
        window.parent.postMessage({
          type: 'CONTAINER_DATA_UPDATED',
          planId: route.params.id,
          action: editingContainer.value ? 'updated' : 'created'
        }, '*')
        
        closeContainerDialog()
      } catch (error) {
        console.error('保存箱件失败:', error)
      }
    }

    const editContainer = (container) => {
      editingContainer.value = container
      Object.assign(containerForm, container)
      showAddContainerDialog.value = true
    }

    const deleteContainer = async (id) => {
      try {
        await ElMessageBox.confirm(
          '确定要删除此箱件吗？删除后该箱件中的所有物料分配也将被删除。',
          '删除箱件确认',
          {
            confirmButtonText: '确定删除',
            cancelButtonText: '取消',
            type: 'warning'
          }
        )

        await containerApi.deleteContainer(id)
        await loadPlanDetail()

        // Notify other components that container data has changed
        window.parent.postMessage({
          type: 'CONTAINER_DATA_UPDATED',
          planId: route.params.id,
          action: 'deleted',
          containerId: id
        }, '*')

        ElMessage.success('箱件已删除')

        if (selectedContainer.value?.id === id) {
          selectedContainer.value = null
          materialAssignments.value = []
        }
      } catch (error) {
        if (error === 'cancel' || error === 'close') {
          return
        }
        console.error('删除箱件失败:', error)
        ElMessage.error('删除箱件失败: ' + (error.response?.data?.detail || error.message))
      }
    }

    const saveMaterialAssignment = async () => {
      try {
        const data = {
          ...materialForm,
          container_id: selectedContainer.value.id
        }
        
        await packingPlanApi.addMaterialAssignment(data)
        await loadMaterialAssignments(selectedContainer.value.id)
        closeMaterialDialog()
      } catch (error) {
        console.error('保存物料分配失败:', error)
      }
    }

    const editMaterialAssignment = (assignment) => {
      // 编辑物料分配逻辑
      console.log('编辑物料分配:', assignment)
    }

    const deleteMaterialAssignment = async (id) => {
      try {
        await ElMessageBox.confirm(
          '确定要删除此物料分配吗？',
          '删除物料分配确认',
          {
            confirmButtonText: '确定删除',
            cancelButtonText: '取消',
            type: 'warning'
          }
        )

        await packingPlanApi.deleteMaterialAssignment(id)
        await loadMaterialAssignments(selectedContainer.value.id)
        ElMessage.success('物料分配已删除')
      } catch (error) {
        if (error === 'cancel' || error === 'close') {
          return
        }
        console.error('删除物料分配失败:', error)
        ElMessage.error('删除物料分配失败: ' + (error.response?.data?.detail || error.message))
      }
    }

    const closeContainerDialog = () => {
      showAddContainerDialog.value = false
      editingContainer.value = null
      Object.assign(containerForm, {
        container_name: '',
        container_code: '',
        packaging_method: '',
        packaging_supplier: '',
        packing_drawing: '',
        length: '',
        width: '',
        height: '',
        net_weight: '',
        gross_weight: '',
        notes: ''
      })
    }

    const onBoxCodePrefixChanged = (prefix) => {
      console.log('箱号前缀变更:', prefix)
      // 根据前缀自动设置箱件名称
      if (prefix && !containerForm.container_name) {
        const prefixNames = {
          'YMJ': '预埋件',
          'ZJ': '主机',
          'PTJ': '配套件',
          'BS': '备件',
          'FS': '工具',
          'WJ': '文件',
          'GH': '消耗材料',
          'ZCX': '主出线',
          'RE': '补发',
          'LCJ': '励磁机',
          'JDH': '集电环',
          'YXT': '油系统',
          'SXT': '水系统',
          'QXT': '氢系统',
          'QGD': '氢油水管道',
          'QYM': '氢油水预埋件',
          'LC': '励磁系统'
        }
        containerForm.container_name = prefixNames[prefix] || `${prefix}箱件`
      }
    }

    const closeMaterialDialog = () => {
      showAddMaterialDialog.value = false
      Object.assign(materialForm, {
        material_id: '',
        quantity: '',
        weight: ''
      })
    }

    const openPackingEditor = () => {
      // 在新标签页打开装箱编辑页面
      const url = `/packing-plans/${route.params.id}/edit`
      window.open(url, '_blank')
    }

    const refreshData = async () => {
      refreshing.value = true
      try {
        await loadPlanDetail()
        ElMessage.success('数据刷新成功')
      } catch (error) {
        console.error('刷新数据失败:', error)
        ElMessage.error('刷新数据失败')
      } finally {
        refreshing.value = false
      }
    }

    const goBack = () => {
      router.push('/packing-plans')
    }

    const getStatusClass = (status) => {
      const statusMap = {
        'draft': 'status-draft',
        'in_progress': 'status-progress',
        'completed': 'status-completed'
      }
      return statusMap[status] || 'status-default'
    }

    const getStatusText = (status) => {
      const statusMap = {
        'draft': '草稿',
        'in_progress': '进行中',
        'completed': '已完成'
      }
      return statusMap[status] || '未知'
    }

    const formatDate = (dateString) => {
      return new Date(dateString).toLocaleDateString('zh-CN')
    }

    const getContainerDisplayName = (container) => {
      // 解析箱号格式: YMJ-01/10-1/2
      const code = container.container_code
      if (!code) return container.container_name || '未命名箱件'

      // 匹配新格式: YMJ-01/10-1/2
      const match = code.match(/^([A-Z]+)-(\d+)\/(\d+)-(\d+)\/(\d+)$/)
      if (match) {
        const [, prefix, bigBoxSeq, totalBigBoxes, subBoxSeq, subBoxCount] = match

        // 前缀对应的中文名称
        const prefixNames = {
          'YMJ': '预埋件',
          'ZJ': '主机',
          'PTJ': '配套件',
          'BS': '备件',
          'FS': '工具',
          'WJ': '文件',
          'GH': '消耗材料',
          'ZCX': '主出线',
          'RE': '补发',
          'LCJ': '励磁机',
          'JDH': '集电环',
          'YXT': '油系统',
          'SXT': '水系统',
          'QXT': '氢系统',
          'QGD': '氢油水管道',
          'QYM': '氢油水预埋件',
          'LC': '励磁系统'
        }

        const prefixName = prefixNames[prefix] || prefix
        return `${prefixName}-${bigBoxSeq}/${totalBigBoxes}大箱-${subBoxSeq}/${subBoxCount}分箱`
      }

      // 如果不匹配新格式，尝试旧格式或直接返回原名称
      return container.container_name || code
    }

    // 滚动容器引用
    let scrollContainer = null

    // 监听滚动事件，控制回到顶部按钮的显示
    const handleScroll = (e) => {
      const container = e.target
      showBackToTop.value = container.scrollTop > 300
    }

    // 平滑滚动到顶部
    const scrollToTop = () => {
      if (scrollContainer) {
        scrollContainer.scrollTo({
          top: 0,
          behavior: 'smooth'
        })
      }
    }

    onMounted(() => {
      loadPlanDetail()
      loadMaterials()
      loadProjects()
      loadUsers()  // 加载用户列表

      // 查找滚动容器（layout-main）
      setTimeout(() => {
        scrollContainer = document.querySelector('.layout-main')
        if (scrollContainer) {
          scrollContainer.addEventListener('scroll', handleScroll)
          console.log('回到顶部按钮: 已绑定滚动监听')
        } else {
          console.warn('回到顶部按钮: 未找到滚动容器 .layout-main')
        }
      }, 100)
    })

    onBeforeUnmount(() => {
      if (scrollContainer) {
        scrollContainer.removeEventListener('scroll', handleScroll)
      }
    })

    return {
      plan,
      containers,
      materials,
      projects,
      users,  // 用户列表
      materialAssignments,
      selectedContainer,
      refreshing,
      showBackToTop,
      showAddContainerDialog,
      showAddMaterialDialog,
      showEditPlanDialog,
      showBoxCodeDialog,
      showMaterialsDialog,
      editingContainer,
      containerForm,
      materialForm,
      planForm,
      selectContainer,
      clearMaterialAssignments,
      saveContainer,
      editContainer,
      deleteContainer,
      saveMaterialAssignment,
      editMaterialAssignment,
      deleteMaterialAssignment,
      closeContainerDialog,
      closeMaterialDialog,
      onBoxCodePrefixChanged,
      openEditPlanDialog,
      savePlanInfo,
      closePlanDialog,
      openPackingEditor,
      refreshData,
      scrollToTop,
      goBack,
      getStatusClass,
      getStatusText,
      formatDate,
      getContainerDisplayName
    }
  }
}
</script>

<style scoped>
.packing-plan-detail {
  padding: 20px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 15px;
}

.plan-info {
  margin-bottom: 30px;
}

.info-card {
  background: white;
  border: 1px solid #ddd;
  border-radius: 8px;
  padding: 20px;
}

.info-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 2px solid #f0f0f0;
}

.info-header h3 {
  margin: 0;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 15px;
  margin-bottom: 20px;
}

.info-item {
  display: flex;
  gap: 10px;
}

.info-item label {
  font-weight: bold;
  min-width: 80px;
}

.info-notes {
  margin-top: 15px;
  padding-top: 15px;
  border-top: 1px solid #eee;
}

.info-notes label {
  font-weight: bold;
  display: block;
  margin-bottom: 8px;
}

.info-notes p {
  margin: 0;
  color: #606266;
  line-height: 1.6;
  white-space: pre-wrap;
}

.containers-section {
  margin-bottom: 30px;
}

.containers-table {
  margin-top: 20px;
}

.containers-table table {
  width: 100%;
  border-collapse: collapse;
  background: white;
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.containers-table th,
.containers-table td {
  padding: 12px;
  text-align: left;
  border-bottom: 1px solid #eee;
}

.containers-table th {
  background-color: #f8f9fa;
  font-weight: 600;
  color: #333;
  border-bottom: 2px solid #dee2e6;
}

.containers-table tbody tr {
  cursor: pointer;
  transition: background-color 0.2s;
}

.containers-table tbody tr:hover {
  background-color: #f8f9fa;
}

.containers-table tbody tr.active {
  background-color: #e3f2fd;
}

.containers-table .btn {
  margin-right: 8px;
}

.materials-section {
  margin-top: 30px;
}

.materials-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.materials-table table {
  width: 100%;
  border-collapse: collapse;
}

.materials-table th,
.materials-table td {
  padding: 12px;
  text-align: left;
  border-bottom: 1px solid #ddd;
}

.materials-table th {
  background-color: #f5f5f5;
  font-weight: bold;
}

.btn {
  padding: 8px 16px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  margin-right: 8px;
}

.btn-primary {
  background-color: #007bff;
  color: white;
}

.btn-secondary {
  background-color: #6c757d;
  color: white;
}

.btn-success {
  background-color: #28a745;
  color: white;
}

.btn-danger {
  background-color: #dc3545;
  color: white;
}

.btn-sm {
  padding: 4px 8px;
  font-size: 12px;
}

.modal {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background-color: rgba(0, 0, 0, 0.5);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
}

.modal-content {
  background: white;
  padding: 20px;
  border-radius: 8px;
  width: 500px;
  max-width: 90%;
  max-height: 90vh;
  overflow-y: auto;
}

.form-group {
  margin-bottom: 15px;
}

.form-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
  gap: 15px;
  margin-bottom: 15px;
}

.form-row .form-group {
  margin-bottom: 0;
}

.form-group label {
  display: block;
  margin-bottom: 5px;
  font-weight: bold;
}

.form-group input,
.form-group textarea,
.form-group select {
  width: 100%;
  padding: 8px 12px;
  border: 1px solid #ddd;
  border-radius: 4px;
}

.form-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 20px;
}

.status-draft {
  color: #6c757d;
}

.status-progress {
  color: #007bff;
}

.status-completed {
  color: #28a745;
}

/* 回到顶部按钮样式 */
.back-to-top {
  position: fixed;
  bottom: 40px;
  right: 40px;
  width: 50px;
  height: 50px;
  background-color: #007bff;
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  box-shadow: 0 4px 12px rgba(0, 123, 255, 0.4);
  transition: all 0.3s ease;
  z-index: 999;
  font-size: 24px;
  font-weight: bold;
}

.back-to-top:hover {
  background-color: #0056b3;
  transform: translateY(-5px);
  box-shadow: 0 6px 16px rgba(0, 123, 255, 0.6);
}

.back-to-top:active {
  transform: translateY(-2px);
}

/* 淡入淡出动画 */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
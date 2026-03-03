<template>
  <div class="projects-page">
    <div class="page-header">
      <h1>项目管理</h1>
      <div class="header-actions">
        <button class="btn btn-info" @click="goToMaterialCompare">
          项目物料对比
        </button>
        <button class="btn btn-primary" @click="showCreateDialog = true">
          新建项目
        </button>
      </div>
    </div>
    
    <div class="projects-list">
      <div class="search-bar">
        <input 
          v-model="searchKeyword" 
          type="text" 
          placeholder="搜索项目..."
          class="search-input"
        />
      </div>
      
      <div class="projects-table">
        <table>
          <thead>
            <tr>
              <th>项目名称</th>
              <th>项目编号</th>
              <th>工厂</th>
              <th>所有者</th>
              <th>状态</th>
              <th>创建时间</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="project in filteredProjects" :key="project.id">
              <td>{{ project.project_name }}</td>
              <td>{{ project.project_code }}</td>
              <td>{{ project.factory }}</td>
              <td>{{ project.created_by_name || '-' }}</td>
              <td>
                <span :class="getStatusClass(project.status)">
                  {{ getStatusText(project.status) }}
                </span>
              </td>
              <td>{{ formatDate(project.created_at) }}</td>
              <td>
                <button class="btn btn-sm btn-success" @click="exportMaterials(project)">
                  导出物料
                </button>
                <button class="btn btn-sm btn-primary" @click="editProject(project)">
                  编辑
                </button>
                <button class="btn btn-sm btn-danger" @click="deleteProject(project.id)">
                  删除
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- 创建/编辑项目对话框 -->
    <div v-if="showCreateDialog" class="modal">
      <div class="modal-content">
        <h3>{{ editingProject ? '编辑项目' : '新建项目' }}</h3>
        <form @submit.prevent="saveProject">
          <div class="form-group">
            <label>项目名称</label>
            <input v-model="projectForm.project_name" type="text" required />
          </div>
          <div class="form-group">
            <label>项目编号(制造令/工号)</label>
            <input v-model="projectForm.project_code" type="text" required />
          </div>
          <div class="form-group">
            <label>工厂</label>
            <select v-model="projectForm.factory" class="form-select">
              <option value="">请选择工厂</option>
              <option v-for="factory in factoryOptions" :key="factory.id" :value="factory.value">
                {{ factory.value }}
              </option>
            </select>
          </div>
          <div class="form-group">
            <label>描述</label>
            <textarea v-model="projectForm.description" rows="3"></textarea>
          </div>
          <div class="form-actions">
            <button type="button" class="btn btn-secondary" @click="closeDialog">
              取消
            </button>
            <button type="submit" class="btn btn-primary">
              保存
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, reactive, computed, onMounted, toRaw } from 'vue'
import { useRouter } from 'vue-router'
import { projectApi } from '@/services/projects'
import { projectMaterialApi } from '@/services/project-materials'
import { settingsApi } from '@/services/settings'
import { ElMessage } from 'element-plus'

export default {
  name: 'Projects',
  setup() {
    const router = useRouter()
    const projects = ref([])
    const searchKeyword = ref('')
    const showCreateDialog = ref(false)
    const editingProject = ref(null)
    const factoryOptions = ref([])

    const projectForm = reactive({
      project_name: '',
      project_code: '',
      factory: '',
      description: ''
    })

    const filteredProjects = computed(() => {
      if (!searchKeyword.value) return projects.value
      return projects.value.filter(project =>
        project.project_name.toLowerCase().includes(searchKeyword.value.toLowerCase()) ||
        project.project_code.toLowerCase().includes(searchKeyword.value.toLowerCase())
      )
    })

    const loadProjects = async () => {
      try {
        const response = await projectApi.getProjects()
        projects.value = response.data.items || response.data || []
      } catch (error) {
        console.error('加载项目失败:', error)
        ElMessage.error('加载项目失败')
      }
    }

    const loadFactoryOptions = async () => {
      try {
        const response = await settingsApi.getFactories()
        factoryOptions.value = response.data || []
      } catch (error) {
        console.error('加载工厂列表失败:', error)
        // 如果加载失败，使用默认值
        factoryOptions.value = [
          { id: 1, value: '1307' },
          { id: 2, value: '1308' },
          { id: 3, value: '1309' },
          { id: 4, value: '1310' }
        ]
      }
    }

    const saveProject = async () => {
      try {
        console.log('保存项目数据:', projectForm)
        console.log('编辑项目ID:', editingProject.value?.id)

        // Convert reactive object to plain object
        const formData = toRaw(projectForm)
        console.log('转换后的数据:', formData)

        if (editingProject.value) {
          const response = await projectApi.updateProject(editingProject.value.id, formData)
          console.log('更新项目响应:', response)
          ElMessage.success('项目更新成功')
        } else {
          const response = await projectApi.createProject(formData)
          console.log('创建项目响应:', response)
          ElMessage.success('项目创建成功')
        }

        await loadProjects()
        closeDialog()
      } catch (error) {
        console.error('保存项目失败:', error)
        console.error('错误状态:', error.response?.status)
        console.error('错误数据:', error.response?.data)

        let errorMessage = '保存项目失败'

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
      }
    }

    const editProject = (project) => {
      editingProject.value = project
      Object.assign(projectForm, project)
      showCreateDialog.value = true
    }

    const deleteProject = async (id) => {
      if (confirm('确定要删除此项目吗？')) {
        try {
          await projectApi.deleteProject(id)
          await loadProjects()
        } catch (error) {
          console.error('删除项目失败:', error)
        }
      }
    }

    const closeDialog = () => {
      showCreateDialog.value = false
      editingProject.value = null
      Object.assign(projectForm, {
        project_name: '',
        project_code: '',
        factory: '',
        description: ''
      })
    }

    const getStatusClass = (status) => {
      const statusMap = {
        'ACTIVE': 'status-active',
        'active': 'status-active',
        'COMPLETED': 'status-completed',
        'completed': 'status-completed',
        'INACTIVE': 'status-on-hold',
        'on_hold': 'status-on-hold'
      }
      return statusMap[status] || 'status-default'
    }

    const getStatusText = (status) => {
      const statusMap = {
        'ACTIVE': '进行中',
        'active': '进行中',
        'COMPLETED': '已完成',
        'completed': '已完成',
        'INACTIVE': '未激活',
        'on_hold': '暂停'
      }
      return statusMap[status] || '未知'
    }

    const formatDate = (dateString) => {
      return new Date(dateString).toLocaleDateString('zh-CN')
    }

    // 跳转到项目物料对比页面
    const goToMaterialCompare = () => {
      router.push('/projects/material-compare')
    }

    // 导出项目物料
    const exportMaterials = async (project) => {
      try {
        ElMessage.info('正在导出物料...')
        const response = await projectMaterialApi.exportProjectMaterials(project.id, 'xlsx')

        // 从响应头获取文件名或使用默认名称
        const filename = `${project.project_name}_物料清单.xlsx`
        projectMaterialApi.downloadFile(response.data, filename)

        ElMessage.success('导出成功')
      } catch (error) {
        console.error('导出物料失败:', error)
        ElMessage.error('导出物料失败')
      }
    }

    onMounted(() => {
      loadProjects()
      loadFactoryOptions()
    })

    return {
      projects,
      searchKeyword,
      showCreateDialog,
      editingProject,
      projectForm,
      filteredProjects,
      factoryOptions,
      saveProject,
      editProject,
      deleteProject,
      closeDialog,
      getStatusClass,
      getStatusText,
      formatDate,
      goToMaterialCompare,
      exportMaterials
    }
  }
}
</script>

<style scoped>
.projects-page {
  padding: 20px;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.header-actions {
  display: flex;
  gap: 10px;
}

.search-bar {
  margin-bottom: 20px;
}

.search-input {
  width: 300px;
  padding: 8px 12px;
  border: 1px solid #ddd;
  border-radius: 4px;
}

.projects-table table {
  width: 100%;
  border-collapse: collapse;
}

.projects-table th,
.projects-table td {
  padding: 12px;
  text-align: left;
  border-bottom: 1px solid #ddd;
}

.projects-table th {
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

.btn-danger {
  background-color: #dc3545;
  color: white;
}

.btn-info {
  background-color: #17a2b8;
  color: white;
}

.btn-success {
  background-color: #28a745;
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
}

.form-group {
  margin-bottom: 15px;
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

.form-select {
  background-color: #fff;
  cursor: pointer;
}

.form-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 20px;
}

.status-active {
  color: #28a745;
}

.status-completed {
  color: #6c757d;
}

.status-on-hold {
  color: #ffc107;
}
</style>